"""
The Appointment Pass — ₹40, two visits, 30 days.

Covers the four places it can go wrong with money:

  * the price splits back out of ₹40 exactly (no rounding leak into GST),
  * a credit is only ever spent once, and only while the pass is live,
  * a redemption is a ₹0 booking that never touches the gateway,
  * a cancellation gives a spent credit back — but cancelling the booking that
    BOUGHT the pass voids the rest of it, because that money is refunded.

Every test that reaches a booking view patches the notification thread: it
opens its own DB connection and outlives the test, and against the shared-cache
in-memory SQLite it fails a LATER, unrelated test with 'database table is
locked'. See CLAUDE.md → "Four traps that have already cost a session".

Run:  python manage.py test payments.tests_pass
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import (
    compute_fee_breakdown, compute_pass_split, pass_eligible,
    PASS_BOOKINGS, PASS_PRICE, PASS_BUY, PASS_REDEEM,
)
from notifications.models import WhatsAppLog
from notifications.whatsapp import send_pass_expiring
from payments.models import AppointmentPass, Payment

User = get_user_model()

# Computed, never a literal — a hard-coded date silently rots past the booking
# cutoff and then starts failing for a reason that has nothing to do with passes.
FUTURE_DATE = str(timezone.localdate() + timedelta(days=3))


class PassWorldMixin:
    """A service-fee-only doctor (the only kind a pass works with) and a patient."""

    def make_actors(self, *, fee=200, mode=Doctor.COLLECT_SERVICE_ONLY):
        self.user = User.objects.create(username='pat', mobile='9000000001', role='patient')
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000003', fee=fee, slots=['09:00 AM', '10:00 AM'],
            payment_collection_mode=mode)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        return self

    def give_pass(self, *, used=0, days=30, voided=False, user=None):
        return AppointmentPass.objects.create(
            user           = user or self.user,
            price          = PASS_PRICE,
            total_bookings = PASS_BOOKINGS,
            used_bookings  = used,
            expires_at     = timezone.now() + timedelta(days=days),
            voided_at      = timezone.now() if voided else None,
        )


# ─────────────────────────────────────────────────────────────────────────────
# The money
# ─────────────────────────────────────────────────────────────────────────────
class PassFeeMathTests(TestCase):
    def test_split_sums_to_exactly_the_price(self):
        s = compute_pass_split()
        self.assertEqual(s['platform_fee'] + s['gateway_fee'] + s['gst_amount'],
                         Decimal('40.00'))

    def test_split_is_the_documented_one(self):
        s = compute_pass_split()
        self.assertEqual(s['taxable_value'], Decimal('33.90'))
        self.assertEqual(s['platform_fee'],  Decimal('32.40'))
        self.assertEqual(s['gateway_fee'],   Decimal('1.50'))
        self.assertEqual(s['gst_amount'],    Decimal('6.10'))

    def test_buying_replaces_the_service_fee_not_the_doctor_fee(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY', PASS_BUY)
        self.assertEqual(b['final_amount'], Decimal('40.00'))
        # The consultation fee is still payable at the clinic, untouched.
        self.assertEqual(b['offline_doctor_fee'], Decimal('200.00'))
        self.assertEqual(b['doctor_fee'], Decimal('0.00'))

    def test_redeeming_a_service_only_visit_costs_nothing(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY', PASS_REDEEM)
        self.assertEqual(b['final_amount'], Decimal('0.00'))
        self.assertEqual(b['platform_fee'], Decimal('0.00'))
        self.assertEqual(b['gst_amount'],   Decimal('0.00'))

    def test_a_pass_is_cheaper_than_two_single_visits(self):
        single = compute_fee_breakdown(200, 'SERVICE_ONLY')['final_amount']
        self.assertEqual(single * 2, Decimal('52.00'))
        self.assertLess(PASS_PRICE, single * 2)

    def test_ordinary_pricing_is_unchanged(self):
        # The regression that matters most: adding pass_action must not move a
        # normal bill by a paisa.
        self.assertEqual(compute_fee_breakdown(200, 'FULL')['final_amount'],
                         Decimal('226.00'))
        self.assertEqual(compute_fee_breakdown(200, 'SERVICE_ONLY')['final_amount'],
                         Decimal('26.00'))

    def test_pass_eligibility_is_universal(self):
        self.assertTrue(pass_eligible('SERVICE_ONLY'))
        self.assertTrue(pass_eligible(''))          # blank ⇒ service only
        self.assertTrue(pass_eligible('FULL'))

    def test_buying_a_pass_on_a_full_doctor_adds_it_to_the_consultation_fee(self):
        # The service fee is still ₹40 flat — a FULL doctor's consultation fee
        # rides alongside it, never replaced by it.
        b = compute_fee_breakdown(200, 'FULL', PASS_BUY)
        self.assertEqual(b['final_amount'], Decimal('240.00'))       # 200 + 40
        self.assertEqual(b['doctor_fee'], Decimal('200.00'))
        self.assertEqual(b['offline_doctor_fee'], Decimal('0.00'))

    def test_redeeming_on_a_full_doctor_still_charges_the_consultation_fee(self):
        # Only the SERVICE fee is waived by the pass — the consultation fee is
        # charged online exactly as it is on any other FULL booking.
        b = compute_fee_breakdown(200, 'FULL', PASS_REDEEM)
        self.assertEqual(b['final_amount'], Decimal('200.00'))
        self.assertEqual(b['doctor_fee'], Decimal('200.00'))
        self.assertEqual(b['platform_fee'], Decimal('0.00'))
        self.assertEqual(b['gateway_fee'], Decimal('0.00'))
        self.assertEqual(b['gst_amount'], Decimal('0.00'))


# ─────────────────────────────────────────────────────────────────────────────
# Buying one at checkout
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class BuyPassTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()

    @mock.patch('payments.views.create_order',
                return_value={'order_id': 'order_pass', 'key': 'rzp_test_x'})
    def test_order_is_for_the_pass_price_and_tagged(self, mock_create):
        r = self.client.post('/api/payment/create-order/',
                             {'doctorId': self.doctor.id, 'buyPass': True}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['breakdown']['final_amount'], '40.00')
        self.assertEqual(mock_create.call_args.kwargs['amount_rupees'], Decimal('40.00'))
        self.assertEqual(mock_create.call_args.kwargs['tags']['pass'], 'buy')

    @mock.patch('payments.views.create_order',
                return_value={'order_id': 'order_plain', 'key': 'rzp_test_x'})
    def test_without_the_flag_nothing_changes(self, mock_create):
        r = self.client.post('/api/payment/create-order/',
                             {'doctorId': self.doctor.id}, format='json')
        self.assertEqual(r.json()['breakdown']['final_amount'], '26.00')
        self.assertEqual(mock_create.call_args.kwargs['tags']['pass'], '')

    @mock.patch('payments.views.create_order',
                return_value={'order_id': 'order_pass_full', 'key': 'rzp_test_x'})
    def test_a_full_doctor_can_buy_a_pass_priced_fee_plus_40(self, mock_create):
        self.doctor.payment_collection_mode = Doctor.COLLECT_FULL
        self.doctor.save(update_fields=['payment_collection_mode'])
        r = self.client.post('/api/payment/create-order/',
                             {'doctorId': self.doctor.id, 'buyPass': True}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['breakdown']['final_amount'], '240.00')
        self.assertEqual(mock_create.call_args.kwargs['amount_rupees'], Decimal('240.00'))
        self.assertEqual(mock_create.call_args.kwargs['tags']['pass'], 'buy')

    @override_settings(PASS_ENABLED=False)
    @mock.patch('payments.views.create_order')
    def test_kill_switch_stops_sales(self, mock_create):
        r = self.client.post('/api/payment/create-order/',
                             {'doctorId': self.doctor.id, 'buyPass': True}, format='json')
        self.assertEqual(r.status_code, 400)
        mock_create.assert_not_called()

    def _confirm(self, *, tags=None):
        base = {'plan': 'booking', 'doctor_fee': '200', 'user_id': str(self.user.id),
                'collection_mode': 'SERVICE_ONLY', 'pass': 'buy'}
        base.update(tags or {})
        return (True, 'rzp_pay_pass', Decimal('40.00'), base)

    def _verify(self):
        return self.client.post('/api/payment/verify/', {
            'order_id': 'order_pass',
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
        }, format='json')

    @mock.patch('payments.views.confirm_order_paid')
    def test_verify_mints_the_pass_with_the_first_visit_spent(self, mock_confirm):
        mock_confirm.return_value = self._confirm()
        r = self._verify()
        self.assertEqual(r.status_code, 200, r.content)

        ap = AppointmentPass.objects.get()
        self.assertEqual(ap.used_bookings, 1)
        self.assertEqual(ap.total_bookings, 2)
        self.assertEqual(ap.remaining, 1)
        self.assertEqual(ap.price, Decimal('40.00'))
        # A snapshot at purchase, not a constant read back later.
        self.assertGreater(ap.expires_at, timezone.now() + timedelta(days=29))
        self.assertLess(ap.expires_at, timezone.now() + timedelta(days=31))

        booking = Booking.objects.get()
        self.assertEqual(ap.source_booking_id, booking.id)
        self.assertEqual(booking.appointment_pass_id, ap.id)
        self.assertEqual(booking.payment.final_amount, Decimal('40.00'))
        self.assertEqual(booking.payment.platform_fee, Decimal('32.40'))
        self.assertEqual(r.json()['pass']['remaining'], 1)

    @mock.patch('payments.views.confirm_order_paid')
    def test_verify_mints_a_pass_on_a_full_doctor_with_the_fee_charged(self, mock_confirm):
        self.doctor.payment_collection_mode = Doctor.COLLECT_FULL
        self.doctor.save(update_fields=['payment_collection_mode'])
        mock_confirm.return_value = (True, 'rzp_pay_pass_full', Decimal('240.00'),
                                     {'plan': 'booking', 'doctor_fee': '200',
                                      'user_id': str(self.user.id),
                                      'collection_mode': 'FULL', 'pass': 'buy'})
        r = self.client.post('/api/payment/verify/', {
            'order_id': 'order_pass_full',
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
        }, format='json')
        self.assertEqual(r.status_code, 200, r.content)

        ap = AppointmentPass.objects.get()
        self.assertEqual(ap.used_bookings, 1)
        booking = Booking.objects.get()
        self.assertEqual(booking.appointment_pass_id, ap.id)
        # The consultation fee was charged in full; only the service fee was
        # replaced by the pass price.
        self.assertEqual(booking.payment.doctor_fee, Decimal('200.00'))
        self.assertEqual(booking.payment.platform_fee, Decimal('32.40'))
        self.assertEqual(booking.payment.final_amount, Decimal('240.00'))

    @mock.patch('payments.views.confirm_order_paid')
    def test_a_client_cannot_claim_a_pass_the_order_never_bought(self, mock_confirm):
        # The tag is the only record that matters. An order paid at the single
        # -visit price stays a single visit however the client asks.
        mock_confirm.return_value = (True, 'rzp_pay_x', Decimal('26.00'),
                                     {'plan': 'booking', 'doctor_fee': '200',
                                      'user_id': str(self.user.id),
                                      'collection_mode': 'SERVICE_ONLY', 'pass': ''})
        r = self.client.post('/api/payment/verify/', {
            'order_id': 'order_plain', 'buyPass': True,
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                        'slot': '09:00 AM', 'buyPass': True},
        }, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(AppointmentPass.objects.exists())
        self.assertIsNone(r.json()['pass'])

    @mock.patch('payments.views.confirm_order_paid')
    def test_amount_must_match_the_pass_price(self, mock_confirm):
        paid_less = list(self._confirm())
        paid_less[2] = Decimal('26.00')          # paid single-visit, tagged as a pass
        mock_confirm.return_value = tuple(paid_less)
        r = self._verify()
        self.assertEqual(r.status_code, 400)
        self.assertFalse(AppointmentPass.objects.exists())
        self.assertFalse(Booking.objects.exists())


# ─────────────────────────────────────────────────────────────────────────────
# Spending it
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class RedeemPassTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()

    def _redeem(self, **overrides):
        body = {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'}
        body.update(overrides)
        return self.client.post('/api/payment/pass/redeem/', body, format='json')

    @mock.patch('payments.views.create_order')
    @mock.patch('payments.views.confirm_order_paid')
    def test_redeeming_books_for_free_without_the_gateway(self, mock_confirm, mock_create):
        ap = self.give_pass(used=1)
        r  = self._redeem()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['success'])

        booking = Booking.objects.get()
        self.assertEqual(booking.status, 'CONFIRMED')
        self.assertTrue(booking.queue_access)
        self.assertEqual(booking.appointment_pass_id, ap.id)
        self.assertEqual(booking.amount, 0)
        self.assertEqual(booking.payment_id, '')

        pay = booking.payment
        self.assertEqual(pay.status, Payment.PAID)
        self.assertEqual(pay.final_amount, Decimal('0.00'))
        self.assertEqual(pay.platform_fee, Decimal('0.00'))
        # The consultation fee is still payable at the clinic.
        self.assertEqual(pay.offline_doctor_fee, Decimal('200.00'))

        ap.refresh_from_db()
        self.assertEqual(ap.used_bookings, 2)
        self.assertEqual(r.json()['pass']['remaining'], 0)
        mock_create.assert_not_called()
        mock_confirm.assert_not_called()

    def test_a_credit_is_spent_once(self):
        self.give_pass(used=1)
        self.assertEqual(self._redeem().status_code, 200)
        second = self._redeem(slot='10:00 AM')
        self.assertEqual(second.status_code, 409)
        self.assertEqual(Booking.objects.count(), 1)

    def test_no_pass_at_all_is_refused(self):
        self.assertEqual(self._redeem().status_code, 409)
        self.assertFalse(Booking.objects.exists())

    def test_expired_pass_is_refused(self):
        self.give_pass(used=1, days=-1)
        self.assertEqual(self._redeem().status_code, 409)
        self.assertFalse(Booking.objects.exists())

    def test_voided_pass_is_refused(self):
        self.give_pass(used=1, voided=True)
        self.assertEqual(self._redeem().status_code, 409)

    def test_another_patients_pass_is_not_yours(self):
        other = User.objects.create(username='other', mobile='9000000009', role='patient')
        self.give_pass(used=1, user=other)
        self.assertEqual(self._redeem().status_code, 409)

    def test_full_doctor_cannot_be_redeemed_against(self):
        self.give_pass(used=1)
        self.doctor.payment_collection_mode = Doctor.COLLECT_FULL
        self.doctor.save(update_fields=['payment_collection_mode'])
        r = self._redeem()
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Booking.objects.exists())

    def test_a_full_slot_does_not_burn_the_credit(self):
        # The booking rolls back; the credit must roll back with it.
        ap = self.give_pass(used=1)
        with mock.patch('payments.views.check_slot_available_locked',
                        side_effect=__import__('bookings.capacity', fromlist=['x'])
                        .SlotUnavailable('Slot is full.', reason='full')):
            r = self._redeem()
        self.assertEqual(r.status_code, 409)
        ap.refresh_from_db()
        self.assertEqual(ap.used_bookings, 1)
        self.assertFalse(Booking.objects.exists())

    @override_settings(PASS_ENABLED=False)
    def test_kill_switch_stops_redemptions(self):
        self.give_pass(used=1)
        self.assertEqual(self._redeem().status_code, 400)

    def test_unauthenticated_rejected(self):
        anon = APIClient()
        r = anon.post('/api/payment/pass/redeem/',
                      {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
                      format='json')
        self.assertIn(r.status_code, (401, 403))


# ─────────────────────────────────────────────────────────────────────────────
# Spending it on a FULL doctor — a real, paid checkout for the consultation
# fee, never the ₹0 RedeemPassView flow above.
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
class RedeemPassOnFullDoctorTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200, mode=Doctor.COLLECT_FULL)

    @mock.patch('payments.views.create_order')
    def test_the_free_endpoint_refuses_a_full_doctor(self, mock_create):
        self.give_pass(used=1)
        r = self.client.post('/api/payment/pass/redeem/',
                             {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                              'slot': '09:00 AM'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Booking.objects.exists())
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order')
    def test_create_order_refuses_without_an_active_pass(self, mock_create):
        r = self.client.post('/api/payment/create-order/',
                             {'doctorId': self.doctor.id, 'redeemPass': True}, format='json')
        self.assertEqual(r.status_code, 409)
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order',
                return_value={'order_id': 'order_redeem_full', 'key': 'rzp_test_x'})
    def test_create_order_prices_just_the_consultation_fee(self, mock_create):
        self.give_pass(used=1)
        r = self.client.post('/api/payment/create-order/',
                             {'doctorId': self.doctor.id, 'redeemPass': True}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['breakdown']['final_amount'], '200.00')
        self.assertEqual(mock_create.call_args.kwargs['amount_rupees'], Decimal('200.00'))
        self.assertEqual(mock_create.call_args.kwargs['tags']['pass'], 'redeem')

    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    @mock.patch('payments.views.confirm_order_paid')
    def test_verify_spends_the_credit_and_charges_only_the_consultation_fee(self, mock_confirm):
        ap = self.give_pass(used=1)
        mock_confirm.return_value = (True, 'rzp_pay_redeem_full', Decimal('200.00'),
                                     {'plan': 'booking', 'doctor_fee': '200',
                                      'user_id': str(self.user.id),
                                      'collection_mode': 'FULL', 'pass': 'redeem'})
        r = self.client.post('/api/payment/verify/', {
            'order_id': 'order_redeem_full',
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
        }, format='json')
        self.assertEqual(r.status_code, 200, r.content)

        booking = Booking.objects.get()
        self.assertEqual(booking.appointment_pass_id, ap.id)
        self.assertEqual(booking.payment.doctor_fee, Decimal('200.00'))
        self.assertEqual(booking.payment.platform_fee, Decimal('0.00'))
        self.assertEqual(booking.payment.final_amount, Decimal('200.00'))
        ap.refresh_from_db()
        self.assertEqual(ap.used_bookings, 2)
        self.assertEqual(r.json()['pass']['remaining'], 0)

    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    @mock.patch('payments.views.confirm_order_paid')
    def test_a_pass_gone_by_verify_time_is_refunded_not_just_refused(self, mock_confirm):
        # Real money was already captured for the consultation fee by the time
        # verify runs. If the pass has since been fully spent (another tab,
        # another visit), refusing without a refund would keep the patient's
        # money for a visit nobody is getting.
        self.give_pass(used=2)   # nothing left by the time verify runs
        mock_confirm.return_value = (True, 'rzp_pay_redeem_full2', Decimal('200.00'),
                                     {'plan': 'booking', 'doctor_fee': '200',
                                      'user_id': str(self.user.id),
                                      'collection_mode': 'FULL', 'pass': 'redeem'})
        with mock.patch('payments.views.refund_payment',
                        return_value={'id': 'rfnd_pass'}) as mock_refund:
            r = self.client.post('/api/payment/verify/', {
                'order_id': 'order_redeem_full2',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
            }, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json().get('refunded'))
        mock_refund.assert_called_once()
        self.assertEqual(mock_refund.call_args.args[:2], ('rzp_pay_redeem_full2', Decimal('200.00')))
        self.assertFalse(Booking.objects.exists())


# ─────────────────────────────────────────────────────────────────────────────
# What checkout reads
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
class PassStatusTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()

    def test_offer_is_served_even_with_no_pass(self):
        r = self.client.get('/api/payment/pass/')
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data['enabled'])
        self.assertEqual(data['original_price'], '55.00')   # struck-out, display only
        self.assertEqual(data['price'], '40.00')
        self.assertEqual(data['bookings'], 2)
        self.assertEqual(data['days'], 30)
        self.assertIsNone(data['pass'])

    def test_active_pass_is_reported(self):
        self.give_pass(used=1)
        data = self.client.get('/api/payment/pass/').json()
        self.assertEqual(data['pass']['remaining'], 1)
        self.assertEqual(data['pass']['used'], 1)

    def test_spent_and_expired_passes_are_not_reported(self):
        self.give_pass(used=2)
        self.give_pass(used=0, days=-1)
        self.assertIsNone(self.client.get('/api/payment/pass/').json()['pass'])

    @override_settings(PASS_ENABLED=False)
    def test_kill_switch_shows_in_the_offer(self):
        self.assertFalse(self.client.get('/api/payment/pass/').json()['enabled'])

    def test_anonymous_caller_gets_the_offer_with_no_pass(self):
        # Advertised pre-login (e.g. the landing page) — never 401, and never
        # a query for a pass against a user who doesn't exist.
        r = APIClient().get('/api/payment/pass/')
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data['enabled'])
        self.assertEqual(data['price'], '40.00')
        self.assertIsNone(data['pass'])

    @override_settings(PASS_ENABLED=False)
    def test_anonymous_caller_sees_the_kill_switch_too(self):
        # The flag is the real answer for everyone — an anonymous caller is
        # never told the pass is on when it's actually off.
        self.assertFalse(APIClient().get('/api/payment/pass/').json()['enabled'])


# ─────────────────────────────────────────────────────────────────────────────
# Cancellation — the exploit this closes
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
@mock.patch('bookings.views._whatsapp_async', lambda fn, b, label: None)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class PassCancellationTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()

    def _booking(self, ap, *, source=False, days_ahead=3):
        b = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=days_ahead), slot='09:00 AM',
            token=f'TW-T{Booking.objects.count()}', status='CONFIRMED',
            amount=0, appointment_pass=ap)
        Payment.objects.create(booking=b, order_id='', payment_id='', amount=0,
                               status=Payment.PAID, final_amount=Decimal('0.00'))
        if source:
            ap.source_booking = b
            ap.save(update_fields=['source_booking'])
        return b

    def test_cancelling_a_redeemed_visit_gives_the_credit_back(self):
        ap = self.give_pass(used=2)
        b  = self._booking(ap)
        r  = self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['pass'], 'credit_restored')
        ap.refresh_from_db()
        self.assertEqual(ap.used_bookings, 1)
        self.assertTrue(ap.is_active())

    def test_cancelling_the_purchase_voids_the_rest_of_the_pass(self):
        # Otherwise: buy for ₹40, cancel, take the refund, keep a free visit.
        ap = self.give_pass(used=1)
        b  = self._booking(ap, source=True)
        r  = self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['pass'], 'voided')
        ap.refresh_from_db()
        self.assertIsNotNone(ap.voided_at)
        self.assertFalse(ap.is_active())

    def test_cancelling_an_ordinary_booking_is_unaffected(self):
        b = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=3), slot='09:00 AM',
            token='TW-PLAIN', status='CONFIRMED', amount=25)
        Payment.objects.create(booking=b, order_id='o', payment_id='p', amount=25,
                               status=Payment.PAID, final_amount=Decimal('26.00'),
                               platform_fee=Decimal('20.00'))
        with mock.patch('payments.razorpay_utils.refund_payment', return_value={'id': 'rf_1'}):
            r = self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(r.json()['pass'])

    def test_a_free_booking_refunds_nothing_through_the_gateway(self):
        ap = self.give_pass(used=2)
        b  = self._booking(ap)
        with mock.patch('payments.razorpay_utils.refund_payment') as mock_refund:
            r = self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertEqual(r.status_code, 200)
        mock_refund.assert_not_called()


# ─────────────────────────────────────────────────────────────────────────────
# Refunding a pass purchase — only what nobody has spent
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
@mock.patch('bookings.views._whatsapp_async', lambda fn, b, label: None)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class PassRefundShareTests(PassWorldMixin, TestCase):
    """₹40 buys two visits' service fee. Refunding the whole tier on the paid
    booking while the free visit still stands pays for a visit we are going to
    deliver — buy, redeem, cancel, keep the free one, pocket the difference."""

    def setUp(self):
        self.make_actors(fee=120)

    def _buy(self, slot='09:00 AM'):
        with mock.patch('payments.views.confirm_order_paid') as confirm:
            confirm.return_value = (True, 'rzp_buy', Decimal('40.00'),
                                    {'plan': 'booking', 'doctor_fee': '120',
                                     'user_id': str(self.user.id),
                                     'collection_mode': 'SERVICE_ONLY', 'pass': 'buy'})
            r = self.client.post('/api/payment/verify/', {
                'order_id': 'o1',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': slot},
            }, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return Booking.objects.get(payment_id='rzp_buy')

    def _cancel(self, booking):
        with mock.patch('payments.razorpay_utils.refund_payment',
                        return_value={'id': 'rf'}) as refund:
            r = self.client.patch(f'/api/bookings/cancel/{booking.id}/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        return r.json(), refund

    def test_nothing_spent_refunds_the_whole_tier(self):
        purchase = self._cancel(self._buy())
        body, refund = purchase
        # 70% of the full ₹32.40 platform share.
        self.assertEqual(refund.call_args.kwargs['amount_rupees'], Decimal('22.68'))

    def test_free_visit_already_booked_halves_the_refund(self):
        purchase = self._buy()
        r = self.client.post('/api/payment/pass/redeem/',
                             {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                              'slot': '10:00 AM'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        free = Booking.objects.exclude(pk=purchase.pk).get()

        _, refund = self._cancel(purchase)
        # One of two visits is still going to be delivered, so only the other
        # half of the pass fee is refundable: 70% × (32.40 ÷ 2).
        self.assertEqual(refund.call_args.kwargs['amount_rupees'], Decimal('11.34'))

        # The free booking is untouched — the patient keeps the visit they have.
        free.refresh_from_db()
        self.assertEqual(free.status, 'CONFIRMED')
        # Net ₹25.14 for one visit, against ₹26.00 for a single booking: the
        # arbitrage that made this worth doing is gone.
        self.assertAlmostEqual(Decimal('40.00') - Decimal('11.34'), Decimal('28.66'))

    def test_a_cancelled_sibling_does_not_count_as_spent(self):
        purchase = self._buy()
        self.client.post('/api/payment/pass/redeem/',
                         {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                          'slot': '10:00 AM'}, format='json')
        free = Booking.objects.exclude(pk=purchase.pk).get()
        self._cancel(free)                       # nothing was delivered
        _, refund = self._cancel(purchase)
        self.assertEqual(refund.call_args.kwargs['amount_rupees'], Decimal('22.68'))

    def test_an_ordinary_booking_refund_is_unchanged(self):
        b = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=3), slot='09:00 AM',
            token='TW-PLAIN2', status='CONFIRMED', amount=25)
        Payment.objects.create(booking=b, order_id='o', payment_id='p', amount=25,
                               status=Payment.PAID, final_amount=Decimal('26.00'),
                               platform_fee=Decimal('20.00'))
        _, refund = self._cancel(b)
        self.assertEqual(refund.call_args.kwargs['amount_rupees'], Decimal('14.00'))


# ─────────────────────────────────────────────────────────────────────────────
# What the patient is actually told, and the late-cancel window
# ─────────────────────────────────────────────────────────────────────────────
@override_settings(PASS_ENABLED=True)
@mock.patch('bookings.views._whatsapp_async', lambda fn, b, label: None)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class PassCancellationMessageTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()

    def _pass_booking(self, ap):
        b = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=3), slot='09:00 AM',
            token=f'TW-M{Booking.objects.count()}', status='CONFIRMED',
            amount=0, appointment_pass=ap)
        Payment.objects.create(booking=b, order_id='', payment_id='', amount=0,
                               status=Payment.PAID, final_amount=Decimal('0.00'))
        return b

    def test_a_free_visit_is_never_told_no_refund_was_due(self):
        ap = self.give_pass(used=2)
        b  = self._pass_booking(ap)
        with mock.patch('notifications.push.push_to_user') as push:
            self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        body = push.call_args_list[0].kwargs['body']
        self.assertNotIn('No refund was due', body)
        self.assertIn('back on your Appointment Pass', body)
        self.assertIn('1 visit left', body)

    def test_cancelling_the_purchase_says_the_pass_ended(self):
        ap = self.give_pass(used=1)
        b  = self._pass_booking(ap)
        ap.source_booking = b
        ap.save(update_fields=['source_booking'])
        with mock.patch('notifications.push.push_to_user') as push:
            self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertIn('no longer available', push.call_args_list[0].kwargs['body'])

    def test_a_late_cancel_reopens_the_window_once(self):
        ap = self.give_pass(used=2, days=-1)          # already lapsed
        b  = self._pass_booking(ap)
        r  = self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        ap.refresh_from_db()

        self.assertEqual(r.json()['pass'], 'credit_restored')
        self.assertTrue(ap.is_active(), 'the credit came back into a dead pass')
        self.assertGreater(ap.expires_at, timezone.now() + timedelta(days=6))
        self.assertIsNotNone(ap.expiry_extended_at)

        # Second time round it must NOT reopen again, or book-and-cancel keeps a
        # pass alive forever and the expiry the promo relies on never happens.
        ap.expires_at = timezone.now() - timedelta(minutes=1)
        ap.used_bookings = 2
        ap.save()
        b2 = self._pass_booking(ap)
        self.client.patch(f'/api/bookings/cancel/{b2.id}/', {}, format='json')
        ap.refresh_from_db()
        self.assertFalse(ap.is_active())


# ─────────────────────────────────────────────────────────────────────────────
# The expiry nudge
# ─────────────────────────────────────────────────────────────────────────────
class PassExpiryReminderTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()

    def _run(self):
        """Both channels patched. The WhatsApp half is a real outbound call on
        any machine with a token in .env — see CLAUDE.md trap 1."""
        from django.core.management import call_command
        base = 'payments.management.commands.send_pass_expiry_reminders.'
        with mock.patch(base + 'push_pass_expiring') as push, \
             mock.patch(base + 'send_pass_expiring') as wa:
            call_command('send_pass_expiry_reminders')
        return push, wa

    def test_nudges_an_unused_visit_three_days_out(self):
        ap = self.give_pass(used=1, days=2)
        push, wa = self._run()
        push.assert_called_once()
        # WhatsApp is not a fallback the command chooses — it always fires, and
        # for a web-only buyer (every buyer today) it is the only one that lands.
        wa.assert_called_once_with(ap)
        ap.refresh_from_db()
        self.assertTrue(ap.expiry_reminder_sent)

    def test_never_nudges_twice(self):
        self.give_pass(used=1, days=2)
        self._run()
        push, wa = self._run()
        self.assertFalse(push.called)
        self.assertFalse(wa.called)

    def test_leaves_alone_what_it_should(self):
        self.give_pass(used=2, days=2)                 # nothing left to spend
        self.give_pass(used=1, days=20)                # not close enough yet
        self.give_pass(used=1, days=-1)                # already lapsed
        self.give_pass(used=1, days=2, voided=True)    # voided
        push, wa = self._run()
        self.assertFalse(push.called)
        self.assertFalse(wa.called)

    def test_one_unsendable_pass_does_not_strand_the_rest(self):
        # Without the guard the loop dies on the first raise, the flag is never
        # set, and the same row re-breaks the run every 10 minutes forever.
        self.give_pass(used=1, days=2)
        self.give_pass(used=1, days=2, user=User.objects.create(
            username='pat2', mobile='9000000009', role='patient'))
        from django.core.management import call_command
        base = 'payments.management.commands.send_pass_expiry_reminders.'
        with mock.patch(base + 'push_pass_expiring', side_effect=RuntimeError('boom')), \
             mock.patch(base + 'send_pass_expiring'):
            call_command('send_pass_expiry_reminders')
        self.assertEqual(AppointmentPass.objects.filter(expiry_reminder_sent=True).count(), 2)


class PassExpiringWhatsAppTests(PassWorldMixin, TestCase):
    """The WhatsApp half of the nudge, on its own.

    The template is APPROVED, and its live body is not the one first drafted in
    WHATSAPP_TEMPLATES.md §15: "...expires in {{2}} days. You still have {{3}}
    visit(s) remaining." These lock the params to THAT body — params meaning
    the wrong thing is the failure that only shows up on a handset (ROADMAP 4b).
    """

    def setUp(self):
        self.make_actors()

    def _send(self, ap, success=True):
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': success, 'message_id': 'wamid.1',
                                      'error': None if success else '132001'}) as st:
            send_pass_expiring(ap)
        return st

    def test_it_sends_the_pass_template_and_logs_the_send(self):
        ap = self.give_pass(used=1, days=3)
        st = self._send(ap)
        kwargs = st.call_args.kwargs
        self.assertEqual(kwargs['to_mobile'], '9000000001')
        self.assertEqual(kwargs['template_name'], 'pass_expiring')
        # The APPROVED body: "...expires in {{2}} days. You still have {{3}}
        # visit(s) remaining." It previously got "1 free visit" and a date.
        name, days, visits = kwargs['params']
        self.assertEqual(name, 'pat')
        self.assertEqual(days, '3')
        self.assertEqual(visits, '1')

        log = WhatsAppLog.objects.get()
        self.assertEqual(log.event_type, 'pass_expiring')
        self.assertEqual(log.status, 'sent')
        # A pass outlives the booking that bought it, so there is none to point
        # at — the same reason the payout notification leaves this null.
        self.assertIsNone(log.booking)

    def test_two_credits_left_sends_the_count(self):
        st = self._send(self.give_pass(used=0, days=3))
        self.assertEqual(st.call_args.kwargs['params'][2], '2')

    def test_days_round_up_and_never_read_zero(self):
        # The cron's first run inside the window sees ~2.99 days: "3 days".
        ap = self.give_pass(used=1, days=3)
        AppointmentPass.objects.filter(pk=ap.pk).update(
            expires_at=timezone.now() + timedelta(days=2, hours=23, minutes=50))
        ap.refresh_from_db()
        self.assertEqual(self._send(ap).call_args.kwargs['params'][1], '3')
        AppointmentPass.objects.filter(pk=ap.pk).update(
            expires_at=timezone.now() + timedelta(hours=5))
        ap.refresh_from_db()
        WhatsAppLog.objects.all().delete()
        self.assertEqual(self._send(ap).call_args.kwargs['params'][1], '1')

    def test_a_refused_send_is_recorded_not_swallowed(self):
        # An unapproved template comes back 132001; the row is the only way
        # anyone finds out the nudge never landed.
        self._send(self.give_pass(used=1, days=3), success=False)
        log = WhatsAppLog.objects.get()
        self.assertEqual(log.status, 'failed')
        self.assertEqual(log.error, '132001')

    def test_an_opted_out_patient_is_not_messaged(self):
        self.user.whatsapp_opt_in = False
        self.user.save(update_fields=['whatsapp_opt_in'])
        st = self._send(self.give_pass(used=1, days=3))
        self.assertFalse(st.called)
        self.assertFalse(WhatsAppLog.objects.exists())


class ConcurrentCancelTests(TestCase):
    """A double-submitted cancel must restore ONE credit, not two.

    CancelBookingView's `status != 'CONFIRMED'` check is an unlocked read, so
    two concurrent requests both get past it. The refund path is immune (it
    locks the Payment row and re-checks under it) — but a pass-redeemed visit is
    a ₹0 booking with NO Payment to lock, so nothing serialised the two callers
    and `used_bookings -= 1` ran twice, handing back a free visit.

    True concurrency needs Postgres and is skipUnless'd elsewhere, so the
    interleaving is simulated. Since ROADMAP 64b the cancel flips the status
    before its refund call, in one transaction, so the remaining window is
    between the unlocked read and the conditional UPDATE (first test), and a
    racer arriving during the refund call finds nothing to flip (second).
    """

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from hospitals.models import Hospital
        from doctors.models import Doctor
        from payments.models import AppointmentPass
        User = get_user_model()

        self.user = User.objects.create(username='p', mobile='9500000001', role='patient')
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9500000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9500000003', fee=200, slots=['09:00 AM'])
        self.ap = AppointmentPass.objects.create(
            user=self.user, price=Decimal('40.00'), total_bookings=2,
            used_bookings=2, expires_at=AppointmentPass.default_expiry())
        self.booking = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=3), slot='09:00 AM',
            token='TW-CC1', status=Booking.CONFIRMED, amount=0,
            appointment_pass=self.ap)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    @mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
    def test_the_loser_of_a_concurrent_cancel_restores_nothing(self):
        # Since ROADMAP 64b the cancel flips the status BEFORE the refund call,
        # in one transaction, so the window is now between the unlocked status
        # read and the conditional UPDATE: both requests read CONFIRMED, the
        # other one commits its flip (and its credit restore) first, and this
        # one's UPDATE matches nothing. (Before 64b the refund ran first and
        # this test made the other racer win DURING that call — a window the
        # status-first order no longer has; see the next test.)
        from django.shortcuts import get_object_or_404 as real_get

        def _stale_read_then_other_racer_wins(*args, **kwargs):
            stale = real_get(*args, **kwargs)          # this request read CONFIRMED
            Booking.objects.filter(pk=stale.pk).update(status=Booking.CANCELLED)
            self.ap.used_bookings = 1                  # the winner's restore happened
            self.ap.save(update_fields=['used_bookings'])
            return stale

        with mock.patch('bookings.views.get_object_or_404',
                        side_effect=_stale_read_then_other_racer_wins), \
             mock.patch('bookings.views.process_cancellation_refund') as refund:
            res = self.client.patch(f'/api/bookings/cancel/{self.booking.id}/')

        self.assertEqual(res.status_code, 400, res.content)
        refund.assert_not_called()
        self.ap.refresh_from_db()
        self.assertEqual(
            self.ap.used_bookings, 1,
            'the losing request restored a second credit — one cancelled visit '
            'handed back two free visits')

    @mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
    def test_a_racer_arriving_during_the_refund_call_finds_nothing_to_flip(self):
        # The pre-64b window, closed: by the time the refund runs, this request
        # has already flipped the row, so another cancel's conditional UPDATE
        # (or a staff Complete) matches nothing. On Postgres it also waits on
        # this request's row lock first.
        racer = {}

        def _racer_tries_during_refund(booking):
            racer['rows'] = (Booking.objects
                             .filter(pk=booking.pk, status=Booking.CONFIRMED)
                             .update(status=Booking.CANCELLED))
            return None, {'refunded': False, 'reason': 'no_paid_payment'}

        with mock.patch('bookings.views.process_cancellation_refund',
                        side_effect=_racer_tries_during_refund):
            res = self.client.patch(f'/api/bookings/cancel/{self.booking.id}/')

        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(racer['rows'], 0)
        self.ap.refresh_from_db()
        self.assertEqual(self.ap.used_bookings, 1)      # restored exactly once

    @mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
    def test_an_uncontended_cancel_still_restores_exactly_one(self):
        res = self.client.patch(f'/api/bookings/cancel/{self.booking.id}/')
        self.assertEqual(res.status_code, 200, res.content)
        self.ap.refresh_from_db()
        self.assertEqual(self.ap.used_bookings, 1)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.CANCELLED)


@override_settings(PASS_ENABLED=True)
class PassRedeemDoubleTapTests(TestCase):
    """A double-tapped redemption must spend ONE credit, not two.

    The decorator is not decoration: every other class in this file carries it,
    this one did not, and it passed only because PASS_ENABLED used to default to
    True. A test of the pass has to turn the pass on itself rather than inherit
    it from a deployment default it does not control.

    A redemption is a ₹0 booking with a blank payment_id, and the partial unique
    index only covers non-blank ones — so nothing collapsed a repeat the way the
    paid path's unique payment_id does.

    The guard is a WINDOW, not a ban on same-slot bookings: a patient may
    legitimately spend both credits on two family members in one slot, which is
    what booked_for_name exists for.
    """

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from hospitals.models import Hospital
        from doctors.models import Doctor
        from payments.models import AppointmentPass
        User = get_user_model()
        self.user = User.objects.create(username='p', mobile='9900000001', role='patient')
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9900000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9900000003', fee=200, slots=['09:00 AM'], max_per_slot=5)
        self.ap = AppointmentPass.objects.create(
            user=self.user, price=Decimal('40.00'), total_bookings=2,
            used_bookings=0, expires_at=AppointmentPass.default_expiry())
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.date = str(timezone.localdate() + timedelta(days=3))

    def _redeem(self, **extra):
        return self.client.post('/api/payment/pass/redeem/', {
            'booking': {'doctorId': self.doctor.id, 'date': self.date,
                        'slot': '09:00 AM', **extra},
        }, format='json')

    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    def test_a_double_tap_spends_one_credit(self):
        first = self._redeem()
        self.assertEqual(first.status_code, 200, first.content)

        second = self._redeem()          # the same tap, milliseconds later
        self.assertEqual(second.status_code, 409, second.content)

        self.ap.refresh_from_db()
        self.assertEqual(self.ap.used_bookings, 1,
                         'a double-tap burned both credits on one visit')
        self.assertEqual(Booking.objects.filter(appointment_pass=self.ap).count(), 1)

    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    def test_a_second_person_in_the_same_slot_is_still_allowed(self):
        from payments.views import PASS_REDEEM_DEDUPE_SECONDS
        self.assertEqual(self._redeem().status_code, 200)

        # Outside the window: a deliberate second booking, not a double-tap.
        Booking.objects.filter(appointment_pass=self.ap).update(
            created=timezone.now() - timedelta(seconds=PASS_REDEEM_DEDUPE_SECONDS + 5))

        second = self._redeem(bookedForName='Sister', bookedForMobile='9900000004')
        self.assertEqual(second.status_code, 200, second.content)
        self.ap.refresh_from_db()
        self.assertEqual(self.ap.used_bookings, 2)
