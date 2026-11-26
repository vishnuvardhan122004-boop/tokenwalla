"""
Priority booking — a patient pays the doctor's priority fee, TokenWalla's 5% on
it, and 18% GST on both, rounded to a whole rupee, to be called first in their
slot. The fee is the provider's and is paid out in full; the 5% is ours.

Covers where it can go wrong with money or with the queue:

  * the bill: priority is GST-taxable, folded into the provider's doctor_fee,
    and a doctor with no priority prices exactly as before,
  * checkout refuses before money moves; verify refunds if the priority seats
    filled in between,
  * the payout ledger pays the priority fee to the provider (SERVICE_ONLY too),
  * the queue: slot time, then priority, then booking time,
  * a hospital cannot switch it on without payout details.

Run:  python manage.py test payments.tests_priority
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import (PASS_BUY, PASS_REDEEM, PRIORITY_FEE_MAX, PRIORITY_FEE_MIN,
                           compute_fee_breakdown)
from payments.models import DoctorLedger, Payment

User = get_user_model()

# Computed, never a literal (CLAUDE.md trap 2); 3 days out clears the 2h cutoff
# at any time of day (trap 3).
FUTURE_DATE = str(timezone.localdate() + timedelta(days=3))


class PriorityWorld:
    def make_actors(self, *, priority_fee=50, per_slot=1, mode=Doctor.COLLECT_SERVICE_ONLY):
        self.user = User.objects.create(username='pat', mobile='9000000001', role='patient')
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000002', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000003', fee=200, slots=['09:00 AM', '10:00 AM'],
            payment_collection_mode=mode, upi_vpa='rao@okhdfc',
            priority_fee=priority_fee, priority_per_slot=per_slot)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def book(self, slot='09:00 AM', *, priority=False, date=FUTURE_DATE, n=[0]):
        n[0] += 1
        return Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=date, slot=slot, token=f'T{n[0]}', status='CONFIRMED',
            is_priority=priority)


class PriorityFeeMathTests(TestCase):
    def test_service_only_priority_is_taxed_and_owed_to_the_provider(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY', priority_fee=50)
        self.assertEqual(b['priority_fee'], Decimal('50.00'))
        self.assertEqual(b['doctor_fee'], Decimal('50.00'))          # payout reads this
        self.assertEqual(b['offline_doctor_fee'], Decimal('200.00'))  # still at the clinic
        self.assertEqual(b['platform_fee'], Decimal('23.07'))         # 20.53 + our 2.54
        self.assertEqual(b['taxable_value'], Decimal('74.57'))        # 23.07 + 1.50 + 50
        self.assertEqual(b['gst_amount'], Decimal('13.43'))
        self.assertEqual(b['final_amount'], Decimal('88.00'))         # 26 + 62

    def test_full_priority_rides_on_the_consultation_fee(self):
        b = compute_fee_breakdown(200, 'FULL', priority_fee=50)
        self.assertEqual(b['doctor_fee'], Decimal('250.00'))
        self.assertEqual(b['final_amount'], Decimal('288.00'))

    def test_with_a_pass_purchase_priority_adds_its_own_gst(self):
        # ₹40 pass (GST-inclusive) + the ₹62 a ₹50 seat adds.
        b = compute_fee_breakdown(200, 'SERVICE_ONLY', PASS_BUY, priority_fee=50)
        self.assertEqual(b['final_amount'], Decimal('102.00'))

    def test_every_allowed_fee_adds_a_whole_rupee_and_the_hospital_keeps_all_of_it(self):
        base = compute_fee_breakdown(200, 'SERVICE_ONLY')
        for fee in range(PRIORITY_FEE_MIN, PRIORITY_FEE_MAX + 1):
            b = compute_fee_breakdown(200, 'SERVICE_ONLY', priority_fee=fee)
            added = b['final_amount'] - base['final_amount']
            self.assertEqual(added, added.to_integral_value(), fee)
            self.assertEqual(b['doctor_fee'], fee)                    # all of it, paid out
            ours = b['platform_fee'] - base['platform_fee']
            self.assertGreaterEqual(ours, Decimal(fee) * Decimal('0.05') - Decimal('0.43'), fee)
            self.assertEqual(b['doctor_fee'] + b['platform_fee'] + b['gateway_fee']
                             + b['gst_amount'], b['final_amount'], fee)

    def test_the_old_price_is_fee_plus_gst_only(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY', priority_fee=50, priority_service=False)
        self.assertEqual(b['platform_fee'], Decimal('20.53'))
        self.assertEqual(b['final_amount'], Decimal('85.00'))

    def test_a_pass_visit_skips_the_five_percent_so_it_never_earns_the_staff_reward(self):
        # platform_fee must stay 0 on a pass visit: `platform_fee > 0` is the
        # staff ₹7 rule (payments.incentive_utils.EARNS_Q).
        b = compute_fee_breakdown(200, 'FULL', PASS_REDEEM, priority_fee=50)
        self.assertEqual(b['platform_fee'], Decimal('0.00'))
        self.assertEqual(b['doctor_fee'], Decimal('250.00'))
        self.assertEqual(b['final_amount'], Decimal('259.00'))        # 200 + 50 + ₹9 GST

    def test_a_shop_still_saves_exactly_five_rupees_on_a_priority_seat(self):
        b = compute_fee_breakdown(200, 'SERVICE_ONLY', priority_fee=50, shop=True)
        self.assertEqual(b['shop_saving'], Decimal('5.00'))
        self.assertEqual(b['final_amount'], Decimal('83.00'))

    def test_no_priority_prices_exactly_as_before(self):
        self.assertEqual(compute_fee_breakdown(200, 'FULL')['final_amount'], Decimal('226.00'))
        self.assertEqual(compute_fee_breakdown(200, 'SERVICE_ONLY')['final_amount'],
                         Decimal('26.00'))


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class PriorityCheckoutTests(PriorityWorld, TestCase):
    def setUp(self):
        self.make_actors()

    def _order(self, **extra):
        return self.client.post('/api/payment/create-order/', {
            'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM', **extra,
        }, format='json')

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_order_prices_and_tags_the_priority_fee(self, mock_create):
        r = self._order(priority=True)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['breakdown']['final_amount'], '88.00')
        self.assertEqual(r.json()['breakdown']['priority_fee'], '50.00')
        self.assertEqual(mock_create.call_args.kwargs['tags']['priority_fee'], '50')

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_without_the_flag_nothing_changes(self, mock_create):
        r = self._order()
        self.assertEqual(r.json()['breakdown']['final_amount'], '26.00')
        self.assertEqual(mock_create.call_args.kwargs['tags']['priority_fee'], '0')

    @mock.patch('payments.views.create_order')
    def test_refused_before_payment_when_the_doctor_sells_none(self, mock_create):
        self.doctor.priority_fee = 0
        self.doctor.save(update_fields=['priority_fee'])
        self.assertEqual(self._order(priority=True).status_code, 400)
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order')
    def test_refused_before_payment_when_priority_seats_are_taken(self, mock_create):
        self.book(priority=True)                       # per_slot=1 → now full
        r = self._order(priority=True)
        self.assertEqual(r.status_code, 409)
        mock_create.assert_not_called()

    def _verify(self, tags, paid='88.00'):
        base = {'plan': 'booking', 'doctor_id': str(self.doctor.id), 'doctor_fee': '200',
                'user_id': str(self.user.id), 'collection_mode': 'SERVICE_ONLY',
                'pass': '', 'priority_fee': '50'}
        base.update(tags)
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, 'rzp_pay_pri', Decimal(paid), base)):
            return self.client.post('/api/payment/verify/', {
                'order_id': 'o',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
            }, format='json')

    def test_verify_books_a_priority_seat_and_records_the_fee(self):
        r = self._verify({})
        self.assertEqual(r.status_code, 200, r.content)
        booking = Booking.objects.get()
        self.assertTrue(booking.is_priority)
        self.assertEqual(booking.payment.priority_fee, Decimal('50.00'))
        self.assertEqual(booking.payment.doctor_fee, Decimal('50.00'))
        self.assertEqual(booking.payment.platform_fee, Decimal('23.07'))
        self.assertEqual(booking.payment.final_amount, Decimal('88.00'))

    def test_verify_books_an_order_opened_at_the_old_price(self):
        # Checkout opened before the 5% shipped quoted ₹85: book it at that split.
        r = self._verify({}, paid='85.00')
        self.assertEqual(r.status_code, 200, r.content)
        payment = Booking.objects.get().payment
        self.assertEqual(payment.platform_fee, Decimal('20.53'))
        self.assertEqual(payment.doctor_fee, Decimal('50.00'))
        self.assertEqual(payment.final_amount, Decimal('85.00'))

    def test_verify_rejects_a_priority_sum_neither_price_explains(self):
        self.assertEqual(self._verify({}, paid='86.00').status_code, 400)
        self.assertFalse(Booking.objects.exists())

    def test_verify_rejects_a_paid_sum_the_tags_do_not_explain(self):
        # Paid ₹88.00 but the order says no priority → the split is ₹26.00.
        r = self._verify({'priority_fee': '0'})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Booking.objects.exists())

    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_1'})
    def test_seats_taken_between_checkout_and_verify_is_refunded(self, mock_refund):
        self.book(priority=True)
        r = self._verify({})
        self.assertEqual(r.status_code, 409)
        mock_refund.assert_called_once()
        self.assertEqual(Booking.objects.filter(payment_id='rzp_pay_pri').count(), 0)


class PriorityPayoutTests(PriorityWorld, TestCase):
    def test_a_completed_service_only_priority_booking_ledgers_the_fee(self):
        self.make_actors()
        b = self.book(priority=True)
        b.status = 'COMPLETED'
        b.save(update_fields=['status'])
        bd = compute_fee_breakdown(200, 'SERVICE_ONLY', priority_fee=50)
        Payment.objects.create(booking=b, order_id='o', payment_id='p', amount=84,
                               status=Payment.PAID, doctor_fee=bd['doctor_fee'],
                               priority_fee=bd['priority_fee'],
                               platform_fee=bd['platform_fee'], gateway_fee=bd['gateway_fee'],
                               gst_amount=bd['gst_amount'], final_amount=bd['final_amount'])
        call_command('run_daily_payouts', stdout=mock.MagicMock())
        row = DoctorLedger.objects.get(booking=b)
        self.assertEqual(row.amount, Decimal('50.00'))
        self.assertEqual(row.doctor_id, self.doctor.id)


class PriorityQueueTests(PriorityWorld, TestCase):
    def setUp(self):
        self.make_actors(per_slot=2)
        self.tomorrow = timezone.localdate() + timedelta(days=1)

    def test_queue_is_slot_time_then_priority_then_booking_time(self):
        late    = self.book('10:00 AM', date=self.tomorrow)                 # booked first
        normal  = self.book('09:00 AM', date=self.tomorrow)
        jumper  = self.book('09:00 AM', date=self.tomorrow, priority=True)  # booked last

        staff = User.objects.create(username='staff', mobile='9000000004', role='hospital',
                                    last_name=str(self.hospital.id))
        self.client.force_authenticate(staff)
        r = self.client.get(f'/api/bookings/queue/{self.hospital.id}/')
        waiting = r.json()['waiting']
        self.assertEqual([w['id'] for w in waiting], [jumper.id, normal.id, late.id])
        self.assertEqual([w['queue_position'] for w in waiting], [1, 2, 3])
        self.assertTrue(waiting[0]['is_priority'])

    def test_queue_shows_what_a_priority_seat_paid_and_what_is_left_at_the_desk(self):
        from payments.models import Payment
        normal = self.book('09:00 AM', date=self.tomorrow)
        jumper = self.book('09:00 AM', date=self.tomorrow, priority=True)
        Payment.objects.create(booking=jumper, payment_id='p1', order_id='o1', doctor_fee=50,
                               priority_fee=50, offline_doctor_fee=200, platform_fee=5,
                               gateway_fee=1, gst_amount=1, final_amount=57, amount=57, status=Payment.PAID)
        staff = User.objects.create(username='staff', mobile='9000000004', role='hospital',
                                    last_name=str(self.hospital.id))
        self.client.force_authenticate(staff)
        w = {x['id']: x for x in self.client.get(f'/api/bookings/queue/{self.hospital.id}/').json()['waiting']}
        self.assertEqual((Decimal(w[jumper.id]['priority_paid']), Decimal(w[jumper.id]['collect_at_desk'])),
                         (50, 200))
        self.assertIsNone(w[normal.id]['priority_paid'])      # nothing extra on a normal row

    @mock.patch('notifications.push.push_to_hospital')
    def test_the_hospital_push_for_a_priority_booking_says_so_and_names_the_amounts(self, push):
        from notifications.push import push_new_booking_to_hospital
        from payments.models import Payment
        b = self.book('09:00 AM', date=self.tomorrow, priority=True)
        Payment.objects.create(booking=b, payment_id='p2', order_id='o2', doctor_fee=50,
                               priority_fee=50, offline_doctor_fee=200, platform_fee=5,
                               gateway_fee=1, gst_amount=1, final_amount=57, amount=57, status=Payment.PAID)
        push_new_booking_to_hospital(b)
        kw = push.call_args.kwargs
        self.assertIn('Priority', kw['title'])
        self.assertIn('₹50', kw['body'])
        self.assertIn('Collect ₹200 at the desk', kw['body'])

    def test_slot_availability_reports_priority_seats_left(self):
        self.book(priority=True)
        r = self.client.get(f'/api/doctors/{self.doctor.id}/slot-availability/?date={FUTURE_DATE}')
        self.assertEqual(r.json()['09:00 AM']['priority_left'], 1)
        self.assertEqual(r.json()['10:00 AM']['priority_left'], 2)


class PriorityDoctorFormTests(PriorityWorld, TestCase):
    def setUp(self):
        self.make_actors(priority_fee=0)
        staff = User.objects.create(username='staff', mobile='9000000004', role='hospital',
                                    last_name=str(self.hospital.id))
        self.client.force_authenticate(staff)

    def _patch(self, **data):
        return self.client.patch(f'/api/doctors/{self.doctor.id}/', data, format='json')

    def test_needs_payout_details(self):
        self.doctor.upi_vpa = ''
        self.doctor.save(update_fields=['upi_vpa'])
        r = self._patch(priority_fee=50)
        self.assertEqual(r.status_code, 400)
        self.assertIn('priority_fee', r.json()['errors'])

    def test_refusal_says_why_in_message(self):
        # The app shows `message` before anything else, so a bare "Validation
        # failed" there was all a hospital ever saw when priority was refused.
        self.doctor.upi_vpa = ''
        self.doctor.save(update_fields=['upi_vpa'])
        msg = self._patch(priority_fee=50).json()['message']
        self.assertIn('before turning on priority booking', msg)
        self.assertIn("hospital's account", msg)
        self.assertIn('₹20', self._patch(priority_fee=5).json()['message'])

    def test_price_must_be_in_range(self):
        for bad in (5, 500):
            with self.subTest(bad=bad):
                self.assertEqual(self._patch(priority_fee=bad).status_code, 400)

    def test_owner_with_payout_details_can_switch_it_on_and_off(self):
        self.assertEqual(self._patch(priority_fee=50, priority_per_slot=3).status_code, 200)
        self.doctor.refresh_from_db()
        self.assertEqual((self.doctor.priority_fee, self.doctor.priority_per_slot), (50, 3))
        self.assertEqual(self._patch(priority_fee=0).status_code, 200)


class PriorityRescheduleTests(PriorityWorld, TestCase):
    """A booking that paid for priority keeps it when moved — and can always move."""

    def setUp(self):
        self.make_actors(per_slot=1)
        self.paid = self.book('09:00 AM', priority=True)
        self.paid.free_reschedule = True
        self.paid.save(update_fields=['free_reschedule'])

    def _move(self):
        return self.client.patch(f'/api/bookings/reschedule/{self.paid.id}/',
                                 {'date': FUTURE_DATE, 'slot': '10:00 AM'}, format='json')

    def test_still_movable_after_the_hospital_switches_priority_off(self):
        for off in ({'priority_fee': 0}, {'priority_per_slot': 0}):
            with self.subTest(off=off):
                Doctor.objects.filter(pk=self.doctor.pk).update(
                    **{'priority_fee': 50, 'priority_per_slot': 1, **off})
                self.paid.slot = '09:00 AM'
                self.paid.free_reschedule = True
                self.paid.save(update_fields=['slot', 'free_reschedule'])
                r = self._move()
                self.assertEqual(r.status_code, 200, r.content)
                self.paid.refresh_from_db()
                self.assertEqual(self.paid.slot, '10:00 AM')
                self.assertTrue(self.paid.is_priority)        # it was paid for

    @mock.patch('payments.views.create_order', return_value={'order_id': 'o', 'key': 'k'})
    def test_the_paid_reschedule_precheck_lets_it_move_too(self, _):
        Doctor.objects.filter(pk=self.doctor.pk).update(priority_fee=0)
        r = self.client.post('/api/payment/create-order/', {
            'amount': 5, 'booking_id': self.paid.id, 'date': FUTURE_DATE, 'slot': '10:00 AM',
        }, format='json')
        self.assertEqual(r.status_code, 200, r.content)

    def test_refused_while_priority_is_on_sale_and_the_seats_are_full(self):
        self.book('10:00 AM', priority=True)
        self.assertEqual(self._move().status_code, 400)


class PriorityEditAfterPayoutChangeTests(PriorityWorld, TestCase):
    def test_unrelated_edits_still_save_once_payout_details_are_gone(self):
        self.make_actors(priority_fee=50)
        Doctor.objects.filter(pk=self.doctor.pk).update(upi_vpa='')
        staff = User.objects.create(username='staff', mobile='9000000004', role='hospital',
                                    last_name=str(self.hospital.id))
        self.client.force_authenticate(staff)
        url = f'/api/doctors/{self.doctor.id}/'
        # The app never sends priority_fee; the website re-sends it unchanged.
        for body in ({'max_per_slot': 12}, {'max_per_slot': 13, 'priority_fee': 50}):
            with self.subTest(body=body):
                r = self.client.patch(url, body, format='json')
                self.assertEqual(r.status_code, 200, r.content)
