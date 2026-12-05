"""ROADMAP 108: a desk walk-in or self check-in gets the WhatsApp token in the
hospital's own language; a failed translation falls back to English."""
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.models import WhatsAppLog
from notifications.whatsapp import send_booking_confirmation, send_template
from users.models import User

SENT = {'success': True, 'message_id': 'wamid.TEST', 'error': None}
FAILED = {'success': False, 'message_id': None, 'error': 'Template name does not exist in the translation'}


class MessageLanguageTests(TestCase):
    def _booking(self, via, language='en'):
        hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000801', password='x',
            message_language=language)
        doctor = Doctor.objects.create(
            hospital=hospital, name='Anita Rao', specialization='GP',
            mobile='9000000802', fee=200, slots=['09:00 AM'])
        patient = User.objects.create(
            username='9000000803', mobile='9000000803', first_name='Rahul', role='patient')
        return Booking.objects.create(
            user=patient, doctor=doctor, hospital=hospital, date=timezone.localdate(),
            slot='Walk-in', token='TW-LANG-1', status=Booking.CONFIRMED, booked_via=via)

    def _langs(self, booking, *results):
        with mock.patch('notifications.whatsapp.send_template', side_effect=list(results)) as send:
            send_booking_confirmation(booking)
        return [c.kwargs.get('lang') for c in send.call_args_list]

    def test_default_hospital_sends_as_today(self):
        self.assertEqual(self._langs(self._booking('desk'), SENT), [''])

    def test_a_telugu_hospital_walk_in_is_sent_in_telugu(self):
        self.assertEqual(self._langs(self._booking('desk', 'te'), SENT), ['te'])

    def test_a_self_check_in_is_sent_in_telugu_too(self):
        self.assertEqual(self._langs(self._booking('self', 'te'), SENT), ['te'])

    def test_an_online_booking_stays_english_whatever_the_hospital_says(self):
        self.assertEqual(self._langs(self._booking('web', 'te'), SENT), [''])

    def test_a_failed_translation_is_retried_in_english_and_logged_sent(self):
        booking = self._booking('desk', 'te')
        self.assertEqual(self._langs(booking, FAILED, SENT), ['te', ''])
        self.assertEqual(WhatsAppLog.objects.get().status, 'sent')

    def test_an_english_failure_is_not_retried(self):
        self.assertEqual(self._langs(self._booking('desk'), FAILED), [''])

    @override_settings(WHATSAPP_ACCESS_TOKEN='tok', DEBUG=False, WHATSAPP_TEMPLATE_LANG='en')
    def test_the_language_code_reaches_meta(self):
        with mock.patch('notifications.whatsapp.requests.post') as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {'messages': [{'id': 'x'}]}
            send_template('9000000803', 'booking_confirmation', ['a'], lang='te')
            send_template('9000000803', 'booking_confirmation', ['a'])
        sent = [c.kwargs['json']['template']['language']['code'] for c in post.call_args_list]
        self.assertEqual(sent, ['te', 'en'])
