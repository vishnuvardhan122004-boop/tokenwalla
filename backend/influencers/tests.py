"""
Influencer promo codes, slice 1 (ROADMAP 81): a patient's FIRST booking with an
approved influencer's code is exactly ₹5.00 cheaper, and the influencer earns
₹5 once that visit is COMPLETED.

Run:  python manage.py test influencers
"""
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from influencers.models import Influencer, InfluencerCommission
from payments.fees import PASS_BUY, compute_fee_breakdown
from payments.models import Payment, Refund
from shops.models import ShopProfile

User = get_user_model()

# Computed, never a literal (CLAUDE.md trap 2); 3 days out clears the 2h cutoff
# at any time of day (trap 3).
FUTURE_DATE = str(timezone.localdate() + timedelta(days=3))


class FeeMathTests(TestCase):
    def test_service_only_is_exactly_five_rupees_less(self):
        normal = compute_fee_breakdown(200, 'SERVICE_ONLY')
        promo = compute_fee_breakdown(200, 'SERVICE_ONLY', influencer=True)
        self.assertEqual(promo['final_amount'], Decimal('21.00'))
        self.assertEqual(normal['final_amount'] - promo['final_amount'], Decimal('5.00'))
        self.assertEqual((promo['platform_fee'], promo['gst_amount']),
                         (Decimal('16.30'), Decimal('3.20')))
        self.assertEqual(promo['influencer_discount'], Decimal('4.23'))
        self.assertEqual(promo['influencer_saving'], Decimal('5.00'))
        self.assertEqual(promo['shop_discount'], Decimal('0.00'))

    def test_full_mode_still_pays_the_doctor_in_full(self):
        normal = compute_fee_breakdown(200, 'FULL')
        promo = compute_fee_breakdown(200, 'FULL', influencer=True)
        self.assertEqual(normal['final_amount'] - promo['final_amount'], Decimal('5.00'))
        self.assertEqual(promo['doctor_fee'], Decimal('200.00'))   # the payout
        self.assertEqual(promo['final_amount'], Decimal('221.00'))

    def test_no_code_is_the_old_price(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY')
        self.assertEqual(b['final_amount'], Decimal('26.00'))
        self.assertEqual((b['influencer_discount'], b['influencer_saving']),
                         (Decimal('0.00'), Decimal('0.00')))

    def test_a_pass_purchase_ignores_the_code(self):
        self.assertEqual(compute_fee_breakdown(200, 'SERVICE_ONLY', PASS_BUY, influencer=True)
                         ['final_amount'], Decimal('40.00'))

    def test_a_shop_and_a_code_never_stack(self):
        with self.assertRaises(ValueError):
            compute_fee_breakdown(200, 'SERVICE_ONLY', shop=True, influencer=True)


class World:
    def setUp(self):
        cache.clear()   # throttles are shared across the whole suite
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hindupur', mobile='9000000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000003', fee=200, slots=['09:00 AM', '10:00 AM', '11:00 AM'],
            payment_collection_mode=Doctor.COLLECT_SERVICE_ONLY)
        self.patient = User.objects.create(
            username='9222200001', mobile='9222200001', first_name='Sita', role='patient')
        self.inf_user = User.objects.create(
            username='9333300001', mobile='9333300001', first_name='Insta', role='patient')
        self.inf = Influencer.objects.create(
            user=self.inf_user, instagram_id='insta_star', code='STAR5',
            status=Influencer.ACTIVE)
        self.client = APIClient()
        self.client.force_authenticate(self.patient)

    def order(self, **extra):
        return self.client.post('/api/payment/create-order/', {
            'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM',
            **extra}, format='json')

    def verify(self, tags=None, amount='21.00', payment='pay_promo1', slot='09:00 AM'):
        base = {'plan': 'booking', 'doctor_id': str(self.doctor.id), 'doctor_fee': '200',
                'user_id': str(self.patient.id), 'collection_mode': 'SERVICE_ONLY',
                'pass': '', 'priority_fee': '0', 'influencer': str(self.inf.id),
                **(tags or {})}
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, payment, Decimal(amount), base)):
            return self.client.post('/api/payment/verify/', {
                'order_id': 'o',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': slot},
            }, format='json')


