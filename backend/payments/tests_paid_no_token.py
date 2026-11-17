"""Admin "paid, no token" list (ROADMAP 76b): Razorpay took the money, we have
no booking, reschedule or refund for that payment."""
import time
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from bookings.models import Booking
from payments.models import Payment, PaymentClaim
from payments.tests_daily_ops import DailyOpsMixin

URL = '/api/payment/paid-no-token/'
HOUR = 3600


def _pay(pid, status='captured', age=HOUR, amount=25537, refunded=0, order=None):
    return {'id': pid, 'order_id': order or f'order_{pid}', 'status': status,
            'amount': amount, 'amount_refunded': refunded,
            'created_at': int(time.time()) - age, 'contact': '+919999900000'}


class PaidNoTokenTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)
        self.client_mock = mock.Mock()
        self.client_mock.order.fetch.return_value = {'notes': {
            'plan': 'booking', 'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id)}}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.client_mock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _get(self, *payments):
        self.client_mock.payment.all.return_value = {'items': list(payments)}
        return self.api.get(URL)

    def test_patients_and_hospitals_cannot_see_it(self):
        self.api.force_authenticate(user=self.user)
        self.assertEqual(self._get().status_code, 403)

    def test_a_paid_order_with_no_booking_is_listed_with_who_and_what(self):
        res = self._get(_pay('pay_lost'))
        self.assertEqual(res.status_code, 200)
        [row] = res.data['payments']
        self.assertEqual(row['payment_id'], 'pay_lost')
        self.assertEqual(row['amount'], '255.37')
        self.assertEqual(row['patient_mobile'], '9000000001')
        self.assertEqual((row['provider'], row['hospital']), ('Rao', 'Apollo'))
        self.assertTrue(row['needs_action'])
        self.assertIn('Refund it', row['state'])

    def test_payments_we_booked_or_refunded_are_left_out(self):
        self.add_booking()   # pay_1 is booked
        PaymentClaim.objects.create(payment_id='pay_refunded', kind=PaymentClaim.REFUND)
        res = self._get(_pay('pay_1'), _pay('pay_refunded'), _pay('pay_lost'))
        self.assertEqual([r['payment_id'] for r in res.data['payments']], ['pay_lost'])

    def test_failed_and_just_paid_payments_are_left_out(self):
        res = self._get(_pay('pay_failed', status='failed'), _pay('pay_new', age=60))
        self.assertEqual(res.data['count'], 0)

    def test_authorized_and_refunded_payments_need_no_action(self):
        res = self._get(_pay('pay_auth', status='authorized'),
                        _pay('pay_back', refunded=25537))
        rows = {r['payment_id']: r for r in res.data['payments']}
        self.assertFalse(rows['pay_auth']['needs_action'])
        self.assertIn('on its own', rows['pay_auth']['state'])
        self.assertFalse(rows['pay_back']['needs_action'])
        self.assertEqual(rows['pay_back']['state'], 'Refunded.')

    def test_a_gateway_error_is_a_plain_502(self):
        self.client_mock.payment.all.side_effect = Exception('down')
        res = self.api.get(URL)
        self.assertEqual(res.status_code, 502)
        self.assertEqual(res.data['message'], 'Could not reach Razorpay. Try again.')

    def test_it_never_writes_anything(self):
        before = (Booking.objects.count(), Payment.objects.count(), PaymentClaim.objects.count())
        self._get(_pay('pay_lost'))
        self.assertEqual(before, (Booking.objects.count(), Payment.objects.count(),
                                  PaymentClaim.objects.count()))
        self.client_mock.payment.refund.assert_not_called()
        self.client_mock.payment.capture.assert_not_called()
