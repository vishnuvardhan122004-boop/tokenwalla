"""The token's QR as the picture on the booking WhatsApp (WHATSAPP_TEMPLATES.md §26).

Load-bearing: blank setting = exactly today's message; a failed QR send still
gets the patient their confirmation; the picture is the scanner's JSON and goes
to Meta's media store, never a public link.
"""
import json
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.models import WhatsAppLog
from notifications.whatsapp import booking_qr_value, qr_png, send_booking_confirmation, send_template
from users.models import User

SENT = {'success': True, 'message_id': 'wamid.TEST', 'error': None}
FAILED = {'success': False, 'message_id': None, 'error': 'QR image upload failed.'}
QR = 'booking_confirmation_qr'


class ConfirmationQrTests(TestCase):
    def setUp(self):
        hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000701', password='x')
        doctor = Doctor.objects.create(
            hospital=hospital, name='Anita Rao', specialization='GP',
            mobile='9000000702', fee=200, slots=['09:00 AM'])
        patient = User.objects.create(
            username='9000000703', mobile='9000000703', first_name='Rahul', role='patient')
        self.booking = Booking.objects.create(
            user=patient, doctor=doctor, hospital=hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-7',
            status=Booking.CONFIRMED)

    def _send(self, *results):
        with mock.patch('notifications.whatsapp.send_template', side_effect=list(results)) as send:
            send_booking_confirmation(self.booking)
        return [c.kwargs for c in send.call_args_list]

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR='')
    def test_blank_setting_sends_todays_message_with_no_picture(self):
        calls = self._send(SENT)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['template_name'], 'booking_confirmation')
        self.assertIsNone(calls[0].get('header_png'))

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR=QR)
    def test_the_qr_template_carries_the_scanners_json_as_a_picture(self):
        calls = self._send(SENT)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['template_name'], QR)
        self.assertEqual(len(calls[0]['params']), 6)
        self.assertEqual(calls[0]['header_png'], qr_png(booking_qr_value(self.booking)))
        self.assertTrue(calls[0]['header_png'].startswith(b'\x89PNG'))
        self.assertEqual(json.loads(booking_qr_value(self.booking))['token_code'], 'TW-TEST-7')
        self.assertEqual(WhatsAppLog.objects.get().status, 'sent')

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR=QR)
    def test_a_failed_qr_send_still_confirms_with_todays_message(self):
        calls = self._send(FAILED, SENT)
        self.assertEqual([c['template_name'] for c in calls], [QR, 'booking_confirmation'])
        self.assertIsNone(calls[1].get('header_png'))
        self.assertEqual(WhatsAppLog.objects.get().status, 'sent')

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR=QR,
                       WHATSAPP_TEMPLATE_PRIORITY_CONFIRM='priority_booking_confirmation')
    def test_a_priority_seat_keeps_its_own_wording(self):
        self.booking.is_priority = True
        calls = self._send(SENT)
        self.assertEqual([c['template_name'] for c in calls], ['priority_booking_confirmation'])


@override_settings(WHATSAPP_ACCESS_TOKEN='t', WHATSAPP_PHONE_NUMBER_ID='1', DEBUG=False)
class HeaderImagePayloadTests(TestCase):
    def test_the_png_is_uploaded_to_meta_and_sent_by_id(self):
        upload = mock.Mock(status_code=200, json=lambda: {'id': 'media-9'})
        message = mock.Mock(status_code=200, json=lambda: {'messages': [{'id': 'wamid.X'}]})
        with mock.patch('notifications.whatsapp.requests.post', side_effect=[upload, message]) as post:
            result = send_template('9000000703', QR, ['a'], header_png=b'png')
        self.assertTrue(result['success'])
        first, second = post.call_args_list
        self.assertTrue(first.args[0].endswith('/1/media'))
        self.assertEqual(first.kwargs['files']['file'][1], b'png')
        self.assertEqual(second.kwargs['json']['template']['components'][0], {
            'type': 'header', 'parameters': [{'type': 'image', 'image': {'id': 'media-9'}}]})

    def test_a_failed_upload_sends_nothing(self):
        upload = mock.Mock(status_code=400, json=lambda: {'error': {'message': 'bad'}})
        with mock.patch('notifications.whatsapp.requests.post', return_value=upload) as post:
            result = send_template('9000000703', QR, ['a'], header_png=b'png')
        self.assertFalse(result['success'])
        self.assertEqual(post.call_count, 1)

    @override_settings(DEBUG=True)
    def test_dev_mode_uploads_nothing(self):
        with mock.patch('notifications.whatsapp.requests.post') as post:
            send_template('9000000703', QR, ['a'], header_png=b'png')
        post.assert_not_called()
