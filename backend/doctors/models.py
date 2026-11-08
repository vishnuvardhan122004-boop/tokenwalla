from django.db import models
from hospitals.models import Hospital

# Closed set: this text lands on patients' phones and on their booking banner.
# The column stores the key; the patient-facing text is looked up from here.
DELAY_REASONS = {
    'surgery': 'in surgery',
    'emergency': 'attending an emergency',
    'on_the_way': 'on the way to the hospital',
}


class Doctor(models.Model):
    hospital       = models.ForeignKey(
        Hospital, on_delete=models.CASCADE, related_name="doctors"
    )
    name           = models.CharField(max_length=200)
    specialization = models.CharField(max_length=200)
    # Free-text search keywords (comma/space separated) hospitals enter so the
    # doctor surfaces for patient searches beyond just name/specialization,
    # e.g. "child fever vaccination" for a pediatrician.
    keywords       = models.CharField(max_length=500, blank=True, default="")
    experience     = models.IntegerField(default=0)
    # Optional now: a small clinic may only have a landline. Exactly one of
    # `mobile` / `landline` is required, enforced in DoctorSerializer.validate.
    # Keep them apart — `mobile` is the only number WhatsApp is ever sent to
    # (notifications.whatsapp.send_doctor_payout_paid).
    mobile         = models.CharField(max_length=15, blank=True, default="")
    landline       = models.CharField(max_length=20, blank=True, default="")
    # Where this doctor is pinged on WhatsApp when a patient books them
    # (notifications.whatsapp.send_doctor_new_booking). Deliberately SEPARATE
    # from `mobile`: `mobile` is the clinic's public call-us number, this is the
    # doctor's own handset, and the two are often different people's phones.
    # Blank is the off switch — there is no second opt-in boolean, because
    # "filled in" is the only consent signal that cannot drift out of sync with
    # the number itself. Never exposed on the public doctor endpoints; see
    # DoctorSerializer.to_representation.
    whatsapp_number = models.CharField(max_length=15, blank=True, default="")
    available      = models.BooleanField(default=True)
    fee            = models.IntegerField(default=0)          # consultation fee in ₹
    # Must be JSONField — stores ["09:00 AM", "09:30 AM", ...]
    slots          = models.JSONField(default=list, blank=True)
    # Available days of the week, e.g. ["Mon", "Tue", "Wed"]
    days           = models.JSONField(default=list, blank=True)
    max_per_slot   = models.IntegerField(default=10)
    # Priority booking: ₹ a patient pays on top to be called first in their
    # slot. 0 = off (the default). Owed to the provider like the consultation
    # fee, so it needs payout details on file — see DoctorSerializer.validate.
    # `priority_per_slot` caps how many of a slot's `max_per_slot` seats can be
    # priority, or "called first" would mean nothing once everyone buys it.
    # db_default as well: Railway migrates BEFORE the new code deploys, and the
    # old code's INSERTs do not name these columns.
    priority_fee      = models.PositiveIntegerField(default=0, db_default=0)
    priority_per_slot = models.PositiveSmallIntegerField(default=2, db_default=2)

    # ── Booking lead time ─────────────────────────────────────────────────────
    # How much notice this doctor needs before a slot starts. NULL means "use
    # the platform default" (tokenwalla.utils.BOOKING_CUTOFF_HOURS, 2h) — the
    # field is nullable rather than defaulting to 2 because 0 is a legitimate
    # setting, and a plain integer default could not tell "wants zero notice"
    # from "never chose". Resolve it through utils.cutoff_hours_for(), never by
    # reading this attribute directly.
    booking_cutoff_hours = models.PositiveSmallIntegerField(null=True, blank=True)

    # How far ahead a patient may book: today through today + N days. NULL means
    # no limit (the 7-day strip). Resolve it through utils.within_booking_window().
    max_days_ahead = models.PositiveSmallIntegerField(null=True, blank=True)

    # How many times a patient has opened this doctor's page. Feeds the
    # "popular first" ordering — see DoctorViewSet.record_view. Deliberately a
    # plain counter and not per-user analytics: we only need a ranking signal,
    # so nothing about WHO looked is stored.
    view_count     = models.PositiveIntegerField(default=0, db_index=True)
    city           = models.CharField(max_length=100, blank=True)

    # ── Payment collection mode ───────────────────────────────────────────────
    # How the patient checkout is charged for this doctor. Set per doctor by the
    # hospital and read server-side at order time (payments.CreateOrderView):
    #   FULL          → patient pays doctor_fee + service fee online. TokenWalla
    #                   settles the doctor.
    #   SERVICE_ONLY  → patient pays ONLY the service fee online; the doctor's
    #                   consultation fee is collected offline at the hospital, so
    #                   no online doctor fee is captured and no payout is owed.
    # SERVICE_ONLY is the DEFAULT: a hospital that hasn't made a choice (or given
    # us payout details) must not have its doctors' fees collected online, or we
    # end up holding money we have no account to send it to. Collecting the full
    # fee is opt-in. payments.fees treats anything that isn't exactly FULL the
    # same way, so a blank/unknown value is service-only too.
    COLLECT_FULL         = 'FULL'
    COLLECT_SERVICE_ONLY = 'SERVICE_ONLY'
    COLLECTION_MODE_CHOICES = [
        (COLLECT_FULL,         'Doctor Fee + Service Fee'),
        (COLLECT_SERVICE_ONLY, 'Service Fee Only'),
    ]
    payment_collection_mode = models.CharField(
        max_length=20, choices=COLLECTION_MODE_CHOICES, default=COLLECT_SERVICE_ONLY,
    )

    # ── Payout routing (payouts are MANUAL) ──────────────────────────────────────────
    # Where the doctor's payout is sent. Admin staff read these off the payouts
    # page and transfer the money by hand — nothing here is sent to a gateway.
    # UPI is preferred when a VPA is present; otherwise the bank account (IMPS).
    # `payment_method` records which one the hospital chose as primary; the
    # column names below are the canonical storage the payout utils already read
    # (exposed to the hospital UI as upi_id / account_number / ifsc_code).
    UPI  = 'UPI'
    BANK = 'BANK'
    PAYMENT_METHOD_CHOICES = [(UPI, 'UPI'), (BANK, 'Bank Account')]
    payment_method      = models.CharField(max_length=10, choices=PAYMENT_METHOD_CHOICES, blank=True, default="")
    # Salaried/employed doctors don't collect their own consultation fees — the
    # hospital does. When set, the payout goes to the HOSPITAL's account instead
    # of this doctor's (payments.payout_utils.payout_target). The
    # ledger stays per-doctor either way, so who earned what is still auditable.
    payout_to_hospital  = models.BooleanField(default=False)
    account_holder_name = models.CharField(max_length=200, blank=True, default="")
    bank_name           = models.CharField(max_length=200, blank=True, default="")
    payout_notes        = models.CharField(max_length=300, blank=True, default="")
    upi_vpa             = models.CharField(max_length=100, blank=True, default="")
    bank_account_number = models.CharField(max_length=30,  blank=True, default="")
    ifsc                = models.CharField(max_length=15,  blank=True, default="")
    # When any field that decides WHERE this doctor's payout goes last changed
    # (method, UPI, account, IFSC, holder, payout_to_hospital), set by
    # DoctorViewSet.payment_details. Payouts are wired by hand from the admin
    # Payouts screen, which flags a recent change so a swapped account is
    # checked before money goes to it (ROADMAP 65b). Null = never changed since
    # this column was added.
    payout_details_changed_at = models.DateTimeField(null=True, blank=True)
    image          = models.ImageField(upload_to="doctors/",          null=True, blank=True)
    hospital_image = models.ImageField(upload_to="hospital_banners/", null=True, blank=True)
    created        = models.DateTimeField(auto_now_add=True)

    # ── Running-late broadcast ─────────────────────────────────────────────────
    # Set by hospital staff via DoctorViewSet.set_delay when the doctor falls
    # behind; broadcast (push + WhatsApp) to today's CONFIRMED patients. Reset
    # to 0 by the nightly cron (run_daily_payouts) so a forgotten delay never
    # carries into the next day. delay_updated_at is null until first set.
    running_delay_minutes = models.IntegerField(default=0)
    delay_updated_at      = models.DateTimeField(null=True, blank=True)
    # Why, as a DELAY_REASONS key. Set with the delay, cleared whenever the delay
    # is (Clear, Arrived, nightly reset). db_default keeps an INSERT from code
    # that predates this column working: Railway migrates before it deploys.
    running_delay_reason  = models.CharField(max_length=20, blank=True, default='', db_default='')

    # What the patient is told to bring or expect, shown on their token page
    # (Scan.prep_instructions is the same thing for a test). db_default for the
    # same reason as above: Railway migrates before the code that writes it.
    instructions          = models.TextField(blank=True, default='', db_default='')

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} — {self.specialization}"

class DoctorLeave(models.Model):
    """A single day a doctor is away. The day is closed to new bookings and
    reschedules (bookings.capacity.check_slot_timing); patients already booked
    are flagged for a free reschedule when it is created. One row per day."""
    doctor     = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='leaves')
    date       = models.DateField()
    # Shown to patients in the push and on their booking.
    reason     = models.CharField(max_length=120, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['doctor', 'date'], name='unique_doctor_leave_day'),
        ]
