"""
ROADMAP 66d, fixes 1 and 2.

Fix 1 — rejecting a hospital set its user inactive (so its tokens 401) but
left its DeviceToken rows, and push_to_hospital never looked at is_active: a
rejected or suspended hospital's tablets kept getting pushes that name
patients. The reject now ends its sessions (revoke_sessions also deletes its
hospital device tokens) and push_to_hospital skips inactive staff.

Fix 2 — register-device stored any string as a push token and any role a
caller claimed. It now requires an Expo token and stores role 'hospital' only
for a hospital account.

Run:  python manage.py test notifications.tests_device_and_push_guards
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from hospitals.models import Hospital
from notifications.models import DeviceToken

User = get_user_model()

TOKEN = 'ExponentPushToken[abc123XYZ]'


class RejectedHospitalPushTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Rejected Clinic', city='Hyd', mobile='9355800001', password='x', status='active')
        self.staff = User.objects.create(username='9355800001', mobile='9355800001',
                                         role='hospital', last_name=str(self.hospital.id))
        DeviceToken.objects.create(user=self.staff, expo_token=TOKEN, role='hospital')
        admin = User.objects.create(username='9355800099', mobile='9355800099', role='admin')
        self.admin = APIClient()
        self.admin.force_authenticate(admin)

    def test_rejecting_a_hospital_removes_its_device_tokens(self):
        r = self.admin.patch(f'/api/hospitals/{self.hospital.id}/approve/',
                             {'action': 'reject'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(DeviceToken.objects.filter(user=self.staff).exists())

    @mock.patch('notifications.push._send')
    def test_an_inactive_hospital_gets_no_pushes_even_with_a_token_left(self, send):
        from notifications.push import push_to_hospital
        # A token that survived somehow (registered before this fix, say).
        User.objects.filter(pk=self.staff.pk).update(is_active=False)
        push_to_hospital(self.hospital.id, 'New booking', 'Ravi, 10:00 AM')
        sent = [t for call in send.call_args_list for t in (call.args[0] if call.args else [])]
        self.assertNotIn(TOKEN, sent)

    @mock.patch('notifications.push._send')
    def test_an_active_hospital_still_gets_its_pushes(self, send):
        from notifications.push import push_to_hospital
        push_to_hospital(self.hospital.id, 'New booking', 'Ravi, 10:00 AM')
        send.assert_called_once()
        self.assertIn(TOKEN, send.call_args.args[0])


class RegisterDeviceTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create(username='9355800002', mobile='9355800002',
                                           role='patient')
        self.client = APIClient()
        self.client.force_authenticate(self.patient)

    def _register(self, **data):
        return self.client.post('/api/notifications/register-device/', data, format='json')

    def test_a_junk_token_is_refused(self):
        r = self._register(token='not-a-push-token', role='patient')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(DeviceToken.objects.exists())

    def test_a_patient_claiming_the_hospital_role_is_stored_as_patient(self):
        r = self._register(token=TOKEN, role='hospital')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(DeviceToken.objects.get(expo_token=TOKEN).role, 'patient')

    def test_a_valid_token_registers_as_before(self):
        self.assertEqual(self._register(token=TOKEN).status_code, 200)
        self.assertEqual(self._register(token='ExpoPushToken[other-format-1]').status_code, 200)
        self.assertEqual(DeviceToken.objects.filter(user=self.patient).count(), 2)

    def test_a_hospital_account_can_still_register_as_hospital(self):
        h = Hospital.objects.create(name='Ok Clinic', city='Hyd', mobile='9355800003',
                                    password='x', status='active')
        staff = User.objects.create(username='9355800003', mobile='9355800003',
                                    role='hospital', last_name=str(h.id))
        c = APIClient()
        c.force_authenticate(staff)
        r = c.post('/api/notifications/register-device/', {'token': TOKEN, 'role': 'hospital'},
                   format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(DeviceToken.objects.get(user=staff).role, 'hospital')
