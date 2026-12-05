"""Refunds Razorpay refused but patients were promised: Daily Ops flags them,
the admin lists them and marks them made, and nothing here moves money."""
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from bookings.capacity import SlotUnavailable
from payments.daily_ops import _attention
from payments.models import PaymentClaim
from payments.tests_daily_ops import DailyOpsMixin

LIST = '/api/payment/refunds-owed/'
DONE = '/api/payment/refunds-owed/done/'
FIND = 'payments.views.find_existing_refund'
REFUND = 'payments.views.refund_payment'


class RefundsOwedTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)
        self.owed = self.claim('pay_owed', '12.00')

    def claim(self, pid, amount, kind=PaymentClaim.REFUND, refund_id=''):
        return PaymentClaim.objects.create(
            payment_id=pid, order_id=f'order_{pid}', kind=kind, user=self.user,
            amount=Decimal(amount), reason='full', razorpay_refund_id=refund_id)

    def refunds_item(self):
        return next((i for i in _attention(self.today, []) if i['code'] == 'refunds_owed'), None)

    def test_daily_ops_counts_only_unrefunded_refund_claims_with_money(self):
        self.claim('pay_b', '66.00')
        self.claim('pay_booked', '50.00', kind=PaymentClaim.BOOKING)
        self.claim('pay_done', '40.00', refund_id='rfnd_1')
        self.claim('pay_zero', '0.00')
        item = self.refunds_item()
        self.assertEqual(item['count'], 2)
        self.assertEqual(item['severity'], 'high')
        self.assertIn('78.00', item['message'])

    def test_daily_ops_is_quiet_when_nothing_is_owed(self):
        PaymentClaim.objects.all().delete()
        self.assertIsNone(self.refunds_item())

    def test_list_shows_who_and_why_for_admin_only(self):
        [row] = self.api.get(LIST).data['refunds']
        self.assertEqual((row['payment_id'], row['amount'], row['reason']), ('pay_owed', '12.00', 'full'))
        self.assertEqual(row['patient_mobile'], '9000000001')
        self.assertTrue(row['why'])
        self.api.force_authenticate(user=self.user)
        self.assertEqual(self.api.get(LIST).status_code, 403)
        self.assertEqual(self.api.post(DONE, {'payment_id': 'pay_owed'}).status_code, 403)

    def test_done_adopts_razorpays_refund_id(self):
        with mock.patch(FIND, return_value='rfnd_9'), mock.patch(REFUND) as refund:
            res = self.api.post(DONE, {'payment_id': 'pay_owed'})
        self.assertEqual(res.status_code, 200)
        self.owed.refresh_from_db()
        self.assertEqual(self.owed.razorpay_refund_id, 'rfnd_9')
        refund.assert_not_called()

    def test_done_stores_the_note_when_razorpay_holds_nothing(self):
        with mock.patch(FIND, return_value=''), mock.patch(REFUND) as refund:
            res = self.api.post(DONE, {'payment_id': 'pay_owed', 'note': ' UTR123 '})
        self.assertEqual(res.status_code, 200)
        self.owed.refresh_from_db()
        self.assertEqual(self.owed.razorpay_refund_id, 'manual:UTR123')
        refund.assert_not_called()

    def test_blank_note_with_no_refund_found_is_refused(self):
        with mock.patch(FIND, return_value=''):
            res = self.api.post(DONE, {'payment_id': 'pay_owed', 'note': '  '})
        self.assertEqual(res.status_code, 400)
        self.owed.refresh_from_db()
        self.assertEqual(self.owed.razorpay_refund_id, '')

    def test_gateway_error_with_a_note_still_records_it(self):
        with mock.patch(FIND, side_effect=Exception('down')), mock.patch(REFUND) as refund:
            self.assertEqual(self.api.post(DONE, {'payment_id': 'pay_owed'}).status_code, 400)
            res = self.api.post(DONE, {'payment_id': 'pay_owed', 'note': 'UTR9'})
        self.assertEqual(res.status_code, 200)
        self.owed.refresh_from_db()
        self.assertEqual(self.owed.razorpay_refund_id, 'manual:UTR9')
        refund.assert_not_called()

    def test_second_call_changes_nothing(self):
        with mock.patch(FIND, return_value=''):
            self.api.post(DONE, {'payment_id': 'pay_owed', 'note': 'first'})
            res = self.api.post(DONE, {'payment_id': 'pay_owed', 'note': 'second'})
        self.assertTrue(res.data['already'])
        self.owed.refresh_from_db()
        self.assertEqual(self.owed.razorpay_refund_id, 'manual:first')

    def test_booking_claim_or_unknown_id_is_404(self):
        self.claim('pay_booked', '50.00', kind=PaymentClaim.BOOKING)
        for pid in ('pay_booked', 'pay_nope'):
            self.assertEqual(self.api.post(DONE, {'payment_id': pid, 'note': 'x'}).status_code, 404)

    def test_done_row_leaves_the_list_and_daily_ops(self):
        with mock.patch(FIND, return_value='rfnd_9'):
            self.api.post(DONE, {'payment_id': 'pay_owed'})
        self.assertEqual(self.api.get(LIST).data['count'], 0)
        self.assertIsNone(self.refunds_item())

    @mock.patch('payments.views._notify_payment_refunded', lambda *a, **k: None)
    def test_a_retry_after_a_manual_mark_refunds_nothing_twice(self):
        from payments.views import _refund_unfulfillable_booking
        with mock.patch(FIND, return_value=''):
            self.api.post(DONE, {'payment_id': 'pay_owed', 'note': 'UTR1'})
        with mock.patch(REFUND) as refund, mock.patch(FIND) as find:
            res = _refund_unfulfillable_booking(
                payment_id='pay_owed', order_id='order_pay_owed', amount_inr=Decimal('12'),
                breakdown=None, reason=SlotUnavailable('Slot full.', reason='full'),
                user_id=self.user.id)
        self.assertTrue(res.data.get('refunded'))
        refund.assert_not_called()
        find.assert_not_called()
