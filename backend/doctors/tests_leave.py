"""ROADMAP 61: a doctor on leave for one day. The leave endpoint (permissions,
date bounds, idempotence, delete), the day being closed to every booking path
through bookings.capacity, and only that day's bookings being flagged.

Dates come from timezone.localdate(), never literals. The notification thread
is patched (CLAUDE.md trap 1); the dispatch itself is asserted on the mock.
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.capacity import SlotUnavailable, check_slot_available, check_slot_timing
from bookings.models import Booking
from doctors.models import Doctor, DoctorLeave
from hospitals.models import Hospital

User = get_user_model()
NOTIFY = 'doctors.views._notify_doctor_unavailable'


def days_out(n):
    return timezone.localdate() + timedelta(days=n)


class LeaveBase(TestCase):
    def setUp(self):
        # ~25 API calls share the 300/min user throttle with every later test;
        # leave the cache clean so they are not the ones that get a 429.
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000006101', password='x')
        self.other_hospital = Hospital.objects.create(
            name='Rainbow', city='Hyd', mobile='9000006102', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000006103', fee=200, slots=['09:00 AM', '10:00 AM'])
        self.staff = User.objects.create(
            username='9000006101', mobile='9000006101', role='hospital',
            last_name=str(self.hospital.id))
        self.other_staff = User.objects.create(
            username='9000006102', mobile='9000006102', role='hospital',
            last_name=str(self.other_hospital.id))
        self.admin = User.objects.create(
            username='admin61', mobile='9000006100', role='admin')
        self.patient = User.objects.create(
            username='pat61', mobile='9000006104', role='patient')
        self.url = f'/api/doctors/{self.doctor.id}/leave/'

    def book(self, day, status='CONFIRMED', token='TW-L-1'):
        return Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=day, slot='09:00 AM', token=token, status=status)


class LeaveEndpointTests(LeaveBase):
    def post(self, day, **extra):
        return self.client.post(self.url, {'date': str(day), **extra}, format='json')

    @mock.patch(NOTIFY)
    def test_owner_creates_leave_and_only_that_day_is_notified(self, notify):
        self.client.force_authenticate(self.staff)
        self.book(days_out(3), token='TW-L-1')
        self.book(days_out(3), status='CANCELLED', token='TW-L-2')
        self.book(days_out(4), token='TW-L-3')
        r = self.post(days_out(3), reason='Out of station')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json(), {'date': str(days_out(3)),
                                    'reason': 'Out of station', 'affected': 1})
        notify.assert_called_once_with(self.doctor.id, days_out(3), 'Out of station')
        self.assertTrue(DoctorLeave.objects.filter(doctor=self.doctor, date=days_out(3)).exists())

    @mock.patch(NOTIFY)
    def test_posting_the_same_day_twice_does_not_renotify(self, notify):
        self.client.force_authenticate(self.staff)
        self.book(days_out(2))
        self.post(days_out(2), reason='first')
        r = self.post(days_out(2), reason='second')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['reason'], 'first')
        self.assertEqual(notify.call_count, 1)
        self.assertEqual(DoctorLeave.objects.count(), 1)

    @mock.patch(NOTIFY)
    def test_no_bookings_means_no_dispatch(self, notify):
        self.client.force_authenticate(self.staff)
        r = self.post(days_out(2))
        self.assertEqual(r.json()['affected'], 0)
        notify.assert_not_called()

    @mock.patch(NOTIFY)
    def test_today_is_allowed_a_past_date_is_not(self, notify):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.post(days_out(0)).status_code, 200)
        r = self.post(days_out(-1))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(DoctorLeave.objects.filter(date=days_out(-1)).exists())

    @mock.patch(NOTIFY)
    def test_beyond_max_days_ahead_is_refused(self, notify):
        self.doctor.max_days_ahead = 2
        self.doctor.save(update_fields=['max_days_ahead'])
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.post(days_out(2)).status_code, 200)
        r = self.post(days_out(3))
        self.assertEqual(r.status_code, 400, r.content)

    @mock.patch(NOTIFY)
    def test_reason_over_120_characters_is_refused(self, notify):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.post(days_out(2), reason='x' * 121).status_code, 400)
        self.assertEqual(self.post(days_out(2), reason='x' * 120).status_code, 200)

    @mock.patch(NOTIFY)
    def test_bad_or_missing_date_is_a_400(self, notify):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(self.url, {}, format='json').status_code, 400)
        self.assertEqual(self.client.post(self.url, {'date': 'soon'}, format='json').status_code, 400)

    @mock.patch(NOTIFY)
    def test_admin_allowed_other_hospital_patient_anonymous_refused(self, notify):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.post(days_out(2)).status_code, 200)
        for user in (self.other_staff, self.patient):
            DoctorLeave.objects.all().delete()
            self.client.force_authenticate(user)
            self.assertEqual(self.post(days_out(2)).status_code, 403)
            self.assertFalse(DoctorLeave.objects.exists())
        self.client.force_authenticate(None)
        self.assertIn(self.post(days_out(2)).status_code, (401, 403))

    @mock.patch(NOTIFY)
    def test_delete_reopens_the_day_but_keeps_the_flag(self, notify):
        self.client.force_authenticate(self.staff)
        b = self.book(days_out(2))
        self.post(days_out(2))
        Booking.objects.filter(pk=b.pk).update(free_reschedule=True)
        r = self.client.delete(f'{self.url}?date={days_out(2)}')
        self.assertEqual(r.status_code, 204, r.content)
        self.assertFalse(DoctorLeave.objects.exists())
        b.refresh_from_db()
        self.assertTrue(b.free_reschedule)
        # Reopening again is harmless.
        self.assertEqual(self.client.delete(f'{self.url}?date={days_out(2)}').status_code, 204)

    @mock.patch(NOTIFY)
    def test_delete_by_another_hospital_is_refused(self, notify):
        DoctorLeave.objects.create(doctor=self.doctor, date=days_out(2))
        self.client.force_authenticate(self.other_staff)
        r = self.client.delete(f'{self.url}?date={days_out(2)}')
        self.assertEqual(r.status_code, 403)
        self.assertTrue(DoctorLeave.objects.exists())


class LeaveDayIsClosedTests(LeaveBase):
    def setUp(self):
        super().setUp()
        self.day = days_out(3)
        DoctorLeave.objects.create(doctor=self.doctor, date=self.day, reason='Conference')

    def test_new_booking_check_refuses_the_leave_day(self):
        with self.assertRaises(SlotUnavailable) as cm:
            check_slot_available(self.doctor, str(self.day), '09:00 AM')
        self.assertEqual(cm.exception.reason, 'on_leave')

    def test_date_object_and_string_both_match(self):
        for val in (self.day, str(self.day)):
            with self.assertRaises(SlotUnavailable):
                check_slot_timing(self.doctor, val, '09:00 AM')

    def test_other_days_are_unaffected(self):
        check_slot_timing(self.doctor, str(days_out(4)), '09:00 AM')

    def test_another_doctor_is_unaffected(self):
        other = Doctor.objects.create(
            hospital=self.hospital, name='Dr Sen', specialization='GP',
            mobile='9000006105', fee=200, slots=['09:00 AM'])
        check_slot_timing(other, str(self.day), '09:00 AM')

    def test_free_reschedule_into_a_leave_day_is_refused_and_keeps_the_waiver(self):
        b = self.book(days_out(1))
        Booking.objects.filter(pk=b.pk).update(free_reschedule=True)
        self.client.force_authenticate(self.patient)
        r = self.client.patch(f'/api/bookings/reschedule/{b.id}/',
                              {'date': str(self.day), 'slot': '10:00 AM'}, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        b.refresh_from_db()
        self.assertEqual(b.date, days_out(1))
        self.assertTrue(b.free_reschedule)

    def test_slot_availability_reports_the_leave(self):
        r = self.client.get(f'/api/doctors/{self.doctor.id}/slot-availability/?date={self.day}')
        self.assertEqual(r.status_code, 200)
        for info in r.json().values():
            self.assertTrue(info['on_leave'])
            self.assertTrue(info['full'])
            self.assertEqual(info['leave_reason'], 'Conference')
        r = self.client.get(f'/api/doctors/{self.doctor.id}/slot-availability/?date={days_out(4)}')
        self.assertFalse(r.json()['09:00 AM']['on_leave'])

    def test_doctor_serializer_lists_upcoming_leave_only(self):
        DoctorLeave.objects.create(doctor=self.doctor, date=days_out(-2), reason='old')
        r = self.client.get(f'/api/doctors/{self.doctor.id}/')
        self.assertEqual(r.json()['leave_dates'], [{'date': str(self.day), 'reason': 'Conference'}])

    def test_booking_serializer_carries_the_reason(self):
        from bookings.serializers import BookingSerializer
        b = self.book(self.day)
        Booking.objects.filter(pk=b.pk).update(free_reschedule=True)
        b.refresh_from_db()
        self.assertEqual(BookingSerializer(b).data['leave_reason'], 'Conference')
        other = self.book(days_out(5), token='TW-L-9')
        self.assertEqual(BookingSerializer(other).data['leave_reason'], '')
