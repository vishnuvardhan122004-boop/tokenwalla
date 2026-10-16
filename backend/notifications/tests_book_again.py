"""send_booking_confirmation's "Book again" templates (WHATSAPP_TEMPLATES.md §19/§20).

The load-bearing part is the fallback: each new template's setting is blank
until Meta approves it, and blank must keep sending the approved button-less
`booking_confirmation` WITHOUT a button param — Meta rejects a button param on
a template that has no button, which would silence every confirmation.
"""
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.whatsapp import send_booking_confirmation, send_template
from scans.models import Scan
from users.models import User

SENT = {'success': True, 'message_id': 'wamid.TEST', 'error': None}
LINK = 'booking_confirmation_link'
PRIORITY = 'priority_booking_confirmation'


class BookAgainTemplateTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000601', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000602', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(
            username='9000000603', mobile='9000000603', first_name='Rahul', role='patient')
        self.booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-6',
            status=Booking.CONFIRMED)

    def _send(self):
        with mock.patch('notifications.whatsapp.send_template', return_value=SENT) as send:
            send_booking_confirmation(self.booking)
        kwargs = send.call_args.kwargs
        return kwargs['template_name'], kwargs['button_url_suffix'], kwargs['params']

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK='', WHATSAPP_TEMPLATE_PRIORITY_CONFIRM='')
    def test_blank_settings_keep_the_approved_template_and_no_button(self):
        self.booking.is_priority = True
        self.assertEqual(self._send()[:2], ('booking_confirmation', ''))

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK=LINK, WHATSAPP_TEMPLATE_PRIORITY_CONFIRM=PRIORITY)
    def test_a_regular_booking_gets_the_link_template_and_the_doctor_page(self):
        template, suffix, params = self._send()
        self.assertEqual((template, suffix), (LINK, f'doctor/{self.doctor.id}'))
        self.assertEqual(len(params), 6)   # same six the approved body takes

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK=LINK, WHATSAPP_TEMPLATE_PRIORITY_CONFIRM=PRIORITY)
    def test_a_priority_booking_gets_the_priority_template(self):
        self.booking.is_priority = True
        self.assertEqual(self._send()[:2], (PRIORITY, f'doctor/{self.doctor.id}'))

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK=LINK, WHATSAPP_TEMPLATE_PRIORITY_CONFIRM='')
    def test_priority_falls_back_to_the_link_template_until_its_own_is_approved(self):
        self.booking.is_priority = True
        self.assertEqual(self._send()[0], LINK)

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK='', WHATSAPP_TEMPLATE_PRIORITY_CONFIRM=PRIORITY)
    def test_a_regular_booking_is_untouched_when_only_priority_is_approved(self):
        self.assertEqual(self._send()[:2], ('booking_confirmation', ''))

    @override_settings(WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK=LINK)
    def test_a_scan_booking_links_to_the_centre_page(self):
        scan = Scan.objects.create(
            center=self.hospital, name='MRI Brain', modality='MRI',
            price=Decimal('3000.00'), slots=['08:00 AM'])
        self.booking.doctor, self.booking.scan = None, scan
        self.assertEqual(self._send()[1], f'scan-center/{self.hospital.id}')


@override_settings(WHATSAPP_ACCESS_TOKEN='t', WHATSAPP_PHONE_NUMBER_ID='1', DEBUG=False)
class SendTemplateButtonPayloadTests(TestCase):
    def _components(self, **kwargs):
        resp = mock.Mock(status_code=200, json=lambda: {'messages': [{'id': 'wamid.X'}]})
        with mock.patch('notifications.whatsapp.requests.post', return_value=resp) as post:
            send_template('9000000603', 'x', ['a'], **kwargs)
        return post.call_args.kwargs['json']['template']['components']

    def test_no_suffix_sends_the_body_only(self):
        self.assertEqual([c['type'] for c in self._components()], ['body'])

    def test_a_suffix_fills_the_first_url_button(self):
        button = self._components(button_url_suffix='doctor/7')[1]
        self.assertEqual(button, {
            'type': 'button', 'sub_type': 'url', 'index': '0',
            'parameters': [{'type': 'text', 'text': 'doctor/7'}],
        })
