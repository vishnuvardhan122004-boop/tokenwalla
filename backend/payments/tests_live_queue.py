"""ROADMAP 104, slice 2: the paid ₹11 live queue (`LIVE_QUEUE_PAID`).

A ₹0 token (self check-in, desk walk-in) pays ₹11 to see its place in the queue
on the patient's own phone. What must hold:

- the price is the server's: exactly ₹11.00, ₹5.00 to the hospital, GST on our
  ₹6 only;
- with the flag off nothing is sold and every ₹0 token keeps the free live view;
- with it on a new ₹0 token has none, and online bookings and Pass visits keep it;
- one unlock per booking and per payment; if verify can't grant it, the FULL ₹11
  is refunded; once unlocked it is never refunded;
- the webhook unlocks and never makes a booking;
- it earns no staff ₹7 and never changes admin Reports' `collected`;
- the hospital's ₹5 is one ledger row per unlock, paid by hand, held (then
  dropped at ₹0 after 30 days) while the hospital has no payout account;
- "you're next" on WhatsApp skips a locked token.

Every test that reaches a background thread patches it (CLAUDE.md trap 1), and
the dates are computed, never typed (traps 2 and 3).
"""
import hashlib
import hmac
import json
from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from notifications.whatsapp import send_queue_advance
from payments.fees import (GATEWAY_FEE, GST_RATE, LIVE_QUEUE_HOSPITAL_SHARE, LIVE_QUEUE_PRICE,
                           compute_live_queue_split)
from payments.models import (DoctorLedger, LiveQueuePurchase, PayoutBatch, PaymentClaim,
                             StaffIncentive, financial_rows_for)
from payments.tests_daily_ops import DailyOpsMixin

CREATE = '/api/payment/live-queue/create-order/'
VERIFY = '/api/payment/verify/'
HOOK = '/api/payment/razorpay-webhook/'
SECRET = 'whsec_test'
TEN_AM = timezone.make_aware(datetime.combine(timezone.localdate(), time(10, 0)))


class SplitTests(TestCase):
    def test_the_price_is_exactly_eleven_rupees_and_five_go_to_the_hospital(self):
        self.assertEqual(LIVE_QUEUE_PRICE, Decimal('11.00'))
        self.assertEqual(LIVE_QUEUE_HOSPITAL_SHARE, Decimal('5.00'))
        s = compute_live_queue_split()
        self.assertEqual(s['final_amount'], Decimal('11.00'))
        self.assertEqual(s['hospital_share'], Decimal('5.00'))

    def test_the_lines_add_up_to_exactly_eleven(self):
        s = compute_live_queue_split()
        self.assertEqual(s['hospital_share'] + s['platform_fee'] + s['gateway_fee'] + s['gst_amount'],
                         Decimal('11.00'))

    def test_gst_is_charged_on_our_six_rupees_only(self):
        s = compute_live_queue_split()
        ours = s['platform_fee'] + s['gateway_fee'] + s['gst_amount']
        self.assertEqual(ours, Decimal('6.00'))
        self.assertEqual(s['taxable_value'], s['platform_fee'] + s['gateway_fee'])
        self.assertEqual(s['taxable_value'], Decimal('5.08'))
        self.assertEqual(s['gst_amount'], Decimal('0.92'))
        self.assertEqual(s['gateway_fee'], GATEWAY_FEE)
        # Not 18% of the hospital's ₹5, and within a paisa of 18% of our taxable part.
        self.assertLessEqual(abs(s['gst_amount'] - s['taxable_value'] * GST_RATE), Decimal('0.01'))


class LiveQueueMixin(DailyOpsMixin):
    """The mixin's world, a ₹0 token (no Payment) and a mocked Razorpay."""

    def setUp(self):
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)
        self.token = self.make_token()
        self.notes = {'plan': 'live_queue', 'user_id': str(self.user.id),
                      'live_queue': str(self.token.id)}
        self.gw = mock.Mock()
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 1100, 'notes': dict(self.notes)}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lq1', 'status': 'captured', 'amount': 1100}]}
        self.gw.order.create.return_value = {'id': 'order_lq1'}
        self.gw.payment.refund.return_value = {'id': 'rfnd_lq1'}
        self.gw.payment.fetch_multiple_refund.return_value = {'items': []}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def make_token(self, **kw):
        self._n += 1
        fields = dict(user=self.user, doctor=self.doctor, hospital=self.hospital,
                      date=self.today, slot='09:00 AM', token=f'TW-LQ{self._n}',
                      status=Booking.CONFIRMED, amount=0, queue_access=False, booked_via='self')
        fields.update(kw)
        return Booking.objects.create(**fields)

    def verify(self, order_id='order_lq1', client=None):
        return (client or self.api).post(VERIFY, {'order_id': order_id}, format='json')

    def add_account(self):
        self.hospital.upi_vpa = 'clinic@upi'
        self.hospital.save(update_fields=['upi_vpa'])


