"""confirm_order_paid captures an AUTHORIZED payment instead of refusing it.

Checkout reports success at authorization (the patient is already debited);
a verify that lands before capture used to answer "Payment not completed" for
good — money taken, no token.
"""
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase

from payments import razorpay_utils


def _client(*statuses, capture_error=None, fetched_status=None):
    c = mock.Mock()
    c.order.fetch.return_value = {'amount': 2537, 'notes': {'plan': 'booking'}}
    c.order.payments.return_value = {'items': [
        {'id': f'pay_{i}', 'status': s, 'amount': 2537} for i, s in enumerate(statuses)]}
    if capture_error:
        c.payment.capture.side_effect = capture_error
    c.payment.fetch.return_value = {'status': fetched_status}
    return c


class ConfirmOrderPaidCaptureTests(SimpleTestCase):

    def _confirm(self, client):
        with mock.patch.object(razorpay_utils, 'get_client', return_value=client):
            return razorpay_utils.confirm_order_paid('order_1')

    def test_captured_payment_is_used_without_capturing_again(self):
        c = _client('failed', 'captured')
        paid, ref, amount, tags = self._confirm(c)
        self.assertEqual((paid, ref, amount), (True, 'pay_1', Decimal('25.37')))
        self.assertEqual(tags, {'plan': 'booking'})
        c.payment.capture.assert_not_called()

    def test_authorized_payment_is_captured_and_counts_as_paid(self):
        c = _client('authorized')
        paid, ref, _, _ = self._confirm(c)
        self.assertEqual((paid, ref), (True, 'pay_0'))
        c.payment.capture.assert_called_once_with('pay_0', 2537, {'currency': 'INR'})

    def test_capture_losing_the_race_to_auto_capture_still_counts(self):
        c = _client('authorized', capture_error=Exception('already captured'),
                    fetched_status='captured')
        self.assertEqual(self._confirm(c)[:2], (True, 'pay_0'))

    def test_capture_failure_raises_so_verify_answers_502(self):
        c = _client('authorized', capture_error=Exception('gateway down'),
                    fetched_status='authorized')
        with self.assertRaises(Exception):
            self._confirm(c)

    def test_only_one_payment_is_captured_when_one_already_was(self):
        c = _client('authorized', 'captured')
        self.assertEqual(self._confirm(c)[:2], (True, 'pay_1'))
        c.payment.capture.assert_not_called()

    def test_no_authorized_or_captured_payment_is_not_paid(self):
        c = _client('failed', 'created')
        self.assertEqual(self._confirm(c)[:2], (False, ''))
        c.payment.capture.assert_not_called()
