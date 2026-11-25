from django.conf import settings
from django.db import models


class Influencer(models.Model):
    """Someone who shares a promo code (ROADMAP 81). The login is an ordinary
    patient User; this row is their code, payout details and the admin's
    approval state. Only an `active` influencer's code gives the ₹5 off."""
    PENDING, ACTIVE, REJECTED = 'pending', 'active', 'rejected'
    STATUS = [(PENDING, 'Pending'), (ACTIVE, 'Active'), (REJECTED, 'Rejected')]

    user         = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                        related_name='influencer_profile')
    instagram_id = models.CharField(max_length=60)
    upi_id       = models.CharField(max_length=100, blank=True, default='')
    # Free text: account name, number, IFSC. Paid by hand, so a human reads it.
    bank_details = models.TextField(blank=True, default='')
    # Always stored upper-case; unique, so one code is one person.
    code         = models.CharField(max_length=20, unique=True)
    status       = models.CharField(max_length=10, choices=STATUS, default=PENDING)
    created      = models.DateTimeField(auto_now_add=True)
    reviewed_at  = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        self.code = (self.code or '').strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.code} ({self.status})'


class InfluencerOldCode(models.Model):
    """A code an influencer used before changing it. It keeps working for the
    same influencer (their old posts don't break), and nobody else can ever
    take it, so a second influencer can't collect on the first one's audience."""
    influencer = models.ForeignKey(Influencer, on_delete=models.CASCADE, related_name='old_codes')
    code       = models.CharField(max_length=20, unique=True)
    created    = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.code} → {self.influencer_id}'


class InfluencerCommission(models.Model):
    """What TokenWalla owes an influencer for ONE completed booking.

    Deliberately NOT a DoctorLedger row (same reason as StaffIncentive): marking
    a ledger row paid flips the booking's doctor payout status. `booking` is a
    OneToOneField: one row per booking, ever, which is the idempotency guard for
    the nightly step. Paid by hand; `utr` is the hand-entered bank reference.
    """
    influencer = models.ForeignKey(Influencer, on_delete=models.PROTECT,
                                   related_name='commissions')
    booking    = models.OneToOneField('bookings.Booking', on_delete=models.CASCADE,
                                      related_name='influencer_commission')
    amount     = models.DecimalField(max_digits=10, decimal_places=2)
    paid_at    = models.DateTimeField(null=True, blank=True)
    utr        = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['influencer', 'paid_at'], name='idx_infl_comm_paid')]

    def __str__(self):
        return f'₹{self.amount} → {self.influencer_id} (booking {self.booking_id})'
