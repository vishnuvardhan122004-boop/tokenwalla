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
    # Paid a doctor's priority fee: called first within its slot (see
    # bookings.utils.queue_sort_key). What was paid is on Payment.priority_fee.
    is_priority  = models.BooleanField(default=False, db_default=False)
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
    # The stationery shop that booked this token for a walk-in customer
    # (ROADMAP 72). `user` is the PATIENT; the shop paid, so a cancellation
    # refund goes back to it and only it may cancel (CancelBookingView).
    booked_by_shop = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='shop_bookings')
    # ROADMAP 72b: the shop also gets this booking's confirmation and cancellation.
    shop_whatsapp = models.BooleanField(default=False, db_default=False)
    # Where the token was made: 'app', 'web' or 'desk' (front-desk walk-in), for
    # the admin Reports list. Blank on bookings from before it was recorded.
    booked_via = models.CharField(max_length=4, blank=True, default='', db_default='')
    # Who last moved this booking from the front desk or admin (staff reschedule):
    # 'hospital' or 'admin', blank = never moved by staff.
    moved_by = models.CharField(max_length=8, blank=True, default='', db_default='')
    moved_at = models.DateTimeField(null=True, blank=True)
    # Admin's own note from calling the patient (ROADMAP 95). Admin-only: never
    # put it in BookingSerializer, which patients and hospitals read.
    call_note = models.TextField(blank=True, default='', db_default='')
    call_note_at = models.DateTimeField(null=True, blank=True)
    # Admin's "Called" tick on Reports (ROADMAP 110): when and by whom. Admin-only,
    # same rule as call_note: never in BookingSerializer.
    admin_called_at = models.DateTimeField(null=True, blank=True)
    admin_called_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # Optional age, 0-120, asked on self check-in and the desk walk-in (ROADMAP 104).
    patient_age = models.PositiveSmallIntegerField(null=True, blank=True)
    # The hospital's own token for the day: 1, 2, 3 ... up to 500 per doctor, restarting
    # each day. Only desk walk-ins and self check-ins get one; an online booking
    # keeps its TW- token. Blank on every older row.
    day_number = models.PositiveSmallIntegerField(null=True, blank=True)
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
    # The extra front-desk person who pressed Complete, if they signed in with a
    # PIN (ROADMAP 69). NULL = the hospital's main payee. Read by the nightly
    # staff-incentive ledger to decide who earned the booking.
    completed_by_staff = models.ForeignKey(
        'hospitals.HospitalStaff', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='completed_bookings')
    # Set when staff NAMED someone at the QR scan or Complete (ROADMAP 71b), even
    # "main desk" (completed_by_staff stays NULL then). The only way to tell
    # "already picked" from "nobody asked yet", so Complete doesn't ask twice.
    staff_picked_at = models.DateTimeField(null=True, blank=True)
    # The staff incentive rate at the moment this booking became COMPLETED
    # (STAFF_INCENTIVE, or 0 while STAFF_INCENTIVE_ENABLED was off). The nightly
    # ledger pays this, not whatever the flag says at 20:30, so flipping the flag
    # mid-day never re-prices the visits already finished. NULL = completed
    # before this existed; the ledger falls back to the flag for those.
    incentive_rate = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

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
    def instructions(self):
        """What the provider told patients to do before coming: a test's prep or
        a doctor's instructions. Blank when they wrote nothing."""
        p = self.provider
        return ((p.prep_instructions if self.is_scan else p.instructions) or '') if p else ''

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