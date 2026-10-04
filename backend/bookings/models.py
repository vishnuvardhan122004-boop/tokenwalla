from django.db import models
from django.contrib.auth import get_user_model
from doctors.models import Doctor
from hospitals.models import Hospital
from scans.models import Scan
from bookings.utils import parse_slot_datetime

User = get_user_model()


class Booking(models.Model):
    # ── Booking lifecycle ─────────────────────────────────────────────────────
    #   PENDING → CONFIRMED → IN_PROGRESS → COMPLETED
    #                       → ON_HOLD (skip/resume)     → CANCELLED
    #                                                   → NO_SHOW
    # Renamed from the legacy waiting/held/in_progress/completed/cancelled set
    # (data migration 0010) to the spec-aligned settlement lifecycle. The
    # values gate money movement: refunds are only allowed BEFORE COMPLETED,
    # and payouts are only ever generated FROM COMPLETED bookings.
    # IN_PROGRESS / ON_HOLD keep the live hospital-queue semantics.
    PENDING     = 'PENDING'
    CONFIRMED   = 'CONFIRMED'
    IN_PROGRESS = 'IN_PROGRESS'
    ON_HOLD     = 'ON_HOLD'
    COMPLETED   = 'COMPLETED'
    CANCELLED   = 'CANCELLED'
    NO_SHOW     = 'NO_SHOW'
    STATUS = [
        (PENDING,     'Pending'),
        (CONFIRMED,   'Confirmed'),
        (IN_PROGRESS, 'In Progress'),
        (ON_HOLD,     'On Hold'),
        (COMPLETED,   'Completed'),
        (CANCELLED,   'Cancelled'),
        (NO_SHOW,     'No Show'),
    ]
    # Statuses in which money is still refundable to the patient (before the
    # visit is finalised). COMPLETED / CANCELLED / NO_SHOW are terminal.
    REFUNDABLE_STATUSES = (PENDING, CONFIRMED, IN_PROGRESS, ON_HOLD)

    # ── Doctor payout tracking ────────────────────────────────────────────────
    # Whether this booking's doctor share has been paid out. Only COMPLETED
    # bookings are ever picked up by the daily payout task.
    PAYOUT_PENDING    = 'PENDING'
    PAYOUT_PROCESSING = 'PROCESSING'
    PAYOUT_PAID       = 'PAID'
    PAYOUT_STATUS = [
        (PAYOUT_PENDING,    'Pending'),
        (PAYOUT_PROCESSING, 'Processing'),
        (PAYOUT_PAID,       'Paid'),
    ]
    user         = models.ForeignKey(User,     on_delete=models.CASCADE,  related_name='bookings')
    # ── The provider: EXACTLY ONE of doctor / scan ────────────────────────────
    # `doctor` was NOT NULL until scanning centres arrived. It is nullable now
    # because a scan booking has no doctor — but "nullable" is not "optional":
    # the CheckConstraint below requires exactly one of the two, so a booking
    # with neither is rejected by the database. That is deliberate. A missed
    # guard in application code then fails loudly at write time instead of
    # silently creating an orphan booking that no queue, payout or notification
    # can resolve.
    #
    # Read them through the provider_* properties rather than directly; that is
    # what keeps the ~20 display sites (WhatsApp, push, receipts) from each
    # needing their own None check.
    doctor       = models.ForeignKey(Doctor,   on_delete=models.PROTECT,  related_name='bookings',
                                     null=True, blank=True)
    scan         = models.ForeignKey(Scan,     on_delete=models.PROTECT,  related_name='bookings',
                                     null=True, blank=True)
    # The facility, either way — a hospital for a doctor booking, the centre
    # (also a Hospital row, kind=SCAN_CENTER) for a scan. Never null.
    hospital     = models.ForeignKey(Hospital, on_delete=models.PROTECT,  related_name='bookings')
    date         = models.DateField()
    slot         = models.CharField(max_length=20)
    token        = models.CharField(max_length=30, unique=True)
    status       = models.CharField(max_length=20, choices=STATUS, default=CONFIRMED)
    doctor_payout_status = models.CharField(
        max_length=12, choices=PAYOUT_STATUS, default=PAYOUT_PENDING,
    )
    payment_id   = models.CharField(max_length=100, blank=True)
    order_id     = models.CharField(max_length=100, blank=True)
    amount       = models.IntegerField(default=0)
    queue_access = models.BooleanField(default=False)
    # Set when an Appointment Pass paid for this booking's service fee — both on
    # the booking that bought the pass (it spends the first credit) and on the
    # free one redeemed against it later. A string reference, not an import:
    # payments.models already imports this module.
    appointment_pass = models.ForeignKey(
        'payments.AppointmentPass', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='bookings',
    )
    # Payment for a *queue-access upgrade* on an already-created booking. Kept
    # separate from payment_id/order_id (the original booking payment) so an
    # upgrade never clobbers that record. The partial unique constraint below
    # makes one queue payment reusable on at most one booking, closing the
    # concurrent-reuse race in UpgradeQueueAccessView at the DB layer.
    queue_payment_id = models.CharField(max_length=100, blank=True)
    queue_order_id   = models.CharField(max_length=100, blank=True)
    reminder_sent = models.BooleanField(default=False)
    # Set True when the hospital marks the doctor unavailable — grants the
    # patient a ONE-TIME reschedule with the ₹5 fee waived. Consumed (reset to
    # False) once they reschedule.
    free_reschedule = models.BooleanField(default=False)
    # "Book for someone else": when the account holder books on behalf of another
    # person (a family member, etc.), the beneficiary's details are stored here.
    # Blank ⇒ the booking is for the account holder themselves. Notifications
    # still go to the account holder (booking.user); these fields only change who
    # the hospital sees the appointment is *for*.
    booked_for_name   = models.CharField(max_length=100, blank=True)
    booked_for_mobile = models.CharField(max_length=15,  blank=True)
    created      = models.DateTimeField(auto_now_add=True)
    # Set the moment a booking moves CONFIRMED -> IN_PROGRESS (CallNextView, the
    # QR-scan endpoint). NULL means "never called" — that is what lets
    # close_stale_bookings tell a patient still waiting in queue apart from one
    # already in with the doctor, since both can otherwise be CONFIRMED /
    # IN_PROGRESS for hours on a delayed day.
    called_at    = models.DateTimeField(null=True, blank=True)

    @property
    def patient_display_name(self):
        """Name the appointment is for — the beneficiary if set, else the account holder."""
        return self.booked_for_name or self.user.first_name or self.user.username

    @property
    def patient_display_mobile(self):
        """Best contact number for the patient at the hospital — beneficiary's if given, else the account holder's."""
        return self.booked_for_mobile or self.user.mobile

    # ── Provider accessors ────────────────────────────────────────────────────
    # One layer so the rest of the codebase never asks "doctor or scan?". Every
    # display site (notifications, receipts, serializers) reads provider_name and
    # is correct for both without a branch.

    @property
    def is_scan(self):
        return self.scan_id is not None

    @property
    def provider(self):
        """The Doctor or Scan this booking is for."""
        return self.scan if self.is_scan else self.doctor

    @property
    def provider_name(self):
        """What the patient is booked with — "Dr. Hari krishna" or "MRI Brain"."""
        p = self.provider
        return p.name if p else ''

    @property
    def provider_detail(self):
        """The line under the name: a doctor's specialization, a scan's modality."""
        if self.is_scan:
            return self.scan.modality or ''
        return self.doctor.specialization if self.doctor else ''

    @property
    def provider_fee(self):
        """List price in ₹ — consultation fee or scan price.

        NOT what was charged. The amount actually taken is on the Payment row;
        this is the provider's advertised price, which is what the display sites
        were already showing.
        """
        if self.is_scan:
            return self.scan.price
        return self.doctor.fee if self.doctor else 0

    @property
    def provider_slots(self):
        p = self.provider
        return (p.slots or []) if p else []

    @property
    def provider_max_per_slot(self):
        p = self.provider
        return p.max_per_slot if p else 0

    @property
    def provider_filter(self):
        """Kwargs selecting other bookings for the SAME provider.

        Queue position and capacity both mean "other bookings against this
        doctor" or "against this scan". Filtering on `doctor=self.doctor` would
        be actively wrong for a scan: doctor is None there, so it matches
        `doctor__isnull=True` — i.e. every scan booking at every centre in the
        country. Hence an explicit key rather than a plain attribute read.
        """
        return {'scan_id': self.scan_id} if self.is_scan else {'doctor_id': self.doctor_id}

    @property
    def scheduled_datetime(self):
        """The slot's start as an aware datetime (Asia/Kolkata).

        Derived from `date` + the human `slot` string ("09:30 AM"). Returns
        None if the slot can't be parsed. Used by the refund-tier logic to
        measure how long before the appointment a cancellation happens.
        """
        return parse_slot_datetime(self.date, self.slot)

    class Meta:
        ordering = ['-created']
        constraints = [
            # A single queue-upgrade payment can unlock at most one booking.
            # Partial (non-blank only) so the many bookings with no upgrade
            # payment ('') don't collide. Requires Postgres (partial index).
            models.UniqueConstraint(
                fields=['queue_payment_id'],
                condition=~models.Q(queue_payment_id=''),
                name='uniq_booking_queue_payment_id_nonblank',
            ),
            # Exactly one provider. This is what makes the nullable `doctor`
            # column safe: neither-set and both-set are both rejected by the
            # database, so a bug in a booking-creation path surfaces as an
            # IntegrityError at the point of the mistake rather than as an
            # unresolvable booking discovered later by a patient.
            models.CheckConstraint(
                condition=(
                    models.Q(doctor__isnull=False, scan__isnull=True)
                    | models.Q(doctor__isnull=True,  scan__isnull=False)
                ),
                name='booking_exactly_one_provider',
            ),
        ]
        indexes = [
            # Most-used query: queue for a hospital on a date
            models.Index(fields=['hospital', 'date', 'status'], name='idx_booking_hosp_date_status'),
            # My bookings page
            models.Index(fields=['user', 'status'],             name='idx_booking_user_status'),
            # Queue position lookup
            models.Index(fields=['doctor', 'date', 'status'],  name='idx_booking_doc_date_status'),
            # The scan equivalent — queue position and slot capacity query it
            # exactly as the doctor path does.
            models.Index(fields=['scan', 'date', 'status'],    name='idx_booking_scan_date_status'),
            # Admin / reports
            models.Index(fields=['status'],                     name='idx_booking_status'),
            models.Index(fields=['created'],                    name='idx_booking_created'),
        ]

    def __str__(self):
        return f"{self.token} — {self.user.username}"

