from django.conf import settings
from django.db import models
from bookings.models import Booking


class DeviceToken(models.Model):
    """
    An Expo push token registered by the mobile app for a signed-in user.

    A single physical device maps to one Expo token; the app re-registers it on
    every launch (idempotent upsert), so we key on (`expo_token`, `role`) and
    keep the `user` current.

    Keyed on the pair rather than the token alone so one device can hold both a
    patient and a hospital registration. With `expo_token` unique on its own,
    signing into the hospital side silently destroyed the patient registration
    (and vice versa), and the lost side then received no pushes at all.
    """
    ROLE_CHOICES = [('patient', 'Patient'), ('hospital', 'Hospital')]

    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name='device_tokens')
    expo_token = models.CharField(max_length=255)
    role       = models.CharField(max_length=20, choices=ROLE_CHOICES, default='patient')
    # The hospital login this device registered under. Signing that device out
    # (users.sessions.revoke_sessions) deletes the row, so a lost tablet stops
    # getting patient names in pushes even if the app is never opened again —
    # the app's own unregister can't run: its session is already dead.
    session    = models.ForeignKey('users.LoginSession', null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='+')
    updated    = models.DateTimeField(auto_now=True)
    created    = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['expo_token', 'role'],
                                    name='uniq_device_token_per_role'),
        ]
        indexes = [
            models.Index(fields=['user', 'role']),
        ]

    def __str__(self):
        return f'{self.user_id} [{self.role}] {self.expo_token[:24]}…'


class WhatsAppLog(models.Model):
    EVENT_CHOICES = [
        ('booking_confirmation', 'Booking Confirmation'),
        ('appointment_reminder', 'Appointment Reminder'),
        ('doctor_unavailable',   'Doctor Unavailable'),
        ('hospital_new_booking', 'Hospital New Booking'),
        ('doctor_payout',        'Doctor Payout Paid'),
        ('booking_cancelled',    'Booking Cancelled'),
        ('booking_no_show',      'Booking No-show'),
        ('queue_advance',        'Queue Advance (you are next)'),
        ('booking_on_hold',      'Booking On Hold'),
        ('hospital_cancellation', 'Hospital Cancellation Alert'),
        ('scan_report_ready',     'Scan Report Ready'),
        # Written since the scan-centre senders landed, but never listed here,
        # so the admin's event_type filter could not see them.
        ('centre_new_booking',    'Centre New Booking'),
        ('centre_payout',         'Centre Payout Paid'),
        ('appointment_prep',      'Appointment Preparation'),
        ('pass_expiring',         'Appointment Pass Expiring'),
        ('doctor_delay',          'Doctor Running Late'),
        ('doctor_new_booking',    'Doctor New Booking'),
        ('centre_cancellation',   'Centre Cancellation Alert'),
        ('staff_incentive_paid',  'Staff Incentive Paid'),
        ('shop_booking_confirmation', 'Shop Copy: Booking Confirmation'),
        ('shop_booking_cancelled',    'Shop Copy: Booking Cancelled'),
        ('influencer_payout',     'Influencer Payout Paid'),
        ('hospital_approved',     'Hospital Approved'),
    ]
    STATUS_CHOICES = [
        ('sent',   'Sent'),
        ('failed', 'Failed'),
    ]

    # Nullable: a payout notification covers a whole PayoutBatch (many bookings,
    # sometimes none still referenced), so it has no single booking to point at.
    booking       = models.ForeignKey(Booking, null=True, blank=True,
                                      on_delete=models.CASCADE, related_name='whatsapp_logs')
    event_type    = models.CharField(max_length=30, choices=EVENT_CHOICES)
    status        = models.CharField(max_length=10, choices=STATUS_CHOICES)
    wa_message_id = models.CharField(max_length=120, blank=True)
    error         = models.TextField(blank=True)
    created       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']
        indexes = [
            models.Index(fields=['booking', 'event_type']),
        ]

    def __str__(self):
        target = f'booking {self.booking_id}' if self.booking_id else 'no booking'
        return f'{self.event_type} -> {target} [{self.status}]'