@override_settings(INFLUENCER_CODES_ENABLED=True)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class CheckoutTests(World, TestCase):
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_first_booking_with_a_code_pays_21_and_the_order_is_tagged(self, mock_create):
        r = self.order(promoCode='star5')           # case never matters
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['amount'], '21.00')
        self.assertEqual(r.json()['breakdown']['influencer_saving'], '5.00')
        self.assertEqual(mock_create.call_args.kwargs['amount_rupees'], Decimal('21.00'))
        self.assertEqual(mock_create.call_args.kwargs['tags']['influencer'], str(self.inf.id))

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_no_code_is_unchanged_and_carries_no_influencer_tag(self, mock_create):
        r = self.order()
        self.assertEqual(r.json()['amount'], '26.00')
        self.assertNotIn('influencer', mock_create.call_args.kwargs['tags'])

    @override_settings(INFLUENCER_CODE_USES=1)   # the original first-booking rule
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_every_refusal_is_plain_and_creates_no_order(self, mock_create):
        # unknown code
        r = self.order(promoCode='NOPE')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_invalid'))
        # not yet approved, and rejected
        for status in (Influencer.PENDING, Influencer.REJECTED):
            Influencer.objects.filter(pk=self.inf.pk).update(status=status)
            r = self.order(promoCode='STAR5')
            self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_invalid'), status)
        Influencer.objects.filter(pk=self.inf.pk).update(status=Influencer.ACTIVE)
        # with a pass
        with override_settings(PASS_ENABLED=True):
            r = self.order(promoCode='STAR5', buyPass=True)
            self.assertEqual(r.json()['code'], 'promo_with_pass')
        # an earlier booking
        Booking.objects.create(user=self.patient, doctor=self.doctor, hospital=self.hospital,
                               date=timezone.localdate(), slot='10:00 AM',
                               status=Booking.COMPLETED)
        r = self.order(promoCode='STAR5')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_not_first'))
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_create_order_refuses_the_influencers_own_code(self, mock_create):
        self.client.force_authenticate(self.inf_user)
        r = self.order(promoCode='STAR5')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_own'))
        mock_create.assert_not_called()

    @override_settings(INFLUENCER_CODES_ENABLED=False)
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_flag_off_refuses_every_code_at_the_old_price(self, mock_create):
        r = self.order(promoCode='STAR5')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_off'))
        mock_create.assert_not_called()

    @override_settings(INFLUENCER_CODE_USES=1)   # the original first-booking rule
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_a_cancelled_earlier_booking_does_not_spend_the_first_booking(self, _):
        Booking.objects.create(user=self.patient, doctor=self.doctor, hospital=self.hospital,
                               date=timezone.localdate(), slot='10:00 AM',
                               status=Booking.CANCELLED)
        self.assertEqual(self.order(promoCode='STAR5').status_code, 200)

    # ── 5 uses per patient per code (Vishnu 2026-11-24) ─────────────────────
    def coded_booking(self, user=None, status=Booking.COMPLETED, influencer=None, **kw):
        self._n = getattr(self, '_n', 0) + 1
        b = Booking.objects.create(user=user or self.patient, doctor=self.doctor, hospital=self.hospital,
                                   date=timezone.localdate(), slot='10:00 AM', status=status,
                                   token=f'TW-C{self._n}', **kw)
        Payment.objects.create(booking=b, order_id=f'o{b.id}', amount=2100, status=Payment.PAID,
                               influencer=influencer or self.inf)
        return b

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_a_patient_who_booked_before_can_still_use_a_code(self, _):
        Booking.objects.create(user=self.patient, doctor=self.doctor, hospital=self.hospital,
                               date=timezone.localdate(), slot='10:00 AM', status=Booking.COMPLETED)
        self.assertEqual(self.order(promoCode='STAR5').json()['amount'], '21.00')

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_the_code_works_five_times_then_says_used_up(self, mock_create):
        for _ in range(4):
            self.coded_booking()
        self.assertEqual(self.order(promoCode='STAR5').status_code, 200)    # the 5th
        self.coded_booking()
        r = self.order(promoCode='STAR5')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_used_up'))
        self.assertEqual(r.json()['message'], "You've already used this code 5 times.")

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_a_cancelled_booking_gives_the_use_back(self, _):
        for _ in range(4):
            self.coded_booking()
        self.coded_booking(status=Booking.CANCELLED)
        self.assertEqual(self.order(promoCode='STAR5').status_code, 200)

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_another_influencers_code_has_its_own_five(self, _):
        other_user = User.objects.create(username='9333300002', mobile='9333300002', role='patient')
        other = Influencer.objects.create(user=other_user, code='LATA5', instagram_id='lata',
                                          status=Influencer.ACTIVE)
        for _ in range(5):
            self.coded_booking()
        self.assertEqual(self.order(promoCode='STAR5').json()['code'], 'promo_used_up')
        self.assertEqual(self.order(promoCode='LATA5').status_code, 200)
        self.assertEqual(other.code, 'LATA5')

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_booking_for_someone_else_counts_their_uses(self, _):
        relative = User.objects.create(username='9444400001', mobile='9444400001', role='patient')
        for _ in range(5):
            self.coded_booking(user=relative)
        r = self.order(promoCode='STAR5', bookedForName='Amma', bookedForMobile='9444400001')
        self.assertEqual(r.json()['code'], 'promo_used_up')

    @override_settings(INFLUENCER_CODE_USES=2)
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_the_railway_number_sets_the_limit(self, _):
        self.coded_booking(); self.coded_booking()
        r = self.order(promoCode='STAR5')
        self.assertEqual(r.json()['message'], "You've already used this code 2 times.")

    @override_settings(INFLUENCER_CODE_USES=1)   # the original first-booking rule
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_booking_for_someone_else_cannot_dodge_it(self, _):
        # The relative already has a token at this hospital under their own number.
        relative = User.objects.create(username='9444400001', mobile='9444400001',
                                       first_name='Amma', role='patient')
        Booking.objects.create(user=relative, doctor=self.doctor, hospital=self.hospital,
                               date=timezone.localdate(), slot='10:00 AM',
                               status=Booking.CONFIRMED)
        r = self.order(promoCode='STAR5', bookedForName='Amma', bookedForMobile='9444400001')
        self.assertEqual(r.json()['code'], 'promo_not_first')

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_a_shop_cannot_use_a_code(self, mock_create):
        shop = User.objects.create(username='9111100001', mobile='9111100001',
                                   first_name='Ravi', role='shop')
        ShopProfile.objects.create(user=shop, shop_name='Sri Xerox', owner_name='Ravi',
                                   address='x', city='Hindupur', status=ShopProfile.ACTIVE)
        self.client.force_authenticate(shop)
        r = self.order(promoCode='STAR5', patient_name='Lakshmi', patient_mobile='9876500001',
                       whatsapp_consent=True)
        self.assertEqual((r.status_code, r.json().get('code')), (400, 'promo_not_for_shop'))
        mock_create.assert_not_called()


