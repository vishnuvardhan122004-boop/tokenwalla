"""
An OTP send and a failed login must log who did it, not just which number.

/auth/otp/request/ is public, so a number can be texted by whoever typed it —
a typo, a prank. send_otp's own line carries only the last four digits, which
made a burst of unrequested codes to one phone impossible to attribute. The
requester's IP and User-Agent are logged next to it.

The same burst showed 24 failed logins in ten minutes on that account, and
neither failure line (patient or hospital) said who was typing. They log the
caller too.

Run:  python manage.py test users.tests_otp_request_log
"""
from unittest import mock

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import TestCase, override_settings

from hospitals.models import Hospital
from users.auth_views import OTPRateThrottle
from users.models import User


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
)
class OTPRequestLogTests(TestCase):
    url = '/api/auth/otp/request/'
    mobile = '9876543210'

    def setUp(self):
        cache.clear()
        # Real SMS costs money; never let the suite reach the provider.
        p = mock.patch('users.auth_views.send_otp', return_value='session-123')
        p.start()
        self.addCleanup(p.stop)
        # The per-minute burst is DRF's own and not what is under test.
        b = mock.patch.object(OTPRateThrottle, 'allow_request', return_value=True)
        b.start()
        self.addCleanup(b.stop)

    def test_a_send_logs_the_requester_ip_and_user_agent(self):
        with self.assertLogs('tokenwalla', level='INFO') as cm:
            res = self.client.post(self.url, {'mobile': self.mobile},
                                   REMOTE_ADDR='203.0.113.7',
                                   HTTP_USER_AGENT='okhttp/4.12.0')
        self.assertEqual(res.status_code, 200, res.content)
        line = next(m for m in cm.output if 'OTP requested' in m)
        self.assertIn('...3210', line)
        self.assertIn('203.0.113.7', line)
        self.assertIn('okhttp/4.12.0', line)
        self.assertNotIn(self.mobile, line, 'the full number must not reach the log')

    def test_a_crafted_user_agent_cannot_forge_a_log_line(self):
        with self.assertLogs('tokenwalla', level='INFO') as cm:
            self.client.post(self.url, {'mobile': self.mobile},
                             REMOTE_ADDR='203.0.113.7',
                             HTTP_USER_AGENT='x\nINFO fake: OTP verified for mobile ...0000')
        line = next(m for m in cm.output if 'OTP requested' in m)
        self.assertNotIn('\n', line)

    def test_a_refused_request_logs_nothing(self):
        """Only a send is logged; a request the cooldown refuses is not."""
        self.client.post(self.url, {'mobile': self.mobile})
        with self.assertNoLogs('tokenwalla', level='INFO'):
            res = self.client.post(self.url, {'mobile': self.mobile})
        self.assertEqual(res.status_code, 429)


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
)
class FailedLoginLogTests(TestCase):
    """A guess that is not a 4-8 digit code never reaches 2Factor, so these need
    no patching — the same shape as the production burst."""
    PATIENT = '/api/auth/login/'
    HOSPITAL = '/api/hospitals/login/'

    def setUp(self):
        cache.clear()
        User.objects.create_user(username='9111111111', mobile='9111111111',
                                 password='rightpass1', role='patient')
        Hospital.objects.create(name='Sri Sarwodhaya', city='Hindupur', mobile='9222200101',
                                status='active', password=make_password('rightpass1'))

    def _fail(self, url, mobile, user_agent='okhttp/4.12.0'):
        with self.assertLogs('tokenwalla', level='WARNING') as cm:
            res = self.client.post(url, {'mobile': mobile, 'password': 'wrongpass9'},
                                   REMOTE_ADDR='203.0.113.7', HTTP_USER_AGENT=user_agent)
        self.assertEqual(res.status_code, 401, res.content)
        return next(m for m in cm.output if 'Failed' in m)

    def test_a_failed_patient_login_logs_the_caller(self):
        line = self._fail(self.PATIENT, '9111111111')
        self.assertIn('...1111', line)
        self.assertIn('203.0.113.7', line)
        self.assertIn('okhttp/4.12.0', line)
        self.assertNotIn('9111111111', line, 'the full number must not reach the log')

    def test_a_failed_hospital_login_logs_the_caller(self):
        line = self._fail(self.HOSPITAL, '9222200101')
        self.assertIn('Failed hospital login', line)
        self.assertIn('...0101', line)
        self.assertIn('203.0.113.7', line)
        self.assertIn('okhttp/4.12.0', line)

    def test_a_crafted_user_agent_cannot_forge_a_failed_login_line(self):
        for url, mobile in ((self.PATIENT, '9111111111'), (self.HOSPITAL, '9222200101')):
            cache.clear()
            line = self._fail(url, mobile, user_agent='x\nWARNING fake: Password reset for user 1')
            self.assertNotIn('\n', line)
