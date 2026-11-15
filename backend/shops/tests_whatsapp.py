"""
Shop WhatsApp (ROADMAP 72b): the shop picks, per booking, who gets the
confirmation and the cancellation. The shop's copy reuses the approved
templates, is not gated on the customer's opt-in, and is logged on its own.

Run:  python manage.py test shops.tests_whatsapp
"""
from unittest import mock

from django.test import TestCase, override_settings

from bookings.models import Booking
from notifications import whatsapp
from notifications.models import WhatsAppLog
from shops.tests import CUSTOMER, FUTURE_DATE, ShopWorld, User

SHOP_NUMBER = '9111100001'          # the shop's login mobile
OK = {'success': True, 'message_id': 'wamid.1', 'error': None}
REFUND = {'refunded': True, 'amount': '15.76'}


class _Base(ShopWorld):
    def setUp(self):
        super().setUp()
        self.customer = User.objects.create(
            username=CUSTOMER, mobile=CUSTOMER, first_name='Lakshmi', role='patient')

    def booking(self, shop_whatsapp=True, **kw):
        return Booking.objects.create(
            user=self.customer, booked_by_shop=self.shop_user, doctor=self.doctor,
            hospital=self.hospital, date=FUTURE_DATE, slot='09:00 AM', token='TK1',
            status='CONFIRMED', shop_whatsapp=shop_whatsapp, **kw)

    def sent_to(self, m):
        return [c.kwargs['to_mobile'] for c in m.call_args_list]


@mock.patch('notifications.whatsapp.send_template', return_value=OK)
class ShopCopyTests(_Base, TestCase):
    def test_confirmation_goes_to_the_shop_too_with_the_customers_name(self, m):
        b = self.booking()
        whatsapp.send_booking_confirmation(b)
        self.assertEqual(self.sent_to(m), [CUSTOMER, SHOP_NUMBER])
        self.assertEqual(m.call_args_list[1].kwargs['params'][0], 'Lakshmi')
        self.assertEqual(
            list(WhatsAppLog.objects.order_by('id').values_list('event_type', flat=True)),
            ['booking_confirmation', 'shop_booking_confirmation'])

    def test_customer_only_booking_sends_no_shop_copy(self, m):
        b = self.booking(shop_whatsapp=False)
        whatsapp.send_booking_confirmation(b)
        whatsapp.send_booking_cancelled(b, REFUND)
        self.assertEqual(self.sent_to(m), [CUSTOMER, CUSTOMER])
        self.assertFalse(WhatsAppLog.objects.filter(event_type__startswith='shop_').exists())

    def test_shop_copy_goes_out_even_when_the_customer_opted_out(self, m):
        self.customer.whatsapp_opt_in = False
        self.customer.save()
        b = self.booking()
        whatsapp.send_booking_confirmation(b)
        whatsapp.send_booking_cancelled(b, REFUND)
        self.assertEqual(self.sent_to(m), [SHOP_NUMBER, SHOP_NUMBER])
        self.assertEqual(WhatsAppLog.objects.filter(event_type='booking_confirmation').count(), 0)

    def test_the_shops_custom_number_is_used_and_blank_falls_back_to_login(self, m):
        b = self.booking()
        self.profile.whatsapp_mobile = '9222200002'
        self.profile.save()
        whatsapp.send_booking_confirmation(b)
        self.assertEqual(self.sent_to(m)[1], '9222200002')
        self.profile.whatsapp_mobile = ''
        self.profile.save()
        b = Booking.objects.get(pk=b.pk)
        m.reset_mock()
        whatsapp.send_booking_confirmation(b)
        self.assertEqual(self.sent_to(m)[1], SHOP_NUMBER)

    def test_customer_cancellation_line_names_the_shop_and_the_shops_keeps_the_5_7_days(self, m):
        whatsapp.send_booking_cancelled(self.booking(), REFUND)
        by_to = {(c.kwargs.get('to_mobile')): c.kwargs['params'][5] for c in m.call_args_list}
        self.assertEqual(by_to[CUSTOMER],
                         'The ₹15.76 refund goes back to Sri Xerox, who booked this token')
        self.assertEqual(by_to[SHOP_NUMBER],
                         'A refund of ₹15.76 will reach you in 5-7 working days')

    def test_a_walk_in_for_someone_else_uses_that_name_in_the_shops_copy(self, m):
        b = self.booking(booked_for_name='Ramesh')
        whatsapp.send_booking_confirmation(b)
        shop_call = m.call_args_list[1]
        self.assertEqual(shop_call.kwargs['params'][0], 'Ramesh')

    def test_a_non_shop_cancellation_line_is_unchanged(self, m):
        b = Booking.objects.create(
            user=self.customer, doctor=self.doctor, hospital=self.hospital,
            date=FUTURE_DATE, slot='09:00 AM', token='TK2', status='CONFIRMED')
        whatsapp.send_booking_cancelled(b, REFUND)
        self.assertEqual(m.call_count, 1)
        self.assertEqual(m.call_args.kwargs['params'][5],
                         'A refund of ₹15.76 will reach you in 5-7 working days')


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class WhatsappToTagTests(ShopWorld, TestCase):
    def _order(self, **extra):
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as c:
            r = self.order(**extra)
        return r, (c.call_args.kwargs['tags'] if c.called else None)

    def test_missing_whatsapp_to_is_customer(self):
        r, tags = self._order()
        self.assertEqual((r.status_code, tags['wa_to']), (200, 'customer'))

    def test_shop_only_needs_no_consent_and_is_bound_in_the_tags(self):
        r, tags = self._order(whatsapp_to='shop', whatsapp_consent=False)
        self.assertEqual((r.status_code, tags['wa_to'], tags['patient_consent']),
                         (200, 'shop', ''))
        self.assertLessEqual(len(tags), 15)   # Razorpay's tag limit

    def test_customer_and_both_need_consent(self):
        for to in ('customer', 'both'):
            r, tags = self._order(whatsapp_to=to, whatsapp_consent=False)
            self.assertEqual(r.status_code, 400, to)
            self.assertIn('Shop only', r.json()['message'])
            self.assertIsNone(tags)
            r, tags = self._order(whatsapp_to=to)
            self.assertEqual((r.status_code, tags['wa_to']), (200, to))

    def test_an_unknown_value_is_refused(self):
        r, _ = self._order(whatsapp_to='everyone')
        self.assertEqual(r.status_code, 400)

    def test_verify_reads_wa_to_from_the_tags_not_the_client(self):
        for tag, expect in (('shop', True), ('both', True), ('customer', False), (None, False)):
            Booking.objects.all().delete()
            User.objects.filter(mobile=CUSTOMER).delete()
            r = self.verify({'wa_to': tag} if tag else None, payment=f'pay_{tag}')
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(Booking.objects.get().shop_whatsapp, expect, tag)

    def test_verify_ignores_a_whatsapp_to_in_the_client_body(self):
        with mock.patch('payments.views.confirm_order_paid', return_value=(
                True, 'pay_x', __import__('decimal').Decimal('20.37'),
                {'plan': 'booking', 'doctor_id': str(self.doctor.id), 'doctor_fee': '200',
                 'user_id': str(self.shop_user.id), 'collection_mode': 'SERVICE_ONLY',
                 'pass': '', 'priority_fee': '0', 'shop': '1', 'wa_to': 'customer',
                 'shop_id': str(self.shop_user.id), 'patient_name': 'Lakshmi',
                 'patient_mobile': CUSTOMER, 'patient_consent': '1'})):
            self.client.post('/api/payment/verify/', {
                'order_id': 'o', 'whatsapp_to': 'shop', 'wa_to': 'shop',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                            'slot': '09:00 AM', 'whatsapp_to': 'shop'}}, format='json')
        self.assertFalse(Booking.objects.get().shop_whatsapp)

    def test_shop_only_booking_creates_an_opted_out_account(self):
        self.verify({'wa_to': 'shop', 'patient_consent': ''})
        self.assertFalse(User.objects.get(mobile=CUSTOMER).whatsapp_opt_in)