@override_settings(INFLUENCER_CODES_ENABLED=True)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class VerifyTests(World, TestCase):
    def test_a_tagged_order_books_at_21_and_records_whose_code(self):
        r = self.verify()
        self.assertEqual(r.status_code, 200, r.content)
        p = Payment.objects.get()
        self.assertEqual((p.final_amount, p.platform_fee, p.influencer_discount),
                         (Decimal('21.00'), Decimal('16.30'), Decimal('4.23')))
        self.assertEqual(p.influencer_id, self.inf.id)

    def test_a_tagged_order_paid_at_the_full_price_is_refused(self):
        r = self.verify(amount='26.00')
        self.assertEqual((r.status_code, r.json()['message']), (400, 'Payment amount mismatch.'))
        self.assertFalse(Payment.objects.exists())

    def test_a_cheaper_payment_than_the_tags_say_is_refused(self):
        r = self.verify(tags={'influencer': ''}, amount='21.00')
        self.assertEqual(r.status_code, 400)

    def test_verify_still_honours_a_code_switched_off_after_the_order(self):
        with override_settings(INFLUENCER_CODES_ENABLED=False):
            self.assertEqual(self.verify().status_code, 200)

    def test_a_deleted_code_still_books_with_no_owner(self):
        self.inf.delete()
        r = self.verify(tags={'influencer': '9999'})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(Payment.objects.get().influencer_id)


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class CommissionTests(World, TestCase):
    def book(self, payment='pay_promo1', slot='09:00 AM', amount='21.00', **tags):
        self.assertEqual(self.verify(tags=tags or None, payment=payment, slot=slot,
                                     amount=amount).status_code, 200)
        return Booking.objects.order_by('-id').first()

    def nightly(self):
        call_command('run_daily_payouts', stdout=StringIO())

    def test_a_completed_visit_earns_five_rupees_once(self):
        b = self.book()
        self.nightly()
        self.assertFalse(InfluencerCommission.objects.exists())   # not completed yet
        Booking.objects.filter(pk=b.pk).update(status=Booking.COMPLETED)
        self.nightly()
        self.nightly()                                            # a rerun adds nothing
        c = InfluencerCommission.objects.get()
        self.assertEqual((c.influencer_id, c.booking_id, c.amount),
                         (self.inf.id, b.id, Decimal('5.00')))

    def test_cancelled_no_show_and_refunded_visits_earn_nothing(self):
        b1 = self.book('pay_a', '09:00 AM')
        Booking.objects.filter(pk=b1.pk).update(status=Booking.CANCELLED)
        b2 = self.book('pay_b', '10:00 AM')
        Booking.objects.filter(pk=b2.pk).update(status=Booking.NO_SHOW)
        self.nightly()
        self.assertFalse(InfluencerCommission.objects.exists())

    def test_a_refund_before_the_night_run_earns_nothing(self):
        b = self.book()
        Booking.objects.filter(pk=b.pk).update(status=Booking.COMPLETED)
        Refund.objects.create(payment=b.payment, refund_percentage=Decimal('1.00'),
                              doctor_loss=Decimal('0'), platform_loss=Decimal('16.30'),
                              razorpay_refund_id='r1')
        self.nightly()
        self.assertFalse(InfluencerCommission.objects.exists())

    @override_settings(INFLUENCER_CODE_USES=1)   # the original rule
    def test_one_commission_per_patient_even_if_two_discounted_orders_got_paid(self):
        b1 = self.book('pay_a', '09:00 AM')
        b2 = self.book('pay_b', '10:00 AM')       # raced past the first-booking check
        Booking.objects.filter(pk__in=[b1.pk, b2.pk]).update(status=Booking.COMPLETED)
        self.nightly()
        self.assertEqual(InfluencerCommission.objects.count(), 1)
        self.assertEqual(InfluencerCommission.objects.get().booking_id, b1.id)

    def test_each_completed_visit_earns_up_to_five_per_patient(self):
        slots = ['09:00 AM', '10:00 AM', '11:00 AM']
        booked = []
        for i in range(6):        # six discounted orders paid before any was booked
            self.doctor.slots = slots + [f'0{i + 1}:30 PM']
            self.doctor.save()
            booked.append(self.book(f'pay_{i}', f'0{i + 1}:30 PM'))
        Booking.objects.filter(pk__in=[b.pk for b in booked]).update(status=Booking.COMPLETED)
        self.nightly()
        self.nightly()
        rows = InfluencerCommission.objects.order_by('booking_id')
        self.assertEqual([r.booking_id for r in rows], [b.id for b in booked[:5]])
        self.assertTrue(all(r.amount == Decimal('5.00') for r in rows))

    def test_a_booking_with_no_code_never_earns_anyone_anything(self):
        b = self.book(amount='26.00', influencer='')
        Booking.objects.filter(pk=b.pk).update(status=Booking.COMPLETED)
        self.nightly()
        self.assertFalse(InfluencerCommission.objects.exists())