NOTIFY = (mock.patch('payments.views._dispatch_booking_notifications', lambda b: None),
          mock.patch('payments.views._notify_payment_refunded', lambda *a: None),
          mock.patch('payments.views._notify_doctor_payout_async', lambda b: None),
          mock.patch('bookings.views._whatsapp_async'))


def quiet(cls):
    """Patch every background thread a test here can reach (CLAUDE.md trap 1)."""
    for p in reversed(NOTIFY):
        cls = p(cls)
    return cls


@quiet
@override_settings(LIVE_QUEUE_PAID=True)
class CreateOrderTests(LiveQueueMixin, TestCase):

    def test_it_opens_a_razorpay_order_for_eleven_rupees_tagged_with_the_token(self, *_):
        r = self.api.post(CREATE, {'booking_id': self.token.id}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()['order_id'], r.json()['amount']), ('order_lq1', '11.00'))
        sent = self.gw.order.create.call_args.args[0]
        self.assertEqual(sent['amount'], 1100)                  # paise, from the server constant
        self.assertEqual(sent['notes'], {'user_id': str(self.user.id), 'plan': 'live_queue',
                                         'live_queue': str(self.token.id)})

    def test_the_client_cannot_name_a_price(self, *_):
        self.api.post(CREATE, {'booking_id': self.token.id, 'amount': 1, 'price': 1}, format='json')
        self.assertEqual(self.gw.order.create.call_args.args[0]['amount'], 1100)

    @override_settings(LIVE_QUEUE_PAID=False)
    def test_with_the_flag_off_nothing_is_sold(self, *_):
        r = self.api.post(CREATE, {'booking_id': self.token.id}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'live_queue_off'))
        self.gw.order.create.assert_not_called()

    def test_someone_elses_token_is_not_found(self, *_):
        from users.models import User
        other = User.objects.create(username='o', mobile='9000000077', role='patient')
        theirs = self.make_token(user=other)
        r = self.api.post(CREATE, {'booking_id': theirs.id}, format='json')
        self.assertEqual(r.status_code, 404)
        self.gw.order.create.assert_not_called()

    def test_a_token_not_for_today_is_refused(self, *_):
        later = self.make_token(date=self.today + timedelta(days=1))
        r = self.api.post(CREATE, {'booking_id': later.id}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'not_today'))

    def test_a_token_that_is_not_waiting_is_refused(self, *_):
        for status in (Booking.CANCELLED, Booking.COMPLETED, Booking.NO_SHOW):
            b = self.make_token(status=status)
            r = self.api.post(CREATE, {'booking_id': b.id}, format='json')
            self.assertEqual((r.status_code, r.json()['code']), (400, 'not_confirmed'), status)
        self.gw.order.create.assert_not_called()

    def test_a_called_token_may_still_buy_it(self, *_):
        b = self.make_token(status=Booking.IN_PROGRESS)
        self.assertEqual(self.api.post(CREATE, {'booking_id': b.id}, format='json').status_code, 200)

    def test_a_token_that_already_has_the_live_view_is_refused(self, *_):
        b = self.make_token(queue_access=True)           # an online booking, a pass visit, or paid
        r = self.api.post(CREATE, {'booking_id': b.id}, format='json')
        self.assertEqual((r.status_code, r.json()['code']), (409, 'already_unlocked'))
        self.gw.order.create.assert_not_called()

    def test_a_shop_booking_is_refused(self, *_):
        from users.models import User
        shop = User.objects.create(username='shop', mobile='9000000066', role='shop')
        b = self.make_token(booked_by_shop=shop)
        r = self.api.post(CREATE, {'booking_id': b.id}, format='json')
        self.assertEqual(r.status_code, 404)

    def test_no_booking_id_is_not_found(self, *_):
        self.assertEqual(self.api.post(CREATE, {}, format='json').status_code, 404)
        self.assertEqual(self.api.post(CREATE, {'booking_id': 'x'}, format='json').status_code, 404)

    def test_a_gateway_failure_is_a_502(self, *_):
        self.gw.order.create.side_effect = RuntimeError('down')
        self.assertEqual(self.api.post(CREATE, {'booking_id': self.token.id}, format='json').status_code, 502)

    def test_you_must_be_signed_in(self, *_):
        r = APIClient().post(CREATE, {'booking_id': self.token.id}, format='json')
        self.assertIn(r.status_code, (401, 403))


