"""
Google sign-in for hospital staff (ROADMAP 62 slice 2) — users/google_auth.py.

A hospital is one shared login that several staff may each link a Google
account to, from inside the dashboard, with an OTP to the hospital's own mobile.
Google's token check is patched at its one call site, so no test reaches Google,
and no view here starts a background thread.

Run:  python manage.py test users.tests_google_hospital
"""
from unittest import mock

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from hospitals.models import Hospital
from notifications.models import DeviceToken
from users.auth_views import issue_otp_token
from users.models import GoogleIdentity, LoginSession, User

WEB_ID = 'web-client.apps.googleusercontent.com'
VERIFY = 'users.google_auth.id_token.verify_oauth2_token'
GOOGLE = '/api/auth/google/'
IDENTITIES = '/api/auth/google/identities/'
HOSPITAL_MOBILE = '9333300101'


def claims(sub='g-staff-1', email='reception@gmail.com', verified=True):
    return {'sub': sub, 'email': email, 'email_verified': verified, 'name': 'Reception',
            'iss': 'https://accounts.google.com', 'aud': WEB_ID}


@override_settings(GOOGLE_OAUTH_CLIENT_IDS=[WEB_ID])
class HospitalGoogleBase(TestCase):
    def setUp(self):
        cache.clear()
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile=HOSPITAL_MOBILE,
            status='active', password=make_password('secret123'))
        res = APIClient().post('/api/hospitals/login/',
                               {'mobile': HOSPITAL_MOBILE, 'password': 'secret123'}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.user = User.objects.get(mobile=HOSPITAL_MOBILE)
        self.owner = self.as_(res.data['access'])

    def as_(self, access):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        return c

    def add(self, client=None, credential='a.google.jwt', otp=True, mobile=HOSPITAL_MOBILE):
        body = {'credential': credential}
        if otp:
            body['otp_token'] = issue_otp_token(mobile)
        return (client or self.owner).post(IDENTITIES, body, format='json')

    def google_login(self, credential='a.google.jwt'):
        return APIClient().post(GOOGLE, {'credential': credential}, format='json',
                                HTTP_USER_AGENT='Mozilla/5.0 (Windows NT 10.0) Chrome/120.0 Safari/537.36')

    def link(self, sub='g-staff-1', email='reception@gmail.com'):
        return GoogleIdentity.objects.create(sub=sub, user=self.user, email=email)


class AddingALinkTests(HospitalGoogleBase):

    @mock.patch(VERIFY, return_value=claims())
    def test_signed_in_plus_otp_adds_a_link(self, verify):
        r = self.add()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data['email'], 'reception@gmail.com')
        ident = GoogleIdentity.objects.get(sub='g-staff-1')
        self.assertEqual(ident.user, self.user)
        # The OTP proof is single-use.
        self.assertIsNone(cache.get(f'otp_token:{HOSPITAL_MOBILE}'))

    @mock.patch(VERIFY, return_value=claims())
    def test_an_otp_is_required(self, verify):
        r = self.add(otp=False)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GoogleIdentity.objects.exists())
        verify.assert_not_called()

    @mock.patch(VERIFY, return_value=claims())
    def test_the_legacy_otp_flag_alone_is_not_enough(self, verify):
        cache.set(f'otp_verified:{HOSPITAL_MOBILE}', True, timeout=60)
        self.assertEqual(self.add(otp=False).status_code, 400)
        self.assertFalse(GoogleIdentity.objects.exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_an_otp_for_some_other_number_is_refused(self, verify):
        r = self.owner.post(IDENTITIES, {'credential': 'x', 'otp_token': issue_otp_token('9999900001')},
                            format='json')
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GoogleIdentity.objects.exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_not_signed_in_is_401(self, verify):
        r = self.add(client=APIClient())
        self.assertEqual(r.status_code, 401)
        self.assertFalse(GoogleIdentity.objects.exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_a_patient_cannot_use_it(self, verify):
        patient = User.objects.create(username='9876500001', mobile='9876500001')
        c = APIClient()
        c.force_authenticate(patient)
        r = self.add(client=c, mobile='9876500001')
        self.assertEqual(r.status_code, 403)
        self.assertFalse(GoogleIdentity.objects.exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_an_admin_cannot_link_google_to_a_hospital(self, verify):
        admin = User.objects.create(username='9876500002', mobile='9876500002', role='admin')
        c = APIClient()
        c.force_authenticate(admin)
        self.assertEqual(self.add(client=c, mobile='9876500002').status_code, 403)
        self.assertEqual(c.get(IDENTITIES).status_code, 403)

    @mock.patch(VERIFY, side_effect=ValueError('Token expired'))
    def test_a_bad_google_token_is_401(self, verify):
        r = self.add()
        self.assertEqual(r.status_code, 401)
        self.assertFalse(GoogleIdentity.objects.exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_a_google_account_on_another_account_is_409(self, verify):
        other = User.objects.create(username='9876500003', mobile='9876500003')
        GoogleIdentity.objects.create(sub='g-staff-1', user=other)
        r = self.add()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(GoogleIdentity.objects.filter(user=self.user).count(), 0)

    @mock.patch(VERIFY, return_value=claims())
    def test_adding_the_same_account_twice_is_idempotent(self, verify):
        self.assertEqual(self.add().status_code, 201)
        self.assertEqual(self.add().status_code, 200)
        self.assertEqual(GoogleIdentity.objects.count(), 1)

    def test_several_staff_can_each_link_their_own(self):
        with mock.patch(VERIFY, return_value=claims('g-1', 'a@gmail.com')):
            self.assertEqual(self.add().status_code, 201)
        with mock.patch(VERIFY, return_value=claims('g-2', 'b@gmail.com')):
            self.assertEqual(self.add().status_code, 201)
        rows = self.owner.get(IDENTITIES).data
        self.assertEqual([r['email'] for r in rows], ['a@gmail.com', 'b@gmail.com'])

    def test_there_is_a_cap(self):
        for n in range(10):
            self.link(sub=f'g-{n}', email=f'{n}@gmail.com')
        with mock.patch(VERIFY, return_value=claims('g-new')):
            r = self.add()
        self.assertEqual(r.status_code, 400)
        self.assertEqual(GoogleIdentity.objects.count(), 10)

    @mock.patch(VERIFY, return_value=claims(verified=False))
    def test_an_unverified_email_is_not_stored(self, verify):
        self.assertEqual(self.add().data['email'], '')

    @override_settings(GOOGLE_OAUTH_CLIENT_IDS=[])
    def test_off_when_no_client_ids_configured(self):
        self.assertEqual(self.add().status_code, 503)

    def test_list_is_only_this_hospitals(self):
        self.link('g-mine', 'mine@gmail.com')
        other = User.objects.create(username='x', mobile='9444400101', role='hospital')
        GoogleIdentity.objects.create(sub='g-theirs', user=other, email='theirs@gmail.com')
        rows = self.owner.get(IDENTITIES).data
        self.assertEqual([r['email'] for r in rows], ['mine@gmail.com'])


class SigningInWithALinkTests(HospitalGoogleBase):

    @mock.patch(VERIFY, return_value=claims())
    def test_a_linked_account_signs_in_as_the_hospital(self, verify):
        ident = self.link()
        r = self.google_login()
        self.assertEqual(r.status_code, 200, r.content)
        # Same shape the hospital password login returns, so the dashboard works.
        self.assertEqual(r.data['user']['role'], 'hospital')
        self.assertEqual(r.data['user']['hospital']['id'], self.hospital.id)
        self.assertEqual(r.data['user']['hospital']['name'], 'Sri Sarwodhaya')
        self.assertIn('segments', r.data['user']['hospital'])
        self.assertIn('capabilities', r.data['user']['hospital'])
        # It is a real hospital session: the token carries `sid`, tagged with the link.
        session = LoginSession.objects.get(pk=AccessToken(r.data['access'])['sid'])
        self.assertEqual(session.google_identity, ident)
        self.assertEqual(session.user, self.user)
        ident.refresh_from_db()
        self.assertIsNotNone(ident.last_used_at)
        # …and the token works against a hospital-only endpoint.
        c = self.as_(r.data['access'])
        self.assertEqual(c.get('/api/auth/sessions/').status_code, 200)

    @mock.patch(VERIFY, return_value=claims())
    def test_the_session_shows_in_signed_in_devices(self, verify):
        self.link()
        r = self.google_login()
        rows = self.as_(r.data['access']).get('/api/auth/sessions/').data
        self.assertTrue(any(row['current'] for row in rows))
        self.assertIn('Chrome on Windows', [row['device'] for row in rows])

    @mock.patch(VERIFY, return_value=claims())
    def test_a_pending_hospital_is_refused_like_the_password_login(self, verify):
        self.link()
        Hospital.objects.filter(pk=self.hospital.pk).update(status='pending')
        r = self.google_login()
        self.assertEqual(r.status_code, 403)
        self.assertIn('under review', r.data['message'])
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, return_value=claims())
    def test_a_rejected_hospital_is_refused(self, verify):
        self.link()
        Hospital.objects.filter(pk=self.hospital.pk).update(status='rejected')
        self.assertEqual(self.google_login().status_code, 403)

    @mock.patch(VERIFY, return_value=claims())
    def test_a_blocked_hospital_user_is_refused(self, verify):
        self.link()
        User.objects.filter(pk=self.user.pk).update(status='blocked')
        self.assertEqual(self.google_login().status_code, 403)

    @mock.patch(VERIFY, return_value=claims())
    def test_a_missing_hospital_row_is_refused_not_a_500(self, verify):
        self.link()
        self.hospital.delete()
        self.assertEqual(self.google_login().status_code, 403)

    @mock.patch(VERIFY, return_value=claims('g-unknown', 'stranger@gmail.com'))
    def test_an_unlinked_google_account_does_not_get_in(self, verify):
        # Not even if its email equals the hospital's: nothing matches on email.
        Hospital.objects.filter(pk=self.hospital.pk).update(email='stranger@gmail.com')
        r = self.google_login()
        self.assertTrue(r.data['needs_mobile'])
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, return_value=claims('g-unknown'))
    def test_the_patient_link_flow_still_refuses_a_hospital_number(self, verify):
        from django.core import signing
        from users.google_auth import LINK_SALT
        token = signing.dumps({'sub': 'g-unknown', 'email': '', 'name': ''}, salt=LINK_SALT)
        r = APIClient().post('/api/auth/google/link/', {
            'link_token': token, 'mobile': HOSPITAL_MOBILE,
            'otp_token': issue_otp_token(HOSPITAL_MOBILE)}, format='json')
        self.assertEqual(r.status_code, 403)
        self.assertIn('Profile', r.data['message'])
        self.assertFalse(GoogleIdentity.objects.filter(sub='g-unknown').exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_a_link_on_an_admin_user_is_refused(self, verify):
        admin = User.objects.create(username='9876500009', mobile='9876500009', role='admin')
        GoogleIdentity.objects.create(sub='g-staff-1', user=admin)
        r = self.google_login()
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, return_value=claims())
    def test_patient_google_sign_in_is_unchanged(self, verify):
        patient = User.objects.create(username='9876500010', mobile='9876500010', first_name='Rahul')
        GoogleIdentity.objects.create(sub='g-staff-1', user=patient)
        r = self.google_login()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['user']['role'], 'patient')
        self.assertNotIn('hospital', r.data['user'])
        self.assertFalse(LoginSession.objects.filter(user=patient).exists())


class RemovingALinkTests(HospitalGoogleBase):

    def setUp(self):
        super().setUp()
        self.ident = self.link()
        with mock.patch(VERIFY, return_value=claims()):
            res = self.google_login()
        self.google_access = res.data['access']
        self.google_refresh = res.data['refresh']
        self.google_sid = AccessToken(self.google_access)['sid']

    def test_removing_a_link_signs_out_the_devices_it_opened(self):
        DeviceToken.objects.create(user=self.user, expo_token='ExponentPushToken[g]',
                                   role='hospital', session_id=self.google_sid)
        r = self.owner.delete(f'{IDENTITIES}{self.ident.pk}/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['signed_out'], 1)
        self.assertFalse(GoogleIdentity.objects.exists())
        self.assertIsNotNone(LoginSession.objects.get(pk=self.google_sid).revoked_at)
        # Its access token and its refresh token both stop now.
        self.assertEqual(self.as_(self.google_access).get('/api/auth/sessions/').status_code, 401)
        self.assertEqual(APIClient().post('/api/auth/token/refresh/',
                                          {'refresh': self.google_refresh}, format='json').status_code, 401)
        # Its pushes stop too.
        self.assertFalse(DeviceToken.objects.filter(session_id=self.google_sid).exists())

    def test_the_owners_password_session_is_untouched(self):
        self.owner.delete(f'{IDENTITIES}{self.ident.pk}/')
        self.assertEqual(self.owner.get('/api/auth/sessions/').status_code, 200)

    def test_only_that_links_devices_are_signed_out(self):
        other = GoogleIdentity.objects.create(sub='g-2', user=self.user, email='b@gmail.com')
        with mock.patch(VERIFY, return_value=claims('g-2')):
            res = self.google_login()
        other_access = res.data['access']
        self.owner.delete(f'{IDENTITIES}{self.ident.pk}/')
        self.assertEqual(self.as_(other_access).get('/api/auth/sessions/').status_code, 200)
        self.assertTrue(GoogleIdentity.objects.filter(pk=other.pk).exists())

    def test_a_removed_link_can_no_longer_sign_in(self):
        self.owner.delete(f'{IDENTITIES}{self.ident.pk}/')
        with mock.patch(VERIFY, return_value=claims()):
            r = self.google_login()
        self.assertTrue(r.data['needs_mobile'])
        self.assertNotIn('access', r.data)

    def test_another_hospitals_link_is_404(self):
        other = User.objects.create(username='x', mobile='9444400101', role='hospital')
        theirs = GoogleIdentity.objects.create(sub='g-theirs', user=other)
        r = self.owner.delete(f'{IDENTITIES}{theirs.pk}/')
        self.assertEqual(r.status_code, 404)
        self.assertTrue(GoogleIdentity.objects.filter(pk=theirs.pk).exists())

    def test_removing_needs_a_signed_in_hospital(self):
        self.assertEqual(APIClient().delete(f'{IDENTITIES}{self.ident.pk}/').status_code, 401)
        self.assertTrue(GoogleIdentity.objects.filter(pk=self.ident.pk).exists())


class PasswordResetUnlinksTests(HospitalGoogleBase):

    def test_the_hospital_reset_removes_every_link_and_signs_everyone_out(self):
        self.link('g-1', 'a@gmail.com')
        self.link('g-2', 'b@gmail.com')
        with mock.patch(VERIFY, return_value=claims('g-1')):
            google_access = self.google_login().data['access']
        r = APIClient().post('/api/hospitals/reset-password/', {
            'mobile': HOSPITAL_MOBILE, 'otp': '123456', 'password': 'Brandnew9x',
            'otp_token': issue_otp_token(HOSPITAL_MOBILE)}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(GoogleIdentity.objects.filter(user=self.user).exists())
        self.assertEqual(self.as_(google_access).get('/api/auth/sessions/').status_code, 401)
        with mock.patch(VERIFY, return_value=claims('g-1')):
            again = self.google_login()
        self.assertNotIn('access', again.data)

    def test_the_users_reset_endpoint_does_the_same_for_a_hospital_user(self):
        self.link('g-1', 'a@gmail.com')
        r = APIClient().post('/api/auth/reset-password/', {
            'mobile': HOSPITAL_MOBILE, 'otp': '123456', 'password': 'Brandnew9x',
            'otp_token': issue_otp_token(HOSPITAL_MOBILE)}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(GoogleIdentity.objects.filter(user=self.user).exists())

    def test_a_patient_reset_keeps_the_patients_link(self):
        patient = User.objects.create(username='9876500011', mobile='9876500011')
        patient.set_password('Oldpass12')
        patient.save()
        GoogleIdentity.objects.create(sub='g-p', user=patient)
        r = APIClient().post('/api/auth/reset-password/', {
            'mobile': '9876500011', 'otp': '123456', 'password': 'Brandnew9x',
            'otp_token': issue_otp_token('9876500011')}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(GoogleIdentity.objects.filter(user=patient).exists())
