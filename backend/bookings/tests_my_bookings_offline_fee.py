"""
My Bookings carries `offline_doctor_fee`: what is still to pay at the clinic.

The app's My QR told every patient "the consultation fee is to be paid
separately at the hospital", even one who paid it in full online. "0.00" now
lets it hide that note. Additive; null outside My Bookings and when the booking
has no Payment row (a walk-in), so the app keeps its old behaviour there.

Run:  python manage.py test bookings.tests_my_bookings_offline_fee
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.models import Payment

User = get_user_model()


class OfflineDoctorFeeTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9100000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9100000003', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(username='p', mobile='9100000001', role='patient')
        self.client = APIClient()
        self.client.force_authenticate(user=self.patient)

    def book(self, token, offline=None):
        b = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token=token,
            status=Booking.CONFIRMED, amount=200)
        if offline is not None:
            Payment.objects.create(booking=b, order_id=f'o_{token}', payment_id=f'p_{token}',
                                   amount=200, status=Payment.PAID,
                                   offline_doctor_fee=Decimal(offline))
        return b

    def fees(self):
        return {r['token']: r['offline_doctor_fee']
                for r in self.client.get('/api/bookings/my/').data}

    def test_full_fee_paid_online_is_zero(self):
        self.book('TW-F', '0')
        self.assertEqual(self.fees(), {'TW-F': '0.00'})

    def test_service_only_shows_what_is_due_at_the_clinic(self):
        self.book('TW-S', '200')
        self.assertEqual(self.fees(), {'TW-S': '200.00'})

    def test_no_payment_row_is_null(self):
        self.book('TW-W')
        self.assertEqual(self.fees(), {'TW-W': None})

    def test_no_extra_query_per_booking(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        def count():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get('/api/bookings/my/')
            return len(ctx.captured_queries)

        self.book('TW-0', '200')
        one = count()
        for i in range(1, 4):
            self.book(f'TW-{i}', '0')
        self.assertEqual(count(), one)
