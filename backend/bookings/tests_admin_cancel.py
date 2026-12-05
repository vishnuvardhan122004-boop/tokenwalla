"""
An admin cancels a patient's booking from admin Reports, after phoning them.

It is the SAME `CancelBookingView` path the patient uses, not a second one:
the status-first transaction, `process_cancellation_refund` and its tiers, the
pass credit and the messages all come from the one function. So every test here
that touches money compares the admin's cancel against the patient's own cancel
of an identical booking at the same pinned clock, and also pins the rupee
figure, so "both sides wrong the same way" can't pass.

Dates come from timezone.localdate() (CLAUDE.md trap 2); the clock is pinned at
noon (trap 3). `bookings.views._whatsapp_async` is patched (trap 1) and so is
every gateway and push call: nothing here leaves the process.

Run:  python manage.py test bookings.tests_admin_cancel
"""
import itertools
from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import PASS_BOOKINGS, PASS_PRICE, compute_fee_breakdown, compute_pass_split
from payments.models import AppointmentPass, Payment, Refund
from shops.models import ShopProfile

User = get_user_model()

# Computed once from the real clock, BEFORE anything is patched: the patched
# timezone.now would otherwise recurse through localdate().
NOON_TODAY = timezone.make_aware(datetime.combine(timezone.localdate(), time(12, 0)))

OK = {'success': True, 'message_id': 'wamid.1', 'error': None}

# (days ahead, slot, refund tier) with the clock pinned at noon today.
TIERS = [
    (3, '09:00 AM', '0.70'),   # 69 h ahead
    (1, '09:00 AM', '0.60'),   # 21 h ahead
    (0, '03:00 PM', '0.50'),   #  3 h ahead
    (0, '01:00 PM', '0.00'),   #  1 h ahead: too late for any refund
    (0, '09:00 AM', '0.00'),   #  the slot has already started
]
# ₹200 doctor fee: what the tier refunds, written out so a drift in fees.py or
# the tiers fails here too (the same on both sides would otherwise pass).
POOL = {
    ('FULL', '0.70'): '154.37', ('FULL', '0.60'): '132.32', ('FULL', '0.50'): '110.27',
    ('SERVICE_ONLY', '0.70'): '14.37', ('SERVICE_ONLY', '0.60'): '12.32',
    ('SERVICE_ONLY', '0.50'): '10.27',
}


