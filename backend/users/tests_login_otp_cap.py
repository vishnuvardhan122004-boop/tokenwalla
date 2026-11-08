"""
ROADMAP 63, fixes 1 and 3.

Fix 1: the patient and hospital login endpoints try the `password` field as an
OTP too. Wrong codes there used to skip the OTP_MAX_ATTEMPTS cap
(`register_failure=False`), and the password lockout never covered the OTP
check, so /api/auth/login/ was an unlimited oracle for a pending code: about
1,500 guesses per IP per code. A wrong code entered there now counts exactly as
it does on /api/auth/otp/verify/, which already burns a code after 5 guesses.

Fix 3: GET /api/auth/users/?page_size= raised a 500 on a non-number and had no
ceiling.

Run:  python manage.py test users.tests_login_otp_cap
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from hospitals.models import Hospital
from tokenwalla.tests_security import LOCMEM_CACHE, REST_FRAMEWORK_TEST
from users.auth_views import OTP_MAX_ATTEMPTS
from users.models import RateCounter

User = get_user_model()

CODE = '654321'
WRONG = '000000'


@override_settings(CACHES=LOCMEM_CACHE, REST_FRAMEWORK=REST_FRAMEWORK_TEST,
                   TWOFACTOR_API_KEY='')
class LoginOTPCapTests(TestCase):
    """A wrong code through either login endpoint spends an OTP attempt."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.mobile = '9344000001'
        self.user = User.objects.create(
            username=self.mobile, mobile=self.mobile, role='patient')
        self.user.set_password('Pat1ent-Str0ng-2026')
        self.user.save()

    def _pending_code(self, mobile):
        cache.set(f'otp_session:{mobile}', CODE, timeout=300)

    def _login(self, password, mobile=None):
        return self.client.post(
            '/api/auth/login/',
            {'mobile': mobile or self.mobile, 'password': password},
            format='json')

    def test_wrong_codes_through_login_burn_the_code(self):
        self._pending_code(self.mobile)
        for _ in range(OTP_MAX_ATTEMPTS):
            self.assertEqual(self._login(WRONG).status_code, 401)

        self.assertIsNone(cache.get(f'otp_session:{self.mobile}'))
        # Even the right code is dead now — request a new one. (429, not 401:
        # the same five attempts also tripped the password lockout. Either
        # way the point is no tokens.)
        r = self._login(CODE)
        self.assertIn(r.status_code, (401, 429))
        self.assertNotIn('access', r.json())

    def test_wrong_codes_through_hospital_login_burn_the_code(self):
        mobile = '9344000002'
        Hospital.objects.create(
            name='Cap Clinic', city='Hyd', mobile=mobile, status='active',
            password=make_password('H0spital-Str0ng-2026'))
        self._pending_code(mobile)

        for _ in range(OTP_MAX_ATTEMPTS):
            r = self.client.post('/api/hospitals/login/',
                                 {'mobile': mobile, 'password': WRONG}, format='json')
            self.assertEqual(r.status_code, 401)

        self.assertIsNone(cache.get(f'otp_session:{mobile}'))
        r = self.client.post('/api/hospitals/login/',
                             {'mobile': mobile, 'password': CODE}, format='json')
        self.assertIn(r.status_code, (401, 429))
        self.assertNotIn('access', r.json())

    def test_correct_numeric_password_does_not_spend_an_attempt(self):
        # An all-digit password fails NumericPasswordValidator today, but a
        # legacy account can still hold one; set_password skips the validators.
        self.user.set_password('82736451')
        self.user.save()
        self._pending_code(self.mobile)

        r = self._login('82736451')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(cache.get(f'otp_session:{self.mobile}'), CODE)
        self.assertFalse(RateCounter.objects.filter(
            key=f'otp_attempts:{self.mobile}').exists())

    def test_non_numeric_wrong_passwords_never_touch_the_code(self):
        self._pending_code(self.mobile)
        # Enough to trip the password lockout twice over.
        for _ in range(10):
            self._login('wrong-guess')

        r = self._login(CODE)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn('access', r.json())

    def test_the_right_code_still_works_on_the_last_try(self):
        self._pending_code(self.mobile)
        for _ in range(OTP_MAX_ATTEMPTS - 1):
            self.assertEqual(self._login(WRONG).status_code, 401)

        r = self._login(CODE)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn('access', r.json())


@override_settings(CACHES=LOCMEM_CACHE, REST_FRAMEWORK=REST_FRAMEWORK_TEST)
class AllUsersPageSizeTests(TestCase):
    """GET /api/auth/users/ — an admin-only list; a bad page_size must not 500."""

    def setUp(self):
        cache.clear()
        self.admin = User.objects.create(
            username='9344000090', mobile='9344000090', role='admin')
        for i in range(3):
            User.objects.create(username=f'934400010{i}', mobile=f'934400010{i}')
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def test_non_numeric_page_size_falls_back_to_the_default(self):
        r = self.client.get('/api/auth/users/?page_size=abc')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(r.json()['results']), 4)

    def test_page_size_zero_is_one_per_page(self):
        r = self.client.get('/api/auth/users/?page_size=0')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()['results']), 1)

    def test_a_huge_page_size_is_capped_not_refused(self):
        r = self.client.get('/api/auth/users/?page_size=100000')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()['results']), 4)


@override_settings(CACHES=LOCMEM_CACHE, REST_FRAMEWORK=REST_FRAMEWORK_TEST,
                   TWOFACTOR_API_KEY='')
class InactiveLoginTests(TestCase):
    """ROADMAP 67: /api/auth/login/ refuses an inactive account before tokens.

    A rejected (or still pending) hospital's User is inactive. It used to get
    tokens here that 401 on first use, with a LoginSession opened for nothing.
    """

    PASSWORD = 'H0spital-Str0ng-2026'

    def setUp(self):
        cache.clear()
        self.mobile = '9344000050'
        self.hospital = Hospital.objects.create(
            name='Rejected Care', city='Hyd', mobile=self.mobile,
            password=make_password(self.PASSWORD), status='active')
        self.staff = User.objects.create(
            username=self.mobile, mobile=self.mobile, role='hospital',
            last_name=str(self.hospital.id))
        self.staff.set_password(self.PASSWORD)
        self.staff.save()
        admin = User.objects.create(username='9344000099', mobile='9344000099', role='admin')
        self.admin = APIClient()
        self.admin.force_authenticate(admin)
        self.client = APIClient()

    def _login(self, password=None):
        return self.client.post('/api/auth/login/',
                                {'mobile': self.mobile, 'password': password or self.PASSWORD},
                                format='json')

    def test_a_rejected_hospital_gets_403_and_no_session(self):
        from users.models import LoginSession
        r = self.admin.patch(f'/api/hospitals/{self.hospital.id}/approve/',
                             {'action': 'reject'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        r = self._login()
        self.assertEqual(r.status_code, 403, r.content)
        self.assertEqual(r.json()['message'], 'This account is not active. Contact support.')
        self.assertNotIn('access', r.json())
        self.assertFalse(LoginSession.objects.filter(user=self.staff).exists())

    def test_the_wrong_password_on_an_inactive_account_is_still_just_401(self):
        # The 403 only tells someone who already proved the credentials.
        User.objects.filter(pk=self.staff.pk).update(is_active=False)
        self.assertEqual(self._login('not-the-password').status_code, 401)

    def test_an_active_hospital_still_signs_in(self):
        from users.models import LoginSession
        r = self._login()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn('access', r.json())
        self.assertTrue(LoginSession.objects.filter(user=self.staff).exists())
