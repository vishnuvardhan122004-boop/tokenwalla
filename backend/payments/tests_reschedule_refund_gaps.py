"""A paid reschedule fee is never kept for nothing (ROADMAP 99).

A. The booking stopped being Confirmed while the patient was paying the ₹12
   (the desk completed it, or it was cancelled): verify kept the fee with no
   refund and no retry. Now it is refunded, once.
B. A slot that closed while the patient was paying is judged at the moment Pay
   was tapped, as new bookings are since ROADMAP 98.

Dates from timezone.localdate(), the clock pinned (CLAUDE.md traps 2 and 3).
"""
from datetime import datetime, time
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from bookings.models import Booking
from payments.models import PaymentClaim, ReschedulePayment
from payments.tests_integration import FUTURE_DATE
from payments.tests_reschedule_cap import RescheduleCapBase


def _at(hh, mm):
    return timezone.make_aware(datetime.combine(timezone.localdate(), time(hh, mm)))


@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class RescheduleRefundGapTests(RescheduleCapBase, TestCase):

    def _verify(self, date, slot, *, opened=None, now=None):
        tags = {'plan': 'reschedule'}
        if opened is not None:
            tags['_created_at'] = int(opened.timestamp())
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, 'pay_move', Decimal(12), tags)), \
             mock.patch('tokenwalla.utils.timezone.now', return_value=now or _at(6, 0)):
            return self.client.post('/api/payment/verify/', {
                'order_id': 'order_move',
                'booking': {'booking_id': self.booking.id, 'date': date, 'slot': slot},
            }, format='json')

    def _status(self, status):
        Booking.objects.filter(pk=self.booking.pk).update(status=status)

    # ── A ──────────────────────────────────────────────────────────────────
    @mock.patch('payments.views.find_existing_refund', return_value='')
    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_move'})
    def test_a_booking_completed_while_paying_refunds_the_fee_once(self, mock_refund, _find):
        self._status(Booking.COMPLETED)
        for _ in range(2):   # the second is a retried verify
            r = self._verify(FUTURE_DATE, '10:00 AM')
            self.assertEqual(r.status_code, 400, r.content)
            self.assertTrue(r.json()['refunded'])
        mock_refund.assert_called_once()
        self.assertEqual(mock_refund.call_args.args[:2], ('pay_move', Decimal('12')))
        self.assertEqual(PaymentClaim.objects.get(payment_id='pay_move').kind, PaymentClaim.REFUND)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.date, timezone.localdate())
        self.assertFalse(ReschedulePayment.objects.exists())

    @mock.patch('payments.views.find_existing_refund', return_value='')
    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_move'})
    def test_a_cancelled_booking_is_refunded_too(self, mock_refund, _find):
        self._status(Booking.CANCELLED)
        r = self._verify(FUTURE_DATE, '10:00 AM')
        self.assertTrue(r.json()['refunded'])
        mock_refund.assert_called_once()

    # ── B ──────────────────────────────────────────────────────────────────
    def test_a_slot_that_closed_after_pay_was_tapped_is_still_moved_to(self):
        # 10:00 AM closes at 08:00 (2h cutoff). Pay tapped 07:58, paid 08:01.
        r = self._verify(str(timezone.localdate()), '10:00 AM', opened=_at(7, 58), now=_at(8, 1))
        self.assertEqual(r.status_code, 200, r.content)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.slot, '10:00 AM')
        self.assertEqual(ReschedulePayment.objects.get().payment_id, 'pay_move')

    def test_an_order_with_no_creation_time_keeps_the_old_rule(self):
        r = self._verify(str(timezone.localdate()), '10:00 AM', now=_at(8, 1))
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['retryable'])
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.slot, '09:00 AM')