class AdminCancelBase(TestCase):
    def setUp(self):
        cache.clear()   # the user throttle is shared across the whole suite
        self.hospital = Hospital.objects.create(
            name='Cancel Clinic', city='Hyd', mobile='9355300001', password='x', status='active')
        slots = ['09:00 AM', '01:00 PM', '03:00 PM']
        self.doctors = {
            'FULL': Doctor.objects.create(
                hospital=self.hospital, name='Dr Full', specialization='GP', mobile='9355300002',
                fee=200, slots=slots, payment_collection_mode=Doctor.COLLECT_FULL),
            'SERVICE_ONLY': Doctor.objects.create(
                hospital=self.hospital, name='Dr Service', specialization='GP', mobile='9355300004',
                fee=200, slots=slots, payment_collection_mode=Doctor.COLLECT_SERVICE_ONLY),
        }
        self.patient = User.objects.create(
            username='9355300003', mobile='9355300003', first_name='Lakshmi', role='patient')
        self.other = User.objects.create(
            username='9355300005', mobile='9355300005', role='patient')
        self.staff = User.objects.create(
            username='9355300001', mobile='9355300001', role='hospital',
            last_name=str(self.hospital.id))
        self.admin = User.objects.create(
            username='9355300009', mobile='9355300009', first_name='Vishnu', role='admin')
        self.patient_client = self._client(self.patient)
        self.other_client = self._client(self.other)
        self.staff_client = self._client(self.staff)
        self.admin_client = self._client(self.admin)
        self._n = 0

        # Nothing leaves the process: no Razorpay, no Expo, no WhatsApp thread.
        # A fresh id per refund: Refund.razorpay_refund_id is unique.
        gateway_ids = itertools.count(1)
        self.find = self._patch('payments.razorpay_utils.find_existing_refund', return_value='')
        self.refund = self._patch(
            'payments.razorpay_utils.refund_payment',
            side_effect=lambda **kwargs: {'id': f'rfnd_test_{next(gateway_ids)}'})
        self.wa = self._patch('bookings.views._whatsapp_async')
        self.push_user = self._patch('notifications.push.push_to_user')
        self.push_hospital = self._patch('notifications.push.push_to_hospital')

    def _patch(self, target, **kwargs):
        patcher = mock.patch(target, **kwargs)
        patched = patcher.start()
        self.addCleanup(patcher.stop)
        return patched

    @staticmethod
    def _client(user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def _booking(self, mode='FULL', *, days=3, slot='09:00 AM', status=Booking.CONFIRMED,
                 paid=True):
        self._n += 1
        breakdown = compute_fee_breakdown(200, mode)
        booking = Booking.objects.create(
            user=self.patient, doctor=self.doctors[mode], hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=days), slot=slot,
            token=f'TW-ADM-{self._n}', status=status, amount=breakdown['final_amount'])
        if paid:
            Payment.objects.create(
                booking=booking, order_id=f'order_adm_{self._n}', payment_id=f'pay_adm_{self._n}',
                amount=breakdown['final_amount'], doctor_fee=breakdown['doctor_fee'],
                platform_fee=breakdown['platform_fee'], gateway_fee=breakdown['gateway_fee'],
                gst_amount=breakdown['gst_amount'], final_amount=breakdown['final_amount'],
                status=Payment.PAID)
        return booking

    def _cancel(self, client, booking):
        return client.patch(f'/api/bookings/cancel/{booking.id}/')

    def _effects(self, client, booking):
        """Everything one cancel did to money and status, minus ids and tokens."""
        self.refund.reset_mock()
        with mock.patch('django.utils.timezone.now', return_value=NOON_TODAY):
            r = self._cancel(client, booking)
        row = Refund.objects.filter(payment__booking=booking).first()
        return {
            'http': r.status_code,
            'refund': r.json().get('refund'),
            'pass': r.json().get('pass'),
            'gateway': [c.kwargs['amount_rupees'] for c in self.refund.call_args_list],
            'row': (row.refund_percentage, row.doctor_loss, row.platform_loss) if row else None,
            'status': Booking.objects.get(pk=booking.pk).status,
        }


class SamePathAsThePatientTests(AdminCancelBase):
    def test_an_admin_cancel_refunds_exactly_what_the_patients_own_would_at_every_tier(self):
        for mode in ('FULL', 'SERVICE_ONLY'):
            for days, slot, pct in TIERS:
                with self.subTest(mode=mode, days=days, slot=slot, tier=pct):
                    by_patient = self._booking(mode, days=days, slot=slot)
                    by_admin = self._booking(mode, days=days, slot=slot)

                    mine = self._effects(self.patient_client, by_patient)
                    theirs = self._effects(self.admin_client, by_admin)

                    self.assertEqual(theirs, mine)
                    self.assertEqual(theirs['http'], 200)
                    self.assertEqual(theirs['status'], Booking.CANCELLED)
                    self.assertEqual(theirs['row'][0], Decimal(pct))
                    if pct == '0.00':
                        # Too late for money: no gateway call, still a Refund row of 0.
                        self.assertEqual(theirs['gateway'], [])
                        self.assertEqual(theirs['refund'],
                                         {'refunded': False, 'percentage': '0.00', 'amount': '0.00'})
                    else:
                        pool = POOL[(mode, pct)]
                        self.assertEqual(theirs['gateway'], [Decimal(pool)])
                        self.assertEqual(theirs['refund'],
                                         {'refunded': True, 'percentage': pct, 'amount': pool})

    def test_the_gateway_refund_is_keyed_by_the_payment_that_was_made(self):
        booking = self._booking('FULL')
        self.assertEqual(self._cancel(self.admin_client, booking).status_code, 200)
        self.refund.assert_called_once()
        self.assertEqual(self.refund.call_args.kwargs['payment_id'], booking.payment.payment_id)

    def test_the_answer_has_the_same_shape_the_patients_gets(self):
        r = self._cancel(self.admin_client, self._booking('FULL'))
        body = r.json()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(body['message'], 'Booking cancelled successfully.')
        self.assertEqual(body['booking']['status'], 'CANCELLED')
        self.assertEqual(set(body), {'message', 'refund', 'pass', 'pass_detail', 'booking'})

    def test_a_booking_with_nothing_paid_cancels_with_no_gateway_call(self):
        # A front-desk walk-in is in the admin list too, and has no payment.
        booking = self._booking('FULL', paid=False)
        r = self._cancel(self.admin_client, booking)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['refund'], {'refunded': False, 'reason': 'no_paid_payment'})
        self.refund.assert_not_called()
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.CANCELLED)

    def test_the_admins_id_is_logged_with_the_booking_and_the_patients_line_is_unchanged(self):
        by_admin = self._booking('FULL')
        by_patient = self._booking('FULL')
        with self.assertLogs('tokenwalla', level='INFO') as logs:
            self._cancel(self.admin_client, by_admin)
            self._cancel(self.patient_client, by_patient)
        text = '\n'.join(logs.output)
        self.assertIn(f'Booking {by_admin.id} cancelled by admin {self.admin.id} ', text)
        self.assertIn(f'Booking {by_patient.id} cancelled by user {self.patient.id} ', text)


