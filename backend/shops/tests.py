"""
Stationery shops (ROADMAP 72): a shop books a token for a walk-in customer and
pays exactly ₹5.00 less than a patient would.

Run:  python manage.py test shops
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import compute_fee_breakdown
from payments.models import Payment
from shops.models import ShopProfile

User = get_user_model()

# Computed, never a literal (CLAUDE.md trap 2); 3 days out clears the 2h cutoff
# at any time of day (trap 3).
FUTURE_DATE = str(timezone.localdate() + timedelta(days=3))
CUSTOMER = '9876500001'


class ShopWorld:
    def setUp(self):
        cache.clear()   # throttles are shared across the whole suite
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hindupur', mobile='9000000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000003', fee=200, slots=['09:00 AM', '10:00 AM'],
            payment_collection_mode=Doctor.COLLECT_SERVICE_ONLY)
        self.shop_user = User.objects.create(
            username='9111100001', mobile='9111100001', first_name='Ravi', role='shop')
        self.profile = ShopProfile.objects.create(
            user=self.shop_user, shop_name='Sri Xerox', owner_name='Ravi',
            address='Near hospital', city='Hindupur', status=ShopProfile.ACTIVE)
        self.client = APIClient()
        self.client.force_authenticate(self.shop_user)

    def body(self, **extra):
        return {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM',
                'patient_name': 'Lakshmi', 'patient_mobile': CUSTOMER,
                'whatsapp_consent': True, **extra}

    def order(self, **extra):
        return self.client.post('/api/payment/create-order/', self.body(**extra), format='json')

    def verify(self, tags=None, amount='20.37', payment='pay_shop1'):
        base = {'plan': 'booking', 'doctor_id': str(self.doctor.id), 'doctor_fee': '200',
                'user_id': str(self.shop_user.id), 'collection_mode': 'SERVICE_ONLY',
                'pass': '', 'priority_fee': '0', 'shop': '1',
                'shop_id': str(self.shop_user.id), 'patient_name': 'Lakshmi',
                'patient_mobile': CUSTOMER, 'patient_consent': '1', **(tags or {})}
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, payment, Decimal(amount), base)):
            return self.client.post('/api/payment/verify/', {
                'order_id': 'o',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                            'slot': '09:00 AM'},
            }, format='json')


class ShopFeeMathTests(TestCase):
    def test_service_only_is_exactly_five_rupees_less(self):
        normal = compute_fee_breakdown(200, 'SERVICE_ONLY')
        shop = compute_fee_breakdown(200, 'SERVICE_ONLY', shop=True)
        self.assertEqual(shop['final_amount'], Decimal('20.37'))
        self.assertEqual(normal['final_amount'] - shop['final_amount'], Decimal('5.00'))
        self.assertEqual(shop['platform_fee'], Decimal('15.76'))
        self.assertEqual(shop['gst_amount'], Decimal('3.11'))
        self.assertEqual(shop['shop_discount'], Decimal('4.24'))
        self.assertEqual(shop['shop_saving'], Decimal('5.00'))

    def test_full_is_exactly_five_rupees_less_and_the_doctors_fee_is_untouched(self):
        normal = compute_fee_breakdown(200, 'FULL')
        shop = compute_fee_breakdown(200, 'FULL', shop=True)
        self.assertEqual(normal['final_amount'] - shop['final_amount'], Decimal('5.00'))
        self.assertEqual(shop['doctor_fee'], Decimal('200.00'))   # the payout
        self.assertEqual(shop['final_amount'], Decimal('220.37'))

    def test_no_shop_is_the_old_price_and_reports_no_saving(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY')
        self.assertEqual(b['final_amount'], Decimal('25.37'))
        self.assertEqual((b['shop_discount'], b['shop_saving']), (Decimal('0.00'), Decimal('0.00')))

    def test_a_pass_purchase_ignores_shop(self):
        from payments.fees import PASS_BUY
        self.assertEqual(compute_fee_breakdown(200, 'SERVICE_ONLY', PASS_BUY, shop=True)
                         ['final_amount'], Decimal('35.00'))


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class ShopCheckoutTests(ShopWorld, TestCase):
    @override_settings(SHOP_DISCOUNT_ENABLED=True)
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_active_shop_with_flag_on_pays_20_37_and_the_order_is_tagged(self, mock_create):
        r = self.order()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['amount'], '20.37')
        self.assertEqual(r.json()['breakdown']['shop_saving'], '5.00')
        # ROADMAP 72c: the normal bill rides along for the "Customer price" lines.
        full = r.json()['customer_breakdown']
        self.assertEqual((full['platform_fee'], full['gst_amount'], full['final_amount']),
                         ('20.00', '3.87', '25.37'))
        self.assertEqual(mock_create.call_args.kwargs['amount_rupees'], Decimal('20.37'))
        tags = mock_create.call_args.kwargs['tags']
        self.assertEqual(tags['shop'], '1')
        self.assertEqual(tags['shop_id'], str(self.shop_user.id))
        self.assertEqual((tags['patient_name'], tags['patient_mobile'], tags['patient_consent']),
                         ('Lakshmi', CUSTOMER, '1'))

    @override_settings(SHOP_DISCOUNT_ENABLED=False)
    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_flag_off_the_shop_still_books_at_full_price(self, mock_create):
        r = self.order()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['amount'], '25.37')
        self.assertEqual(r.json()['breakdown']['shop_saving'], '0.00')
        self.assertEqual(mock_create.call_args.kwargs['tags']['shop'], '')

    @override_settings(SHOP_DISCOUNT_ENABLED=True)
    @mock.patch('payments.views.create_order')
    def test_pending_and_rejected_shops_cannot_book(self, mock_create):
        for status in (ShopProfile.PENDING, ShopProfile.REJECTED):
            ShopProfile.objects.filter(pk=self.profile.pk).update(status=status)
            r = self.order()
            self.assertEqual(r.status_code, 403, status)
            self.assertEqual(r.json()['code'], 'shop_not_active')
        mock_create.assert_not_called()

    @override_settings(SHOP_DISCOUNT_ENABLED=True, PASS_ENABLED=True)
    @mock.patch('payments.views.create_order')
    def test_a_shop_cannot_buy_a_pass_scan_priority_or_reschedule(self, mock_create):
        self.doctor.priority_fee = 50
        self.doctor.save(update_fields=['priority_fee'])
        for extra in ({'buyPass': True}, {'redeemPass': True}, {'priority': True},
                      {'scanId': 1}):
            self.assertEqual(self.order(**extra).status_code, 400, extra)
        # A fixed-amount plan (the paid reschedule) has no doctorId.
        r = self.client.post('/api/payment/create-order/',
                             {'amount': 5, 'booking_id': 1, **{'date': FUTURE_DATE}},
                             format='json')
        self.assertEqual(r.status_code, 400)
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order')
    def test_customer_details_are_validated_and_a_non_patient_mobile_refused(self, mock_create):
        self.assertEqual(self.order(patient_name='').status_code, 400)
        self.assertEqual(self.order(patient_mobile='12345').status_code, 400)
        self.assertEqual(self.client.post('/api/payment/create-order/', {
            'doctorId': self.doctor.id, 'patient_name': 'X Y', 'patient_mobile': CUSTOMER,
        }, format='json').status_code, 400)                       # no date / slot
        for mobile in ('9000000002', '9111100001'):
            User.objects.get_or_create(mobile=mobile, defaults={
                'username': mobile, 'role': 'hospital' if mobile.endswith('2') else 'shop'})
        r = self.order(patient_mobile='9000000002')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.order(patient_mobile='9111100001').status_code, 400)
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order')
    def test_a_full_slot_is_refused_before_payment(self, mock_create):
        self.doctor.max_per_slot = 1
        self.doctor.save(update_fields=['max_per_slot'])
        Booking.objects.create(user=self.shop_user, doctor=self.doctor, hospital=self.hospital,
                               date=FUTURE_DATE, slot='09:00 AM', token='T1', status='CONFIRMED')
        self.assertEqual(self.order().status_code, 409)
        mock_create.assert_not_called()

    def test_a_patient_order_never_carries_shop_tags_or_price(self):
        patient = User.objects.create(username='9222200001', mobile='9222200001', role='patient')
        c = APIClient()
        c.force_authenticate(patient)
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as mock_create:
            with override_settings(SHOP_DISCOUNT_ENABLED=True):
                r = c.post('/api/payment/create-order/', {
                    'doctorId': self.doctor.id, 'shop': True, 'shop_id': self.shop_user.id,
                    'patient_name': 'x y', 'patient_mobile': CUSTOMER}, format='json')
        self.assertEqual(r.json()['amount'], '25.37')
        self.assertNotIn('shop_id', mock_create.call_args.kwargs['tags'])
        self.assertNotIn('customer_breakdown', r.json())   # patient response unchanged


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class ShopVerifyAndCancelTests(ShopWorld, TestCase):
    def test_verify_books_on_the_customer_with_the_shop_recorded(self):
        r = self.verify()
        self.assertEqual(r.status_code, 200, r.content)
        b = Booking.objects.get()
        customer = User.objects.get(mobile=CUSTOMER)
        self.assertEqual(b.user_id, customer.id)
        self.assertEqual(customer.role, 'patient')
        self.assertTrue(customer.whatsapp_opt_in)
        self.assertFalse(customer.has_usable_password())
        self.assertEqual(b.booked_by_shop_id, self.shop_user.id)
        self.assertEqual(b.patient_display_name, 'Lakshmi')
        self.assertEqual(b.payment.shop_discount, Decimal('4.24'))
        self.assertEqual(b.payment.final_amount, Decimal('20.37'))
        self.assertEqual(b.payment.platform_fee, Decimal('15.76'))
        self.assertEqual(r.json()['booking']['id'], b.id)
        # A retried verify serves the same booking, no second one.
        self.assertEqual(self.verify().status_code, 200)
        self.assertEqual(Booking.objects.count(), 1)

    def test_an_existing_patient_keeps_their_own_whatsapp_setting(self):
        User.objects.create(username=CUSTOMER, mobile=CUSTOMER, first_name='Lakshmi',
                            role='patient', whatsapp_opt_in=False)
        self.verify()
        self.assertFalse(User.objects.get(mobile=CUSTOMER).whatsapp_opt_in)
        self.assertEqual(Booking.objects.get().patient_display_name, 'Lakshmi')

    def test_no_consent_new_account_is_opted_out(self):
        self.verify({'patient_consent': ''})
        self.assertFalse(User.objects.get(mobile=CUSTOMER).whatsapp_opt_in)

    def test_the_paid_sum_must_match_the_tags(self):
        # Tags say shop price but the full price was paid (or the reverse).
        self.assertEqual(self.verify(amount='25.37').status_code, 400)
        self.assertEqual(self.verify({'shop': ''}, amount='20.37').status_code, 400)
        self.assertFalse(Booking.objects.exists())

    def test_the_price_follows_the_tags_not_the_flag_at_verify_time(self):
        with override_settings(SHOP_DISCOUNT_ENABLED=False):
            self.assertEqual(self.verify().status_code, 200)

    def test_another_account_cannot_redeem_a_shops_order(self):
        other = User.objects.create(username='9333300001', mobile='9333300001', role='shop')
        self.client.force_authenticate(other)
        self.assertEqual(self.verify().status_code, 403)

    @mock.patch('payments.views.refund_payment', return_value={'id': 'rf_1'})
    def test_a_mobile_that_turned_into_a_hospital_account_is_refunded_not_stranded(self, mock_refund):
        User.objects.create(username=CUSTOMER, mobile=CUSTOMER, role='hospital')
        r = self.verify()
        self.assertEqual(r.status_code, 409)
        self.assertTrue(r.json()['refunded'])
        mock_refund.assert_called_once()
        self.assertFalse(Booking.objects.exists())

    @mock.patch('payments.views.refund_payment', return_value={'id': 'rf_1'})
    def test_a_slot_that_filled_is_refunded_and_leaves_no_stray_account(self, mock_refund):
        self.doctor.max_per_slot = 1
        self.doctor.save(update_fields=['max_per_slot'])
        Booking.objects.create(user=self.shop_user, doctor=self.doctor, hospital=self.hospital,
                               date=FUTURE_DATE, slot='09:00 AM', token='T1', status='CONFIRMED')
        self.assertEqual(self.verify().status_code, 409)
        mock_refund.assert_called_once()
        self.assertFalse(User.objects.filter(mobile=CUSTOMER).exists())

    def _booked(self):
        self.verify()
        return Booking.objects.get()

    def test_a_patient_cannot_cancel_a_shop_booking(self):
        b = self._booked()
        c = APIClient()
        c.force_authenticate(b.user)
        with mock.patch('payments.razorpay_utils.refund_payment') as mock_refund:
            r = c.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()['code'], 'shop_booking')
        self.assertIn('Sri Xerox', r.json()['message'])
        mock_refund.assert_not_called()
        b.refresh_from_db()
        self.assertEqual(b.status, 'CONFIRMED')

    def test_the_shop_can_cancel_and_the_refund_follows_the_normal_tiers(self):
        b = self._booked()
        with mock.patch('payments.razorpay_utils.refund_payment',
                        return_value={'id': 'rf_2'}) as mock_refund:
            r = self.client.patch(f'/api/bookings/cancel/{b.id}/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        mock_refund.assert_called_once()
        b.refresh_from_db()
        self.assertEqual(b.status, 'CANCELLED')
        # 70% of the discounted platform fee (15.76), never of the full ₹20.
        self.assertEqual(r.json()['refund']['amount'], '11.03')

    def test_a_shop_cannot_cancel_another_shops_booking(self):
        b = self._booked()
        other = User.objects.create(username='9333300001', mobile='9333300001', role='shop')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.patch(f'/api/bookings/cancel/{b.id}/', {},
                                           format='json').status_code, 404)


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class ShopAccountTests(ShopWorld, TestCase):
    def _register(self, **extra):
        body = {'shop_name': 'New Xerox', 'owner_name': 'Suresh', 'mobile': '9444400001',
                'password': 'Strong#Pass91', 'address': 'Main road', 'city': 'Hindupur',
                'role': 'admin', **extra}
        with mock.patch('shops.views.check_otp_proof', return_value=True):
            return APIClient().post('/api/shops/register/', body, format='json')

    def test_register_creates_a_pending_shop_and_sets_the_role_on_the_server(self):
        r = self._register()
        self.assertEqual(r.status_code, 201, r.content)
        u = User.objects.get(mobile='9444400001')
        self.assertEqual(u.role, 'shop')                 # `role: admin` in the body is ignored
        self.assertEqual(u.shop_profile.status, ShopProfile.PENDING)
        self.assertNotIn('access', r.json())
        self.assertTrue(u.check_password('Strong#Pass91'))

    def test_register_needs_otp_proof_a_free_mobile_and_a_good_password(self):
        r = APIClient().post('/api/shops/register/', {'mobile': '9444400002'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self._register(mobile='9111100001').status_code, 400)
        self.assertEqual(self._register(password='abc').status_code, 400)
        self.assertEqual(self._register(city='').status_code, 400)

    def test_register_stores_the_shop_type_and_missing_means_stationery(self):
        """ROADMAP 72d: a medical store signs up on the same page."""
        self.assertEqual(self._register(shop_type='medical').status_code, 201)
        medical = User.objects.get(mobile='9444400001').shop_profile
        self.assertEqual(medical.shop_type, ShopProfile.MEDICAL)
        # An old web tab sends no type: it registers as stationery.
        self.assertEqual(self._register(mobile='9444400003').status_code, 201)
        self.assertEqual(User.objects.get(mobile='9444400003').shop_profile.shop_type,
                         ShopProfile.STATIONERY)
        r = self._register(mobile='9444400004', shop_type='bakery')
        self.assertEqual(r.status_code, 400)
        self.assertIn('shop_type', r.json())
        self.assertFalse(User.objects.filter(mobile='9444400004').exists())

    def test_me_and_the_admin_list_return_the_shop_type(self):
        self.assertEqual(self.client.get('/api/shops/me/').json()['shop_type'], 'stationery')
        profile = self.shop_user.shop_profile
        profile.shop_type = ShopProfile.MEDICAL
        profile.save(update_fields=['shop_type'])
        self.assertEqual(self.client.get('/api/shops/me/').json()['shop_type'], 'medical')
        admin = APIClient()
        admin.force_authenticate(User.objects.create(
            username='9777700002', mobile='9777700002', role='admin'))
        self.assertEqual([s['shop_type'] for s in admin.get('/api/shops/list/').json()['results']],
                         ['medical'])

    def test_admin_approves_and_rejects_and_nobody_else_can(self):
        pending = ShopProfile.objects.create(
            user=User.objects.create(username='9555500001', mobile='9555500001', role='shop'),
            shop_name='P', owner_name='P', address='a', city='c')
        url = f'/api/shops/{pending.id}/review/'
        self.assertEqual(self.client.post(url, {'action': 'approve'}, format='json').status_code, 403)
        patient = APIClient()
        patient.force_authenticate(User.objects.create(
            username='9666600001', mobile='9666600001', role='patient'))
        self.assertEqual(patient.post(url, {'action': 'approve'}, format='json').status_code, 403)

        admin = APIClient()
        admin.force_authenticate(User.objects.create(
            username='9777700001', mobile='9777700001', role='admin'))
        self.assertEqual(admin.post(url, {'action': 'bogus'}, format='json').status_code, 400)
        self.assertEqual(admin.post(url, {'action': 'approve'}, format='json').status_code, 200)
        pending.refresh_from_db()
        self.assertEqual(pending.status, ShopProfile.ACTIVE)
        self.assertIsNotNone(pending.reviewed_at)
        admin.post(url, {'action': 'reject'}, format='json')
        pending.refresh_from_db()
        self.assertEqual(pending.status, ShopProfile.REJECTED)

        r = admin.get('/api/shops/list/?status=rejected')
        self.assertEqual(r.json()['counts'], {'pending': 0, 'active': 1, 'rejected': 1})
        self.assertEqual([s['shop_name'] for s in r.json()['results']], ['P'])
        self.assertEqual(self.client.get('/api/shops/list/').status_code, 403)

    @override_settings(SHOP_DISCOUNT_ENABLED=True)
    def test_me_reports_status_flag_and_this_months_numbers(self):
        for mobile, name in (('9888800001', 'Lakshmi'), ('9888800002', 'Gopal')):
            self.verify({'patient_mobile': mobile, 'patient_name': name},
                        payment=f'pay_{mobile}')
        cancelled = Booking.objects.filter(user__mobile='9888800002').get()
        Booking.objects.filter(pk=cancelled.pk).update(status='CANCELLED')
        # Somebody else's booking is not counted.
        r = self.client.get('/api/shops/me/')
        self.assertEqual(r.status_code, 200, r.content)
        j = r.json()
        self.assertEqual((j['shop_name'], j['status'], j['discount_enabled']),
                         ('Sri Xerox', 'active', True))
        self.assertEqual(j['stats'], {'today': 1, 'month': 1, 'saved_month': '5.00'})
        APIClient().get('/api/shops/me/')
        patient = APIClient()
        patient.force_authenticate(User.objects.get(mobile='9888800001'))
        self.assertEqual(patient.get('/api/shops/me/').status_code, 403)

    def test_bookings_list_is_searchable_by_name_or_mobile_and_paged(self):
        for mobile, name in (('9888800001', 'Lakshmi'), ('9888800002', 'Gopal')):
            self.verify({'patient_mobile': mobile, 'patient_name': name},
                        payment=f'pay_{mobile}')
        r = self.client.get('/api/shops/bookings/')
        self.assertEqual(r.json()['count'], 2)
        row = r.json()['results'][0]
        self.assertEqual(row['patient_name'], 'Gopal')        # newest first
        self.assertEqual(row['refund_preview'], '11.03')
        self.assertEqual(row['paid'], '20.37')
        self.assertEqual(row['customer_price'], '25.37')     # what the slip says was charged
        self.assertEqual([x['patient_name'] for x in
                          self.client.get('/api/shops/bookings/?q=lak').json()['results']],
                         ['Lakshmi'])
        self.assertEqual(self.client.get('/api/shops/bookings/?q=88880000').json()['count'], 2)
        detail = self.client.get(f"/api/shops/bookings/{row['id']}/").json()
        self.assertEqual((detail['shop_name'], detail['hospital_name'], detail['paid'],
                          detail['customer_price']), ('Sri Xerox', 'Apollo', '20.37', '25.37'))
        other = User.objects.create(username='9333300001', mobile='9333300001', role='shop')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f"/api/shops/bookings/{row['id']}/").status_code, 404)
        self.client.force_authenticate(self.shop_user)
        self.assertEqual(self.client.get('/api/shops/bookings/?q=zzz').json()['count'], 0)

    def test_slip_carries_the_doctors_note_live(self):
        self.verify()
        pk = Booking.objects.get().pk
        self.assertEqual(self.client.get(f'/api/shops/bookings/{pk}/').json()['instructions'], '')
        # Written after booking: the slip still shows it (read live off the doctor).
        Doctor.objects.filter(pk=self.doctor.pk).update(instructions='Come fasting.')
        self.assertEqual(self.client.get(f'/api/shops/bookings/{pk}/').json()['instructions'],
                         'Come fasting.')