class ShopWhatsappNumberTests(ShopWorld, TestCase):
    def test_me_reports_the_effective_number(self):
        j = self.client.get('/api/shops/me/').json()
        self.assertEqual((j['whatsapp_mobile'], j['whatsapp_mobile_is_login']), (SHOP_NUMBER, True))

    def test_patch_sets_validates_and_resets(self):
        r = self.client.patch('/api/shops/me/', {'whatsapp_mobile': '9222200002'}, format='json')
        self.assertEqual((r.status_code, r.json()['whatsapp_mobile'],
                          r.json()['whatsapp_mobile_is_login']), (200, '9222200002', False))
        for bad in ('12345', '5222200002', '92222000021', 'abcdefghij'):
            r = self.client.patch('/api/shops/me/', {'whatsapp_mobile': bad}, format='json')
            self.assertEqual(r.status_code, 400, bad)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.whatsapp_mobile, '9222200002')
        r = self.client.patch('/api/shops/me/', {'whatsapp_mobile': ''}, format='json')
        self.assertEqual((r.json()['whatsapp_mobile'], r.json()['whatsapp_mobile_is_login']),
                         (SHOP_NUMBER, True))

    def test_a_non_shop_cannot_patch(self):
        self.client.force_authenticate(self.customer if hasattr(self, 'customer') else
                                       User.objects.create(username='9555500001', mobile='9555500001'))
        self.assertEqual(self.client.patch('/api/shops/me/', {'whatsapp_mobile': ''},
                                           format='json').status_code, 403)

    def test_the_list_row_says_who_gets_whatsapp(self):
        c = User.objects.create(username=CUSTOMER, mobile=CUSTOMER, first_name='L', role='patient')
        for flag, opt, expect in ((True, False, 'shop'), (True, True, 'both'),
                                  (False, True, 'customer')):
            Booking.objects.all().delete()
            c.whatsapp_opt_in = opt
            c.save()
            Booking.objects.create(user=c, booked_by_shop=self.shop_user, doctor=self.doctor,
                                   hospital=self.hospital, date=FUTURE_DATE, slot='09:00 AM',
                                   token='T', status='CONFIRMED', shop_whatsapp=flag)
            row = self.client.get('/api/shops/bookings/').json()['results'][0]
            self.assertEqual(row['whatsapp_to'], expect)