class OneRefundEverTests(AdminCancelBase):
    def test_a_second_cancel_is_refused_and_refunds_nothing_more_whoever_presses_first(self):
        for first, second in (('admin', 'admin'), ('admin', 'patient'), ('patient', 'admin')):
            with self.subTest(first=first, second=second):
                clients = {'admin': self.admin_client, 'patient': self.patient_client}
                booking = self._booking('FULL')
                self.refund.reset_mock()

                one = self._cancel(clients[first], booking)
                two = self._cancel(clients[second], booking)

                self.assertEqual(one.status_code, 200, one.content)
                self.assertEqual(two.status_code, 400, two.content)
                self.assertIn('CANCELLED', two.json()['message'])
                self.assertEqual(self.refund.call_count, 1)
                self.assertEqual(Refund.objects.filter(payment__booking=booking).count(), 1)

    def test_a_booking_that_is_not_confirmed_is_refused_with_no_gateway_call(self):
        for status in (Booking.COMPLETED, Booking.NO_SHOW, Booking.ON_HOLD,
                       Booking.IN_PROGRESS, Booking.CANCELLED):
            with self.subTest(status=status):
                booking = self._booking('FULL', status=status)
                r = self._cancel(self.admin_client, booking)
                self.assertEqual(r.status_code, 400, r.content)
                self.assertIn(status, r.json()['message'])
                booking.refresh_from_db()
                self.assertEqual(booking.status, status)
        self.refund.assert_not_called()
        self.find.assert_not_called()
        self.assertFalse(Refund.objects.exists())
        self.wa.assert_not_called()
        self.push_user.assert_not_called()

    def test_a_refund_the_gateway_refuses_leaves_the_booking_confirmed_and_tells_nobody(self):
        self.refund.side_effect = RuntimeError('gateway down')
        booking = self._booking('FULL')
        r = self._cancel(self.admin_client, booking)
        self.assertEqual(r.status_code, 502, r.content)
        self.assertIn('booking is still active', r.json()['message'])
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.CONFIRMED)
        self.assertFalse(Refund.objects.exists())
        self.wa.assert_not_called()
        self.push_user.assert_not_called()


class NotificationsTests(AdminCancelBase):
    def test_the_patient_and_the_hospital_are_told_once_and_a_refused_cancel_tells_nobody(self):
        booking = self._booking('FULL')
        self.assertEqual(self._cancel(self.admin_client, booking).status_code, 200)

        # The patient's push names the refund; the hospital's says the slot is free.
        self.push_user.assert_called_once()
        self.assertEqual(self.push_user.call_args.args[0], self.patient)
        self.assertIn('A refund of ₹154.37 is on its way', self.push_user.call_args.kwargs['body'])
        self.push_hospital.assert_called_once()
        self.assertEqual(self.push_hospital.call_args.args[0], self.hospital.id)
        # And the two WhatsApps (patient, hospital), each handed to the background sender once.
        self.assertEqual([c.args[2] for c in self.wa.call_args_list],
                         ['cancellation', 'hospital-cancellation'])

        again = self._cancel(self.admin_client, booking)
        self.assertEqual(again.status_code, 400)
        self.assertEqual(self.push_user.call_count, 1)
        self.assertEqual(self.push_hospital.call_count, 1)
        self.assertEqual(self.wa.call_count, 2)

    def test_the_real_whatsapps_are_the_same_whoever_cancels_with_no_outbound_call(self):
        def messages(client, booking):
            self.wa.reset_mock()
            self.wa.side_effect = lambda send, bk, label: send(bk)   # inline: no thread
            with mock.patch('notifications.whatsapp.send_template', return_value=OK) as send:
                r = self._cancel(client, booking)
            self.assertEqual(r.status_code, 200, r.content)
            return sorted(
                (c.kwargs['to_mobile'], [str(p).replace(booking.token, 'TOKEN')
                                         for p in c.kwargs['params']])
                for c in send.call_args_list)

        by_patient = messages(self.patient_client, self._booking('FULL'))
        by_admin = messages(self.admin_client, self._booking('FULL'))
        self.assertEqual(by_admin, by_patient)
        # The patient, then the hospital: once each.
        self.assertEqual([to for to, _ in by_admin], ['9355300001', '9355300003'])
        patient_line = dict(by_admin)['9355300003']
        self.assertEqual(patient_line[5], 'A refund of ₹154.37 will reach you in 5-7 working days')


