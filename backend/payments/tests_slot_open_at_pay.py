"""A slot open when the patient tapped Pay is still theirs at verify (ROADMAP 98).

The UPI app can take minutes. A 09:00 slot closes at 07:00 (the 2h cutoff), so
a patient who tapped Pay at 06:58 and finished at 07:01 was charged, refused
and refunded — and when that refund failed, told "our team will refund you
within 24 hours". Now the Razorpay order's creation time decides, until the
slot actually starts.
"""
from datetime import datetime, time
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from payments.tests_daily_ops import DailyOpsMixin


def _at(hh, mm):
    return timezone.make_aware(datetime.combine(timezone.localdate(), time(hh, mm)))


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class SlotOpenAtPayTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)
        self.order = {'amount': 22600, 'notes': {
            'plan': 'booking', 'user_id': str(self.user.id),
            'doctor_id': str(self.doctor.id), 'pass': '', 'doctor_fee': '200',
            'collection_mode': 'FULL', 'priority_fee': '0',
            'date': str(self.today), 'slot': '09:00 AM'}}
        self.gw = mock.Mock()
        self.gw.order.fetch.side_effect = lambda oid: self.order
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_1', 'status': 'captured', 'amount': 22600}]}
        self.gw.payment.refund.return_value = {'id': 'rfnd_1'}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _verify(self, now, opened=None):
        if opened is not None:
            self.order['created_at'] = int(opened.timestamp())
        with mock.patch('tokenwalla.utils.timezone.now', return_value=now):
            return self.api.post('/api/payment/verify/', {'order_id': 'order_1', 'booking': {
                'doctorId': self.doctor.id, 'date': str(self.today), 'slot': '09:00 AM'}},
                format='json')

    def test_paid_after_the_cutoff_but_tapped_pay_before_it_is_booked(self):
        res = self._verify(now=_at(7, 1), opened=_at(6, 58))
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(Booking.objects.get().payment_id, 'pay_1')
        self.gw.payment.refund.assert_not_called()

    def test_tapped_pay_after_the_cutoff_is_still_refunded(self):
        res = self._verify(now=_at(7, 5), opened=_at(7, 1))
        self.assertFalse(res.data['success'])
        self.assertFalse(Booking.objects.exists())
        self.gw.payment.refund.assert_called_once()

    def test_once_the_slot_has_started_it_is_refunded_whenever_pay_was_tapped(self):
        res = self._verify(now=_at(9, 1), opened=_at(6, 58))
        self.assertFalse(res.data['success'])
        self.assertFalse(Booking.objects.exists())
        self.gw.payment.refund.assert_called_once()

    def test_an_order_with_no_creation_time_keeps_the_old_rule(self):
        res = self._verify(now=_at(7, 1))
        self.assertFalse(res.data['success'])
        self.assertFalse(Booking.objects.exists())
