"""Front desk and admin can move a waiting patient, free (no fee, no waiver used)."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class StaffRescheduleTests(TestCase):
    def setUp(self):
        self.day = timezone.localdate() + timedelta(days=2)
        self.hospital = Hospital.objects.create(
            name='Desk Clinic', city='Hindupur', mobile='9000001501',
            status='active', password='x')
        self.other = Hospital.objects.create(
            name='Other Clinic', city='Hindupur', mobile='9000001502',
            status='active', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000001503', fee=200, slots=['09:00 AM', '10:00 AM'],
            max_per_slot=5)
        self.patient = User.objects.create(
            username='pat', mobile='9000001504', role='patient')
        self.booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=self.day, slot='09:00 AM', token='TW-STAFF-1',
            status='CONFIRMED', free_reschedule=False)

    def as_user(self, **kw):
        u = User.objects.create(**kw)
        c = APIClient()
        c.force_authenticate(u)
        return c

    def move(self, client, slot='10:00 AM', booking=None):
        b = booking or self.booking
        return client.patch(f'/api/bookings/staff-reschedule/{b.id}/',
                            {'date': str(self.day), 'slot': slot}, format='json')

    def desk(self, hospital):
        return self.as_user(username=f'desk{hospital.id}', mobile=f'91000015{hospital.id:02d}',
                            role='hospital', last_name=str(hospital.id))

    def test_own_hospital_moves_it_for_free(self):
        r = self.move(self.desk(self.hospital))
        self.assertEqual(r.status_code, 200, r.content)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.slot, '10:00 AM')

    def test_patient_waiver_is_left_alone(self):
        Booking.objects.filter(pk=self.booking.pk).update(free_reschedule=True)
        self.assertEqual(self.move(self.desk(self.hospital)).status_code, 200)
        self.booking.refresh_from_db()
        self.assertTrue(self.booking.free_reschedule)

    def test_admin_can_move_any_hospital(self):
        admin = self.as_user(username='adm', mobile='9000001509', role='admin')
        self.assertEqual(self.move(admin).status_code, 200)

    def test_another_hospital_is_refused(self):
        r = self.move(self.desk(self.other))
        self.assertEqual(r.status_code, 403)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.slot, '09:00 AM')

    def test_patient_is_refused(self):
        c = APIClient()
        c.force_authenticate(self.patient)
        self.assertEqual(self.move(c).status_code, 403)

    def test_only_waiting_bookings_move(self):
        Booking.objects.filter(pk=self.booking.pk).update(status='COMPLETED')
        self.assertEqual(self.move(self.desk(self.hospital)).status_code, 400)

    def test_unknown_slot_and_full_slot_refused(self):
        desk = self.desk(self.hospital)
        self.assertEqual(self.move(desk, slot='11:00 PM').status_code, 400)
        Doctor.objects.filter(pk=self.doctor.pk).update(max_per_slot=1)
        Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=self.day, slot='10:00 AM', token='TW-STAFF-2', status='CONFIRMED')
        self.assertEqual(self.move(desk).status_code, 400)
