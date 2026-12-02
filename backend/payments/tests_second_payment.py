"""ROADMAP 101 gap 1: a second payment for a slot the patient already holds.

Checkout times out, the patient pays again and gets a token, then the bank
approves the FIRST payment late. Verify used to capture any authorized payment
(item 76), so the webhook booked a second token. Now an authorized-only second
payment is not captured (Razorpay returns it by itself) and a captured one is
refunded in full. The clock is pinned (CLAUDE.md trap 3).
"""
from datetime import datetime, time
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from payments.tests_daily_ops import DailyOpsMixin

SIX_AM = timezone.make_aware(datetime.combine(timezone.localdate(), time(6, 0)))


@mock.patch('tokenwalla.utils.timezone.now', return_value=SIX_AM)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class SecondPaymentTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)
        Booking.objects.create(user=self.user, doctor=self.doctor, hospital=self.hospital,
                               date=self.today, slot='09:00 AM', token='TW-FIRST',
                               status=Booking.CONFIRMED, payment_id='pay_first')
        self.gw = mock.Mock()
        self.gw.order.fetch.return_value = {'amount': 22600, 'notes': {
            'plan': 'booking', 'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id),
            'pass': '', 'doctor_fee': '200', 'collection_mode': 'FULL', 'priority_fee': '0'}}
        self.gw.payment.refund.return_value = {'id': 'rfnd_2'}
        self.gw.payment.fetch_multiple_refund.return_value = {'items': []}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _verify(self, status, **who):
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_second', 'status': status, 'amount': 22600}]}
        return self.api.post('/api/payment/verify/', {'order_id': 'order_2', 'booking': {
            'doctorId': self.doctor.id, 'date': str(self.today), 'slot': '09:00 AM', **who}},
            format='json')

    def test_a_late_approved_second_payment_is_not_taken_or_booked(self, _now):
        r = self._verify('authorized')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['held'])
        self.assertIn('not taken', r.json()['message'])
        self.gw.payment.capture.assert_not_called()
        self.gw.payment.refund.assert_not_called()
        self.assertEqual(Booking.objects.count(), 1)

    def test_a_payment_for_someone_else_in_the_same_slot_is_still_taken(self, _now):
        r = self._verify('authorized', bookedForName='Amma', bookedForMobile='9876543210')
        self.assertEqual(r.status_code, 200, r.content)
        self.gw.payment.capture.assert_called_once()
        self.assertEqual(Booking.objects.count(), 2)

    def test_a_second_payment_already_taken_is_refunded_in_full(self, _now):
        r = self._verify('captured')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['refunded'])
        self.gw.payment.refund.assert_called_once()
        self.assertEqual(Booking.objects.count(), 1)
