"""
My Bookings carries `booked_by_shop_name`: the shop that booked (and paid for)
this token, so the customer is told to ask the shop to cancel instead of being
shown a "Refund in 5-7 days" Cancel button the server then refuses
(CancelBookingView, code 'shop_booking'). Additive; null outside My Bookings
and on every booking no shop made, so installed apps see no change.

Run:  python manage.py test bookings.tests_my_bookings_shop
"""
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from shops.models import ShopProfile

User = get_user_model()


class BookedByShopNameTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9100000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9100000003', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(username='p', mobile='9100000001', role='patient')
        self.shop = User.objects.create(username='s', mobile='9100000009', role='shop')
        ShopProfile.objects.create(
            user=self.shop, shop_name='Sri Xerox', owner_name='Ravi',
            address='Near hospital', city='Hindupur', status=ShopProfile.ACTIVE)
        self.client = APIClient()
        self.client.force_authenticate(user=self.patient)

    def book(self, token, shop=None):
        return Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token=token,
            status=Booking.CONFIRMED, amount=20, booked_by_shop=shop)

    def names(self):
        return {r['token']: r['booked_by_shop_name']
                for r in self.client.get('/api/bookings/my/').data}

    def test_a_shop_booking_names_the_shop(self):
        self.book('TW-S', self.shop)
        self.assertEqual(self.names(), {'TW-S': 'Sri Xerox'})

    def test_a_patient_booking_is_null(self):
        self.book('TW-P')
        self.assertEqual(self.names(), {'TW-P': None})

    def test_a_shop_with_no_profile_still_says_a_shop(self):
        bare = User.objects.create(username='s2', mobile='9100000010', role='shop')
        self.book('TW-B', bare)
        self.assertEqual(self.names(), {'TW-B': 'a shop'})

    def test_no_extra_query_per_booking(self):
        def count():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get('/api/bookings/my/')
            return len(ctx.captured_queries)

        self.book('TW-0', self.shop)
        one = count()
        for i in range(1, 4):
            self.book(f'TW-{i}', self.shop)
        self.assertEqual(count(), one)
