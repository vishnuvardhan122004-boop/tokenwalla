from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from bookings.models import Booking
from doctors.models import Doctor
from payments.fees import PASS_BOOKINGS, PASS_DAYS, PASS_PRICE

class Payment(models.Model):
    # Lifecycle of the patient checkout payment.
    CREATED = 'CREATED'   # Razorpay order made, not yet paid/verified
    PAID    = 'PAID'      # server-confirmed with Razorpay, money captured
    FAILED  = 'FAILED'
    STATUS_CHOICES = [(CREATED, 'Created'), (PAID, 'Paid'), (FAILED, 'Failed')]

    booking    = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='payment')
    # order_id / payment_id are the Razorpay order & payment identifiers.
    order_id   = models.CharField(max_length=100)
    payment_id = models.CharField(max_length=100, blank=True)
    signature  = models.CharField(max_length=300, blank=True)
    # Legacy single total (₹, integer) kept for backward-compatible display and
    # existing reports. The authoritative, exact figures are the split fields
    # below — never read `amount` for money math.
    amount     = models.IntegerField()
    # ── Fee split (exact, 2dp) — never store just a lump total ────────────────
    # gst_amount = 18% × (platform_fee + gateway_fee + priority_fee).
    # final_amount = doctor_fee + platform_fee + gateway_fee + gst_amount.
    # `doctor_fee` is everything owed to the provider online — the GST-exempt
    # consultation fee PLUS any taxable priority_fee — because payouts, refund
    # tiers and the late-cancel ledger all read this one field.
    doctor_fee   = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    # The part of doctor_fee that bought a priority seat. Display/tax only.
    priority_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                       db_default=0)
    # Consultation fee collected OFFLINE at the hospital (Service-Fee-Only mode).
    # In that mode the patient pays only the service fee online, so `doctor_fee`
    # (the online-captured amount) is 0 and the consultation fee is recorded here
    # instead. FULL-mode bookings leave this 0. Never routed through Razorpay.
    offline_doctor_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gateway_fee  = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gst_amount   = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    final_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    # ₹4.23 off the platform fee for an approved stationery shop (ROADMAP 72),
    # 0 otherwise. The shop's whole saving is this plus the GST on it.
    shop_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                        db_default=0)
    # ₹4.24 off the platform fee for a patient's first booking with an
    # influencer's promo code (ROADMAP 81), 0 otherwise, and whose code it was.
    influencer_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                              db_default=0)
    influencer = models.ForeignKey('influencers.Influencer', null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='payments')
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default=CREATED)
    created    = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # A Razorpay payment_id settles exactly one booking. This is the
            # DB-level idempotency guard for the accept-payment API: two
            # concurrent /verify/ calls for the same payment can't both create a
            # Payment (and therefore a Booking) — the second violates this and is
            # rolled back, then served the already-created booking. Partial
            # (non-blank) so legacy/placeholder rows with an empty payment_id
            # don't collide. Mirrors ReschedulePayment.payment_id's unique guard.
            models.UniqueConstraint(
                fields=['payment_id'],
                condition=~models.Q(payment_id=''),
                name='uniq_payment_payment_id_nonblank',
            ),
        ]

    def __str__(self):
        return f"{self.payment_id} — ₹{self.final_amount} [{self.status}]"


