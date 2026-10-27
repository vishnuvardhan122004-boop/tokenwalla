"""The free reschedule obeys the same date rules as every other booking.

`RescheduleBookingView` keeps its own row-locked capacity count, and for a long
time that was all it checked: no start-time cutoff (so a patient could be moved
into the past, or into a slot starting in ten minutes) and, since
`max_days_ahead`, no booking window. The paid reschedule goes through
`bookings.capacity.check_slot_available`, which has both. The free path now
shares that rule through `check_slot_timing`.

A refusal must leave the one-time waiver (`free_reschedule`) untouched, or the
patient is told no and loses the free move as well.

Dates come from timezone.localdate(), never literals, and the cutoff cases pin
the clock, so the time of day cannot decide a result.
"""
from datetime import datetime, time, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


def days_out(n):
    return timezone.localdate() + timedelta(days=n)


class FreeRescheduleTimingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            username='pat', mobile='9000001401', role='patient')
        self.hospital = Hospital.objects.create(
            name='Free Move Clinic', city='Hindupur', mobile='9000001402',
            status='active', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000001403', fee=200, slots=['09:00 AM', '10:00 AM'],
            max_per_slot=5)
        # Fixed before any test pins the clock: days_out() follows `now`.
        self.day1 = days_out(1)
        # The doctor went unavailable, so the hospital flagged this booking.
        self.booking = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=self.day1, slot='09:00 AM', token='TW-FREE-1',
            status='CONFIRMED', free_reschedule=True)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def move(self, date, slot='10:00 AM'):
        return self.client.patch(
            f'/api/bookings/reschedule/{self.booking.id}/',
            {'date': str(date), 'slot': slot}, format='json')

    def set_window(self, days):
        self.doctor.max_days_ahead = days
        self.doctor.save(update_fields=['max_days_ahead'])

    def assertNotMoved(self):
        """Refused: same date and slot, and the free move is still available."""
        self.booking.refresh_from_db()
        self.assertEqual((self.booking.date, self.booking.slot),
                         (self.day1, '09:00 AM'))
        self.assertTrue(self.booking.free_reschedule)

    # ── too_far ──────────────────────────────────────────────────────────────
    def test_beyond_the_booking_window_is_refused(self):
        self.set_window(2)
        r = self.move(days_out(3))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('can only be booked up to 2 days ahead', r.json()['message'])
        self.assertNotMoved()

    def test_the_last_day_of_the_window_is_allowed(self):
        self.set_window(2)
        r = self.move(days_out(2))
        self.assertEqual(r.status_code, 200, r.content)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.date, days_out(2))
        self.assertFalse(self.booking.free_reschedule)      # the waiver is spent

    def test_no_window_set_means_no_limit(self):
        r = self.move(days_out(5))
        self.assertEqual(r.status_code, 200, r.content)

    def test_a_refused_move_can_be_retried_inside_the_window(self):
        self.set_window(2)
        self.assertEqual(self.move(days_out(3)).status_code, 400)
        self.assertEqual(self.move(days_out(2)).status_code, 200)

    # ── too_soon ─────────────────────────────────────────────────────────────
    def test_a_past_date_is_refused(self):
        r = self.move(days_out(-1))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('starts too soon', r.json()['message'])
        self.assertNotMoved()

    def test_a_slot_inside_the_cutoff_is_refused_and_the_boundary_is_allowed(self):
        # "Now" is 08:00 on the booking's own day: 09:00 is 1h away (inside the
        # 2h default), 10:00 is exactly 2h away (the cutoff is inclusive).
        now = timezone.make_aware(datetime.combine(self.day1, time(8, 0)))
        with mock.patch('tokenwalla.utils.timezone.now', return_value=now):
            r = self.move(self.day1, '09:00 AM')
            self.assertEqual(r.status_code, 400, r.content)
            self.assertIn('starts too soon', r.json()['message'])
            self.assertNotMoved()

            self.assertEqual(self.move(self.day1, '10:00 AM').status_code, 200)

    def test_a_malformed_date_is_a_400_not_a_500(self):
        r = self.move('not-a-date')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertNotMoved()
