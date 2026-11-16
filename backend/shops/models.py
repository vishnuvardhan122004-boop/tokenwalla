from django.conf import settings
from django.db import models


class ShopProfile(models.Model):
    """A stationery / xerox shop or a medical store (72d) that books tokens for walk-in customers
    (ROADMAP 72). The login is an ordinary User with role='shop'; this row is
    its business details and the admin's approval state. Only an `active` shop
    can book, and only an active shop gets the ₹5 discount."""
    PENDING, ACTIVE, REJECTED = 'pending', 'active', 'rejected'
    STATUS = [(PENDING, 'Pending'), (ACTIVE, 'Active'), (REJECTED, 'Rejected')]
    # ROADMAP 72d: a medical store gets the same deal; the type is only a label.
    STATIONERY, MEDICAL = 'stationery', 'medical'
    TYPES = [(STATIONERY, 'Stationery / Xerox'), (MEDICAL, 'Medical store')]

    user        = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                       related_name='shop_profile')
    shop_name   = models.CharField(max_length=120)
    owner_name  = models.CharField(max_length=100)
    address     = models.TextField()
    city        = models.CharField(max_length=80)
    status      = models.CharField(max_length=10, choices=STATUS, default=PENDING)
    created     = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    # ROADMAP 72b: where the shop's WhatsApp copies go. Blank = the login mobile.
    whatsapp_mobile = models.CharField(max_length=10, blank=True, default='', db_default='')
    shop_type   = models.CharField(max_length=12, choices=TYPES, default=STATIONERY,
                                   db_default=STATIONERY)

    @property
    def effective_whatsapp_mobile(self):
        return self.whatsapp_mobile or self.user.mobile

    def __str__(self):
        return f'{self.shop_name} ({self.status})'
