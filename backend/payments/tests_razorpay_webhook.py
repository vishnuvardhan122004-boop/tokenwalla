"""Razorpay's webhook makes the token (ROADMAP 76e), so a paid patient no longer
depends on their phone calling /verify/. The webhook and the phone's verify
can arrive in either order; they must end in ONE token, with "book for
someone else" and "booked from" coming from the phone's verify."""
import hashlib
import hmac
import json
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from payments.tests_daily_ops import DailyOpsMixin

URL = '/api/payment/razorpay-webhook/'
SECRET = 'whsec_test'
APP_UA = 'okhttp/4.12.0'


def _event(event='order.paid', order_id='order_lost'):
    return json.dumps({'event': event, 'payload': {'payment': {'entity': {
        'id': 'pay_lost', 'order_id': order_id, 'status': 'captured'}}}}).encode()


def _sign(body, secret=SECRET):
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


@override_settings(RAZORPAY_WEBHOOK_SECRET=SECRET)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class RazorpayWebhookTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.tomorrow = str(timezone.localdate() + timedelta(days=1))
        self.notes = {'plan': 'booking', 'user_id': str(self.user.id),
                      'doctor_id': str(self.doctor.id), 'pass': '',
                      'doctor_fee': '200', 'collection_mode': 'FULL', 'priority_fee': '0',
                      'date': self.tomorrow, 'slot': '09:00 AM'}
        self.gw = mock.Mock()
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 22537, 'notes': self.notes}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lost', 'status': 'captured', 'amount': 22537}]}
        self.gw.payment.refund.return_value = {'id': 'rfnd_1'}
        self.gw.payment.fetch_multiple_refund.return_value = {'items': []}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.phone = APIClient(HTTP_USER_AGENT=APP_UA)
        self.phone.force_authenticate(user=self.user)

    def _hook(self, body=None, signature=None):
        body = body if body is not None else _event()
        return self.client.post(URL, data=body, content_type='application/json',
                                HTTP_X_RAZORPAY_SIGNATURE=_sign(body) if signature is None else signature)

    def _verify(self, **booking):
        return self.phone.post('/api/payment/verify/', {'order_id': 'order_lost', 'booking': {
            'doctorId': self.doctor.id, 'date': self.tomorrow, 'slot': '09:00 AM', **booking}},
            format='json')

    def test_a_signed_order_paid_makes_the_payers_token(self):
        res = self._hook()
        self.assertEqual(res.status_code, 200)
        b = Booking.objects.get()
        self.assertEqual((b.user, str(b.date), b.slot, b.payment_id, b.booked_via),
                         (self.user, self.tomorrow, '09:00 AM', 'pay_lost', ''))

    def test_payment_authorized_also_books_and_captures(self):
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lost', 'status': 'authorized', 'amount': 22537}]}
        self._hook(_event('payment.authorized'))
        self.gw.payment.capture.assert_called_once_with('pay_lost', 22537, {'currency': 'INR'})
        self.assertEqual(Booking.objects.count(), 1)

    def test_the_phones_verify_after_the_webhook_gets_the_same_token_and_fills_in(self):
        self._hook()
        token = Booking.objects.get().token
        res = self._verify(bookedForName='Amma', bookedForMobile='+91 98765 43210')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['token'], token)
        self.assertIn('pass', res.data)
        b = Booking.objects.get()
        self.assertEqual((b.booked_for_name, b.booked_for_mobile, b.booked_via),
                         ('Amma', '9876543210', 'app'))

    def test_the_webhook_after_the_phones_verify_changes_nothing(self):
        self._verify(bookedForName='Amma', bookedForMobile='9876543210')
        self.assertEqual(self._hook().status_code, 200)
        b = Booking.objects.get()
        self.assertEqual((b.booked_for_name, b.booked_via), ('Amma', 'app'))

    def test_the_fill_in_happens_once(self):
        self._hook()
        self._verify(bookedForName='Amma')
        self._verify(bookedForName='Someone else')
        self.assertEqual(Booking.objects.get().booked_for_name, 'Amma')

    def test_two_webhooks_make_one_token(self):
        self._hook()
        self._hook()
        self.assertEqual(Booking.objects.count(), 1)

    def test_a_bad_or_missing_signature_is_refused(self):
        self.assertEqual(self._hook(signature='nope').status_code, 400)
        self.assertEqual(self._hook(signature='').status_code, 400)
        self.assertEqual(self._hook(signature=_sign(_event(), 'other_secret')).status_code, 400)
        self.assertFalse(Booking.objects.exists())
        self.gw.order.fetch.assert_not_called()

    @override_settings(RAZORPAY_WEBHOOK_SECRET='')
    def test_without_a_secret_it_does_nothing(self):
        self.assertEqual(self._hook().status_code, 503)
        self.assertFalse(Booking.objects.exists())

    def test_other_events_are_ignored(self):
        self.assertEqual(self._hook(_event('refund.processed')).status_code, 200)
        self.gw.order.fetch.assert_not_called()

    def test_an_old_reschedule_order_with_nothing_saved_is_left_to_the_phone(self):
        self.notes = {'plan': 'reschedule', 'user_id': str(self.user.id)}
        self.assertEqual(self._hook().status_code, 200)
        self.assertFalse(Booking.objects.exists())

    def test_a_slot_that_has_gone_is_refunded(self):
        self.notes['date'] = str(timezone.localdate() - timedelta(days=1))
        self.assertEqual(self._hook().status_code, 200)
        self.assertFalse(Booking.objects.exists())
        self.gw.payment.refund.assert_called_once()

    def test_razorpay_down_answers_502_so_it_retries(self):
        self.gw.order.fetch.side_effect = Exception('down')
        self.assertEqual(self._hook().status_code, 502)
        self.assertFalse(Booking.objects.exists())

    def test_the_admin_book_button_also_leaves_booked_via_for_the_phone(self):
        admin = APIClient()
        admin.force_authenticate(user=self.admin)
        admin.post('/api/payment/paid-no-token/book/', {'order_id': 'order_lost'}, format='json')
        self.assertEqual(Booking.objects.get().booked_via, '')

    # ── ROADMAP 76f: the gaps ────────────────────────────────────────────────

    def test_create_order_saves_book_for_someone_else_in_the_notes(self):
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o1', 'key': 'k'}) as co:
            self.phone.post('/api/payment/create-order/', {
                'doctorId': self.doctor.id, 'date': self.tomorrow, 'slot': '09:00 AM',
                'bookedForName': 'Amma', 'bookedForMobile': '+91 98765 43210'}, format='json')
            tags = co.call_args.kwargs['tags']
            self.assertEqual((tags['for_name'], tags['for_mobile']), ('Amma', '9876543210'))
            self.phone.post('/api/payment/create-order/', {
                'doctorId': self.doctor.id, 'date': self.tomorrow, 'slot': '09:00 AM'}, format='json')
            self.assertNotIn('for_name', co.call_args.kwargs['tags'])

    def test_the_webhook_books_for_someone_else_from_the_notes(self):
        self.notes.update(for_name='Amma', for_mobile='9876543210')
        seen = []
        with mock.patch('payments.views._dispatch_booking_notifications',
                        lambda b: seen.append(b.patient_display_name)):
            self._hook()
        b = Booking.objects.get()
        self.assertEqual((b.booked_for_name, b.booked_for_mobile), ('Amma', '9876543210'))
        self.assertEqual(seen, ['Amma'])   # the WhatsApp names the right person

    def test_a_phone_verify_landing_at_the_same_instant_still_fills_in(self):
        # The webhook's booking committed between the phone's duplicate check and
        # its own insert: _handle_new_booking hits IntegrityError on the claim.
        from decimal import Decimal
        from rest_framework.request import Request
        from rest_framework.test import APIRequestFactory
        from payments.fees import compute_fee_breakdown
        from payments.views import VerifyPaymentView
        self._hook()
        req = Request(APIRequestFactory().post('/x', HTTP_USER_AGENT=APP_UA))
        req.user = self.user
        res = VerifyPaymentView()._handle_new_booking(
            req, {'doctorId': self.doctor.id, 'date': self.tomorrow, 'slot': '09:00 AM',
                  'bookedForName': 'Amma'},
            'pay_lost', 'order_lost', amount_inr=225, queue_access=True,
            breakdown=compute_fee_breakdown(Decimal('200'), 'FULL'))
        self.assertTrue(res.data['success'])
        b = Booking.objects.get()
        self.assertEqual((res.data['token'], b.booked_for_name, b.booked_via), (b.token, 'Amma', 'app'))


