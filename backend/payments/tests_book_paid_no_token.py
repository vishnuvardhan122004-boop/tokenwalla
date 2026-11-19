"""Admin "Book token" for a paid order whose verify never arrived (ROADMAP 76c).

The order notes now carry the date and slot the patient picked; the button
runs verify itself as the payer, so it books (or refunds) exactly like verify.
"""
import time
from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from payments.models import PaidNoTokenDone
from payments.tests_daily_ops import DailyOpsMixin

URL = '/api/payment/paid-no-token/book/'


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class BookPaidNoTokenTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.tomorrow = str(timezone.localdate() + timedelta(days=1))
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)
        self.gw = mock.Mock()
        self.notes = {'plan': 'booking', 'user_id': str(self.user.id),
                      'doctor_id': str(self.doctor.id), 'pass': '',
                      'doctor_fee': '200', 'collection_mode': 'FULL', 'priority_fee': '0',
                      'date': self.tomorrow, 'slot': '09:00 AM'}
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 22537, 'notes': self.notes}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lost', 'status': 'captured', 'amount': 22537}]}
        self.gw.payment.refund.return_value = {'id': 'rfnd_1'}
        self.gw.payment.fetch_multiple_refund.return_value = {'items': []}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _book(self):
        return self.api.post(URL, {'order_id': 'order_lost'}, format='json')

    def test_only_an_admin_can_press_it(self):
        self.api.force_authenticate(user=self.user)
        self.assertEqual(self._book().status_code, 403)
        self.assertFalse(Booking.objects.exists())

    def test_it_makes_the_token_for_the_payer_on_the_date_and_slot_they_picked(self):
        res = self._book()
        self.assertEqual(res.status_code, 200, res.data)
        self.assertTrue(res.data['success'])
        b = Booking.objects.get()
        self.assertEqual((b.user, str(b.date), b.slot, b.payment_id),
                         (self.user, self.tomorrow, '09:00 AM', 'pay_lost'))
        self.assertEqual(res.data['token'], b.token)

    def test_pressing_twice_makes_one_token(self):
        first, second = self._book(), self._book()
        self.assertEqual(first.data['token'], second.data['token'])
        self.assertEqual(Booking.objects.count(), 1)

    def test_an_order_with_no_date_saved_is_refused_and_nothing_is_captured(self):
        self.notes.pop('date')
        res = self._book()
        self.assertEqual(res.status_code, 400)
        self.assertIn('Refund it in Razorpay', res.data['message'])
        self.gw.order.payments.assert_not_called()
        self.assertFalse(Booking.objects.exists())

    def test_a_slot_that_has_passed_is_refunded_not_booked(self):
        self.notes['date'] = str(timezone.localdate() - timedelta(days=1))
        res = self._book()
        self.assertFalse(res.data['success'])
        self.assertFalse(Booking.objects.exists())
        self.gw.payment.refund.assert_called_once()

    def test_a_gateway_error_is_a_plain_502(self):
        self.gw.order.fetch.side_effect = Exception('down')
        res = self._book()
        self.assertEqual(res.status_code, 502)
        self.assertFalse(Booking.objects.exists())


class OrderNotesCarryDateAndSlotTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def test_create_order_saves_the_date_and_slot_in_the_order_notes(self):
        tomorrow = str(timezone.localdate() + timedelta(days=1))
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'order_1', 'key': 'k'}) as co:
            res = self.api.post('/api/payment/create-order/',
                                {'doctorId': self.doctor.id, 'date': tomorrow, 'slot': '09:00 AM'},
                                format='json')
        self.assertEqual(res.status_code, 200, res.data)
        tags = co.call_args.kwargs['tags']
        self.assertEqual((tags['date'], tags['slot']), (tomorrow, '09:00 AM'))
        self.assertLessEqual(len(tags), 15)   # Razorpay's notes limit

    def test_the_paid_no_token_list_says_which_rows_can_be_booked(self):
        self.api.force_authenticate(user=self.admin)
        gw = mock.Mock()
        now = int(time.time())
        gw.payment.all.return_value = {'items': [
            {'id': p, 'order_id': f'order_{p}', 'status': 'captured', 'amount': 22537,
             'amount_refunded': 0, 'created_at': now - 3600, 'contact': ''}
            for p in ('pay_new', 'pay_old')]}
        gw.order.fetch.side_effect = lambda oid: {'notes': {
            'plan': 'booking', 'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id),
            **({'date': '2026-12-01', 'slot': '09:00 AM'} if oid == 'order_pay_new' else {})}}
        with mock.patch('payments.razorpay_utils.get_client', return_value=gw):
            rows = {r['payment_id']: r for r in self.api.get('/api/payment/paid-no-token/').data['payments']}
        self.assertTrue(rows['pay_new']['can_book'])
        self.assertEqual((rows['pay_new']['date'], rows['pay_new']['slot']), ('2026-12-01', '09:00 AM'))
        self.assertFalse(rows['pay_old']['can_book'])


