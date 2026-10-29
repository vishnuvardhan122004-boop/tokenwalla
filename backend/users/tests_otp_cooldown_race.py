"""
The 60s OTP cooldown must be claimed atomically.

RequestOTPView used to `cache.get()` the cooldown at the top and `cache.set()`
it just before sending. Two requests for one number landing together both read
"no cooldown", both texted, and the later session overwrote the earlier — so
the first SMS to arrive carried a code that no longer verified, and the person
asked for another. Every one of those is a paid SMS.

The race is reproduced deterministically: the second request is fired from
inside the first one's gap between the check and the write.

Run:  python manage.py test users.tests_otp_cooldown_race
"""
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings

from users import auth_views
from users.auth_views import OTPRateThrottle


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
)
class OTPCooldownRaceTests(TestCase):
    url = '/api/auth/otp/request/'
    mobile = '9876543210'

    def setUp(self):
        cache.clear()
        # Real SMS costs money; never let the suite reach the provider.
        p = mock.patch('users.auth_views.send_otp', return_value='session-123')
        self.send_otp = p.start()
        self.addCleanup(p.stop)
        # The per-minute burst is DRF's own and not what is under test.
        b = mock.patch.object(OTPRateThrottle, 'allow_request', return_value=True)
        b.start()
        self.addCleanup(b.stop)

    def test_two_requests_in_the_check_to_write_gap_send_one_sms(self):
        real_reserve = auth_views._reserve_otp_send
        raced = {}

        def reserve_then_race(mobile):
            allowed = real_reserve(mobile)
            if not raced:
                raced['res'] = None  # before posting: the nested request comes back through here
                # The first request is now past its cooldown check and has not
                # yet written the cooldown — exactly where a second tap lands.
                raced['res'] = self.client.post(self.url, {'mobile': mobile})
            return allowed

        with mock.patch('users.auth_views._reserve_otp_send', side_effect=reserve_then_race):
            first = self.client.post(self.url, {'mobile': self.mobile})

        self.assertEqual(self.send_otp.call_count, 1, 'two SMS for one number inside the cooldown')
        # Whoever claimed the cooldown first sent; the other was told to wait.
        self.assertEqual(sorted([first.status_code, raced['res'].status_code]), [200, 429])

    def test_a_second_request_after_a_send_is_still_refused(self):
        self.assertEqual(self.client.post(self.url, {'mobile': self.mobile}).status_code, 200)
        again = self.client.post(self.url, {'mobile': self.mobile})
        self.assertEqual(again.status_code, 429)
        self.assertEqual(self.send_otp.call_count, 1)