@quiet
@override_settings(LIVE_QUEUE_PAID=True)
class VerifyTests(LiveQueueMixin, TestCase):

    def test_paying_unlocks_the_live_view_and_records_the_split(self, *_):
        r = self.verify()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['success'] and r.json()['queue_access'])
        self.token.refresh_from_db()
        self.assertTrue(self.token.queue_access)
        p = LiveQueuePurchase.objects.get()
        self.assertEqual((p.booking_id, p.payment_id, p.order_id), (self.token.id, 'pay_lq1', 'order_lq1'))
        self.assertEqual((p.amount, p.hospital_share), (Decimal('11.00'), Decimal('5.00')))
        self.assertEqual(p.hospital_share + p.platform_fee + p.gateway_fee + p.gst_amount, Decimal('11.00'))
        self.gw.payment.refund.assert_not_called()

    def test_a_retried_verify_gives_the_same_answer_and_changes_nothing(self, *_):
        first = self.verify()
        again = self.verify()
        self.assertEqual((again.status_code, again.json()), (200, first.json()))
        self.assertEqual(LiveQueuePurchase.objects.count(), 1)
        self.gw.payment.refund.assert_not_called()

    def test_it_never_makes_a_booking(self, *_):
        self.verify()
        self.assertEqual(Booking.objects.count(), 1)

    def test_a_second_payment_for_an_unlocked_token_is_refunded_in_full(self, *_):
        self.verify()
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lq2', 'status': 'captured', 'amount': 1100}]}
        r = self.verify('order_lq2')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['refunded'])
        self.gw.payment.refund.assert_called_once()
        self.assertEqual(self.gw.payment.refund.call_args.args[0], 'pay_lq2')
        self.assertEqual(self.gw.payment.refund.call_args.args[1]['amount'], 1100)   # the full ₹11
        self.assertEqual(LiveQueuePurchase.objects.count(), 1)
        self.assertEqual(PaymentClaim.objects.get(payment_id='pay_lq2').kind, PaymentClaim.REFUND)

    def test_a_retried_refusal_refunds_once(self, *_):
        self.token.status = Booking.CANCELLED
        self.token.save(update_fields=['status'])
        first, again = self.verify(), self.verify()
        self.assertEqual((first.status_code, again.status_code), (400, 400))
        self.assertTrue(first.json()['refunded'] and again.json()['refunded'])
        self.gw.payment.refund.assert_called_once()

    def test_a_token_cancelled_while_paying_is_refunded_eleven_rupees(self, *_):
        self.token.status = Booking.CANCELLED
        self.token.save(update_fields=['status'])
        r = self.verify()
        self.assertTrue(r.json()['refunded'])
        self.assertEqual(self.gw.payment.refund.call_args.args[1]['amount'], 1100)
        self.token.refresh_from_db()
        self.assertFalse(self.token.queue_access)
        self.assertFalse(LiveQueuePurchase.objects.exists())

    def test_a_token_finished_while_paying_is_refunded_eleven_rupees(self, *_):
        for status in (Booking.COMPLETED, Booking.NO_SHOW):
            self.gw.payment.refund.reset_mock()
            b = self.make_token(status=status)
            self.notes['live_queue'] = str(b.id)
            self.gw.order.payments.return_value = {'items': [
                {'id': f'pay_{status}', 'status': 'captured', 'amount': 1100}]}
            r = self.verify(f'order_{status}')
            self.assertTrue(r.json()['refunded'], status)
            self.assertEqual(self.gw.payment.refund.call_args.args[1]['amount'], 1100)
            b.refresh_from_db()
            self.assertFalse(b.queue_access)

    def test_a_token_for_another_day_is_refunded(self, *_):
        self.token.date = self.today - timedelta(days=1)
        self.token.save(update_fields=['date'])
        self.assertTrue(self.verify().json()['refunded'])
        self.gw.payment.refund.assert_called_once()

    @override_settings(LIVE_QUEUE_PAID=False)
    def test_the_flag_switched_off_while_paying_refunds_it(self, *_):
        self.assertTrue(self.verify().json()['refunded'])
        self.token.refresh_from_db()
        self.assertFalse(self.token.queue_access)

    def test_a_token_that_is_not_the_payers_is_refunded(self, *_):
        from users.models import User
        other = User.objects.create(username='o', mobile='9000000077', role='patient')
        theirs = self.make_token(user=other)
        self.notes['live_queue'] = str(theirs.id)
        self.assertTrue(self.verify().json()['refunded'])
        theirs.refresh_from_db()
        self.assertFalse(theirs.queue_access)

    def test_a_deleted_token_is_refunded(self, *_):
        self.notes['live_queue'] = '99999999'
        self.assertTrue(self.verify().json()['refunded'])

    def test_another_account_cannot_settle_your_order(self, *_):
        from users.models import User
        other = User.objects.create(username='o', mobile='9000000077', role='patient')
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(self.verify(client=c).status_code, 403)
        self.token.refresh_from_db()
        self.assertFalse(self.token.queue_access)
        self.gw.payment.refund.assert_not_called()

    def test_a_wrong_amount_is_not_guessed_at(self, *_):
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 1000, 'notes': dict(self.notes)}
        r = self.verify()
        self.assertEqual(r.status_code, 400)
        self.token.refresh_from_db()
        self.assertFalse(self.token.queue_access)

    def test_an_unpaid_order_unlocks_nothing(self, *_):
        self.gw.order.payments.return_value = {'items': []}
        self.assertEqual(self.verify().status_code, 400)
        self.assertFalse(LiveQueuePurchase.objects.exists())

    def test_an_authorized_payment_is_captured_then_unlocks(self, *_):
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lq1', 'status': 'authorized', 'amount': 1100}]}
        self.assertEqual(self.verify().status_code, 200)
        self.gw.payment.capture.assert_called_once_with('pay_lq1', 1100, {'currency': 'INR'})

    def test_a_failed_refund_keeps_the_money_findable_and_retries(self, *_):
        self.token.status = Booking.CANCELLED
        self.token.save(update_fields=['status'])
        self.gw.payment.refund.side_effect = RuntimeError('gateway down')
        r = self.verify()
        self.assertFalse(r.json()['refunded'])
        self.gw.payment.refund.side_effect = None
        self.assertTrue(self.verify().json()['refunded'])

    def test_a_payment_already_refunded_is_never_unlocked_later(self, *_):
        self.token.status = Booking.CANCELLED
        self.token.save(update_fields=['status'])
        self.verify()                                   # refunded
        self.token.status = Booking.CONFIRMED
        self.token.save(update_fields=['status'])
        r = self.verify()                               # a retry after the token is valid again
        self.assertTrue(r.json()['refunded'])
        self.assertFalse(LiveQueuePurchase.objects.exists())

    def test_online_bookings_and_pass_visits_still_pass_through_booking_verify(self, *_):
        # A live-queue order is told apart by its tag alone: a normal booking order is untouched.
        self.notes = {'plan': 'booking', 'user_id': str(self.user.id),
                      'doctor_id': str(self.doctor.id), 'pass': '', 'doctor_fee': '200',
                      'collection_mode': 'FULL', 'priority_fee': '0'}
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 22600, 'notes': dict(self.notes)}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_book', 'status': 'captured', 'amount': 22600}]}
        tomorrow = str(self.today + timedelta(days=1))
        r = self.api.post(VERIFY, {'order_id': 'order_b', 'booking': {
            'doctorId': self.doctor.id, 'date': tomorrow, 'slot': '09:00 AM'}}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(Booking.objects.get(payment_id='pay_book').queue_access)
        self.assertFalse(LiveQueuePurchase.objects.exists())


@quiet
class FlagTests(LiveQueueMixin, TestCase):
    """Who gets the free live view: the flag decides, per new ₹0 token."""

    def _walk_in(self):
        from users.models import User
        desk = User.objects.create(username='desk', mobile='9000000703', role='hospital',
                                   last_name=str(self.hospital.id))
        c = APIClient()
        c.force_authenticate(desk)
        r = c.post('/api/bookings/walk-in/', {'doctor_id': self.doctor.id, 'name': 'Ravi Kumar',
                                              'mobile': '9876500001', 'slot': '09:00 AM',
                                              'whatsapp_consent': True}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return Booking.objects.get(pk=r.data['id'])

    @mock.patch('django.utils.timezone.now', lambda: TEN_AM)
    def _self_checkin(self):
        from django.core.cache import cache
        from users.auth_views import issue_otp_token
        cache.clear()
        # Slice 1: self check-in needs the hospital's map pin and the patient's spot.
        self.hospital.self_checkin_enabled = True
        self.hospital.latitude, self.hospital.longitude = 13.8, 77.5
        self.hospital.save(update_fields=['self_checkin_enabled', 'latitude', 'longitude'])
        self.doctor.slots = ['11:00 AM']
        self.doctor.save(update_fields=['slots'])
        mobile = '9876500011'
        with override_settings(SELF_CHECKIN='optional'):
            r = APIClient().post('/api/bookings/self-checkin/', {
                'doctor_id': self.doctor.id, 'slot': '11:00 AM', 'mobile': mobile,
                'name': 'Ravi Kumar', 'whatsapp_consent': True, 'lat': 13.8, 'lng': 77.5,
                'otp_token': issue_otp_token(mobile)}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return Booking.objects.get(pk=r.data['booking']['id'])

    @override_settings(LIVE_QUEUE_PAID=False)
    def test_flag_off_every_zero_rupee_token_keeps_the_free_live_view(self, *_):
        self.assertTrue(self._walk_in().queue_access)
        self.assertTrue(self._self_checkin().queue_access)

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_flag_on_a_new_zero_rupee_token_has_no_live_view(self, *_):
        self.assertFalse(self._walk_in().queue_access)
        self.assertFalse(self._self_checkin().queue_access)

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_flag_on_existing_tokens_are_not_rewritten(self, *_):
        b = self.make_token(queue_access=True)
        self._walk_in()
        b.refresh_from_db()
        self.assertTrue(b.queue_access)

    @override_settings(LIVE_QUEUE_PAID=True, PASS_ENABLED=True)
    def test_flag_on_a_pass_visit_still_has_the_live_view(self, *_):
        from datetime import timedelta as td
        from payments.models import AppointmentPass
        from doctors.models import Doctor
        self.doctor.payment_collection_mode = Doctor.COLLECT_SERVICE_ONLY
        self.doctor.save(update_fields=['payment_collection_mode'])
        AppointmentPass.objects.create(user=self.user, price=Decimal('40.00'), total_bookings=2,
                                       used_bookings=1, expires_at=timezone.now() + td(days=20))
        r = self.api.post('/api/payment/pass/redeem/', {
            'doctorId': self.doctor.id, 'date': str(self.today + td(days=3)), 'slot': '09:00 AM'},
            format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(Booking.objects.get(appointment_pass__isnull=False).queue_access)


@quiet
@override_settings(LIVE_QUEUE_PAID=True, RAZORPAY_WEBHOOK_SECRET=SECRET)
class WebhookTests(LiveQueueMixin, TestCase):

    def _hook(self, event='order.paid'):
        body = json.dumps({'event': event, 'payload': {'payment': {'entity': {
            'id': 'pay_lq1', 'order_id': 'order_lq1', 'status': 'captured'}}}}).encode()
        sig = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
        return self.client.post(HOOK, data=body, content_type='application/json',
                                HTTP_X_RAZORPAY_SIGNATURE=sig)

    def test_the_webhook_unlocks_and_never_books(self, *_):
        before = Booking.objects.count()
        self.assertEqual(self._hook().status_code, 200)
        self.assertEqual(Booking.objects.count(), before)
        self.token.refresh_from_db()
        self.assertTrue(self.token.queue_access)
        self.assertEqual(LiveQueuePurchase.objects.count(), 1)

    def test_the_phones_verify_and_the_webhook_make_one_unlock(self, *_):
        self._hook()
        self.assertEqual(self.verify().status_code, 200)
        self._hook()
        self.assertEqual(LiveQueuePurchase.objects.count(), 1)
        self.gw.payment.refund.assert_not_called()

    def test_the_webhook_refunds_a_payment_it_cannot_unlock(self, *_):
        self.token.status = Booking.CANCELLED
        self.token.save(update_fields=['status'])
        self._hook()
        self.gw.payment.refund.assert_called_once()
        self.assertFalse(LiveQueuePurchase.objects.exists())

    def test_an_order_with_no_payer_is_not_settled(self, *_):
        self.notes.pop('user_id')
        self._hook()
        self.assertFalse(LiveQueuePurchase.objects.exists())


@quiet
@override_settings(LIVE_QUEUE_PAID=True)
class NoStaffSevenTests(LiveQueueMixin, TestCase):

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_an_unlock_earns_no_staff_incentive_and_the_ledger_is_the_hospitals(self, *_):
        self.add_account()
        self.hospital.incentive_upi = 'desk@upi'
        self.hospital.save(update_fields=['incentive_upi'])
        self.verify()
        Booking.objects.filter(pk=self.token.pk).update(status=Booking.COMPLETED)
        call_command('run_daily_payouts')
        self.assertFalse(StaffIncentive.objects.exists())
        self.assertEqual(DoctorLedger.objects.count(), 1)
        self.assertEqual(DoctorLedger.objects.get().reason, DoctorLedger.LIVE_QUEUE_SHARE)

    def test_an_unlock_never_changes_admin_reports_collected(self, *_):
        self.add_booking(status=Booking.CONFIRMED)       # a real ₹226 payment, so the total isn't 0
        admin = APIClient()
        admin.force_authenticate(self.admin)
        before = admin.get('/api/payment/reports/').json()
        self.assertNotEqual(Decimal(before['collected']), 0)
        self.verify()
        after = admin.get('/api/payment/reports/').json()
        self.assertEqual(after['collected'], before['collected'])

    def test_an_unlock_adds_no_payment_row_and_leaves_a_real_one_alone(self, *_):
        from payments.models import Payment
        paid = self.add_booking(status=Booking.CONFIRMED)
        row = Payment.objects.get(booking=paid)
        snapshot = (row.final_amount, row.platform_fee, row.gst_amount, row.status)
        self.verify()
        self.assertEqual(Payment.objects.count(), 1)
        row.refresh_from_db()
        self.assertEqual((row.final_amount, row.platform_fee, row.gst_amount, row.status), snapshot)

    def test_the_booking_stays_unpaid_for_the_doctor(self, *_):
        self.verify()
        self.token.refresh_from_db()
        self.assertEqual(self.token.doctor_payout_status, Booking.PAYOUT_PENDING)
        self.assertEqual(self.token.amount, 0)


@quiet
@override_settings(LIVE_QUEUE_PAID=True)
class HospitalShareTests(LiveQueueMixin, TestCase):

    def _run(self):
        call_command('run_daily_payouts')

    def test_one_ledger_row_per_unlock_to_the_hospital_never_a_doctor(self, *_):
        self.add_account()
        self.verify()
        self._run()
        self._run()                                    # idempotent: a second run adds nothing
        row = DoctorLedger.objects.get()
        self.assertEqual((row.center_id, row.doctor_id, row.amount, row.reason),
                         (self.hospital.id, None, Decimal('5.00'), DoctorLedger.LIVE_QUEUE_SHARE))
        self.assertEqual(row.booking_id, self.token.id)
        p = LiveQueuePurchase.objects.get()
        self.assertEqual((p.ledger_entry_id, bool(p.ledgered_at)), (row.id, True))

    def test_two_unlocks_are_two_rows(self, *_):
        self.add_account()
        self.verify()
        second = self.make_token()
        self.notes['live_queue'] = str(second.id)
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lq2', 'status': 'captured', 'amount': 1100}]}
        self.verify('order_lq2')
        self._run()
        self.assertEqual(DoctorLedger.objects.filter(reason=DoctorLedger.LIVE_QUEUE_SHARE).count(), 2)

    def test_no_payout_account_holds_it_and_admin_payouts_says_so(self, *_):
        self.verify()
        self._run()
        self.assertFalse(DoctorLedger.objects.exists())
        self.assertIsNone(LiveQueuePurchase.objects.get().ledgered_at)
        admin = APIClient()
        admin.force_authenticate(self.admin)
        held = admin.get('/api/payment/payouts/pending/').json()['live_queue_held']
        self.assertEqual(len(held), 1)
        self.assertEqual((held[0]['hospital_id'], held[0]['amount'], held[0]['count']),
                         (self.hospital.id, '5.00', 1))
        self.assertEqual(held[0]['drops_on'], str(self.today + timedelta(days=30)))

    def test_a_held_share_is_paid_once_an_account_is_added(self, *_):
        self.verify()
        self._run()
        self.add_account()
        self._run()
        self.assertEqual(DoctorLedger.objects.get().amount, Decimal('5.00'))
        admin = APIClient()
        admin.force_authenticate(self.admin)
        self.assertEqual(admin.get('/api/payment/payouts/pending/').json()['live_queue_held'], [])

    def test_a_held_share_is_dropped_at_zero_after_thirty_days(self, *_):
        self.verify()
        LiveQueuePurchase.objects.update(created=timezone.now() - timedelta(days=31))
        self._run()
        self.assertFalse(DoctorLedger.objects.exists())
        p = LiveQueuePurchase.objects.get()
        self.assertIsNotNone(p.ledgered_at)
        self.assertIsNone(p.ledger_entry_id)
        self.add_account()                              # too late: it is dropped
        self._run()
        self.assertFalse(DoctorLedger.objects.exists())

    def test_inside_thirty_days_it_is_still_held(self, *_):
        self.verify()
        LiveQueuePurchase.objects.update(created=timezone.now() - timedelta(days=29))
        self._run()
        self.assertIsNone(LiveQueuePurchase.objects.get().ledgered_at)

    def test_it_appears_on_admin_payouts_as_the_hospitals_five_rupees(self, *_):
        self.add_account()
        self.verify()
        self._run()
        admin = APIClient()
        admin.force_authenticate(self.admin)
        rows = admin.get('/api/payment/payouts/pending/').json()['payouts']
        self.assertEqual([(r['center_id'], r['pending_amount'], r['mode'], r['upi_vpa']) for r in rows],
                         [(self.hospital.id, '5.00', 'UPI', 'clinic@upi')])

    def test_mark_paid_settles_it_once_and_leaves_the_booking_alone(self, *_):
        self.add_account()
        self.verify()
        self._run()
        admin = APIClient()
        admin.force_authenticate(self.admin)
        r = admin.post('/api/payment/payouts/mark-paid/', {
            'center_id': self.hospital.id, 'reference': 'UTR1', 'expected_amount': '5.00'}, format='json')
        self.assertEqual((r.status_code, r.json()['amount_paid']), (200, '5.00'))
        batch = PayoutBatch.objects.get()
        self.assertEqual((batch.center_id, batch.total_amount, batch.razorpay_payout_id),
                         (self.hospital.id, Decimal('5.00'), 'UTR1'))
        again = admin.post('/api/payment/payouts/mark-paid/', {'center_id': self.hospital.id}, format='json')
        self.assertEqual(again.status_code, 400)
        self.assertEqual(PayoutBatch.objects.count(), 1)
        self.token.refresh_from_db()
        self.assertEqual(self.token.doctor_payout_status, Booking.PAYOUT_PENDING)

    def test_mark_paid_refuses_an_amount_that_changed(self, *_):
        self.add_account()
        self.verify()
        self._run()
        admin = APIClient()
        admin.force_authenticate(self.admin)
        r = admin.post('/api/payment/payouts/mark-paid/', {
            'center_id': self.hospital.id, 'expected_amount': '10.00'}, format='json')
        self.assertEqual(r.status_code, 409)

    def test_the_nightly_run_ledgers_a_share_whatever_the_flag_says(self, *_):
        self.add_account()
        self.verify()
        with override_settings(LIVE_QUEUE_PAID=False):
            self._run()
        self.assertEqual(DoctorLedger.objects.count(), 1)


@quiet
class QueueAdvanceTests(LiveQueueMixin, TestCase):

    @override_settings(LIVE_QUEUE_PAID=True)
    @mock.patch('notifications.whatsapp.send_template', return_value={'success': True, 'message_id': 'm'})
    def test_a_locked_token_is_not_told_it_is_next(self, send, *_):
        send_queue_advance(self.token)
        send.assert_not_called()

    @override_settings(LIVE_QUEUE_PAID=True)
    @mock.patch('notifications.whatsapp.send_template', return_value={'success': True, 'message_id': 'm'})
    def test_an_unlocked_token_is_told(self, send, *_):
        self.token.queue_access = True
        self.token.save(update_fields=['queue_access'])
        send_queue_advance(self.token)
        send.assert_called_once()

    @override_settings(LIVE_QUEUE_PAID=False)
    @mock.patch('notifications.whatsapp.send_template', return_value={'success': True, 'message_id': 'm'})
    def test_flag_off_everyone_is_told_as_today(self, send, *_):
        send_queue_advance(self.token)                  # queue_access False, flag off: unchanged
        send.assert_called_once()


@quiet
@override_settings(LIVE_QUEUE_PAID=True)
class RecordsTests(LiveQueueMixin, TestCase):

    def test_a_hard_delete_is_told_an_unlock_is_a_money_record(self, *_):
        self.verify()
        self.assertEqual(financial_rows_for(hospital=self.hospital).get('live queue unlocks'), 1)
        self.assertEqual(financial_rows_for(user=self.user).get('live queue unlocks'), 1)

    def test_a_stranded_live_queue_payment_is_not_listed_as_paid_no_token(self, *_):
        self.verify()
        self.gw.payment.all.return_value = {'items': [{
            'id': 'pay_lq1', 'order_id': 'order_lq1', 'status': 'captured', 'amount': 1100,
            'amount_refunded': 0, 'created_at': int(timezone.now().timestamp()) - 3600,
            'contact': '+919000000001'}]}
        admin = APIClient()
        admin.force_authenticate(self.admin)
        r = admin.get('/api/payment/paid-no-token/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['count'], 0)


@quiet
class OfferOnMyBookingsTests(LiveQueueMixin, TestCase):
    """The row tells the web whether to show the ₹11 card, so the page never guesses at the flag."""

    def mine(self):
        r = self.api.get('/api/bookings/my/')
        self.assertEqual(r.status_code, 200, r.content)
        return {b['id']: b for b in r.json()}

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_a_locked_token_for_today_carries_the_servers_price(self, *_):
        self.assertEqual(self.mine()[self.token.id]['live_queue_price'], '11.00')

    @override_settings(LIVE_QUEUE_PAID=False)
    def test_flag_off_no_row_is_offered_it(self, *_):
        self.assertIsNone(self.mine()[self.token.id]['live_queue_price'])

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_unlocked_future_and_finished_tokens_are_not_offered_it(self, *_):
        unlocked = self.make_token(queue_access=True)
        later = self.make_token(date=self.today + timedelta(days=1))
        done = self.make_token(status=Booking.COMPLETED)
        rows = self.mine()
        for b in (unlocked, later, done):
            self.assertIsNone(rows[b.id]['live_queue_price'], b.status)

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_it_flips_off_the_moment_it_is_paid(self, *_):
        self.verify()
        self.assertTrue(self.mine()[self.token.id]['queue_access'])
        self.assertIsNone(self.mine()[self.token.id]['live_queue_price'])

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_someone_viewing_a_shared_token_is_not_offered_it(self, *_):
        from users.models import User
        viewer = User.objects.create(username='fam', mobile='9000000055', role='patient')
        self.token.booked_for_mobile = viewer.mobile
        self.token.save(update_fields=['booked_for_mobile'])
        c = APIClient()
        c.force_authenticate(viewer)
        rows = {b['id']: b for b in c.get('/api/bookings/my/?shared=1').json()}
        self.assertIn(self.token.id, rows)
        self.assertIsNone(rows[self.token.id]['live_queue_price'])

    @override_settings(LIVE_QUEUE_PAID=True)
    def test_the_hospital_queue_never_carries_a_price(self, *_):
        from bookings.serializers import BookingSerializer
        self.assertIsNone(BookingSerializer(self.token).data['live_queue_price'])