class VerifyLogsItsSilentRefusalsTests(DailyOpsMixin, TestCase):

    def test_a_verify_with_no_date_or_slot_is_logged(self):
        self.make_world()
        api = APIClient()
        api.force_authenticate(user=self.user)
        gw = mock.Mock()
        gw.order.fetch.return_value = {'amount': 22537, 'notes': {
            'plan': 'booking', 'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id),
            'doctor_fee': '200', 'collection_mode': 'FULL', 'priority_fee': '0'}}
        gw.order.payments.return_value = {'items': [{'id': 'pay_x', 'status': 'captured', 'amount': 22537}]}
        with mock.patch('payments.razorpay_utils.get_client', return_value=gw), \
                self.assertLogs('tokenwalla', 'WARNING') as logs:
            res = api.post('/api/payment/verify/', {'order_id': 'order_x', 'booking': {}}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('no date or slot', '\n'.join(logs.output))


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class MarkDoneAndCountsTests(DailyOpsMixin, TestCase):
    """ROADMAP 76d: a row that's dealt with leaves the list and counts as done."""

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)
        self.gw = mock.Mock()
        now = int(time.time())
        self.gw.payment.all.return_value = {'items': [
            {'id': p, 'order_id': f'order_{p}', 'status': st, 'amount': 22537,
             'amount_refunded': 0, 'created_at': now - 3600, 'contact': ''}
            for p, st in (('pay_a', 'captured'), ('pay_b', 'captured'), ('pay_c', 'authorized'))]}
        self.notes = {'plan': 'booking', 'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id),
                      'pass': '', 'doctor_fee': '200', 'collection_mode': 'FULL', 'priority_fee': '0',
                      'date': str(timezone.localdate() + timedelta(days=1)), 'slot': '09:00 AM'}
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 22537, 'notes': self.notes}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_a', 'status': 'captured', 'amount': 22537}]}
        self.gw.payment.refund.return_value = {'id': 'rfnd_1'}
        self.gw.payment.fetch_multiple_refund.return_value = {'items': []}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _list(self):
        return self.api.get('/api/payment/paid-no-token/').data

    def _done(self, order_id='order_pay_b'):
        return self.api.post('/api/payment/paid-no-token/done/', {'order_id': order_id}, format='json')

    def test_the_list_counts_what_is_still_open(self):
        data = self._list()
        self.assertEqual((data['open'], data['done']), (2, 0))   # authorized needs nothing

    def test_mark_done_takes_the_row_off_and_counts_it(self):
        self.assertEqual(self._done().status_code, 200)
        data = self._list()
        self.assertNotIn('pay_b', [r['payment_id'] for r in data['payments']])
        self.assertEqual((data['open'], data['done']), (1, 1))
        self.assertEqual(PaidNoTokenDone.objects.get().how, PaidNoTokenDone.MANUAL)

    def test_pressing_mark_done_twice_counts_once(self):
        self._done()
        self._done()
        self.assertEqual(self._list()['done'], 1)

    def test_only_an_admin_can_mark_done(self):
        self.api.force_authenticate(user=self.user)
        self.assertEqual(self._done().status_code, 403)
        self.assertFalse(PaidNoTokenDone.objects.exists())

    def test_book_token_counts_as_done(self):
        self.api.post(URL, {'order_id': 'order_pay_a'}, format='json')
        row = PaidNoTokenDone.objects.get()
        self.assertEqual((row.order_id, row.how, row.done_by), ('order_pay_a', 'BOOKED', self.admin))

    def test_a_book_that_refunds_counts_as_done_refunded(self):
        self.notes['date'] = str(timezone.localdate() - timedelta(days=1))
        self.api.post(URL, {'order_id': 'order_pay_a'}, format='json')
        self.assertEqual(PaidNoTokenDone.objects.get().how, PaidNoTokenDone.REFUNDED)

    def test_a_book_that_is_refused_does_not_count(self):
        self.notes.pop('date')
        self.api.post(URL, {'order_id': 'order_pay_a'}, format='json')
        self.assertFalse(PaidNoTokenDone.objects.exists())