class AppointmentPassTests(AdminCancelBase):
    """The pass rules ride the same path: a spent credit comes back, and
    cancelling the booking that BOUGHT the pass voids the rest of it."""

    def _pass_world(self, *, used):
        ap = AppointmentPass.objects.create(
            user=self.patient, price=PASS_PRICE, total_bookings=PASS_BOOKINGS,
            used_bookings=used, expires_at=timezone.now() + timedelta(days=30))
        return ap

    def _free_visit(self, ap):
        visit = self._booking('SERVICE_ONLY', paid=False, days=4)
        Booking.objects.filter(pk=visit.pk).update(appointment_pass=ap, amount=0)
        Payment.objects.create(booking=visit, order_id='', payment_id='', amount=0,
                               status=Payment.PAID, final_amount=Decimal('0.00'))
        return Booking.objects.get(pk=visit.pk)

    def _purchase(self, ap):
        buy = self._booking('SERVICE_ONLY', paid=False)
        split = compute_pass_split()
        Payment.objects.create(
            booking=buy, order_id=f'order_buy_{buy.id}', payment_id=f'pay_buy_{buy.id}',
            amount=PASS_PRICE, doctor_fee=Decimal('0.00'), platform_fee=split['platform_fee'],
            gateway_fee=split['gateway_fee'], gst_amount=split['gst_amount'],
            final_amount=PASS_PRICE, status=Payment.PAID)
        Booking.objects.filter(pk=buy.pk).update(appointment_pass=ap, amount=PASS_PRICE)
        ap.source_booking = buy
        ap.save(update_fields=['source_booking'])
        return Booking.objects.get(pk=buy.pk)

    def _after(self, client, booking, ap):
        out = self._effects(client, booking)
        ap.refresh_from_db()
        return {**out, 'used': ap.used_bookings, 'voided': ap.voided_at is not None,
                'active': ap.is_active()}

    def test_cancelling_a_free_visit_gives_the_credit_back_as_the_patients_own_cancel_does(self):
        results = {}
        for who, client in (('patient', self.patient_client), ('admin', self.admin_client)):
            ap = self._pass_world(used=2)
            results[who] = self._after(client, self._free_visit(ap), ap)
        self.assertEqual(results['admin'], results['patient'])
        self.assertEqual(results['admin']['pass'], 'credit_restored')
        self.assertEqual((results['admin']['used'], results['admin']['active']), (1, True))
        self.assertEqual(results['admin']['gateway'], [])         # a ₹0 visit: no gateway call

    def test_cancelling_the_booking_that_bought_the_pass_voids_it_and_refunds_only_the_unused_part(self):
        results = {}
        for who, client in (('patient', self.patient_client), ('admin', self.admin_client)):
            ap = self._pass_world(used=2)
            buy = self._purchase(ap)
            free = self._free_visit(ap)          # a free visit is still standing
            results[who] = self._after(client, buy, ap)
            free.refresh_from_db()
            self.assertEqual(free.status, Booking.CONFIRMED)   # the patient keeps the visit they have
        self.assertEqual(results['admin'], results['patient'])
        self.assertEqual(results['admin']['pass'], 'voided')
        self.assertTrue(results['admin']['voided'])
        # 70% of half the ₹32.40 pass fee: the half nobody has spent.
        self.assertEqual(results['admin']['gateway'], [Decimal('11.34')])


