"""
An OTP send must log who asked for it, not just whom we texted.

/auth/otp/request/ is public, so a number can be texted by whoever typed it —
a typo, a prank. send_otp's own line carries only the last four digits, which
made a burst of unrequested codes to one phone impossible to attribute. The
requester's IP and User-Agent are logged next to it.

Run:  python manage.py test users.tests_otp_request_log
"""
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings

from users.auth_views import OTPRateThrottle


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