class BookingMessage(models.Model):
    """One message in the conversation that hangs off a booking.

    The patient asks ("do I need to fast?", "is the doctor running late?") and
    the hospital answers, both against ONE booking. Keyed to the booking rather
    than to a (patient, hospital) pair on purpose: every question real patients
    ask is about a specific appointment, and a thread scoped to the booking is
    the only one where both sides already know the token, the slot and the
    doctor without anyone having to say so.

    `sender_role` is stored, not derived. It could be recomputed from
    `sender` + the booking (booking.user_id == sender_id ⇒ patient), but that
    read breaks the moment a staff account is deleted — `sender` is SET_NULL so
    a removed receptionist never takes a patient's thread with them, and
    without this column every message they ever sent would silently re-render
    as the patient's own. Which side said what is the one fact a chat log must
    not lose.

    `read_at` is "read by the OTHER side", which is why it is one column and not
    two: a message only ever travels one way, so there is exactly one party who
    can read it. Unread-for-the-patient is therefore
    `sender_role=HOSPITAL, read_at=None`, and the hospital's unread count is the
    mirror image. A timestamp rather than a boolean so support can see WHEN a
    hospital picked a question up, which is the number that says whether this
    feature is working at all.
    """
    PATIENT  = 'PATIENT'
    HOSPITAL = 'HOSPITAL'
    SENDER_ROLES = [
        (PATIENT,  'Patient'),
        (HOSPITAL, 'Hospital'),
    ]

    # Length cap lives here so the view, the serializer and the tests all read
    # ONE number. Generous enough for a real question, small enough that the
    # endpoint can't be used to store a megabyte per request.
    MAX_BODY_CHARS = 1000

    booking     = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name='messages')
    # Who typed it, for the audit trail. SET_NULL for the same reason
    # ScanReport.uploaded_by is: removing a staff account must never delete a
    # patient's conversation. Read `sender_role` for the side, never this.
    sender      = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='booking_messages')
    sender_role = models.CharField(max_length=10, choices=SENDER_ROLES)
    body        = models.TextField()
    # True for the acknowledgement the server posts when a patient opens a
    # conversation. It carries sender_role=HOSPITAL because it speaks for the
    # hospital, so without this column it would be indistinguishable from a
    # receptionist's own words — and a patient who reads an automatic line as a
    # human reply has been misled by us. Everything that treats a hospital
    # message as "a person answered" asks this first: the unread badge, the push,
    # the WhatsApp, and the last-message preview on both dashboards.
    is_auto     = models.BooleanField(default=False)
    read_at     = models.DateTimeField(null=True, blank=True)
    created     = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Oldest first — a transcript reads downwards. The id tiebreak keeps the
        # order total: two messages posted in the same microsecond would
        # otherwise come back in an arbitrary order, which a paginated or
        # polled thread renders as messages swapping places under the reader.
        ordering = ['created', 'id']
        indexes = [
            # The thread read: every message on one booking, in order.
            models.Index(fields=['booking', 'created'], name='idx_bookingmsg_booking'),
            # The unread counts on both sides, which is the query the badge in
            # each dashboard runs on every poll.
            models.Index(fields=['sender_role', 'read_at'], name='idx_bookingmsg_unread'),
        ]

    def __str__(self):
        return f'{self.sender_role} on booking {self.booking_id}: {self.body[:40]}'
