"""ROADMAP 68: the paid reschedule fee is ₹12 (₹5 still accepted for installed
app builds), a booking can be moved by PAYING at most MAX_PAID_RESCHEDULES
times, and the patient's My Bookings hides tokens older than 90 days.

Dates come from timezone.localdate(), never literals.
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from bookings.models import Booking
from payments.models import MAX_PAID_RESCHEDULES, PaymentClaim, ReschedulePayment
from payments.tests_integration import FUTURE_DATE, WorldMixin


class RescheduleCapBase(WorldMixin):
    def setUp(self):
        self.make_actors()
        self.booking = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-CAP-1',
            status='CONFIRMED')

    def use_paid(self, n):
        for i in range(n):
            ReschedulePayment.objects.create(
                booking=self.booking, order_id=f'o{i}', payment_id=f'pay_used_{i}',
                signature='', amount=12, status='success')


class FeeTests(RescheduleCapBase, TestCase):
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_12_and_5_are_both_accepted(self, mock_create):
        for amount in (12, 5):
            r = self.client.post('/api/payment/create-order/', {'amount': amount}, format='json')
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(mock_create.call_args.kwargs['amount_rupees'], amount)
        self.assertEqual(self.client.post('/api/payment/create-order/', {'amount': 6},
                                          format='json').status_code, 400)

    @mock.patch('payments.views.confirm_order_paid')
    def test_verify_records_whichever_fee_was_paid(self, mock_confirm):
        for i, fee in enumerate((12, 5)):
            mock_confirm.return_value = (True, f'pay_fee_{fee}', Decimal(fee), {'plan': 'reschedule'})
            r = self.client.post('/api/payment/verify/', {
                'order_id': f'o{i}',
                'booking': {'booking_id': self.booking.id, 'date': FUTURE_DATE, 'slot': '10:00 AM'},
            }, format='json')
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(r.json()['booking']['amount'], fee)
            self.assertEqual(ReschedulePayment.objects.get(payment_id=f'pay_fee_{fee}').amount, fee)


class CreateOrderCapTests(RescheduleCapBase, TestCase):
    def _order(self):
        return self.client.post('/api/payment/create-order/', {
            'amount': 12, 'booking_id': self.booking.id,
            'date': FUTURE_DATE, 'slot': '10:00 AM'}, format='json')

    @mock.patch('payments.views.create_order')
    def test_fourth_paid_reschedule_is_refused_before_any_money(self, mock_create):
        self.use_paid(MAX_PAID_RESCHEDULES)
        r = self._order()
        self.assertEqual(r.status_code, 400)
        self.assertIn('paid reschedules', r.json()['message'])
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_third_is_still_allowed(self, mock_create):
        self.use_paid(MAX_PAID_RESCHEDULES - 1)
        self.assertEqual(self._order().status_code, 200)

    @mock.patch('payments.views.create_order')
    def test_the_cap_applies_without_a_date_and_slot(self, mock_create):
        self.use_paid(MAX_PAID_RESCHEDULES)
        r = self.client.post('/api/payment/create-order/',
                             {'amount': 12, 'booking_id': self.booking.id}, format='json')
        self.assertEqual(r.status_code, 400)
        mock_create.assert_not_called()


class VerifyCapTests(RescheduleCapBase, TestCase):
    def _verify(self, ref='pay_fourth', fee=12):
        with mock.patch('payments.views.confirm_order_paid') as m:
            m.return_value = (True, ref, Decimal(fee), {'plan': 'reschedule'})
            return self.client.post('/api/payment/verify/', {
                'order_id': 'order_fourth',
                'booking': {'booking_id': self.booking.id, 'date': FUTURE_DATE, 'slot': '10:00 AM'},
            }, format='json')

    @mock.patch('payments.views.find_existing_refund', return_value='')
    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_cap'})
    def test_fourth_at_verify_refunds_once_and_a_retry_does_not_refund_again(self, mock_refund, _find):
        self.use_paid(MAX_PAID_RESCHEDULES)
        for _ in range(2):   # the second is the retried verify
            r = self._verify()
            self.assertEqual(r.status_code, 409, r.content)
            body = r.json()
            self.assertTrue(body['refunded'])
            self.assertNotIn('retryable', body)
            self.assertIn('refunded', body['message'])
        mock_refund.assert_called_once()
        self.assertEqual(mock_refund.call_args.args[:2], ('pay_fourth', Decimal('12')))
        claim = PaymentClaim.objects.get(payment_id='pay_fourth')
        self.assertEqual((claim.kind, claim.razorpay_refund_id), (PaymentClaim.REFUND, 'rfnd_cap'))
        # Not moved, and no fourth fee row.
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.date, timezone.localdate())
        self.assertEqual(ReschedulePayment.objects.filter(booking=self.booking).count(), MAX_PAID_RESCHEDULES)

    @mock.patch('payments.views.refund_payment', side_effect=RuntimeError('gateway down'))
    def test_a_failed_refund_is_loud_and_leaves_the_claim_to_retry(self, _refund):
        self.use_paid(MAX_PAID_RESCHEDULES)
        r = self._verify()
        self.assertFalse(r.json()['refunded'])
        self.assertEqual(PaymentClaim.objects.get(payment_id='pay_fourth').razorpay_refund_id, '')

    @mock.patch('payments.views.refund_payment')
    def test_third_at_verify_is_not_refunded(self, mock_refund):
        self.use_paid(MAX_PAID_RESCHEDULES - 1)
        self.assertEqual(self._verify().status_code, 200)
        mock_refund.assert_not_called()

    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_5'})
    @mock.patch('payments.views.find_existing_refund', return_value='')
    def test_an_old_app_paying_5_is_refunded_5(self, _find, mock_refund):
        self.use_paid(MAX_PAID_RESCHEDULES)
        self._verify(ref='pay_old_5', fee=5)
        self.assertEqual(mock_refund.call_args.args[:2], ('pay_old_5', Decimal('5')))


class MyBookingsTests(RescheduleCapBase, TestCase):
    def _mine(self):
        r = self.client.get('/api/bookings/my/')
        self.assertEqual(r.status_code, 200, r.content)
        return {b['token']: b for b in r.json()}

    def _booking_dated(self, days_ago, token):
        return Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() - timedelta(days=days_ago), slot='09:00 AM',
            token=token, status='COMPLETED')

    def test_paid_reschedules_left_counts_down(self):
        self.assertEqual(self._mine()['TW-CAP-1']['paid_reschedules_left'], 3)
        self.use_paid(2)
        self.assertEqual(self._mine()['TW-CAP-1']['paid_reschedules_left'], 1)
        ReschedulePayment.objects.create(
            booking=self.booking, order_id='ox', payment_id='pay_x', signature='',
            amount=12, status='success')
        self.assertEqual(self._mine()['TW-CAP-1']['paid_reschedules_left'], 0)

    def test_a_free_reschedule_is_not_counted(self):
        self.booking.free_reschedule = True
        self.booking.save(update_fields=['free_reschedule'])
        r = self.client.patch(f'/api/bookings/reschedule/{self.booking.id}/',
                              {'date': FUTURE_DATE, 'slot': '10:00 AM'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(ReschedulePayment.objects.count(), 0)
        self.assertEqual(self._mine()['TW-CAP-1']['paid_reschedules_left'], 3)

    def test_staff_do_not_get_a_count(self):
        from rest_framework.test import APIClient
        staff = APIClient()
        staff.force_authenticate(self.admin_user())
        r = staff.get('/api/bookings/')
        self.assertEqual(r.status_code, 200, r.content)
        rows = r.json()['results'] if isinstance(r.json(), dict) else r.json()
        self.assertIsNone(rows[0]['paid_reschedules_left'])

    def admin_user(self):
        from users.models import User
        return User.objects.create(username='adm', mobile='8000000001', role='admin', password='x')

    def test_a_token_older_than_90_days_is_hidden_a_newer_one_is_shown(self):
        self._booking_dated(91, 'TW-OLD')
        self._booking_dated(89, 'TW-NEW')
        mine = self._mine()
        self.assertNotIn('TW-OLD', mine)
        self.assertIn('TW-NEW', mine)
        # Hidden, not deleted — and the admin list still has it.
        self.assertTrue(Booking.objects.filter(token='TW-OLD').exists())
