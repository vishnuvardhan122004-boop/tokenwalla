"""
The hospital live queue — findings from the first audit of Hdashboard.js
(2026-10-10). Each test is red on the code before its fix.

  HD-2  Unavailable via the Edit Doctor form skipped the patient alert and the
        free reschedule the card toggle sends.
  HD-4  Hold/Resume is a toggle, so a double tap reversed itself; a client
        that sends `action` now gets a 409 instead.
  HD-5  A held patient's QR scan came back "already scanned"; No-show on a
        held patient 400'd.
  HD-6  The Completed column was the 50 newest-CREATED rows, so a visit
        booked days ago and completed today fell out of it.

Every view here fires `_whatsapp_async` on a thread (CLAUDE.md trap 1), so
it's patched for the whole class.
"""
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


@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class QueueAuditTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000006000', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9000006001', fee=200, slots=['09:00 AM'], available=True)
        self.patient = User.objects.create(
            username='pat-queue', mobile='9000006002', role='patient')
        staff = User.objects.create(
            username='staff-queue', mobile='9000006003', role='hospital',
            last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(staff)

    def booking(self, status, date=None, **kw):
        return Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=date or timezone.localdate(), slot='09:00 AM',
            token=f'TW-Q{Booking.objects.count()}', status=status, **kw)

    # ── HD-2 ─────────────────────────────────────────────────────────────────
    @mock.patch('doctors.views._notify_doctor_unavailable')
    def test_the_edit_form_turning_a_doctor_off_alerts_patients(self, notify):
        r = self.client.patch(f'/api/doctors/{self.doctor.id}/',
                              {'name': 'Rao', 'available': 'false'}, format='multipart')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertFalse(self.doctor.available)
        notify.assert_called_once_with(self.doctor.id)

    @mock.patch('doctors.views._notify_doctor_unavailable')
    def test_an_edit_that_leaves_availability_alone_alerts_nobody(self, notify):
        r = self.client.patch(f'/api/doctors/{self.doctor.id}/',
                              {'name': 'Dr Rao'}, format='multipart')
        self.assertEqual(r.status_code, 200, r.content)
        notify.assert_not_called()

    # ── HD-4 ─────────────────────────────────────────────────────────────────
    @mock.patch('bookings.views.push_booking_on_hold')
    def test_a_repeated_hold_is_refused_not_reversed(self, push):
        b = self.booking(Booking.CONFIRMED)
        url = f'/api/bookings/hold/{b.id}/'
        self.assertEqual(self.client.patch(url, {'action': 'hold'}, format='json').status_code, 200)
        second = self.client.patch(url, {'action': 'hold'}, format='json')
        self.assertEqual(second.status_code, 409, second.content)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.ON_HOLD)
        self.assertEqual(push.call_count, 1)

    @mock.patch('bookings.views.push_booking_on_hold')
    def test_a_repeated_resume_does_not_re_hold_with_a_fresh_alert(self, push):
        b = self.booking(Booking.ON_HOLD)
        url = f'/api/bookings/hold/{b.id}/'
        self.assertEqual(self.client.patch(url, {'action': 'resume'}, format='json').status_code, 200)
        self.assertEqual(self.client.patch(url, {'action': 'resume'}, format='json').status_code, 409)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.CONFIRMED)
        push.assert_not_called()

    @mock.patch('bookings.views.push_booking_on_hold')
    def test_an_old_client_with_no_body_still_toggles(self, push):
        b = self.booking(Booking.CONFIRMED)
        url = f'/api/bookings/hold/{b.id}/'
        self.client.patch(url)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.ON_HOLD)
        self.client.patch(url)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.CONFIRMED)

    def test_an_unknown_action_is_a_400(self):
        b = self.booking(Booking.CONFIRMED)
        r = self.client.patch(f'/api/bookings/hold/{b.id}/', {'action': 'skip'}, format='json')
        self.assertEqual(r.status_code, 400)

    # ── HD-5 ─────────────────────────────────────────────────────────────────
    @mock.patch('bookings.views.push_booking_in_progress')
    def test_a_held_patient_scanning_back_in_goes_into_consultation(self, push):
        b = self.booking(Booking.ON_HOLD)
        r = self.client.post(f'/api/bookings/scan/{b.token}/')
        self.assertEqual(r.status_code, 200, r.content)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.IN_PROGRESS)
        self.assertIsNotNone(b.called_at)

    def test_a_pending_booking_is_not_reported_as_already_scanned(self):
        b = self.booking(Booking.PENDING)
        r = self.client.post(f'/api/bookings/scan/{b.token}/')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertNotIn('already scanned', r.json()['message'])
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.PENDING)

    @mock.patch('bookings.views.push_booking_no_show')
    def test_a_held_patient_who_never_returns_can_be_marked_no_show(self, push):
        b = self.booking(Booking.ON_HOLD)
        r = self.client.patch(f'/api/bookings/no-show/{b.id}/')
        self.assertEqual(r.status_code, 200, r.content)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.NO_SHOW)

    # ── HD-6 ─────────────────────────────────────────────────────────────────
    def test_todays_completion_is_in_the_list_even_if_booked_long_ago(self):
        today = timezone.localdate()
        old = self.booking(Booking.COMPLETED, date=today)
        Booking.objects.filter(pk=old.pk).update(created=timezone.now() - timedelta(days=6))
        for i in range(55):   # newer bookings for earlier visit dates
            self.booking(Booking.COMPLETED, date=today - timedelta(days=1 + i % 5))
        r = self.client.get(f'/api/bookings/queue/{self.hospital.id}/')
        self.assertEqual(r.status_code, 200, r.content)
        ids = [row['id'] for row in r.json()['completed']]
        self.assertEqual(len(ids), 50)
        self.assertIn(old.id, ids)
