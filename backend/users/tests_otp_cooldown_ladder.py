"""
The wait between OTPs to one number grows: 10s, 15s, 30s, then 60s
(OTP_COOLDOWN_LADDER, 2026-11-23). A correct code, or an hour with no OTP,
starts it over. The server says the wait as `retry_after` so the Resend
countdown on the website and the app shows the real number.

Run:  python manage.py test users.tests_otp_cooldown_ladder
"""
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings

from users.auth_views import OTPRateThrottle, OTPVerifyRateThrottle


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    TWOFACTOR_API_KEY='',
)
class OTPCooldownLadderTests(TestCase):
    url = '/api/auth/otp/request/'
    mobile = '9876543210'

    def setUp(self):
        cache.clear()
        p = mock.patch('users.auth_views.send_otp', return_value='session-123')
        p.start()
        self.addCleanup(p.stop)
        for t in (OTPRateThrottle, OTPVerifyRateThrottle):
            b = mock.patch.object(t, 'allow_request', return_value=True)
            b.start()
            self.addCleanup(b.stop)
        # One clock for the view and the cache's own expiry.
        self.now = 1_000_000.0
        c = mock.patch('time.time', side_effect=lambda: self.now)
        c.start()
        self.addCleanup(c.stop)

    def send(self):
        return self.client.post(self.url, {'mobile': self.mobile})

    def send_after_wait(self):
        """Wait out the current cooldown, send, and return the new wait."""
        self.now += 61
        res = self.send()
        self.assertEqual(res.status_code, 200, res.content)
        return res.json()['retry_after']

    def test_the_wait_grows_10_15_30_then_stays_at_60(self):
        res = self.send()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['retry_after'], 10)
        self.assertEqual([self.send_after_wait() for _ in range(4)], [15, 30, 60, 60])

    def test_a_tap_inside_the_wait_is_told_the_seconds_left(self):
        self.send()
        self.now += 4
        res = self.send()
        self.assertEqual(res.status_code, 429)
        self.assertEqual(res.json()['retry_after'], 6)
        self.assertIn('6 seconds', res.json()['message'])
        # The first wait really is 10s: at 10s the next one goes.
        self.now += 6
        self.assertEqual(self.send().status_code, 200)

    def test_a_correct_code_starts_the_ladder_over(self):
        self.send()
        self.send_after_wait()                    # now on 15s
        cache.set(f'otp_session:{self.mobile}', '123456')
        ok = self.client.post('/api/auth/otp/verify/', {'mobile': self.mobile, 'otp': '123456'})
        self.assertTrue(ok.json().get('verified'), ok.content)
        self.assertEqual(self.send_after_wait(), 10)

    def test_an_hour_with_no_otp_starts_the_ladder_over(self):
        self.send()
        self.send_after_wait()
        self.send_after_wait()                    # now on 30s
        self.now += 60 * 60 + 1
        self.assertEqual(self.send().json()['retry_after'], 10)

    def test_a_cooldown_written_before_the_ladder_says_60(self):
        cache.set(f'otp_limit:{self.mobile}', True, timeout=60)
        res = self.send()
        self.assertEqual(res.status_code, 429)
        self.assertEqual(res.json()['retry_after'], 60)
