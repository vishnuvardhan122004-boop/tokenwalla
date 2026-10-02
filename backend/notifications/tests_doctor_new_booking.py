"""send_doctor_new_booking: the doctor's own WhatsApp ping when a patient books.

Two things here are load-bearing and invisible at runtime:

1. **Opt-in is the presence of `Doctor.whatsapp_number`.** There is no boolean,
   so a blank field MUST be a silent no-op — not a send to `mobile`, which is
   the clinic's public call-us number and may be the front desk's phone.
2. **The template is the approved `hospital_new_booking`.** Its seven params
   mean the same thing to a doctor as to the hospital team, which is the only
   reason reusing it is legitimate. Meta fixes a template's param COUNT at
   approval, so a param list that drifts out of order here fails every send
   against a real patient's booking, not at review time.
"""
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.models import WhatsAppLog
from notifications.whatsapp import send_doctor_new_booking
from scans.models import Scan
from users.models import User

SENT = {'success': True, 'message_id': 'wamid.TEST', 'error': None}


class SendDoctorNewBookingTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000501', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000502', fee=200, slots=['09:00 AM'],
            whatsapp_number='9000000509',
        )
        self.patient = User.objects.create(
            username='9000000503', mobile='9000000503', first_name='Rahul',
            role='patient')
        self.booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-9',
            status=Booking.CONFIRMED,
        )

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_sends_the_seven_params_in_the_approved_order(self, send):
        send_doctor_new_booking(self.booking)

        kwargs = send.call_args.kwargs
        self.assertEqual(kwargs['to_mobile'], '9000000509')
        self.assertEqual(kwargs['template_name'], 'hospital_new_booking')
        self.assertEqual(kwargs['params'], [
            'City Care',
            'Rahul',
            '9000000503',
            'Anita Rao',
            str(self.booking.date),
            '09:00 AM',
            'TW-TEST-9',
        ])

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_goes_to_the_whatsapp_number_not_the_public_mobile(self, send):
        """The two fields exist precisely because they are different phones."""
        send_doctor_new_booking(self.booking)

        self.assertNotEqual(send.call_args.kwargs['to_mobile'], self.doctor.mobile)

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_a_blank_number_is_the_off_switch(self, send):
        self.doctor.whatsapp_number = ''
        self.doctor.save(update_fields=['whatsapp_number'])

        send_doctor_new_booking(self.booking)

        send.assert_not_called()
        self.assertFalse(WhatsAppLog.objects.filter(event_type='doctor_new_booking').exists())

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_a_scan_booking_has_no_doctor_to_notify(self, send):
        scan = Scan.objects.create(
            center=self.hospital, name='MRI Brain', price=2000, slots=['09:00 AM'])
        scan_booking = Booking.objects.create(
            user=self.patient, scan=scan, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-10',
            status=Booking.CONFIRMED,
        )

        send_doctor_new_booking(scan_booking)

        send.assert_not_called()

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_logs_a_sent_row_under_its_own_event_type(self, send):
        send_doctor_new_booking(self.booking)

        log = WhatsAppLog.objects.get(event_type='doctor_new_booking')
        self.assertEqual(log.booking_id, self.booking.id)
        self.assertEqual(log.status, 'sent')
        self.assertEqual(log.wa_message_id, 'wamid.TEST')

    @mock.patch('notifications.whatsapp.send_template',
                return_value={'success': False, 'message_id': None, 'error': 'boom'})
    def test_a_failed_send_is_logged_not_raised(self, send):
        send_doctor_new_booking(self.booking)

        log = WhatsAppLog.objects.get(event_type='doctor_new_booking')
        self.assertEqual(log.status, 'failed')
        self.assertEqual(log.error, 'boom')

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_is_not_gated_on_the_patients_whatsapp_opt_out(self, send):
        """whatsapp_opt_in governs messages to the PATIENT. This is the
        provider's operational alert, same as send_hospital_new_booking — which
        already sends this exact content to the hospital's number."""
        self.patient.whatsapp_opt_in = False
        self.patient.save(update_fields=['whatsapp_opt_in'])

        send_doctor_new_booking(self.booking)

        send.assert_called_once()