@override_settings(RAZORPAY_WEBHOOK_SECRET=SECRET)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('payments.views._notify_payment_refunded', lambda *a: None)
class WebhookRescheduleTests(DailyOpsMixin, TestCase):
    """ROADMAP 76g: a paid reschedule whose verify never arrives is finished
    by the webhook (or the admin Move token button), once."""

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.tomorrow = timezone.localdate() + timedelta(days=1)
        self.later = str(timezone.localdate() + timedelta(days=2))
        self.booking = self.add_booking(status=Booking.CONFIRMED, date=self.tomorrow)
        self.notes = {'plan': 'reschedule', 'user_id': str(self.user.id),
                      'booking_id': str(self.booking.id), 'date': self.later, 'slot': '09:00 AM'}
        self.gw = mock.Mock()
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 1200, 'notes': self.notes}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_rs', 'status': 'captured', 'amount': 1200}]}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.phone = APIClient(HTTP_USER_AGENT=APP_UA)
        self.phone.force_authenticate(user=self.user)

    def _hook(self):
        body = _event(order_id='order_rs')
        return self.client.post(URL, data=body, content_type='application/json',
                                HTTP_X_RAZORPAY_SIGNATURE=_sign(body))

    def test_create_order_saves_what_to_move_where(self):
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as co:
            res = self.phone.post('/api/payment/create-order/', {
                'amount': 12, 'booking_id': self.booking.id, 'date': self.later,
                'slot': '09:00 AM'}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        tags = co.call_args.kwargs['tags']
        self.assertEqual((tags['booking_id'], tags['date'], tags['slot']),
                         (str(self.booking.id), self.later, '09:00 AM'))

    def test_the_webhook_moves_the_booking(self):
        from payments.models import ReschedulePayment
        self.assertEqual(self._hook().status_code, 200)
        self.booking.refresh_from_db()
        self.assertEqual((str(self.booking.date), self.booking.slot), (self.later, '09:00 AM'))
        self.assertEqual(ReschedulePayment.objects.get().payment_id, 'pay_rs')

    def test_the_phones_verify_afterwards_says_already_rescheduled(self):
        from payments.models import ReschedulePayment
        self._hook()
        res = self.phone.post('/api/payment/verify/', {'order_id': 'order_rs', 'booking': {
            'booking_id': self.booking.id, 'date': self.later, 'slot': '09:00 AM'}}, format='json')
        self.assertEqual((res.status_code, res.data['message']), (200, 'Already rescheduled.'))
        self.assertEqual(ReschedulePayment.objects.count(), 1)

    def test_a_phone_verify_landing_at_the_same_instant_is_not_an_error(self):
        # Both passed the duplicate check before either wrote: the loser now
        # answers "already rescheduled" under the lock, not "Internal error".
        from rest_framework.request import Request
        from rest_framework.test import APIRequestFactory
        from payments.views import VerifyPaymentView
        self._hook()
        req = Request(APIRequestFactory().post('/x'))
        req.user = self.user
        res = VerifyPaymentView()._handle_reschedule(
            req, {'booking_id': self.booking.id, 'date': self.later, 'slot': '09:00 AM'},
            'pay_rs', 'order_rs', {'fee': 12, 'plan': 'reschedule'})
        self.assertEqual((res.status_code, res.data['message']), (200, 'Already rescheduled.'))

    def test_the_admin_list_offers_to_move_it(self):
        import time
        admin = APIClient()
        admin.force_authenticate(user=self.admin)
        self.gw.payment.all.return_value = {'items': [
            {'id': 'pay_rs', 'order_id': 'order_rs', 'status': 'captured', 'amount': 1200,
             'amount_refunded': 0, 'created_at': int(time.time()) - 3600, 'contact': ''}]}
        [row] = admin.get('/api/payment/paid-no-token/').data['payments']
        self.assertEqual((row['what'], row['can_book']), ('Reschedule', True))
        res = admin.post('/api/payment/paid-no-token/book/', {'order_id': 'order_rs'}, format='json')
        self.assertTrue(res.data['success'])
        self.booking.refresh_from_db()
        self.assertEqual(str(self.booking.date), self.later)
