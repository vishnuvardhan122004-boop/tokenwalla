"""
A store-review test number is never texted (ROADMAP 75).

After every app upload, Google Play's reviewers and pre-launch robots sign in
with the login given in Play Console → App access, from Google's own data
centres, and tap Get OTP again and again. They can never read the SMS. On
2026-11-16 that sent ten texts to a family member's phone (74.125.215.x,
okhttp), the same on 11-10 and 11-12.

settings.OTP_NO_SMS_NUMBERS lists such numbers. /auth/otp/request/ answers
"OTP sent." for them but texts nobody and issues no code, so the OTP path can
never succeed for a listed number: it is not a back door, it signs in with its
password.

Run:  python manage.py test users.tests_otp_no_sms_numbers
"""
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings

from users.auth_views import OTPRateThrottle
from users.models import RateCounter, User

REVIEW = '9000000075'
REAL = '9876543210'


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    OTP_NO_SMS_NUMBERS=[' ' + REVIEW + ' '],  # Csv() keeps no padding, but be safe
    TWOFACTOR_API_KEY='',
)
class NoSmsNumberTests(TestCase):
    url = '/api/auth/otp/request/'

    def setUp(self):
        cache.clear()
        # Real SMS costs money; never let the suite reach the provider.
        p = mock.patch('users.auth_views.send_otp', return_value='session-123')
        self.send_otp = p.start()
        self.addCleanup(p.stop)
        # DRF's per-minute burst is not what is under test.
        b = mock.patch.object(OTPRateThrottle, 'allow_request', return_value=True)
        b.start()
        self.addCleanup(b.stop)

    def test_a_listed_number_is_answered_but_never_texted(self):
        res = self.client.post(self.url, {'mobile': REVIEW})
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()['message'], 'OTP sent.')
        self.send_otp.assert_not_called()

    def test_a_robot_tapping_again_and_again_texts_nobody(self):
        """The production shape: a tap a minute, past the 10/day cap."""
        for _ in range(15):
            res = self.client.post(self.url, {'mobile': REVIEW})
            self.assertEqual(res.status_code, 200, res.content)
        self.send_otp.assert_not_called()
        self.assertFalse(
            RateCounter.objects.filter(key__startswith='otp_sends').exists(),
            'nothing was sent, so no send budget is spent',
        )

    def test_no_code_is_issued_so_verify_and_otp_login_always_fail(self):
        User.objects.create_user(username=REVIEW, mobile=REVIEW,
                                 password='Review_pass_1', role='patient')
        self.client.post(self.url, {'mobile': REVIEW})
        self.assertIsNone(cache.get(f'otp_session:{REVIEW}'))

        res = self.client.post('/api/auth/otp/verify/', {'mobile': REVIEW, 'otp': '123456'})
        self.assertEqual(res.status_code, 400)
        self.assertNotIn('otp_token', res.json())

        res = self.client.post('/api/auth/login/', {'mobile': REVIEW, 'password': '123456'})
        self.assertNotEqual(res.status_code, 200)

    def test_the_password_login_still_works(self):
        User.objects.create_user(username=REVIEW, mobile=REVIEW,
                                 password='Review_pass_1', role='patient')
        self.client.post(self.url, {'mobile': REVIEW})
        res = self.client.post('/api/auth/login/', {'mobile': REVIEW, 'password': 'Review_pass_1'})
        self.assertEqual(res.status_code, 200, res.content)

    def test_the_skip_is_logged_with_who_asked(self):
        with self.assertLogs('tokenwalla', level='INFO') as cm:
            self.client.post(self.url, {'mobile': REVIEW},
                             REMOTE_ADDR='74.125.215.77', HTTP_USER_AGENT='okhttp/4.12.0')
        line = next(m for m in cm.output if 'OTP not sent' in m)
        self.assertIn('...0075', line)
        self.assertIn('74.125.215.77', line)
        self.assertNotIn(REVIEW, line, 'the full number must not reach the log')

    def test_every_other_number_is_still_texted(self):
        res = self.client.post(self.url, {'mobile': REAL})
        self.assertEqual(res.status_code, 200, res.content)
        self.send_otp.assert_called_once()
        self.assertEqual(self.send_otp.call_args.args[0], REAL)

    def test_a_bad_number_is_still_refused_first(self):
        res = self.client.post(self.url, {'mobile': '12345'})
        self.assertEqual(res.status_code, 400)


class NoSmsDefaultTests(TestCase):
    def test_the_list_is_empty_unless_set(self):
        """Unset on Railway → nothing changes for anyone."""
        from django.conf import settings
        self.assertEqual(list(settings.OTP_NO_SMS_NUMBERS), [])
