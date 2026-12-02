"""Admin changes a hospital's password when its OTP never arrives.

POST /api/hospitals/<pk>/set-password/ does what the OTP reset does: the new
password works, the old one stops, every signed-in device is signed out,
linked Google accounts are removed, and a password lockout is lifted. Only an
admin may call it.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.test import TestCase
from rest_framework.test import APIClient

from hospitals.models import Hospital
from users.auth_views import login_password_allowed
from users.models import GoogleIdentity, LoginSession

User = get_user_model()
OLD, NEW = 'Old#Pass2024', 'Fresh#Gate7731'


class AdminSetPasswordTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create(username='boss', mobile='9000000009', role='admin')
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000002',
            password=make_password(OLD), status='active')
        self.user = User.objects.create(username='9000000002', mobile='9000000002', role='hospital')
        self.user.set_password(OLD)
        self.user.save()
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def change(self, password=NEW, pk=None, client=None):
        return (client or self.client).post(
            f'/api/hospitals/{pk or self.hospital.pk}/set-password/',
            {'password': password}, format='json')

    def login(self, password):
        return APIClient().post('/api/hospitals/login/',
                                {'mobile': '9000000002', 'password': password}, format='json')

    def test_new_password_logs_in_and_old_one_does_not(self):
        res = self.change()
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(self.login(NEW).status_code, 200)
        self.assertEqual(self.login(OLD).status_code, 401)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW))

    def test_signed_in_devices_are_signed_out_and_google_unlinked(self):
        self.assertEqual(self.login(OLD).status_code, 200)
        GoogleIdentity.objects.create(user=self.user, sub='g-123')
        self.change()
        self.assertFalse(LoginSession.objects.filter(user=self.user, revoked_at__isnull=True).exists())
        self.assertFalse(GoogleIdentity.objects.filter(user=self.user).exists())

    def test_a_locked_out_hospital_can_log_in_right_after(self):
        while login_password_allowed('9000000002'):
            pass
        self.change()
        self.assertEqual(self.login(NEW).status_code, 200)

    def test_weak_or_blank_password_is_refused_and_nothing_changes(self):
        for bad in ('', '   ', '123', None):
            res = self.change(bad)
            self.assertEqual(res.status_code, 400, bad)
            self.assertTrue(res.data['message'])
        self.assertEqual(self.login(OLD).status_code, 200)

    def test_only_an_admin_may_change_it(self):
        for who in (self.user, User.objects.create(username='p', mobile='9000000003', role='patient')):
            c = APIClient()
            c.force_authenticate(who)
            self.assertEqual(self.change(client=c).status_code, 403)
        self.assertEqual(self.change(client=APIClient()).status_code, 401)
        self.assertEqual(self.login(OLD).status_code, 200)

    def test_unknown_hospital_is_404(self):
        self.assertEqual(self.change(pk=99999).status_code, 404)
