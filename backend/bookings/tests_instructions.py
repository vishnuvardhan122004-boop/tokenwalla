"""What a patient is told to do before coming: Doctor.instructions for a doctor
booking, Scan.prep_instructions for a test. One rule (`Booking.instructions`),
read by BookingSerializer; /verify/ reads the same property (see
payments/tests_scan_checkout.py).
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.serializers import BookingSerializer
from doctors.models import Doctor
from hospitals.models import Hospital
from scans.models import Scan

User = get_user_model()


class BookingInstructionsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username='patient', mobile='9000000801')
        self.hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000802', password='x')
        self.centre = Hospital.objects.create(
            name='Vijaya Diagnostics', city='Hindupur', mobile='9000000803',
            password='x', kind=Hospital.SCAN_CENTER)
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000804', fee=200, slots=['09:00 AM'],
            instructions='Bring your old reports.')
        self.scan = Scan.objects.create(
            center=self.centre, name='MRI Brain', price=4500, slots=['09:00 AM'],
            prep_instructions='No metal on you.')
        self.today = timezone.localdate()

    def _book(self, token, **provider):
        return Booking.objects.create(
            user=self.user, hospital=provider.get('doctor') and self.hospital or self.centre,
            date=self.today, slot='09:00 AM', token=token, **provider)

    def test_a_doctor_booking_reads_the_doctors_instructions(self):
        b = self._book('TW-D-1', doctor=self.doctor)
        self.assertEqual(b.instructions, 'Bring your old reports.')
        self.assertEqual(BookingSerializer(b).data['instructions'], 'Bring your old reports.')

    def test_a_scan_booking_reads_the_tests_prep(self):
        b = self._book('TW-S-1', scan=self.scan)
        self.assertEqual(b.instructions, 'No metal on you.')
        self.assertEqual(BookingSerializer(b).data['instructions'], 'No metal on you.')

    def test_nothing_written_is_a_blank_string_not_null(self):
        self.doctor.instructions = ''
        self.doctor.save(update_fields=['instructions'])
        self.assertEqual(self._book('TW-D-2', doctor=self.doctor).instructions, '')


class DoctorInstructionsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000811', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000813', fee=200, slots=['09:00 AM'])
        self.staff = User.objects.create(
            username='9000000811', mobile='9000000811', role='hospital',
            last_name=str(self.hospital.id))
        self.url = f'/api/doctors/{self.doctor.id}/'

    def test_the_hospital_can_set_it_and_a_stranger_reads_it(self):
        self.client.force_authenticate(self.staff)
        r = self.client.patch(self.url, {'instructions': 'Come fasting.'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.instructions, 'Come fasting.')
        self.assertEqual(APIClient().get(self.url).data['instructions'], 'Come fasting.')

    def test_it_is_not_required_to_save_a_doctor(self):
        self.client.force_authenticate(self.staff)
        r = self.client.patch(self.url, {'fee': 300}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['instructions'], '')

    def test_an_overlong_text_is_a_400_on_the_field(self):
        self.client.force_authenticate(self.staff)
        r = self.client.patch(self.url, {'instructions': 'x' * 1001}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('instructions', r.data.get('errors', r.data))
