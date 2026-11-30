"""A new hospital hears back (ROADMAP 94).

Approving a sign-up WhatsApps the hospital once, only while the template
setting is filled in, and a failed send never undoes the approval. Daily Ops
lists sign-ups still waiting, so admin is told one is there.
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from hospitals.models import Hospital
from notifications.models import WhatsAppLog
from payments.daily_ops import build_daily_summary

User = get_user_model()
SEND = 'notifications.whatsapp.send_template'
OK = {'success': True, 'message_id': 'wamid.1', 'error': None}


class ApprovedWhatsAppTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create(username='boss', mobile='9000000009', role='admin')
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000002',
            password='x', status='pending')
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def act(self, action='approve'):
        return self.client.patch(f'/api/hospitals/{self.hospital.pk}/approve/',
                                 {'action': action}, format='json')

    @override_settings(WHATSAPP_TEMPLATE_HOSPITAL_APPROVED='hospital_approved')
    def test_approve_whatsapps_the_hospital_its_name(self):
        with mock.patch(SEND, return_value=OK) as send:
            res = self.act()
        self.assertEqual(res.status_code, 200, res.content)
        send.assert_called_once_with(to_mobile='9000000002',
                                     template_name='hospital_approved',
                                     params=['Sri Sarwodhaya'])
        log = WhatsAppLog.objects.get()
        self.assertEqual((log.event_type, log.status), ('hospital_approved', 'sent'))

    def test_nothing_is_sent_while_the_template_is_blank(self):
        with mock.patch(SEND) as send:
            res = self.act()
        self.assertEqual(res.status_code, 200)
        send.assert_not_called()
        self.assertFalse(WhatsAppLog.objects.exists())

    @override_settings(WHATSAPP_TEMPLATE_HOSPITAL_APPROVED='hospital_approved')
    def test_a_crashing_send_never_undoes_the_approval(self):
        with mock.patch(SEND, side_effect=RuntimeError('meta down')):
            res = self.act()
        self.assertEqual(res.status_code, 200)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.status, 'active')

    @override_settings(WHATSAPP_TEMPLATE_HOSPITAL_APPROVED='hospital_approved')
    def test_approving_an_active_hospital_again_sends_nothing(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(status='active')
        with mock.patch(SEND, return_value=OK) as send:
            self.act()
        send.assert_not_called()

    @override_settings(WHATSAPP_TEMPLATE_HOSPITAL_APPROVED='hospital_approved')
    def test_reject_sends_nothing(self):
        with mock.patch(SEND, return_value=OK) as send:
            self.act('reject')
        send.assert_not_called()


class WaitingOnDailyOpsTests(TestCase):
    def _item(self):
        return next((i for i in build_daily_summary()['attention']
                     if i['code'] == 'hospitals_waiting'), None)

    def test_pending_sign_ups_are_listed_with_a_count(self):
        for n in (1, 2):
            Hospital.objects.create(name=f'New {n}', mobile=f'900000010{n}',
                                    password='x', status='pending')
        item = self._item()
        self.assertIsNotNone(item, 'Daily Ops does not list sign-ups waiting')
        self.assertEqual(item['count'], 2)
        self.assertIn('waiting for approval', item['message'])

    def test_none_listed_when_nobody_waits_or_only_test_hospitals(self):
        Hospital.objects.create(name='Live', mobile='9000000101', password='x', status='active')
        Hospital.objects.create(name='Gone', mobile='9000000102', password='x', status='rejected')
        Hospital.objects.create(name='[TEST] Demo', mobile='9000000103', password='x',
                                status='pending')
        self.assertIsNone(self._item())
