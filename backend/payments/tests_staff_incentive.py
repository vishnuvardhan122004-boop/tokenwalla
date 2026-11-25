"""
Staff incentive (ROADMAP 60) — ₹7 (₹4.75 before 2026-11-10) to one front-desk person per hospital for
every booking where the patient paid our service fee online and the visit was
COMPLETED. TokenWalla funds it; nobody else is billed and no patient price
moves.

What can go wrong with money here, and the test that holds it:

  * an incentive earned on a booking we were not paid a service fee for
    (walk-in, pass redemption, cancelled, no-show, refunded, unpaid),
  * the same booking paid twice (one row per booking, a second run, mark-paid),
  * the flag off still paying, or turning it on back-paying history,
  * a stale admin screen stamping money it never showed,
  * the payee's UPI leaking publicly or changing without a trace.

Run:  python manage.py test payments.tests_staff_incentive
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import STAFF_INCENTIVE, STAFF_INCENTIVE_FROM
from payments.models import Payment, Refund, StaffIncentive
from scans.models import Scan

User = get_user_model()

# A day that is safely on/after the cut-over whatever today's date is, so no
# test depends on the clock (CLAUDE.md traps 2 and 3).
DAY = STAFF_INCENTIVE_FROM + timedelta(days=1)
UPI = 'frontdesk@okhdfc'


def run_payouts():
    call_command('run_daily_payouts', stdout=mock.MagicMock())


class World:
    n = 0

    def make_world(self, *, upi=UPI):
        self.user = User.objects.create(username='pat', mobile='9000000001', role='patient')
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000002', password='x',
            incentive_name='Ravi', incentive_upi=upi)
        self.other = Hospital.objects.create(
            name='Rainbow', city='Hyd', mobile='9000000009', password='x',
            incentive_name='Sita', incentive_upi='sita@okicici')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000003', fee=200, slots=['09:00 AM'])
        self.owner = User.objects.create(
            username='9000000002', mobile='9000000002', role='hospital',
            last_name=str(self.hospital.id))
        self.other_owner = User.objects.create(
            username='9000000009', mobile='9000000009', role='hospital',
            last_name=str(self.other.id))
        self.admin = User.objects.create(username='admin', mobile='9000000000', role='admin')
        self.api = APIClient()

    def book(self, *, status='COMPLETED', date=DAY, paid=True, platform_fee='20.00',
             pay_status=None, doctor=None, hospital=None):
        World.n += 1
        doctor = doctor or self.doctor
        b = Booking.objects.create(
            user=self.user, doctor=doctor, hospital=hospital or doctor.hospital,
            date=date, slot='09:00 AM', token=f'T{World.n}', status=status)
        if paid:
            Payment.objects.create(
                booking=b, order_id=f'o{World.n}', payment_id=f'p{World.n}', amount=25,
                status=pay_status or Payment.PAID, platform_fee=Decimal(platform_fee),
                gateway_fee=Decimal('1.50'), gst_amount=Decimal('3.97'),
                final_amount=Decimal('26.00'))
        return b

    def refund(self, booking):
        return Refund.objects.create(
            payment=booking.payment, refund_percentage=Decimal('1.00'),
            doctor_loss=Decimal('0'), platform_loss=Decimal('20.00'),
            razorpay_refund_id=f'r{booking.id}')

    def incentive(self, booking, amount='4.75', **kw):
        return StaffIncentive.objects.create(
            hospital=booking.hospital, booking=booking, amount=Decimal(amount), **kw)


# ─────────────────────────────────────────────────────────────────────────────
# The daily step
# ─────────────────────────────────────────────────────────────────────────────

@override_settings(STAFF_INCENTIVE_ENABLED=True)
class LedgerStepTests(World, TestCase):
    def setUp(self):
        self.make_world()

    def test_a_paid_completed_booking_gets_one_row_and_a_rerun_writes_nothing(self):
        b = self.book()
        run_payouts()
        row = StaffIncentive.objects.get(booking=b)
        self.assertEqual(row.amount, STAFF_INCENTIVE)
        self.assertEqual(row.amount, Decimal('7.00'))
        self.assertEqual(row.hospital_id, self.hospital.id)
        self.assertIsNone(row.paid_at)
        self.assertEqual(row.utr, '')
        run_payouts()
        self.assertEqual(StaffIncentive.objects.count(), 1)

    def test_the_row_is_the_booking_not_a_second_one_for_the_same_booking(self):
        b = self.book()
        self.incentive(b)
        with self.assertRaises(Exception):
            StaffIncentive.objects.create(hospital=self.hospital, booking=b, amount=Decimal('4.75'))

    def test_a_scan_booking_counts_and_belongs_to_the_centre(self):
        scan = Scan.objects.create(center=self.other, name='MRI', price=2000, slots=['09:00 AM'])
        World.n += 1
        b = Booking.objects.create(
            user=self.user, scan=scan, hospital=self.other, date=DAY, slot='09:00 AM',
            token=f'T{World.n}', status='COMPLETED')
        Payment.objects.create(
            booking=b, order_id='os', payment_id='ps', amount=25, status=Payment.PAID,
            platform_fee=Decimal('20.00'), final_amount=Decimal('26.00'))
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).hospital_id, self.other.id)

    def test_only_a_paid_completed_unrefunded_booking_with_a_service_fee_earns(self):
        cancelled = self.book(status='CANCELLED')
        no_show = self.book(status='NO_SHOW')
        still_open = self.book(status='CONFIRMED')
        refunded = self.book()
        self.refund(refunded)
        pass_redeemed = self.book(platform_fee='0.00')       # service fee waived by a pass
        walk_in = self.book(paid=False)                      # no Payment at all
        unpaid = self.book(pay_status=Payment.CREATED)       # order made, never captured
        failed = self.book(pay_status=Payment.FAILED)
        before_cutover = self.book(date=STAFF_INCENTIVE_FROM - timedelta(days=1))
        earns = self.book()
        run_payouts()
        self.assertEqual(
            set(StaffIncentive.objects.values_list('booking_id', flat=True)), {earns.id})
        for b in (cancelled, no_show, still_open, refunded, pass_redeemed, walk_in,
                  unpaid, failed, before_cutover):
            self.assertFalse(StaffIncentive.objects.filter(booking=b).exists(), b.status)

    def test_the_cutover_day_itself_is_included(self):
        b = self.book(date=STAFF_INCENTIVE_FROM)
        run_payouts()
        self.assertTrue(StaffIncentive.objects.filter(booking=b).exists())

    def test_a_hospital_with_no_upi_gets_no_row_until_one_is_set(self):
        self.hospital.incentive_upi = ''
        self.hospital.save()
        b = self.book()
        run_payouts()
        self.assertFalse(StaffIncentive.objects.exists())
        self.hospital.incentive_upi = UPI
        self.hospital.save()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, Decimal('7.00'))

    def test_a_row_written_at_the_old_rate_keeps_it(self):
        b = self.book()
        old = self.incentive(b)                        # ledgered before the rate change: ₹4.75
        run_payouts()
        old.refresh_from_db()
        self.assertEqual(old.amount, Decimal('4.75'))
        self.assertEqual(StaffIncentive.objects.count(), 1)

    def test_each_row_goes_to_its_own_hospital(self):
        other_doc = Doctor.objects.create(
            hospital=self.other, name='Dr Lee', specialization='GP',
            mobile='9000000004', fee=200, slots=['09:00 AM'])
        a, b = self.book(), self.book(doctor=other_doc)
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=a).hospital_id, self.hospital.id)
        self.assertEqual(StaffIncentive.objects.get(booking=b).hospital_id, self.other.id)

    def test_the_doctor_ledger_is_untouched(self):
        from payments.models import DoctorLedger
        self.book()
        run_payouts()
        # SERVICE_ONLY booking, doctor_fee 0: no ledger row, and the incentive
        # never borrowed one.
        self.assertFalse(DoctorLedger.objects.exists())
        self.assertEqual(Booking.objects.get().doctor_payout_status, Booking.PAYOUT_PAID)


class FlagOffTests(World, TestCase):
    def setUp(self):
        self.make_world()

    def test_the_flag_defaults_to_off(self):
        from django.conf import settings
        self.assertFalse(settings.STAFF_INCENTIVE_ENABLED)

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_off_writes_a_zero_row_and_turning_it_on_later_changes_nothing(self):
        b = self.book()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, Decimal('0'))
        with override_settings(STAFF_INCENTIVE_ENABLED=True):
            run_payouts()
            self.assertEqual(StaffIncentive.objects.get(booking=b).amount, Decimal('0'))
            fresh = self.book()
            run_payouts()
            self.assertEqual(StaffIncentive.objects.get(booking=fresh).amount, STAFF_INCENTIVE)

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_off_with_no_upi_still_writes_the_zero_row_so_a_later_upi_pays_nothing(self):
        # The gap found 2026-11-08: while off, a hospital with no staff UPI was
        # skipped, so its booking stayed unhandled and entering a UPI after the
        # flag went on paid ₹4.75 for a booking completed while it was off.
        self.hospital.incentive_upi = ''
        self.hospital.save()
        b = self.book()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, Decimal('0'))
        self.hospital.incentive_upi = UPI
        self.hospital.save()
        with override_settings(STAFF_INCENTIVE_ENABLED=True):
            run_payouts()
            self.assertEqual(StaffIncentive.objects.get(booking=b).amount, Decimal('0'))
            self.api.force_authenticate(self.admin)
            self.assertEqual(
                self.api.get('/api/payment/incentives/pending/').json()['incentives'], [])

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_on_with_no_upi_still_holds_and_pays_once_a_upi_is_entered(self):
        # Decided with Vishnu 2026-11-08: while ON, no UPI means "held", not "lost".
        self.hospital.incentive_upi = ''
        self.hospital.save()
        b = self.book()
        run_payouts()
        self.assertFalse(StaffIncentive.objects.filter(booking=b).exists())
        self.hospital.incentive_upi = UPI
        self.hospital.save()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, STAFF_INCENTIVE)

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_7_nov_never_earns_the_flag_was_off_all_that_day(self):
        # The flag went on at ~02:50 IST on 8 Nov; no 7 Nov booking was ever
        # meant to earn (decided with Vishnu 2026-11-08).
        from datetime import date
        self.assertEqual(STAFF_INCENTIVE_FROM, date(2026, 11, 8))
        seventh = self.book(date=date(2026, 11, 7))
        eighth = self.book(date=date(2026, 11, 8))
        run_payouts()
        self.assertFalse(StaffIncentive.objects.filter(booking=seventh).exists())
        self.assertEqual(StaffIncentive.objects.get(booking=eighth).amount, STAFF_INCENTIVE)

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_off_leaves_nothing_owed(self):
        self.book()
        run_payouts()
        self.api.force_authenticate(self.admin)
        r = self.api.get('/api/payment/incentives/pending/')
        self.assertEqual(r.json()['incentives'], [])


# ─────────────────────────────────────────────────────────────────────────────
# The hospital's own totals
# ─────────────────────────────────────────────────────────────────────────────

@override_settings(STAFF_INCENTIVE_ENABLED=True)
class HospitalIncentiveViewTests(World, TestCase):
    def setUp(self):
        self.make_world()

    def url(self, h=None):
        return f'/api/hospitals/{(h or self.hospital).id}/incentive/'

    def test_another_hospital_is_refused_and_anonymous_is_refused(self):
        self.assertEqual(self.api.get(self.url()).status_code, 401)
        self.api.force_authenticate(self.other_owner)
        self.assertEqual(self.api.get(self.url()).status_code, 403)

    def test_a_patient_is_refused(self):
        self.api.force_authenticate(self.user)
        self.assertEqual(self.api.get(self.url()).status_code, 403)

    def test_owner_and_admin_can_read(self):
        for u in (self.owner, self.admin):
            self.api.force_authenticate(u)
            self.assertEqual(self.api.get(self.url()).status_code, 200)

    def test_unknown_hospital_is_404(self):
        self.api.force_authenticate(self.admin)
        self.assertEqual(self.api.get('/api/hospitals/999999/incentive/').status_code, 404)

    def test_totals_across_a_month_boundary(self):
        today = timezone.localdate()
        first = today.replace(day=1)
        last_month = first - timedelta(days=1)
        this_a = self.incentive(self.book(date=first))
        this_b = self.incentive(self.book(date=first))
        old_unpaid = self.incentive(self.book(date=last_month))
        old_paid = self.incentive(self.book(date=last_month),
                                  paid_at=timezone.now(), utr='UTR1')
        self.incentive(self.book(date=first), amount='0.00')     # recorded while off
        refunded = self.book(date=first)
        self.incentive(refunded)
        self.refund(refunded)
        self.incentive(self.book(date=first, hospital=self.other, doctor=Doctor.objects.create(
            hospital=self.other, name='Dr Lee', specialization='GP', mobile='9000000004',
            fee=200, slots=['09:00 AM'])))                      # someone else's

        self.api.force_authenticate(self.owner)
        body = self.api.get(self.url()).json()
        self.assertEqual(body['enabled'], True)
        self.assertEqual(body['per_booking'], '7.00')
        self.assertEqual(body['payee_set'], True)
        self.assertEqual(body['month_count'], 2)
        self.assertEqual(body['month_amount'], '9.50')
        # Unpaid: both this month's rows and last month's; the ₹0 row, the
        # refunded one and the paid one are not.
        self.assertEqual(body['unpaid_amount'], '14.25')
        self.assertEqual(body['paid_total'], '4.75')
        self.assertLessEqual(
            {'enabled', 'per_booking', 'month_count', 'month_amount',
             'unpaid_amount', 'paid_total', 'payee_set'}, set(body))

    def test_an_empty_hospital_reads_zero_and_reports_no_payee(self):
        self.hospital.incentive_upi = ''
        self.hospital.save()
        self.api.force_authenticate(self.owner)
        body = self.api.get(self.url()).json()
        self.assertEqual(body['month_count'], 0)
        self.assertEqual(body['month_amount'], '0.00')
        self.assertEqual(body['unpaid_amount'], '0.00')
        self.assertEqual(body['paid_total'], '0.00')
        self.assertEqual(body['payee_set'], False)

    def test_named_only_is_reported(self):
        # The card and Payments page stop asking for the hospital UPI while it's on.
        self.api.force_authenticate(self.owner)
        with override_settings(STAFF_NAMED_ONLY=False):
            self.assertIs(self.api.get(self.url()).json()['named_only'], False)
        with override_settings(STAFF_NAMED_ONLY=True):
            self.assertIs(self.api.get(self.url()).json()['named_only'], True)

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_the_flag_state_is_reported(self):
        self.api.force_authenticate(self.owner)
        self.assertEqual(self.api.get(self.url()).json()['enabled'], False)


# ─────────────────────────────────────────────────────────────────────────────
# Admin: who is owed, and marking them paid
# ─────────────────────────────────────────────────────────────────────────────

class AdminIncentiveTests(World, TestCase):
    PENDING = '/api/payment/incentives/pending/'
    PAY = '/api/payment/incentives/mark-paid/'

    def setUp(self):
        self.make_world()
        self.api.force_authenticate(self.admin)
        self.r1 = self.incentive(self.book())
        self.r2 = self.incentive(self.book())

    def pay(self, **over):
        body = {'hospital_id': self.hospital.id, 'utr': 'UTR123', 'expected_amount': '9.50'}
        body.update(over)
        return self.api.post(self.PAY, body, format='json')

    # ── who may call ──
    def test_non_admins_are_refused_on_both(self):
        for who in (None, self.user, self.owner):
            self.api.force_authenticate(who)
            self.assertIn(self.api.get(self.PENDING).status_code, (401, 403))
            self.assertIn(self.pay().status_code, (401, 403))
        self.assertFalse(StaffIncentive.objects.exclude(paid_at=None).exists())

    # ── pending ──
    def test_pending_is_one_row_per_hospital_with_the_payee(self):
        Doctor.objects.create(hospital=self.other, name='Dr Lee', specialization='GP',
                              mobile='9000000004', fee=200, slots=['09:00 AM'])
        self.hospital.incentive_upi_changed_at = timezone.now()
        self.hospital.save()
        rows = self.api.get(self.PENDING).json()['incentives']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['hospital_id'], self.hospital.id)
        self.assertEqual(row['hospital_name'], 'Apollo')
        self.assertEqual(row['count'], 2)
        self.assertEqual(row['amount'], '9.50')
        self.assertEqual(row['payee_name'], 'Ravi')
        self.assertEqual(row['payee_upi'], UPI)
        self.assertIsNotNone(row['upi_changed_at'])

    def test_pending_ignores_paid_zero_and_refunded_rows(self):
        self.incentive(self.book(), paid_at=timezone.now(), utr='OLD')
        self.incentive(self.book(), amount='0.00')
        gone = self.book()
        self.incentive(gone)
        self.refund(gone)
        row = self.api.get(self.PENDING).json()['incentives'][0]
        self.assertEqual((row['count'], row['amount']), (2, '9.50'))

    # ── mark paid ──
    def test_mark_paid_stamps_the_unpaid_rows_and_only_those(self):
        old = self.incentive(self.book(), paid_at=timezone.now() - timedelta(days=9), utr='OLD')
        zero = self.incentive(self.book(), amount='0.00')
        refunded_b = self.book()
        refunded = self.incentive(refunded_b)
        self.refund(refunded_b)
        theirs_doc = Doctor.objects.create(hospital=self.other, name='Dr Lee', specialization='GP',
                                           mobile='9000000004', fee=200, slots=['09:00 AM'])
        theirs = self.incentive(self.book(doctor=theirs_doc))
        old_paid_at = old.paid_at

        r = self.pay()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['amount_paid'], '9.50')
        for row in (self.r1, self.r2):
            row.refresh_from_db()
            self.assertIsNotNone(row.paid_at)
            self.assertEqual(row.utr, 'UTR123')
        old.refresh_from_db()
        self.assertEqual((old.utr, old.paid_at), ('OLD', old_paid_at))
        for row in (zero, refunded, theirs):
            row.refresh_from_db()
            self.assertIsNone(row.paid_at, row.id)
            self.assertEqual(row.utr, '')

    def test_paying_twice_is_refused(self):
        self.assertEqual(self.pay().status_code, 200)
        r = self.pay()
        self.assertEqual(r.status_code, 400)

    def test_a_blank_utr_is_refused(self):
        for utr in ('', '   ', None):
            self.assertEqual(self.pay(utr=utr).status_code, 400, repr(utr))
        self.assertFalse(StaffIncentive.objects.exclude(paid_at=None).exists())

    def test_a_stale_screen_gets_409_and_nothing_is_stamped(self):
        # The page showed 9.50; a booking landed since.
        self.incentive(self.book())
        r = self.pay(expected_amount='9.50')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()['current_amount'], '14.25')
        self.assertFalse(StaffIncentive.objects.exclude(paid_at=None).exists())

    def test_expected_amount_is_required_and_must_be_a_number(self):
        for bad in (None, '', 'abc'):
            self.assertEqual(self.pay(expected_amount=bad).status_code, 400, repr(bad))
        r = self.api.post(self.PAY, {'hospital_id': self.hospital.id, 'utr': 'U'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertFalse(StaffIncentive.objects.exclude(paid_at=None).exists())

    def test_the_amount_paid_is_never_taken_from_the_request(self):
        r = self.pay(amount='500.00', total='500.00')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['amount_paid'], '9.50')

    def test_unknown_hospital_is_404(self):
        self.assertEqual(self.pay(hospital_id=999999).status_code, 404)

    def test_a_hospital_with_nothing_owed_is_refused(self):
        self.assertEqual(self.pay(hospital_id=self.other.id, expected_amount='0').status_code, 400)

    def test_marking_paid_leaves_doctor_payouts_alone(self):
        b = self.r1.booking
        self.assertEqual(self.pay().status_code, 200)
        b.refresh_from_db()
        self.assertEqual(b.doctor_payout_status, Booking.PAYOUT_PENDING)


# ─────────────────────────────────────────────────────────────────────────────
# The payee fields on payment-details
# ─────────────────────────────────────────────────────────────────────────────

class PayeeDetailsTests(World, TestCase):
    def setUp(self):
        self.make_world(upi='')
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_name='')
        self.hospital.refresh_from_db()
        self.api.force_authenticate(self.owner)

    def url(self, h=None):
        return f'/api/hospitals/{(h or self.hospital).id}/payment-details/'

    def put(self, **body):
        return self.api.put(self.url(), body, format='json', REMOTE_ADDR='203.0.113.7',
                            HTTP_USER_AGENT='okhttp/4.12.0')

    def test_the_response_gains_the_three_keys(self):
        body = self.api.get(self.url()).json()
        self.assertEqual(body['incentive_name'], '')
        self.assertEqual(body['incentive_upi'], '')
        self.assertIn('incentive_upi_changed_at', body)
        self.assertIsNone(body['incentive_upi_changed_at'])

    def test_a_bad_upi_is_a_400(self):
        for bad in ('nope', 'a@', '@bank', 'a b@bank', 'x@y1'):
            r = self.put(incentive_upi=bad)
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn('incentive_upi', r.json()['errors'])
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.incentive_upi, '')

    def test_a_change_stamps_the_time_and_logs_who_made_it(self):
        with self.assertLogs('tokenwalla', level='INFO') as cm:
            r = self.put(incentive_name='Ravi', incentive_upi=UPI)
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual((self.hospital.incentive_name, self.hospital.incentive_upi),
                         ('Ravi', UPI))
        self.assertIsNotNone(self.hospital.incentive_upi_changed_at)
        self.assertAlmostEqual(
            self.hospital.incentive_upi_changed_at.timestamp(), timezone.now().timestamp(), delta=10)
        line = next(m for m in cm.output if 'Incentive UPI' in m)
        self.assertIn('203.0.113.7', line)
        self.assertIn('okhttp/4.12.0', line)
        self.assertNotIn(UPI, line)        # a payee's VPA does not belong in the log

    def test_saving_the_same_upi_or_only_the_name_does_not_restamp(self):
        self.put(incentive_upi=UPI)
        self.hospital.refresh_from_db()
        stamp = self.hospital.incentive_upi_changed_at
        self.put(incentive_upi=UPI, incentive_name='Ravi K')
        self.put(upi_id='apollo@okhdfc')
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.incentive_upi_changed_at, stamp)
        self.assertEqual(self.hospital.incentive_name, 'Ravi K')

    def test_changing_to_a_different_upi_restamps(self):
        self.put(incentive_upi=UPI)
        Hospital.objects.filter(pk=self.hospital.pk).update(
            incentive_upi_changed_at=timezone.now() - timedelta(days=30))
        self.put(incentive_upi='someone.else@paytm')
        self.hospital.refresh_from_db()
        self.assertGreater(self.hospital.incentive_upi_changed_at,
                           timezone.now() - timedelta(minutes=1))

    def test_the_stamp_cannot_be_set_by_the_client(self):
        self.put(incentive_upi_changed_at='2020-01-01T00:00:00Z')
        self.hospital.refresh_from_db()
        self.assertIsNone(self.hospital.incentive_upi_changed_at)

    def test_another_hospital_cannot_edit_the_payee(self):
        self.api.force_authenticate(self.other_owner)
        r = self.put(incentive_upi=UPI)
        self.assertEqual(r.status_code, 403)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.incentive_upi, '')

    def test_the_public_hospital_endpoints_do_not_expose_the_incentive_fields(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(
            incentive_name='Ravi Secret', incentive_upi='secretvpa@okhdfc')
        anon = APIClient()
        bodies = [anon.get(f'/api/hospitals/{self.hospital.id}/').content.decode(),
                  anon.get('/api/hospitals/').content.decode()]
        for body in bodies:
            self.assertNotIn('incentive', body)
            self.assertNotIn('secretvpa', body)
            self.assertNotIn('Ravi Secret', body)


# ─────────────────────────────────────────────────────────────────────────────
# Follow-up: staff phone, payout cycle, the fuller dashboard, WhatsApp when paid
# ─────────────────────────────────────────────────────────────────────────────

class CycleAndPhoneFieldTests(World, TestCase):
    def setUp(self):
        self.make_world()
        self.api.force_authenticate(self.owner)
        self.url = f'/api/hospitals/{self.hospital.id}/payment-details/'

    def test_frequency_defaults_to_monthly_and_phone_to_blank(self):
        body = self.api.get(self.url).json()
        self.assertEqual(body['incentive_frequency'], 'MONTHLY')
        self.assertEqual(body['incentive_phone'], '')

    def test_each_cycle_can_be_chosen_and_nothing_else(self):
        for freq in ('WEEKLY', 'FIFTEEN_DAYS', 'MONTHLY'):
            r = self.api.put(self.url, {'incentive_frequency': freq}, format='json')
            self.assertEqual(r.status_code, 200, r.content)
            self.hospital.refresh_from_db()
            self.assertEqual(self.hospital.incentive_frequency, freq)
        for bad in ('DAILY', 'weekly', '7', ''):
            r = self.api.put(self.url, {'incentive_frequency': bad}, format='json')
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn('incentive_frequency', r.json()['errors'])

    def test_phone_must_be_an_indian_mobile(self):
        for bad in ('12345', 'abcdefghij', '5123456789', '98765432101'):
            r = self.api.put(self.url, {'incentive_phone': bad}, format='json')
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn('incentive_phone', r.json()['errors'])
        r = self.api.put(self.url, {'incentive_phone': ' 9876543210 '}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.incentive_phone, '9876543210')

    def test_phone_can_be_cleared(self):
        self.api.put(self.url, {'incentive_phone': '9876543210'}, format='json')
        self.assertEqual(
            self.api.put(self.url, {'incentive_phone': ''}, format='json').status_code, 200)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.incentive_phone, '')

    def test_changing_phone_or_cycle_does_not_stamp_the_upi_change(self):
        self.api.put(self.url, {'incentive_phone': '9876543210',
                                'incentive_frequency': 'WEEKLY'}, format='json')
        self.hospital.refresh_from_db()
        self.assertIsNone(self.hospital.incentive_upi_changed_at)

    def test_neither_is_public(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(
            incentive_phone='9123456780', incentive_frequency='WEEKLY')
        anon = APIClient()
        for path in (f'/api/hospitals/{self.hospital.id}/', '/api/hospitals/'):
            body = anon.get(path).content.decode()
            self.assertNotIn('9123456780', body)
            self.assertNotIn('incentive', body)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class DashboardAndCycleTests(World, TestCase):
    def setUp(self):
        self.make_world()

    def url(self):
        return f'/api/hospitals/{self.hospital.id}/incentive/'

    def get(self):
        self.api.force_authenticate(self.owner)
        return self.api.get(self.url()).json()

    def set_created(self, row, days_ago):
        StaffIncentive.objects.filter(pk=row.pk).update(
            created_at=timezone.now() - timedelta(days=days_ago))

    def test_the_cycle_and_its_length_are_reported(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_frequency='FIFTEEN_DAYS')
        body = self.get()
        self.assertEqual(body['frequency'], 'FIFTEEN_DAYS')
        self.assertEqual(body['frequency_days'], 15)

    def test_payout_day_follows_the_fixed_calendar(self):
        from datetime import date
        from payments.incentive_utils import payout_day
        cases = [
            # WEEKLY: every Thursday, a Thursday's own bookings paid that day
            ('WEEKLY', date(2026, 11, 13), date(2026, 11, 19)),    # Fri -> next Thu
            ('WEEKLY', date(2026, 11, 18), date(2026, 11, 19)),    # Wed
            ('WEEKLY', date(2026, 11, 19), date(2026, 11, 19)),    # Thu itself
            # FIFTEEN_DAYS: 1st-14th on the 15th, 15th-end on the 1st
            ('FIFTEEN_DAYS', date(2026, 11, 1), date(2026, 11, 15)),
            ('FIFTEEN_DAYS', date(2026, 11, 14), date(2026, 11, 15)),
            ('FIFTEEN_DAYS', date(2026, 11, 15), date(2026, 12, 1)),
            ('FIFTEEN_DAYS', date(2026, 12, 31), date(2027, 1, 1)),
            # MONTHLY: the previous calendar month on the 5th
            ('MONTHLY', date(2026, 11, 1), date(2026, 12, 5)),
            ('MONTHLY', date(2026, 11, 30), date(2026, 12, 5)),
            ('MONTHLY', date(2026, 12, 31), date(2027, 1, 5)),
            ('', date(2026, 1, 31), date(2026, 2, 5)),             # unknown = monthly
        ]
        for freq, day, expect in cases:
            self.assertEqual(payout_day(freq, day), expect, (freq, day))

    def test_next_payout_is_the_date_covering_the_oldest_unpaid_booking(self):
        from payments.incentive_utils import payout_day
        today = timezone.localdate()
        old = today - timedelta(days=20)
        self.incentive(self.book(date=today))
        self.incentive(self.book(date=old))
        self.incentive(self.book(date=old - timedelta(days=30)), paid_at=timezone.now(), utr='U1')
        for freq in ('WEEKLY', 'FIFTEEN_DAYS', 'MONTHLY'):
            Hospital.objects.filter(pk=self.hospital.pk).update(incentive_frequency=freq)
            self.assertEqual(self.get()['next_payout_date'], str(payout_day(freq, old)), freq)

    def test_no_unpaid_rows_means_no_payout_date(self):
        self.assertIsNone(self.get()['next_payout_date'])
        self.incentive(self.book(), paid_at=timezone.now(), utr='U1')
        self.assertIsNone(self.get()['next_payout_date'])

    def test_daily_history_groups_earned_rows_by_visit_day_and_skips_zero_rows(self):
        today = timezone.localdate()
        d1, d2 = today - timedelta(days=1), today - timedelta(days=2)
        self.incentive(self.book(date=d1))
        self.incentive(self.book(date=d1))
        self.incentive(self.book(date=d2))
        self.incentive(self.book(date=d2), amount='0.00')
        old = self.incentive(self.book(date=today - timedelta(days=45)))
        daily = self.get()['daily']
        self.assertEqual(
            [(d['date'], d['count'], d['amount']) for d in daily],
            [(str(d1), 2, '9.50'), (str(d2), 1, '4.75')])      # newest first, 30 days only

    def test_payments_are_listed_one_line_per_payout_with_the_utr(self):
        t1 = timezone.now() - timedelta(days=9)
        t2 = timezone.now() - timedelta(days=1)
        self.incentive(self.book(), paid_at=t1, utr='UTR-A')
        self.incentive(self.book(), paid_at=t2, utr='UTR-B')
        self.incentive(self.book(), paid_at=t2, utr='UTR-B')
        self.incentive(self.book())                                  # unpaid: not a payment
        pays = self.get()['payments']
        self.assertEqual([(p['utr'], p['count'], p['amount']) for p in pays],
                         [('UTR-B', 2, '9.50'), ('UTR-A', 1, '4.75')])
        self.assertIn('paid_at', pays[0])

    def test_another_hospitals_payments_and_days_are_not_shown(self):
        doc = Doctor.objects.create(hospital=self.other, name='Dr Lee', specialization='GP',
                                    mobile='9000000004', fee=200, slots=['09:00 AM'])
        self.incentive(self.book(doctor=doc), paid_at=timezone.now(), utr='THEIRS')
        body = self.get()
        self.assertEqual(body['payments'], [])
        self.assertEqual(body['daily'], [])

    def test_the_dashboard_lists_no_booking_or_patient_detail(self):
        self.incentive(self.book())
        text = str(self.get())
        for leak in ('token', 'T1', 'pat', 'booking'):
            self.assertNotIn(f"'{leak}'", text)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class AdminCycleDueTests(World, TestCase):
    def setUp(self):
        self.make_world()
        self.api.force_authenticate(self.admin)

    def row(self):
        return self.api.get('/api/payment/incentives/pending/').json()['incentives'][0]

    @mock.patch('payments.incentive_utils.timezone.localdate')
    def test_due_on_the_payout_day_and_not_before(self, today):
        self.incentive(self.book(date=DAY))
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_frequency='WEEKLY')
        thursday = DAY + timedelta(days=(3 - DAY.weekday()) % 7)
        today.return_value = thursday - timedelta(days=1)
        row = self.row()
        self.assertEqual((row['frequency'], row['frequency_days'], row['due']), ('WEEKLY', 7, False))
        self.assertEqual(row['next_payout_date'], str(thursday))
        today.return_value = thursday
        self.assertTrue(self.row()['due'])

    def test_the_row_carries_the_next_payout_date(self):
        self.incentive(self.book())
        self.assertIn('next_payout_date', self.row())


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class PaidWhatsAppTests(World, TestCase):
    PAY = '/api/payment/incentives/mark-paid/'

    def setUp(self):
        self.make_world()
        self.api.force_authenticate(self.admin)
        self.incentive(self.book())
        self.incentive(self.book())
        p = mock.patch('notifications.whatsapp.send_template',
                       return_value={'success': True, 'message_id': 'wamid.1', 'error': None})
        self.send = p.start()
        self.addCleanup(p.stop)

    def pay(self, **over):
        body = {'hospital_id': self.hospital.id, 'utr': 'UTR123', 'expected_amount': '9.50'}
        body.update(over)
        return self.api.post(self.PAY, body, format='json')

    def test_a_paid_message_goes_to_the_staff_phone(self):
        from django.conf import settings
        from notifications.models import WhatsAppLog
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_phone='9876543210')
        self.assertEqual(self.pay().status_code, 200)
        self.send.assert_called_once()
        kw = self.send.call_args.kwargs
        self.assertEqual(kw['to_mobile'], '9876543210')
        self.assertEqual(kw['template_name'], settings.WHATSAPP_TEMPLATE_STAFF_INCENTIVE)
        self.assertEqual(kw['params'], ['Ravi', '9.50', '2', 'Apollo', 'UTR123'])
        log = WhatsAppLog.objects.get(event_type='staff_incentive_paid')
        self.assertEqual((log.status, log.wa_message_id), ('sent', 'wamid.1'))

    def test_no_phone_means_no_message_and_still_paid(self):
        r = self.pay()
        self.assertEqual(r.status_code, 200)
        self.send.assert_not_called()

    def test_a_blank_staff_name_still_sends_a_non_blank_param(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(
            incentive_phone='9876543210', incentive_name='')
        self.pay()
        self.assertTrue(self.send.call_args.kwargs['params'][0].strip())

    def test_a_failed_send_never_fails_or_undoes_the_payment(self):
        from notifications.models import WhatsAppLog
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_phone='9876543210')
        self.send.return_value = {'success': False, 'message_id': None, 'error': 'template not approved'}
        self.assertEqual(self.pay().status_code, 200)
        self.assertEqual(WhatsAppLog.objects.get(event_type='staff_incentive_paid').status, 'failed')
        self.assertEqual(StaffIncentive.objects.exclude(paid_at=None).count(), 2)

    def test_an_exception_in_the_sender_never_fails_the_payment(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_phone='9876543210')
        self.send.side_effect = RuntimeError('graph down')
        self.assertEqual(self.pay().status_code, 200)
        self.assertEqual(StaffIncentive.objects.exclude(paid_at=None).count(), 2)

    def test_a_refused_payment_sends_nothing(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(incentive_phone='9876543210')
        self.assertEqual(self.pay(utr='').status_code, 400)
        self.assertEqual(self.pay(expected_amount='1.00').status_code, 409)
        self.send.assert_not_called()
