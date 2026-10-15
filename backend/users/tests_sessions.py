"""
Signed-in devices on a hospital account (users/sessions.py).

A hospital is one shared login. Each hospital login is a LoginSession whose id
rides in the tokens as `sid`; signing a device out must stop its ACCESS token
on the next request, not just its refresh token, and a hospital token minted
before sessions existed must not refresh (each device signs in once more).

Run:  python manage.py test users.tests_sessions
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import Client, RequestFactory, TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from hospitals.models import Hospital
from notifications.models import DeviceToken
from users.auth_views import issue_otp_token
from users.models import LoginSession, User
from users.sessions import client_ip, device_label

LOGIN    = '/api/hospitals/login/'
REFRESH  = '/api/auth/token/refresh/'
LOGOUT   = '/api/auth/logout/'
SESSIONS = '/api/auth/sessions/'
OTHERS   = '/api/auth/sessions/revoke-others/'
ME       = '/api/auth/me/'


class HospitalSessionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9222200101',
            status='active', password=make_password('secret123'))

    def login(self, mobile='9222200101', **extra):
        res = APIClient().post(LOGIN, {'mobile': mobile, 'password': 'secret123', **extra},
                               format='json')
        self.assertEqual(res.status_code, 200, res.content)
        return res.data['access'], res.data['refresh']

    def as_(self, access):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        return c

    def test_a_login_opens_a_session_and_both_tokens_carry_it(self):
        access, refresh = self.login(device_name='Reception tablet')
        session = LoginSession.objects.get()
        self.assertEqual(AccessToken(access)['sid'], str(session.id))
        self.assertEqual(RefreshToken(refresh)['sid'], str(session.id))
        self.assertEqual(session.device, 'Reception tablet')

        rows = self.as_(access).get(SESSIONS).data
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['current'])
        self.assertEqual(rows[0]['device'], 'Reception tablet')

    def test_signing_one_device_out_stops_its_access_and_refresh_now(self):
        a_access, _ = self.login()
        b_access, b_refresh = self.login()
        b_sid = AccessToken(b_access)['sid']

        res = self.as_(a_access).post(f'{SESSIONS}{b_sid}/revoke/')
        self.assertEqual(res.status_code, 200, res.content)

        self.assertEqual(self.as_(b_access).get(ME).status_code, 401)
        self.assertEqual(APIClient().post(REFRESH, {'refresh': b_refresh}, format='json')
                         .status_code, 401)
        # The device that did it is untouched, and the list no longer shows B.
        self.assertEqual(self.as_(a_access).get(ME).status_code, 200)
        self.assertEqual([r['id'] for r in self.as_(a_access).get(SESSIONS).data],
                         [AccessToken(a_access)['sid']])

    def test_sign_out_all_others_keeps_this_device(self):
        a_access, _ = self.login()
        others = [self.login()[0] for _ in range(3)]

        res = self.as_(a_access).post(OTHERS)
        self.assertEqual(res.data, {'revoked': 3})
        for access in others:
            self.assertEqual(self.as_(access).get(ME).status_code, 401)
        self.assertEqual(self.as_(a_access).get(ME).status_code, 200)
        self.assertEqual(len(self.as_(a_access).get(SESSIONS).data), 1)

    def test_a_hospital_cannot_see_or_sign_out_another_hospitals_devices(self):
        Hospital.objects.create(name='Other', city='Hindupur', mobile='9222200102',
                                status='active', password=make_password('secret123'))
        mine, _ = self.login()
        theirs, _ = self.login('9222200102')
        their_sid = AccessToken(theirs)['sid']

        self.assertEqual(len(self.as_(mine).get(SESSIONS).data), 1)
        self.assertEqual(self.as_(mine).post(f'{SESSIONS}{their_sid}/revoke/').status_code, 404)
        self.as_(mine).post(OTHERS)
        self.assertEqual(self.as_(theirs).get(ME).status_code, 200)

    def test_logout_ends_the_session_and_its_access_token(self):
        a_access, _ = self.login()
        b_access, b_refresh = self.login()
        res = APIClient().post(LOGOUT, {'refresh': b_refresh}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(self.as_(b_access).get(ME).status_code, 401)
        self.assertEqual(len(self.as_(a_access).get(SESSIONS).data), 1)

    def test_refresh_keeps_the_session_and_pushes_its_expiry(self):
        access, refresh = self.login()
        sid = AccessToken(access)['sid']
        LoginSession.objects.update(expires_at=timezone.now() + timedelta(days=1))

        res = APIClient().post(REFRESH, {'refresh': refresh}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(AccessToken(res.data['access'])['sid'], sid)
        self.assertEqual(RefreshToken(res.data['refresh'])['sid'], sid)
        self.assertGreater(LoginSession.objects.get().expires_at,
                           timezone.now() + timedelta(days=13))
        # Rotation still blacklists the old one.
        self.assertEqual(APIClient().post(REFRESH, {'refresh': refresh}, format='json')
                         .status_code, 401)

    def test_an_expired_session_drops_off_the_list(self):
        a_access, _ = self.login()
        self.login()
        LoginSession.objects.exclude(pk=AccessToken(a_access)['sid']).update(
            expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(len(self.as_(a_access).get(SESSIONS).data), 1)

    def test_last_seen_moves_but_not_on_every_request(self):
        access, _ = self.login()
        then = timezone.now() - timedelta(minutes=10)
        LoginSession.objects.update(last_seen_at=then)
        self.as_(access).get(ME)
        seen = LoginSession.objects.get().last_seen_at
        self.assertGreater(seen, then)
        self.as_(access).get(ME)
        self.assertEqual(LoginSession.objects.get().last_seen_at, seen)

    def test_a_hospital_token_from_before_sessions_must_sign_in_again(self):
        self.login()   # creates the hospital User
        user = User.objects.get(mobile='9222200101')
        legacy = RefreshToken.for_user(user)
        # Its access token still works until it expires (at most a day) ...
        self.assertEqual(self.as_(str(legacy.access_token)).get(ME).status_code, 200)
        # ... but it can't be refreshed into a session nobody can see.
        self.assertEqual(APIClient().post(REFRESH, {'refresh': str(legacy)}, format='json')
                         .status_code, 401)

    def test_logout_with_an_already_rotated_refresh_still_ends_the_session(self):
        # The refresh response was lost in transit: the client still holds R1.
        access, r1 = self.login()
        self.assertEqual(APIClient().post(REFRESH, {'refresh': r1}, format='json').status_code, 200)
        res = APIClient().post(LOGOUT, {'refresh': r1}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIsNotNone(LoginSession.objects.get().revoked_at)
        self.assertEqual(self.as_(access).get(ME).status_code, 401)

    def register_push(self, access, token):
        res = self.as_(access).post('/api/notifications/register-device/',
                                    {'token': token, 'role': 'hospital'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)

    def push_targets(self):
        from notifications import push
        with mock.patch.object(push, '_send') as send:
            push.push_to_hospital(self.hospital.id, 't', 'b')
        return sorted(send.call_args[0][0]) if send.called else []

    def test_a_signed_out_device_stops_getting_pushes(self):
        # Push bodies carry patient names; the lost tablet's own unregister
        # can't run once its session is dead, so the server has to drop it.
        a_access, _ = self.login()
        b_access, _ = self.login()
        self.register_push(a_access, 'ExponentPushToken[a]')
        self.register_push(b_access, 'ExponentPushToken[lost]')
        self.as_(a_access).post(f"{SESSIONS}{AccessToken(b_access)['sid']}/revoke/")
        self.assertEqual(self.push_targets(), ['ExponentPushToken[a]'])

    def test_sign_out_others_also_drops_pushes_registered_before_sessions(self):
        a_access, _ = self.login()
        self.register_push(a_access, 'ExponentPushToken[a]')
        user = User.objects.get(mobile='9222200101')
        DeviceToken.objects.create(user=user, expo_token='ExponentPushToken[old]', role='hospital')
        self.as_(a_access).post(OTHERS)
        self.assertEqual(self.push_targets(), ['ExponentPushToken[a]'])

    def test_blocking_the_account_signs_every_device_out(self):
        access, _ = self.login()
        self.register_push(access, 'ExponentPushToken[a]')
        user = User.objects.get(mobile='9222200101')
        admin = User.objects.create_user(username='9000000299', mobile='9000000299',
                                         password='pw123456', role='admin')
        res = self.as_(RefreshToken.for_user(admin).access_token).patch(
            f'/api/auth/users/{user.id}/block/', {'status': 'blocked'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertFalse(LoginSession.objects.filter(revoked_at__isnull=True).exists())
        self.assertFalse(DeviceToken.objects.exists())

    def test_blocking_from_the_django_admin_signs_every_device_out_too(self):
        # `status` is editable on the admin's User form, and that path used to
        # skip everything BlockUserView does on block.
        access, refresh = self.login()
        jti = RefreshToken(refresh)['jti']
        self.register_push(access, 'ExponentPushToken[a]')
        user = User.objects.get(mobile='9222200101')
        staff = User.objects.create_superuser(username='9000000298', mobile='9000000298',
                                              password='pw123456')
        c = Client()
        c.force_login(staff)
        url = f'/secure-admin-tw/users/user/{user.id}/change/'
        joined = timezone.localtime(user.date_joined)
        form = {'username': user.username, 'mobile': user.mobile, 'role': 'hospital',
                'status': 'active', 'whatsapp_opt_in': 'on', 'is_active': 'on',
                'date_joined_0': joined.strftime('%Y-%m-%d'),
                'date_joined_1': joined.strftime('%H:%M:%S')}

        # A save that leaves status alone leaves the devices alone ...
        self.assertEqual(c.post(url, form).status_code, 302)
        self.assertEqual(self.as_(access).get(ME).status_code, 200)
        self.assertTrue(DeviceToken.objects.exists())

        # ... and blocking ends the session, its pushes and the refresh token —
        # even spelled "Blocked": auth refuses anything but 'active'.
        self.assertEqual(c.post(url, {**form, 'status': 'Blocked'}).status_code, 302)
        self.assertFalse(LoginSession.objects.filter(revoked_at__isnull=True).exists())
        self.assertFalse(DeviceToken.objects.exists())
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=jti).exists())

    def test_password_reset_signs_every_device_out(self):
        tokens = [self.login() for _ in range(2)]
        self.register_push(tokens[0][0], 'ExponentPushToken[a]')
        mobile = '9222200101'
        cache.set(f'otp_verified:{mobile}', True)
        res = APIClient().post('/api/hospitals/reset-password/', {
            'mobile': mobile, 'otp': '123456', 'password': 'N3w-strong-pass',
            'otp_token': issue_otp_token(mobile)}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertFalse(DeviceToken.objects.exists())
        for access, refresh in tokens:
            self.assertEqual(self.as_(access).get(ME).status_code, 401)
            self.assertEqual(APIClient().post(REFRESH, {'refresh': refresh}, format='json')
                             .status_code, 401)


class PatientsAreUntouchedTests(TestCase):
    def setUp(self):
        cache.clear()
        self.patient = User.objects.create_user(
            username='9000000201', mobile='9000000201', password='pw123456')

    def test_a_patient_login_opens_no_session_and_still_refreshes(self):
        res = APIClient().post('/api/auth/login/', {'mobile': '9000000201',
                                                    'password': 'pw123456'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertNotIn('sid', AccessToken(res.data['access']).payload)
        self.assertFalse(LoginSession.objects.exists())
        self.assertEqual(APIClient().post(REFRESH, {'refresh': res.data['refresh']},
                                          format='json').status_code, 200)

    def test_blocking_a_patient_keeps_their_own_push_registration(self):
        # Their pushes are about their own bookings (a refund, a cancellation),
        # not anyone else's — so block ends their tokens, not their pushes.
        DeviceToken.objects.create(user=self.patient, expo_token='ExponentPushToken[p]')
        admin = User.objects.create_user(username='9000000299', mobile='9000000299',
                                         password='pw123456', role='admin')
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(admin).access_token}')
        res = c.patch(f'/api/auth/users/{self.patient.id}/block/', {'status': 'blocked'},
                      format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(DeviceToken.objects.filter(user=self.patient).exists())

    def test_a_patient_cannot_use_the_devices_endpoints(self):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(self.patient).access_token}')
        self.assertEqual(c.get(SESSIONS).status_code, 403)
        self.assertEqual(c.post(OTHERS).status_code, 403)


class DeviceLabelTests(TestCase):
    def label(self, ua='', **data):
        req = RequestFactory().post('/', HTTP_USER_AGENT=ua)
        req.data = data
        return device_label(req)

    def test_labels(self):
        cases = {
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/129.0 Safari/537.36': 'Chrome on Windows',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 '
            '(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1': 'Safari on iPhone',
            'Mozilla/5.0 (Linux; Android 14; SM-A515F) AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/129.0 Mobile Safari/537.36': 'Chrome on Android',
            'Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/129.0 Safari/537.36 '
            'Edg/129.0': 'Edge on Windows',
            'okhttp/4.12.0': 'Android app',
            'TokenWalla/50 CFNetwork/1498 Darwin/23.0.0': 'iPhone app',
            '': '',
        }
        for ua, want in cases.items():
            with self.subTest(ua=ua):
                self.assertEqual(self.label(ua), want)

    def test_the_apps_device_name_wins_and_is_capped(self):
        self.assertEqual(self.label('okhttp/4.12.0', device_name=' Pixel 7 '), 'Pixel 7')
        self.assertEqual(len(self.label(device_name='x' * 500)), 120)

    def test_a_junk_forwarded_for_does_not_break_the_ip_column(self):
        # A Postgres `inet` column would 500 the whole login on 'not-an-ip'.
        for junk in ('not-an-ip', 'fe80::1%' + 'a' * 60):
            req = RequestFactory().post('/', HTTP_X_FORWARDED_FOR=junk)
            self.assertIsNone(client_ip(req))
        req = RequestFactory().post('/', HTTP_X_FORWARDED_FOR='49.37.1.2')
        self.assertEqual(client_ip(req), '49.37.1.2')
