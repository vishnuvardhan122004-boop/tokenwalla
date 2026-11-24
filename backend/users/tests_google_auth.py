"""
"Continue with Google" for patients — users/google_auth.py.

Google's ID token verification is patched at its one call site
(`users.google_auth.id_token.verify_oauth2_token`), so no test reaches Google.
No view here starts a background thread.

Run:  python manage.py test users.tests_google_auth
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from users.auth_views import issue_otp_token
from users.google_auth import LINK_SALT, LINK_TOKEN_MAX_AGE
from users.models import GoogleIdentity

User = get_user_model()

WEB_ID = 'web-client.apps.googleusercontent.com'
APP_ID = 'android-client.apps.googleusercontent.com'
VERIFY = 'users.google_auth.id_token.verify_oauth2_token'


def claims(sub='g-123', email='rahul@gmail.com', verified=True, name='Rahul Kumar'):
    return {'sub': sub, 'email': email, 'email_verified': verified, 'name': name,
            'iss': 'https://accounts.google.com', 'aud': WEB_ID}


@override_settings(GOOGLE_OAUTH_CLIENT_IDS=[WEB_ID, APP_ID])
class GoogleAuthTestBase(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def login(self, credential='a.google.jwt'):
        return self.client.post('/api/auth/google/', {'credential': credential}, format='json')

    def link(self, link_token, mobile, otp_token):
        return self.client.post('/api/auth/google/link/', {
            'link_token': link_token, 'mobile': mobile, 'otp_token': otp_token,
        }, format='json')

    def link_token(self, sub='g-123', email='rahul@gmail.com', name='Rahul Kumar'):
        return signing.dumps({'sub': sub, 'email': email, 'name': name}, salt=LINK_SALT)

    def patient(self, mobile='9876500001', **kw):
        u = User(username=mobile, mobile=mobile, first_name='Existing', **kw)
        u.set_password('Passw0rd!')
        u.save()
        return u


class GoogleLoginTests(GoogleAuthTestBase):

    @mock.patch(VERIFY, return_value=claims())
    def test_unknown_google_account_asks_for_mobile(self, verify):
        r = self.login()
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['needs_mobile'])
        self.assertNotIn('access', r.data)
        self.assertEqual(r.data['name'], 'Rahul Kumar')
        self.assertEqual(r.data['email'], 'rahul@gmail.com')
        payload = signing.loads(r.data['link_token'], salt=LINK_SALT, max_age=LINK_TOKEN_MAX_AGE)
        self.assertEqual(payload['sub'], 'g-123')
        self.assertFalse(GoogleIdentity.objects.exists())
        self.assertFalse(User.objects.exists())

    @mock.patch(VERIFY, return_value=claims())
    def test_audience_is_our_own_client_ids(self, verify):
        self.login('the.jwt')
        args, kwargs = verify.call_args
        self.assertEqual(args[0], 'the.jwt')
        self.assertEqual(kwargs['audience'], [WEB_ID, APP_ID])

    @mock.patch(VERIFY, return_value=claims())
    def test_linked_account_signs_straight_in(self, verify):
        user = self.patient()
        GoogleIdentity.objects.create(sub='g-123', user=user)
        r = self.login()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['user']['id'], user.pk)
        self.assertEqual(r.data['user']['mobile'], '9876500001')
        self.assertIn('access', r.data)
        self.assertIn('refresh', r.data)
        self.assertNotIn('needs_mobile', r.data)
        self.assertIsNotNone(GoogleIdentity.objects.get(sub='g-123').last_used_at)

    @mock.patch(VERIFY, return_value=claims(email='Sameaddress@gmail.com'))
    def test_matching_email_alone_never_signs_in(self, verify):
        # The address on a User was never verified; matching it would let anyone
        # who registers that Gmail walk into the account.
        self.patient(email='sameaddress@gmail.com')
        r = self.login()
        self.assertTrue(r.data['needs_mobile'])
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, side_effect=ValueError('Token expired'))
    def test_invalid_token_is_401(self, verify):
        r = self.login()
        self.assertEqual(r.status_code, 401)
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, side_effect=ConnectionError('no route to googleapis'))
    def test_unreachable_google_keys_fail_closed(self, verify):
        r = self.login()
        self.assertEqual(r.status_code, 401)

    @mock.patch(VERIFY, return_value=claims())
    def test_missing_credential_is_400(self, verify):
        r = self.client.post('/api/auth/google/', {}, format='json')
        self.assertEqual(r.status_code, 400)
        verify.assert_not_called()

    @mock.patch(VERIFY, return_value=claims())
    def test_blocked_account_is_refused(self, verify):
        user = self.patient(status='blocked')
        GoogleIdentity.objects.create(sub='g-123', user=user)
        r = self.login()
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, return_value=claims())
    def test_non_patient_link_is_refused(self, verify):
        hosp = User.objects.create(username='9876500009', mobile='9876500009', role='hospital')
        GoogleIdentity.objects.create(sub='g-123', user=hosp)
        r = self.login()
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('access', r.data)

    @mock.patch(VERIFY, return_value=claims(verified=False))
    def test_unverified_email_is_not_carried(self, verify):
        r = self.login()
        self.assertEqual(r.data['email'], '')

    @override_settings(GOOGLE_OAUTH_CLIENT_IDS=[])
    @mock.patch(VERIFY)
    def test_off_when_no_client_ids_configured(self, verify):
        self.assertEqual(self.login().status_code, 503)
        self.assertEqual(self.link(self.link_token(), '9876500001', 'x').status_code, 503)
        verify.assert_not_called()


class GoogleLinkTests(GoogleAuthTestBase):

    def test_new_number_creates_a_patient_and_signs_in(self):
        otp = issue_otp_token('9876500002')
        r = self.link(self.link_token(), '9876500002', otp)
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.data['created'])
        self.assertIn('access', r.data)
        user = User.objects.get(mobile='9876500002')
        self.assertEqual(user.role, 'patient')
        self.assertEqual(user.first_name, 'Rahul Kumar')
        self.assertEqual(user.username, '9876500002')
        self.assertFalse(user.has_usable_password())
        ident = GoogleIdentity.objects.get(sub='g-123')
        self.assertEqual(ident.user, user)
        self.assertEqual(ident.email, 'rahul@gmail.com')
        # Proof is single-use.
        self.assertIsNone(cache.get('otp_token:9876500002'))

    def test_existing_number_gets_google_linked_not_a_new_account(self):
        user = self.patient('9876500003')
        otp = issue_otp_token('9876500003')
        r = self.link(self.link_token(), '9876500003', otp)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data['created'])
        self.assertEqual(r.data['user']['id'], user.pk)
        self.assertEqual(User.objects.count(), 1)
        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Existing')       # their name is kept
        self.assertTrue(user.check_password('Passw0rd!'))    # and their password
        self.assertEqual(GoogleIdentity.objects.get(sub='g-123').user, user)

    @mock.patch(VERIFY, return_value=claims())
    def test_after_linking_google_alone_signs_in(self, verify):
        user = self.patient('9876500004')
        self.link(self.link_token(), '9876500004', issue_otp_token('9876500004'))
        r = self.login()
        self.assertEqual(r.data['user']['id'], user.pk)
        self.assertIn('access', r.data)

    def test_otp_token_is_required(self):
        self.patient('9876500005')
        # The legacy bearer flag alone is not accepted on this new endpoint.
        cache.set('otp_verified:9876500005', True, timeout=60)
        r = self.link(self.link_token(), '9876500005', '')
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_otp_token_for_another_number_is_refused(self):
        self.patient('9876500006')
        otp = issue_otp_token('9876500099')
        r = self.link(self.link_token(), '9876500006', otp)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_forged_link_token_is_refused(self):
        otp = issue_otp_token('9876500007')
        forged = signing.dumps({'sub': 'g-123'}, salt='some.other.salt')
        r = self.link(forged, '9876500007', otp)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_expired_link_token_is_refused(self):
        token = self.link_token()
        otp = issue_otp_token('9876500008')
        with mock.patch('django.core.signing.time.time', return_value=10 ** 11):
            r = self.link(token, '9876500008', otp)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_invalid_mobile_is_refused(self):
        r = self.link(self.link_token(), '12345', 'x')
        self.assertEqual(r.status_code, 400)

    def test_blocked_number_is_refused(self):
        self.patient('9876500010', status='blocked')
        r = self.link(self.link_token(), '9876500010', issue_otp_token('9876500010'))
        self.assertEqual(r.status_code, 403)
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_hospital_number_is_refused(self):
        User.objects.create(username='9876500011', mobile='9876500011', role='hospital')
        r = self.link(self.link_token(), '9876500011', issue_otp_token('9876500011'))
        self.assertEqual(r.status_code, 403)
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_shop_number_is_refused_with_the_shop_wording(self):
        # A shop owner was told "belongs to a hospital account".
        User.objects.create(username='9876500015', mobile='9876500015', role='shop')
        r = self.link(self.link_token(), '9876500015', issue_otp_token('9876500015'))
        self.assertEqual(r.status_code, 403)
        self.assertIn('shop account', r.data['message'])
        self.assertNotIn('hospital', r.data['message'])
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_admin_number_is_refused(self):
        User.objects.create(username='9876500012', mobile='9876500012', role='admin')
        r = self.link(self.link_token(), '9876500012', issue_otp_token('9876500012'))
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('hospital', r.data['message'])
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_google_account_already_on_another_number_is_409(self):
        other = self.patient('9876500013')
        GoogleIdentity.objects.create(sub='g-123', user=other)
        r = self.link(self.link_token(), '9876500014', issue_otp_token('9876500014'))
        self.assertEqual(r.status_code, 409)
        self.assertFalse(User.objects.filter(mobile='9876500014').exists())

    def test_repeat_link_on_same_number_just_signs_in(self):
        user = self.patient('9876500015')
        GoogleIdentity.objects.create(sub='g-123', user=user)
        r = self.link(self.link_token(), '9876500015', issue_otp_token('9876500015'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(GoogleIdentity.objects.count(), 1)

    def test_otp_login_still_works_for_a_google_created_account(self):
        # A Google-created account has no password; its OTP login must still open.
        self.link(self.link_token(), '9876500016', issue_otp_token('9876500016'))
        with mock.patch('users.auth_views.verify_otp', return_value=True):
            r = self.client.post('/api/auth/login/', {'mobile': '9876500016', 'password': '123456'},
                                 format='json')
        self.assertEqual(r.status_code, 200)


class DeletedAccountUnlinksGoogleTests(GoogleAuthTestBase):

    def test_admin_delete_removes_google_link(self):
        user = self.patient('9876500017')
        GoogleIdentity.objects.create(sub='g-123', user=user)
        admin = User.objects.create(username='9876500018', mobile='9876500018', role='admin')
        self.client.force_authenticate(admin)
        r = self.client.delete(f'/api/auth/users/{user.pk}/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(GoogleIdentity.objects.exists())