@override_settings(INFLUENCER_CODES_ENABLED=True)
class CheckCodeEndpointTests(World, TestCase):
    def check(self, **body):
        return self.client.post('/api/influencers/check-code/', body, format='json')

    def test_a_good_code_says_so(self):
        r = self.check(code=' star5 ')
        self.assertEqual((r.status_code, r.json()['valid'], r.json()['code']),
                         (200, True, 'STAR5'))
        self.assertEqual((r.json()['saving'], r.json()['message'], r.json()['uses_left']),
                         ('5.00', 'Code applied. You save ₹5. You can use it on 4 more bookings '
                          'after this one.', 4))

    def test_it_says_how_many_uses_are_left(self):
        # Sita's 3rd booking with the code, then her 5th.
        def used(n):
            for i in range(n):
                b = Booking.objects.create(user=self.patient, doctor=self.doctor, hospital=self.hospital,
                                           date=timezone.localdate(), slot='10:00 AM',
                                           status=Booking.COMPLETED, token=f'TW-U{used.n}')
                used.n += 1
                Payment.objects.create(booking=b, order_id=f'u{b.id}', amount=2100,
                                       status=Payment.PAID, influencer=self.inf)
        used.n = 0
        used(2)
        self.assertTrue(self.check(code='STAR5').json()['message'].endswith(
            'You can use it on 2 more bookings after this one.'))
        used(1)
        self.assertTrue(self.check(code='STAR5').json()['message'].endswith(
            'You can use it on 1 more booking after this one.'))
        used(1)
        r = self.check(code='STAR5').json()
        self.assertEqual((r['uses_left'], r['message']),
                         (0, 'Code applied. You save ₹5. This is your last booking with this code.'))

    @override_settings(INFLUENCER_CODE_USES=1)
    def test_the_first_booking_rule_says_nothing_about_uses(self):
        r = self.check(code='STAR5').json()
        self.assertEqual((r['uses_left'], r['message']), (None, 'Code applied. You save ₹5.'))

    def test_bad_codes_get_a_plain_message(self):
        r = self.check(code='NOPE')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_invalid'))
        self.assertEqual(self.check(code='').status_code, 400)

    def test_an_influencer_cannot_use_their_own_code(self):
        self.client.force_authenticate(self.inf_user)
        r = self.check(code='STAR5')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_own'))
        self.assertEqual(r.json()['message'], "You can't use your own code.")

    def test_nor_book_a_token_for_the_influencer_with_it(self):
        r = self.check(code='STAR5', bookedForMobile=self.inf_user.mobile)
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_own'))

    def test_it_needs_a_login_and_writes_nothing(self):
        self.client.force_authenticate(None)
        self.assertIn(self.check(code='STAR5').status_code, (401, 403))
        self.assertFalse(InfluencerCommission.objects.exists())


class PromoBoxFlagTests(TestCase):
    """Checkout reads /payment/pass/ already; its `promo_codes_enabled` decides
    whether the promo box shows. It must follow INFLUENCER_CODES_ENABLED."""

    def setUp(self):
        cache.clear()

    def test_off_by_default(self):
        with override_settings(INFLUENCER_CODES_ENABLED=False):
            self.assertIs(self.client.get('/api/payment/pass/').json()['promo_codes_enabled'], False)

    def test_on_with_the_flag(self):
        with override_settings(INFLUENCER_CODES_ENABLED=True):
            self.assertIs(self.client.get('/api/payment/pass/').json()['promo_codes_enabled'], True)