class ShopBookingTests(AdminCancelBase):
    def setUp(self):
        super().setUp()
        self.shop_user = User.objects.create(
            username='9355300100', mobile='9355300100', first_name='Suresh', role='shop')
        ShopProfile.objects.create(
            user=self.shop_user, shop_name='Sri Xerox', owner_name='Suresh',
            address='Near the clinic', city='Hyd', status=ShopProfile.ACTIVE)
        self.shop_client = self._client(self.shop_user)

    def _shop_booking(self):
        booking = self._booking('SERVICE_ONLY')     # the customer's token, the shop's payment
        Booking.objects.filter(pk=booking.pk).update(
            booked_by_shop=self.shop_user, shop_whatsapp=True)
        return Booking.objects.get(pk=booking.pk)

    def test_an_admin_can_cancel_a_shop_token_and_the_refund_goes_back_on_the_shops_payment(self):
        booking = self._shop_booking()
        outcome = self._effects(self.admin_client, booking)
        self.assertEqual(outcome['http'], 200)
        self.assertEqual(outcome['status'], Booking.CANCELLED)
        self.assertEqual(outcome['gateway'], [Decimal('14.37')])
        self.assertEqual(self.refund.call_args.kwargs['payment_id'], booking.payment.payment_id)

    def test_it_refunds_what_the_shops_own_cancel_would(self):
        by_shop = self._effects(self.shop_client, self._shop_booking())
        by_admin = self._effects(self.admin_client, self._shop_booking())
        self.assertEqual(by_admin, by_shop)

    def test_the_patient_is_still_told_to_ask_the_shop(self):
        booking = self._shop_booking()
        r = self._cancel(self.patient_client, booking)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()['code'], 'shop_booking')
        self.assertIn('Sri Xerox', r.json()['message'])
        self.refund.assert_not_called()
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.CONFIRMED)

    def test_the_shop_copy_and_the_customers_refund_line_are_the_same_whoever_cancels(self):
        def messages(client, booking):
            self.wa.reset_mock()
            self.wa.side_effect = lambda send, bk, label: send(bk)   # inline: no thread
            with mock.patch('notifications.whatsapp.send_template', return_value=OK) as send:
                r = self._cancel(client, booking)
            self.assertEqual(r.status_code, 200, r.content)
            return sorted(
                (c.kwargs['to_mobile'], [str(p).replace(booking.token, 'TOKEN')
                                         for p in c.kwargs['params']])
                for c in send.call_args_list)

        by_shop = messages(self.shop_client, self._shop_booking())
        by_admin = messages(self.admin_client, self._shop_booking())
        self.assertEqual(by_admin, by_shop)
        # The hospital, the customer, and the shop's own copy: one message each.
        self.assertEqual([to for to, _ in by_admin], ['9355300001', '9355300003', '9355300100'])
        lines = dict(by_admin)
        self.assertEqual(lines['9355300003'][5],
                         'The ₹14.37 refund goes back to Sri Xerox, who booked this token')
        self.assertEqual(lines['9355300100'][0], 'Lakshmi')


class WhoMayCancelTests(AdminCancelBase):
    def test_hospital_staff_and_other_patients_still_get_404_on_a_booking_that_is_not_theirs(self):
        booking = self._booking('FULL')
        for who, client in (('its own hospital staff', self.staff_client),
                            ('another patient', self.other_client)):
            with self.subTest(who=who):
                self.assertEqual(self._cancel(client, booking).status_code, 404)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.CONFIRMED)
        self.refund.assert_not_called()
        self.wa.assert_not_called()

    def test_a_logged_out_caller_is_refused(self):
        booking = self._booking('FULL')
        self.assertEqual(APIClient().patch(f'/api/bookings/cancel/{booking.id}/').status_code, 401)
        self.refund.assert_not_called()

    def test_an_admin_asking_for_a_booking_that_does_not_exist_gets_404(self):
        self.assertEqual(self.admin_client.patch('/api/bookings/cancel/999999/').status_code, 404)

    def test_a_patient_still_cancels_their_own_booking_as_before(self):
        booking = self._booking('FULL')
        r = self._effects(self.patient_client, booking)
        self.assertEqual((r['http'], r['status'], r['gateway']),
                         (200, Booking.CANCELLED, [Decimal('154.37')]))
