"""
ROADMAP 64a: one captured payment gets exactly one outcome, a booking or a
refund, never both.

Two /verify/ calls for the same order — one with a slot that fails, one with a
slot that works — both passed the payment_id duplicate check before either
committed. The good one booked; the bad one's _refund_unfulfillable_booking
refunded the FULL amount without asking whether a booking existed, and only
logged it, so run_daily_payouts still paid the doctor for the visit. Both
outcomes now claim the payment in PaymentClaim (unique payment_id) first.

SQLite can't hold a row lock across "concurrent" requests, so the race is
modelled by running the second request inside the first one's Razorpay call —
the interleaving the probe that found this used. The Postgres row-lock half
(two refund attempts queueing on the claim row) is code review, per CLAUDE.md
trap 4.

Run:  python manage.py test payments.tests_verify_claim
"""
from unittest import mock

from django.test import TestCase

from bookings.models import Booking
from payments.fees import compute_fee_breakdown
from payments.models import PaymentClaim
from payments.tests_integration import FUTURE_DATE, WorldMixin

GOOD_SLOT = '09:00 AM'
BAD_SLOT = '11:59 PM'      # not one of the doctor's slots → SlotUnavailable(invalid_slot)


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class VerifyClaimTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)
        self.amount = compute_fee_breakdown(200, 'FULL')['final_amount']   # 226.00
        self.tags = {
            'plan': 'booking', 'doctor_fee': '200', 'collection_mode': 'FULL',
            'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id),
        }

    def _verify(self, slot):
        return self.client.post('/api/payment/verify/', {
            'order_id': 'order_claim',
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': slot},
        }, format='json')

    def _paid(self, mock_confirm):
        mock_confirm.return_value = (True, 'pay_claim', self.amount, self.tags)

    @mock.patch('payments.views.find_existing_refund')
    @mock.patch('payments.views.confirm_order_paid')
    def test_race_refund_first_never_books(self, mock_confirm, mock_find):
        self._paid(mock_confirm)
        # Razorpay holds no refund until A's call reaches it; from then on a
        # lookup finds A's refund — i.e. B runs after the gateway processed A
        # but before A's response came back.
        mock_find.return_value = ''
        inner = {}

        def gateway(payment_id, amount, refund_id, note=None):
            if 'response' not in inner:
                mock_find.return_value = 'rfnd_x'
                inner['response'] = self._verify(GOOD_SLOT)   # the concurrent good-slot verify
            return {'id': 'rfnd_x'}

        with mock.patch('payments.views.refund_payment', side_effect=gateway) as mock_refund:
            outer = self._verify(BAD_SLOT)

        self.assertTrue(outer.json()['refunded'])
        b = inner['response']
        self.assertIn(b.status_code, (400, 409), b.content)
        self.assertTrue(b.json().get('refunded'), b.content)
        self.assertEqual(mock_refund.call_count, 1)
        self.assertFalse(Booking.objects.filter(payment_id='pay_claim').exists())
        claim = PaymentClaim.objects.get(payment_id='pay_claim')
        self.assertEqual(claim.kind, PaymentClaim.REFUND)
        self.assertEqual(claim.razorpay_refund_id, 'rfnd_x')

    @mock.patch('payments.views.refund_payment')
    @mock.patch('payments.views.confirm_order_paid')
    def test_race_booking_first_never_refunds(self, mock_confirm, mock_refund):
        from bookings.capacity import SlotUnavailable
        from payments.views import _refund_unfulfillable_booking

        self._paid(mock_confirm)
        self.assertEqual(self._verify(GOOD_SLOT).status_code, 200)
        self.assertEqual(PaymentClaim.objects.get(payment_id='pay_claim').kind,
                         PaymentClaim.BOOKING)

        # The losing bad-slot request reaches the refund path after the booking
        # committed (its duplicate check ran before that).
        r = _refund_unfulfillable_booking(
            payment_id='pay_claim', order_id='order_claim', amount_inr=225,
            breakdown=compute_fee_breakdown(200, 'FULL'),
            reason=SlotUnavailable('Invalid slot for this doctor.', reason='invalid_slot'),
            user_id=self.user.id,
        )
        mock_refund.assert_not_called()
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['success'])
        self.assertEqual(r.data['booking']['paymentId'], 'pay_claim')

    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_once'})
    @mock.patch('payments.views.confirm_order_paid')
    def test_retried_bad_slot_refunds_once(self, mock_confirm, mock_refund):
        self._paid(mock_confirm)
        first = self._verify(BAD_SLOT)
        second = self._verify(BAD_SLOT)

        self.assertEqual(mock_refund.call_count, 1)
        self.assertEqual(first.status_code, second.status_code)
        self.assertTrue(first.json()['refunded'])
        self.assertTrue(second.json()['refunded'])
        self.assertFalse(Booking.objects.filter(payment_id='pay_claim').exists())

    @mock.patch('payments.views.find_existing_refund', return_value='')
    @mock.patch('payments.views.confirm_order_paid')
    def test_a_failed_refund_is_retried(self, mock_confirm, mock_find):
        self._paid(mock_confirm)
        with mock.patch('payments.views.refund_payment',
                        side_effect=[RuntimeError('gateway timeout'), {'id': 'rfnd_retry'}]) as mock_refund:
            first = self._verify(BAD_SLOT)
            self.assertFalse(first.json()['refunded'])
            claim = PaymentClaim.objects.get(payment_id='pay_claim')
            self.assertEqual((claim.kind, claim.razorpay_refund_id), (PaymentClaim.REFUND, ''))

            second = self._verify(BAD_SLOT)

        self.assertEqual(mock_refund.call_count, 2)
        self.assertTrue(second.json()['refunded'])
        claim.refresh_from_db()
        self.assertEqual(claim.razorpay_refund_id, 'rfnd_retry')
        # A retry asks the gateway what it already holds before refunding again.
        mock_find.assert_called_once_with('pay_claim')

    @mock.patch('payments.views.find_existing_refund', return_value='rfnd_landed')
    @mock.patch('payments.views.confirm_order_paid')
    def test_a_retry_adopts_a_refund_the_gateway_already_holds(self, mock_confirm, mock_find):
        # The first call timed out on our side but reached Razorpay.
        self._paid(mock_confirm)
        with mock.patch('payments.views.refund_payment',
                        side_effect=RuntimeError('read timeout')) as mock_refund:
            self._verify(BAD_SLOT)
            second = self._verify(BAD_SLOT)

        self.assertEqual(mock_refund.call_count, 1)        # never a second refund
        self.assertTrue(second.json()['refunded'])
        self.assertEqual(PaymentClaim.objects.get(payment_id='pay_claim').razorpay_refund_id,
                         'rfnd_landed')

    @mock.patch('payments.views.confirm_order_paid')
    def test_a_normal_booking_writes_one_booking_claim(self, mock_confirm):
        self._paid(mock_confirm)
        self.assertEqual(self._verify(GOOD_SLOT).status_code, 200)
        self.assertEqual(self._verify(GOOD_SLOT).status_code, 200)   # idempotent retry
        claims = PaymentClaim.objects.filter(payment_id='pay_claim')
        self.assertEqual([c.kind for c in claims], [PaymentClaim.BOOKING])
        self.assertEqual(claims[0].amount, self.amount)
