"""
PR #226: the admin user list carries `booking_count`, every status counted.

An additive field on GET /api/auth/users/ (admin only). User Management shows
it as a Bookings column. It must count each account's own bookings and nobody
else's, and it must not undo ROADMAP 63's page_size clamp.

Run:  python manage.py test users.tests_booking_count
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class BookingCountTests(TestCase):
    def setUp(self):
        hospital = Hospital.objects.create(name='Count Clinic', city='Hyd', mobile='9355700001',
                                           password='x', status='active')
        doctor = Doctor.objects.create(hospital=hospital, name='Dr Count', specialization='GP',
                                       mobile='9355700002', fee=200, slots=['09:00 AM'])
        self.busy = User.objects.create(username='9355700003', mobile='9355700003', role='patient')
        self.idle = User.objects.create(username='9355700004', mobile='9355700004', role='patient')
        day = timezone.localdate() + timedelta(days=1)
        for n, status in enumerate(['CONFIRMED', 'CANCELLED', 'COMPLETED']):
            Booking.objects.create(user=self.busy, doctor=doctor, hospital=hospital, date=day,
                                   slot='09:00 AM', token=f'TW-COUNT-{n}', status=status, amount=0)
        admin = User.objects.create(username='9355700099', mobile='9355700099', role='admin')
        self.client = APIClient()
        self.client.force_authenticate(admin)

    def _rows(self, **params):
        r = self.client.get('/api/auth/users/', params)
        self.assertEqual(r.status_code, 200, r.content)
        return {row['id']: row for row in r.json()['results']}

    def test_each_account_carries_its_own_count_all_statuses(self):
        rows = self._rows()
        self.assertEqual(rows[self.busy.id]['booking_count'], 3)
        self.assertEqual(rows[self.idle.id]['booking_count'], 0)

    def test_page_size_is_still_clamped_and_still_counted(self):
        r = self.client.get('/api/auth/users/', {'page_size': 'abc'})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(all('booking_count' in row for row in r.json()['results']))

    def test_a_patient_cannot_read_the_list(self):
        c = APIClient()
        c.force_authenticate(self.busy)
        self.assertEqual(c.get('/api/auth/users/').status_code, 403)