class AppointmentPass(models.Model):
    """₹35, two visits, 30 days — a prepaid wallet of SERVICE-fee credits.

    Bought as an upgrade at checkout: the patient pays ₹35 instead of that one
    booking's ₹25.37 service fee, and the second visit's service fee is already
    paid for. It never covers a doctor's consultation fee (fees.pass_eligible is
    universal — every collection mode qualifies). At a SERVICE_ONLY provider
    that makes a redemption a ₹0 booking: no gateway call, no split to verify
    and no payout owed. At a FULL provider the consultation fee is still
    charged online, so a redemption there is a real, paid checkout for just the
    doctor_fee — see views.py's paid redeem path (tagged `pass: 'redeem'`) as
    opposed to RedeemPassView, which only ever handles the ₹0 case.

    price / total_bookings / expires_at are COLUMNS, not constants read back at
    display time. Changing the price or the window later must not retroactively
    rewrite what somebody already bought.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='appointment_passes')
    # The booking whose checkout bought this pass. It also consumes the first
    # credit, so it appears in `bookings` too — this field is what tells the two
    # apart when it is cancelled (see pass_utils.on_booking_cancelled).
    source_booking = models.OneToOneField(Booking, on_delete=models.SET_NULL,
                                          null=True, blank=True,
                                          related_name='pass_purchased')
    price          = models.DecimalField(max_digits=10, decimal_places=2, default=PASS_PRICE)
    total_bookings = models.PositiveSmallIntegerField(default=PASS_BOOKINGS)
    used_bookings  = models.PositiveSmallIntegerField(default=0)
    expires_at     = models.DateTimeField()
    # Set when the purchasing booking is cancelled and refunded: the money went
    # back, so the unused credits must not survive. Voiding rather than deleting
    # keeps the history readable.
    voided_at      = models.DateTimeField(null=True, blank=True)
    # The 3-days-before nudge has been sent. A flag rather than a log query so
    # the cron can run every hour without ever sending twice.
    expiry_reminder_sent = models.BooleanField(default=False)
    # Cancelling a visit after the pass has lapsed hands the credit back and
    # reopens the window once (pass_utils.on_booking_cancelled). Stamped so it
    # can happen at most once — otherwise book-and-cancel keeps a pass alive
    # forever, which is exactly the expiry the promo's economics rely on.
    expiry_extended_at = models.DateTimeField(null=True, blank=True)
    created        = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    @staticmethod
    def default_expiry():
        return timezone.now() + timedelta(days=PASS_DAYS)

    @property
    def remaining(self) -> int:
        return max(0, self.total_bookings - self.used_bookings)

    def is_active(self) -> bool:
        """Spendable right now. Checked again under select_for_update before a
        credit is actually taken — this is the cheap read, not the guarantee."""
        return (self.voided_at is None
                and self.remaining > 0
                and self.expires_at > timezone.now())

    def __str__(self):
        return (f'Pass#{self.pk} user={self.user_id} '
                f'{self.used_bookings}/{self.total_bookings} → {self.expires_at:%Y-%m-%d}')


class ReschedulePayment(models.Model):
    """
    Stores the paid reschedule fee (₹12; ₹5 before 2026-11-10) separately from the main Payment,
    because Payment has a OneToOneField → Booking and cannot be reused.
    A single booking can be rescheduled multiple times, so this is ForeignKey.
    """
    booking    = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='reschedule_payments',
    )
    order_id   = models.CharField(max_length=100)
    payment_id = models.CharField(max_length=100, unique=True)  # idempotency key
    signature  = models.TextField()
    amount     = models.PositiveIntegerField(default=5)          # INR; the handler always writes plan_info['fee']
    status     = models.CharField(max_length=20, default='success')
    created    = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f'Reschedule ₹{self.amount} for Booking#{self.booking_id} [{self.payment_id}]'


# ROADMAP 68: a booking can be moved at most this many times by PAYING. The
# hospital-caused free reschedule (bookings.RescheduleBookingView) writes no
# ReschedulePayment row, so it never counts.
MAX_PAID_RESCHEDULES = 3


def paid_reschedules_used(booking_id, user=None) -> int:
    qs = ReschedulePayment.objects.filter(booking_id=booking_id, status='success')
    if user is not None:
        qs = qs.filter(booking__user=user)
    return qs.count()


# ─────────────────────────────────────────────────────────────────────────────
# Refunds
# ─────────────────────────────────────────────────────────────────────────────

class Refund(models.Model):
    """A cancellation refund against a booking's Payment.

    Only issued while the booking is still refundable (before COMPLETED). The
    refunded pool covers (doctor_fee + platform_fee) proportionally — gateway
    fee and GST are NOT returned by Razorpay, so they're never refunded. The
    split is recorded so each party's share of the loss is auditable.
    """
    payment            = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    refund_percentage  = models.DecimalField(max_digits=4,  decimal_places=2)
    doctor_loss        = models.DecimalField(max_digits=10, decimal_places=2)
    platform_loss      = models.DecimalField(max_digits=10, decimal_places=2)
    razorpay_refund_id = models.CharField(max_length=100, blank=True)
    created_at         = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            # The database half of the never-refund-twice rule. refunds.py
            # already re-checks under select_for_update(), but that lock only
            # serialises concurrent cancels within one process — this holds
            # even if a second writer ever reaches the table another way.
            models.UniqueConstraint(fields=['payment'], name='unique_payment_refund'),
            # Non-BLANK, not non-null: the column is blank=True with no
            # null=True, so an unspent id is '' and never NULL. Keyed on
            # isnull the condition would match every row, sweep in every ₹0
            # refund (pool <= 0 never calls the gateway, so the id stays '')
            # and collide on the first duplicate blank. Same shape as
            # Payment's uniq_payment_payment_id_nonblank.
            models.UniqueConstraint(
                fields=['razorpay_refund_id'],
                name='unique_razorpay_refund_id',
                condition=~models.Q(razorpay_refund_id=''),
            ),
        ]

    @property
    def refund_amount(self):
        return self.doctor_loss + self.platform_loss

    def __str__(self):
        return f'Refund {self.refund_percentage} on Payment#{self.payment_id}'


# ─────────────────────────────────────────────────────────────────────────────
# Doctor ledger + payout batches
# ─────────────────────────────────────────────────────────────────────────────

class PayoutBatch(models.Model):
    """One MANUAL payout to a doctor, created when admin staff mark that
    doctor's unbatched ledger entries as paid (payments.views.
    MarkPayoutPaidView) after wiring the money themselves. Always created
    directly as PROCESSED — there is no gateway call, so QUEUED/FAILED/
    REVERSED are unused today but kept for schema compatibility."""
    QUEUED    = 'QUEUED'
    PROCESSED = 'PROCESSED'
    FAILED    = 'FAILED'
    REVERSED  = 'REVERSED'
    STATUS_CHOICES = [
        (QUEUED, 'Queued'), (PROCESSED, 'Processed'),
        (FAILED, 'Failed'), (REVERSED, 'Reversed'),
    ]
    UPI   = 'UPI'
    IMPS  = 'IMPS'
    OTHER = 'OTHER'   # paid manually with no UPI/bank on file (e.g. cash)
    MODE_CHOICES = [(UPI, 'UPI'), (IMPS, 'IMPS'), (OTHER, 'Other')]

    # EXACTLY ONE of doctor / center. A payout is owed either to a doctor or to
    # a scanning centre, and the same nullable-but-constrained shape as
    # Booking's provider columns is used for the same reason: a routing bug
    # fails at the write instead of stranding somebody's money in a row nothing
    # can resolve.
    doctor             = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='payout_batches',
                                           null=True, blank=True)
    center             = models.ForeignKey('hospitals.Hospital', on_delete=models.CASCADE,
                                           related_name='payout_batches', null=True, blank=True)
    total_amount       = models.DecimalField(max_digits=10, decimal_places=2)
    # Optional UTR / transaction reference the admin enters for reconciliation
    # when marking the doctor paid — no gateway ever writes this now.
    razorpay_payout_id = models.CharField(max_length=100, blank=True)
    payout_mode        = models.CharField(max_length=10, choices=MODE_CHOICES)
    status             = models.CharField(max_length=20, choices=STATUS_CHOICES, default=QUEUED)
    # f"manual_{doctor.id}_{timestamp}" — unique per mark-paid action.
    idempotency_key    = models.CharField(max_length=100, unique=True)
    created_at         = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(doctor__isnull=False, center__isnull=True)
                    | models.Q(doctor__isnull=True,  center__isnull=False)
                ),
                name='payoutbatch_exactly_one_payee',
            ),
        ]

    def __str__(self):
        return f'Payout ₹{self.total_amount} → {self.payee_label} [{self.status}]'

    @property
    def payee_label(self):
        return f'centre {self.center_id}' if self.center_id else f'doctor {self.doctor_id}'


class DoctorLedger(models.Model):
    """Double-sided running ledger of what TokenWalla owes each doctor.

    Positive rows are earnings — the FULL online consultation fee for a
    completed booking. TokenWalla deducts nothing; our revenue is the patient's
    service fee. Negative rows are absence-refund clawbacks netted against a
    FUTURE payout (we never reverse a payout that already went out). Marking a
    doctor paid (payments.views.MarkPayoutPaidView) groups all their unbatched
    rows into one PayoutBatch.
    """
    BOOKING_COMPLETED   = 'BOOKING_COMPLETED'
    ABSENCE_REFUND      = 'ABSENCE_REFUND'
    # A FULL booking cancelled inside the refund tiers: the part of the
    # provider's fee the patient's tier did not return (ROADMAP 35).
    CANCELLATION_RETAINED = 'CANCELLATION_RETAINED'
    # The hospital's ₹5 of a paid live-queue unlock (ROADMAP 104). NOT in
    # EARNINGS on purpose: its booking is a ₹0 token, and mark-paid must never
    # flip that booking's doctor_payout_status for it.
    LIVE_QUEUE_SHARE = 'LIVE_QUEUE_SHARE'
    REASON_CHOICES = [
        (BOOKING_COMPLETED,   'Booking Completed'),
        (ABSENCE_REFUND,      'Absence Refund'),
        (CANCELLATION_RETAINED, 'Cancellation (unrefunded share)'),
        (LIVE_QUEUE_SHARE, 'Live queue (hospital share)'),
    ]
    # Rows that CREDIT the provider for a booking (vs the ABSENCE_REFUND
    # clawback). Mark-paid settles a booking only when one of these is batched.
    EARNINGS = (BOOKING_COMPLETED, CANCELLATION_RETAINED)

    # EXACTLY ONE of doctor / center, enforced by the constraint below. A scan
    # booking has no doctor, so its earnings are owed to the centre that owns
    # the Scan. Route with payout_utils.ledger_owner(booking) rather than
    # reaching for `booking.doctor` — that is None on every scan booking and an
    # ORM filter on it silently matches EVERY scan booking in the system.
    doctor       = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='ledger_entries',
                                     null=True, blank=True)
    center       = models.ForeignKey('hospitals.Hospital', on_delete=models.CASCADE,
                                     related_name='ledger_entries', null=True, blank=True)
    booking      = models.ForeignKey(Booking, null=True, on_delete=models.SET_NULL, related_name='ledger_entries')
    amount       = models.DecimalField(max_digits=10, decimal_places=2)  # + earning, − adjustment
    reason       = models.CharField(max_length=30, choices=REASON_CHOICES)
    payout_batch = models.ForeignKey(PayoutBatch, null=True, blank=True, on_delete=models.SET_NULL, related_name='ledger_entries')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            # The daily payout task's core query: this doctor's unbatched rows.
            models.Index(fields=['doctor', 'payout_batch'], name='idx_ledger_doctor_batch'),
            # Same query for a scanning centre.
            models.Index(fields=['center', 'payout_batch'], name='idx_ledger_center_batch'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(doctor__isnull=False, center__isnull=True)
                    | models.Q(doctor__isnull=True,  center__isnull=False)
                ),
                name='ledger_exactly_one_payee',
            ),
        ]

    def __str__(self):
        payee = f'centre {self.center_id}' if self.center_id else f'doctor {self.doctor_id}'
        return f'{self.reason} ₹{self.amount} → {payee}'

class LiveQueuePurchase(models.Model):
    """A paid ₹11 unlock of the live queue for ONE ₹0 token (ROADMAP 104).

    One row per booking, ever (`booking` is a OneToOneField) and one per Razorpay
    payment (`payment_id` unique): the database half of "one unlock per booking"
    and of "a retried verify never unlocks twice". It is the only record of the
    payment, since a ₹0 token has no Payment row; deliberately NOT a Payment, so
    admin Reports' `collected`, the staff incentive (`payment__platform_fee__gt=0`)
    and every payout that reads Payment never see it.

    The split is stored, like Payment's: hospital_share + platform_fee +
    gateway_fee + gst_amount = amount, exactly. `ledgered_at` is set by
    run_daily_payouts once the hospital's share is handled: with `ledger_entry`
    set it was credited, with no ledger_entry it was dropped at ₹0 (no payout
    account for 30 days). Never refunded once a row exists.
    """
    booking    = models.OneToOneField(Booking, on_delete=models.CASCADE,
                                      related_name='live_queue_purchase')
    order_id   = models.CharField(max_length=100)
    payment_id = models.CharField(max_length=100, unique=True)
    amount         = models.DecimalField(max_digits=10, decimal_places=2)
    hospital_share = models.DecimalField(max_digits=10, decimal_places=2)
    platform_fee   = models.DecimalField(max_digits=10, decimal_places=2)
    gateway_fee    = models.DecimalField(max_digits=10, decimal_places=2)
    gst_amount     = models.DecimalField(max_digits=10, decimal_places=2)
    ledger_entry = models.OneToOneField('DoctorLedger', null=True, blank=True,
                                        on_delete=models.SET_NULL, related_name='live_queue_purchase')
    ledgered_at  = models.DateTimeField(null=True, blank=True)
    created      = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'LiveQueue ₹{self.amount} for Booking#{self.booking_id} [{self.payment_id}]'


def financial_rows_for(*, hospital=None, doctor=None, user=None):
    """Money records a HARD delete of this provider would destroy.

    `Booking.doctor` and `Booking.hospital` are PROTECT (bookings migration
    0004, whose own comment says it exists so "deleting a doctor/hospital
    doesn't silently wipe patient booking history"). The force-delete endpoints
    bypass that by deleting the Bookings first — and every money model behind a
    Booking is still CASCADE:

        Payment.booking             CASCADE
        Refund.payment              CASCADE  (reached via Payment)
        ReschedulePayment.booking   CASCADE
        DoctorLedger.doctor/center  CASCADE
        PayoutBatch.doctor/center   CASCADE

    So one admin click erased every Payment row for that provider — including
    the GST charged to patients on it — every Refund, and every PROCESSED
    PayoutBatch carrying a hand-entered UTR. Silently, with a success response,
    and with the admin reports and daily totals simply dropping by that amount.

    Returns {label: count} for whatever is non-empty, so the caller can refuse
    and name what it would have destroyed. Empty dict means the provider carries
    no financial history and is safe to remove — which is the case the
    force-delete endpoints actually exist for (test fixtures and abandoned
    registrations).
    """
    if hospital is not None:
        booking_q  = {'booking__hospital': hospital}
        ledger_q   = {'center': hospital}
    elif doctor is not None:
        booking_q  = {'booking__doctor': doctor}
        ledger_q   = {'doctor': doctor}
    else:
        # A patient. `Booking.user` is CASCADE while doctor and hospital are
        # PROTECT, so deleting the account takes their Payment, Refund and
        # ReschedulePayment rows — and the GST charged on them — with it. The
        # ledger is keyed on the PROVIDER, not the patient, so no ledger rows
        # hang off a patient; the {} keeps the two counts honest rather than
        # inventing a filter that would match everything.
        booking_q  = {'booking__user': user}
        ledger_q   = None

    counts = {
        'payments':          Payment.objects.filter(**booking_q).count(),
        'refunds':           Refund.objects.filter(
                                 payment__in=Payment.objects.filter(**booking_q)).count(),
        'reschedule fees':   ReschedulePayment.objects.filter(**booking_q).count(),
        'live queue unlocks': LiveQueuePurchase.objects.filter(**booking_q).count(),
    }
    if ledger_q is not None:
        counts['ledger entries'] = DoctorLedger.objects.filter(**ledger_q).count()
        counts['payout batches'] = PayoutBatch.objects.filter(**ledger_q).count()
    return {k: v for k, v in counts.items() if v}


# ─────────────────────────────────────────────────────────────────────────────
# Staff incentive (ROADMAP 60)
# ─────────────────────────────────────────────────────────────────────────────

class StaffIncentive(models.Model):
    """What TokenWalla owes a hospital's front-desk person for ONE booking.

    Deliberately NOT a DoctorLedger row: marking a ledger row paid flips the
    booking's doctor_payout_status, so a mixed row would settle a doctor's
    booking or send incentive money to the hospital's account.

    `booking` is a OneToOneField: one row per booking, ever. That is the
    idempotency guard for the daily step. `amount` is 0 for a booking completed
    while STAFF_INCENTIVE_ENABLED was off — the row marks it handled, so turning
    the flag on later pays nothing for it. Paid by hand (payments.views.
    MarkIncentivesPaidView); `utr` is the hand-entered bank reference.
    """
    hospital   = models.ForeignKey('hospitals.Hospital', on_delete=models.CASCADE,
                                   related_name='staff_incentives')
    booking    = models.OneToOneField(Booking, on_delete=models.CASCADE,
                                      related_name='staff_incentive')
    # Who earned it (ROADMAP 69). NULL = the hospital's main payee
    # (Hospital.incentive_*), which is every row written before this existed.
    staff      = models.ForeignKey('hospitals.HospitalStaff', null=True, blank=True,
                                   on_delete=models.PROTECT, related_name='incentives')
    amount     = models.DecimalField(max_digits=10, decimal_places=2)
    paid_at    = models.DateTimeField(null=True, blank=True)
    utr        = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['hospital', 'paid_at'], name='idx_incentive_hosp_paid')]

    def __str__(self):
        return f'₹{self.amount} → hospital {self.hospital_id} (booking {self.booking_id})'


class PaymentClaim(models.Model):
    """Which outcome a captured payment got: a booking, or a refund because no
    booking could be made. Exactly one, enforced by the unique payment_id.

    ROADMAP 64a. Two /verify/ calls for one order could both pass the
    payment_id duplicate check before either committed: one booked, the other
    hit SlotUnavailable and refunded the full amount — booked AND refunded, and
    the doctor still ledgered. `_handle_new_booking` now creates a BOOKING claim
    as the first write of its transaction, and `_refund_unfulfillable_booking`
    a REFUND claim before it calls Razorpay, holding the row, so whichever
    outcome claims the payment first is the only one it gets.

    A REFUND row is also the database record of a refund that used to live only
    in the `oversold_refund` log lines: `razorpay_refund_id` blank means the
    refund has not gone through yet (the next /verify/ retry tries again,
    asking the gateway first what it already holds).
    """
    BOOKING = 'BOOKING'
    REFUND  = 'REFUND'
    KIND_CHOICES = [(BOOKING, 'Booking'), (REFUND, 'Refund')]

    payment_id = models.CharField(max_length=100, unique=True)
    order_id   = models.CharField(max_length=100, blank=True, default='')
    kind       = models.CharField(max_length=10, choices=KIND_CHOICES)
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='payment_claims')
    amount     = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reason     = models.CharField(max_length=30, blank=True, default='')
    razorpay_refund_id = models.CharField(max_length=100, blank=True, default='')
    created    = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.kind} {self.payment_id} ₹{self.amount}'


class PaidNoTokenDone(models.Model):
    """A "Paid, no token" row that is dealt with (ROADMAP 76d), so it leaves the
    admin list and counts as done. BOOKED / REFUNDED are written by the Book
    token button; MANUAL is an admin's "Mark done" after refunding in Razorpay
    or booking by hand. Never moves money and nothing on the money path reads it.
    """
    BOOKED   = 'BOOKED'
    REFUNDED = 'REFUNDED'
    MANUAL   = 'MANUAL'
    HOW_CHOICES = [(BOOKED, 'Booked with the button'), (REFUNDED, 'Refunded by the button'),
                   (MANUAL, 'Marked done by hand')]

    order_id = models.CharField(max_length=100, unique=True)
    how      = models.CharField(max_length=10, choices=HOW_CHOICES)
    done_by  = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name='+')
    done_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.how} {self.order_id}'
