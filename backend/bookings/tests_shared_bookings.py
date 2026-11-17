"""
"Book for someone else": the token also shows on the other person's account.

When a patient books for a family member and types that person's number, the
token appears in that number's My Bookings, read-only (`is_shared`). Only the
payer can cancel or reschedule, so no refund can go to the wrong person.

Run:  python manage.py test bookings.tests_shared_bookings
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class SharedBookingTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9100000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9100000003', fee=200, slots=['09:00 AM'])
        self.payer = User.objects.create(username='ravi', mobile='9100000001', role='patient')
        self.mother = User.objects.create(username='amma', mobile='9876543210', role='patient')
        self.booking = Booking.objects.create(
            user=self.payer, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=2), slot='09:00 AM',
            token='TW-S1', status=Booking.CONFIRMED, amount=200,
            booked_for_name='Amma', booked_for_mobile='9876543210')

    def my(self, user):
        c = APIClient()
        c.force_authenticate(user=user)
        return c, c.get('/api/bookings/my/?shared=1').data

    def test_the_other_person_sees_it_read_only(self):
        _, rows = self.my(self.mother)
        self.assertEqual([r['token'] for r in rows], ['TW-S1'])
        self.assertTrue(rows[0]['is_shared'])
        self.assertIsNone(rows[0]['paid_reschedules_left'])

    def test_installed_apps_without_the_param_see_no_change(self):
        c = APIClient()
        c.force_authenticate(user=self.mother)
        self.assertEqual(c.get('/api/bookings/my/').data, [])

    def test_the_payer_still_owns_it(self):
        _, rows = self.my(self.payer)
        self.assertEqual([r['token'] for r in rows], ['TW-S1'])
        self.assertFalse(rows[0]['is_shared'])

    def test_a_number_saved_with_plus91_still_matches(self):
        Booking.objects.filter(pk=self.booking.pk).update(booked_for_mobile='+919876543210')
        _, rows = self.my(self.mother)
        self.assertEqual(len(rows), 1)

    def test_an_account_with_no_mobile_sees_nothing_of_others(self):
        blank = User.objects.create(username='g', mobile='', role='patient')
        _, rows = self.my(blank)
        self.assertEqual(rows, [])

    def test_a_stranger_sees_nothing(self):
        other = User.objects.create(username='x', mobile='9000000009', role='patient')
        _, rows = self.my(other)
        self.assertEqual(rows, [])

    def test_the_other_person_cannot_cancel_or_reschedule(self):
        c, _ = self.my(self.mother)
        with mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None):
            self.assertEqual(c.patch(f'/api/bookings/cancel/{self.booking.id}/').status_code, 404)
            res = c.patch(f'/api/bookings/reschedule/{self.booking.id}/',
                          {'date': str(timezone.localdate() + timedelta(days=3)),
                           'slot': '09:00 AM'}, format='json')
        self.assertEqual(res.status_code, 404)
        self.assertEqual(c.get(f'/api/payment/receipt/{self.booking.id}/').status_code, 403)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.CONFIRMED)


@override_settings(PASS_ENABLED=True)
class BookedForMobileIsCleanedTests(TestCase):
    """A '+91 98765 43210' typed at booking is stored as '9876543210'."""

    def setUp(self):
        from payments.models import AppointmentPass
        self.user = User.objects.create(username='p', mobile='9900000001', role='patient')
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9900000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9900000003', fee=200, slots=['09:00 AM'], max_per_slot=5)
        AppointmentPass.objects.create(
            user=self.user, price=Decimal('35.00'), total_bookings=2,
            used_bookings=0, expires_at=AppointmentPass.default_expiry())
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    def test_the_number_is_stored_as_ten_digits(self):
        res = self.client.post('/api/payment/pass/redeem/', {'booking': {
            'doctorId': self.doctor.id, 'slot': '09:00 AM',
            'date': str(timezone.localdate() + timedelta(days=3)),
            'bookedForName': 'Amma', 'bookedForMobile': '+91 98765 43210'}}, format='json')
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(Booking.objects.get().booked_for_mobile, '9876543210')
