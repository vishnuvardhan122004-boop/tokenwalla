"""
ROADMAP 64c, the bookings half.

Fix 6 — the free reschedule locked only the bookings already in the target
slot, so two concurrent moves into the last seat could both pass. It now locks
the provider row first. Proving that needs real concurrency, i.e. Postgres
(CLAUDE.md trap 4): the test below is skipUnless'd and does not run in CI.

Fix 7 — a non-string date or slot on the free reschedule raised a 500.

Fix 8 — the absence refund is closed (decided by Vishnu 2026-11-07): it clawed
the doctor's fee back but refunded the patient nothing.

Run:  python manage.py test bookings.tests_reschedule_absence_guards
"""
import threading
import unittest
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.models import DoctorLedger

User = get_user_model()


class GuardWorld:
    def make_world(self):
        self.hospital = Hospital.objects.create(
            name='Guard Clinic', city='Hyd', mobile='9355300001', password='x', status='active')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Guard', specialization='GP',
            mobile='9355300002', fee=200, slots=['09:00 AM', '10:00 AM'], max_per_slot=1)
        self.patient = User.objects.create(username='9355300003', mobile='9355300003',
                                           role='patient')
        self.staff = User.objects.create(username='9355300001', mobile='9355300001',
                                         role='hospital', last_name=str(self.hospital.id))

    def booking(self, *, user=None, slot='09:00 AM', days=3, status=Booking.CONFIRMED,
                free=False, token='TW-RG-1'):
        return Booking.objects.create(
            user=user or self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=days), slot=slot, token=token,
            status=status, amount=225, free_reschedule=free)


class AbsenceRefundClosedTests(GuardWorld, TestCase):
    def setUp(self):
        self.make_world()

    def test_the_owning_hospital_gets_410_and_nothing_is_written(self):
        b = self.booking(status=Booking.COMPLETED, days=-1)
        c = APIClient()
        c.force_authenticate(self.staff)
        r = c.post(f'/api/bookings/absence-refund/{b.id}/')
        self.assertEqual(r.status_code, 410, r.content)
        self.assertIn('no longer available', r.json()['message'])
        self.assertFalse(DoctorLedger.objects.filter(booking=b).exists())

    def test_another_hospital_is_still_403(self):
        b = self.booking(status=Booking.COMPLETED, days=-1)
        other = User.objects.create(username='9355300009', mobile='9355300009',
                                    role='hospital', last_name='999999')
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(c.post(f'/api/bookings/absence-refund/{b.id}/').status_code, 403)


class FreeRescheduleInputTests(GuardWorld, TestCase):
    def setUp(self):
        self.make_world()

    def test_a_non_string_date_is_a_400_not_a_500(self):
        b = self.booking(free=True)
        c = APIClient()
        c.force_authenticate(self.patient)
        r = c.patch(f'/api/bookings/reschedule/{b.id}/',
                    {'date': 20261110, 'slot': '10:00 AM'}, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        b.refresh_from_db()
        self.assertTrue(b.free_reschedule)       # the one-time waiver survives


_ConcurrencyBase = (TransactionTestCase if connection.vendor == 'postgresql' else TestCase)


@unittest.skipUnless(
    connection.vendor == 'postgresql',
    'Needs Postgres: SQLite raises "database table is locked" instead of making the '
    'second mover wait, so this would test the harness, not the lock. Run with '
    'DATABASE_URL=postgres://... before trusting the free-reschedule capacity guard.'
)
class ConcurrentFreeRescheduleTests(GuardWorld, _ConcurrencyBase):
    """Two patients move into the last seat of a slot at the same time: one wins."""

    def test_two_moves_into_the_last_seat_cannot_both_win(self):
        self.make_world()
        other = User.objects.create(username='9355300004', mobile='9355300004', role='patient')
        a = self.booking(free=True, token='TW-RG-A')
        b = self.booking(user=other, free=True, token='TW-RG-B')
        results, lock = [], threading.Lock()

        def move(user, booking):
            from django.db import connection as conn
            try:
                c = APIClient()
                c.force_authenticate(user)
                r = c.patch(f'/api/bookings/reschedule/{booking.id}/',
                            {'date': str(booking.date), 'slot': '10:00 AM'}, format='json')
                with lock:
                    results.append(r.status_code)
            finally:
                conn.close()

        workers = [threading.Thread(target=move, args=(self.patient, a)),
                   threading.Thread(target=move, args=(other, b))]
        for w in workers:
            w.start()
        for w in workers:
            w.join(timeout=30)

        self.assertEqual(sorted(results), [200, 400])
        self.assertEqual(Booking.objects.filter(slot='10:00 AM').count(), 1)
