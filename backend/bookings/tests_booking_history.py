"""
Hospital booking history (ROADMAP 105): GET /api/bookings/history/<id>/?from=&to=

A register the hospital can open for any dates, not just the queue's last 7 days.
Read-only; no ids of payments or orders, no call note.

Run:  python manage.py test bookings.tests_booking_history
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from bookings import views
from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital, HospitalStaff
from payments.models import Payment, Refund
from scans.models import Scan

User = get_user_model()


class HistoryBase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9200000002', password='x')
        self.other = Hospital.objects.create(
            name='Other', city='Hyd', mobile='9200000012', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9200000003', fee=200, slots=['09:00 AM'])
        self.other_doctor = Doctor.objects.create(
            hospital=self.other, name='Other Dr', specialization='GP',
            mobile='9200000013', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(
            username='pat', first_name='Asha', mobile='9200000001', role='patient')
        self.staff = User.objects.create(
            username='staff', mobile='9200000004', role='hospital',
            last_name=str(self.hospital.id))
        self.other_staff = User.objects.create(
            username='staff2', mobile='9200000014', role='hospital',
            last_name=str(self.other.id))
        self.admin = User.objects.create(
            username='adm', mobile='9200000005', role='admin')
        self.client = APIClient()
        self.client.force_authenticate(user=self.staff)
        self._n = 0

    def day(self, offset=0):
        return self.today + timedelta(days=offset)

    def book(self, *, days=0, slot='09:00 AM', status=Booking.CONFIRMED, doctor=None,
             hospital=None, **extra):
        self._n += 1
        return Booking.objects.create(
            user=self.patient, doctor=doctor or self.doctor,
            hospital=hospital or self.hospital, date=self.day(days), slot=slot,
            token=f'TW-H{self._n}', status=status, **extra)

    def pay(self, booking, final='50.00', offline='0', status=Payment.PAID):
        return Payment.objects.create(
            booking=booking, order_id=f'order_{booking.id}', payment_id=f'pay_{booking.id}',
            amount=int(Decimal(final)), final_amount=Decimal(final),
            offline_doctor_fee=Decimal(offline), status=status)

    def get(self, frm=None, to=None, hospital=None):
        q = {}
        if frm is not None:
            q['from'] = frm.isoformat() if hasattr(frm, 'isoformat') else frm
        if to is not None:
            q['to'] = to.isoformat() if hasattr(to, 'isoformat') else to
        return self.client.get(f'/api/bookings/history/{(hospital or self.hospital).id}/', q)

    def rows(self, frm, to):
        return self.get(frm, to).data['bookings']


class AccessTests(HistoryBase):
    def test_own_hospital_may_read(self):
        self.assertEqual(self.get(self.day(), self.day()).status_code, 200)

    def test_another_hospital_is_refused(self):
        self.client.force_authenticate(user=self.other_staff)
        self.assertEqual(self.get(self.day(), self.day()).status_code, 403)

    def test_a_patient_is_refused(self):
        self.client.force_authenticate(user=self.patient)
        self.assertEqual(self.get(self.day(), self.day()).status_code, 403)

    def test_anonymous_is_refused(self):
        self.client.force_authenticate(user=None)
        self.assertIn(self.get(self.day(), self.day()).status_code, (401, 403))

    def test_admin_may_read_any_hospital(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.get(self.day(), self.day()).status_code, 200)


class DateTests(HistoryBase):
    def test_missing_or_bad_dates_are_a_plain_400(self):
        for frm, to in [(None, None), (self.day(), None), ('nope', 'nope'), ('2026-13-45', '2026-12-01')]:
            r = self.get(frm, to)
            self.assertEqual(r.status_code, 400, (frm, to))
            self.assertIn('date', r.data['message'])

    def test_from_after_to_is_refused(self):
        r = self.get(self.day(1), self.day(0))
        self.assertEqual(r.status_code, 400)
        self.assertIn('From', r.data['message'])

    def test_a_year_is_allowed_and_longer_is_not(self):
        self.assertEqual(self.get(self.day(-365), self.day(0)).status_code, 200)   # 366 days
        r = self.get(self.day(-366), self.day(0))                                   # 367 days
        self.assertEqual(r.status_code, 400)
        self.assertIn('one year', r.data['message'])


class RangeAndOrderTests(HistoryBase):
    def test_only_the_range_and_only_this_hospital(self):
        inside = self.book(days=-30)
        self.book(days=-31)                       # a day before the range
        self.book(days=1)                         # a day after
        self.book(days=-30, doctor=self.other_doctor, hospital=self.other)
        rows = self.rows(self.day(-30), self.day(0))
        self.assertEqual([r['number'] for r in rows], [inside.token])

    def test_every_status_is_listed(self):
        for st, _ in Booking.STATUS:
            self.book(status=st)
        self.assertEqual(len(self.rows(self.day(), self.day())), len(Booking.STATUS))

    def test_date_then_clock_order_then_booking_order(self):
        # Booked in a scrambled order; the string "01:00 PM" < "09:00 AM" would mis-sort.
        late = self.book(days=0, slot='01:00 PM')
        tomorrow = self.book(days=1, slot='09:00 AM')
        first = self.book(days=0, slot='09:00 AM')
        noon = self.book(days=0, slot='12:30 PM')
        second = self.book(days=0, slot='09:00 AM')
        got = [r['number'] for r in self.rows(self.day(), self.day(1))]
        self.assertEqual(got, [first.token, second.token, noon.token, late.token, tomorrow.token])


class FieldTests(HistoryBase):
    def test_row_carries_the_register_fields_and_nothing_secret(self):
        b = self.book(patient_age=41, call_note='admin only')
        self.pay(b, final='26.00', offline='200')
        row = self.rows(self.day(), self.day())[0]
        self.assertEqual(set(row), {
            'date', 'slot', 'provider', 'number', 'patient_name', 'patient_mobile',
            'patient_age', 'status', 'booked_via', 'paid_online', 'to_collect', 'handled_by'})
        self.assertEqual(row['date'], self.day().isoformat())
        self.assertEqual(row['provider'], 'Rao')
        self.assertEqual(row['patient_age'], 41)
        self.assertEqual(row['paid_online'], '26.00')
        self.assertEqual(row['to_collect'], '200.00')
        blob = str(self.get(self.day(), self.day()).data)
        for secret in ('pay_', 'order_', 'admin only', 'call_note', 'payment_id', 'order_id'):
            self.assertNotIn(secret, blob)

    def test_patient_is_the_beneficiary_when_booked_for_someone(self):
        self.book(booked_for_name='Amma', booked_for_mobile='9333333333')
        self.book(days=1)
        a, b = self.rows(self.day(), self.day(1))
        self.assertEqual((a['patient_name'], a['patient_mobile']), ('Amma', '9333333333'))
        self.assertEqual((b['patient_name'], b['patient_mobile']), ('Asha', '9200000001'))

    def test_number_is_the_day_number_else_the_token(self):
        walk = self.book(booked_via='desk', day_number=7)
        online = self.book(days=1)
        a, b = self.rows(self.day(), self.day(1))
        self.assertEqual(a['number'], '7')
        self.assertEqual(b['number'], online.token)
        self.assertNotEqual(walk.token, '7')

    def test_how_it_was_booked(self):
        for i, via in enumerate(['app', 'web', 'desk', 'self', '']):
            self.book(days=i, booked_via=via)
        got = [r['booked_via'] for r in self.rows(self.day(), self.day(4))]
        self.assertEqual(got, ['App', 'Website', 'Walk-in', 'Self check-in', 'Online'])

    def test_a_scan_booking_shows_the_test_name(self):
        centre = Hospital.objects.create(name='Vijaya', city='Hyd', mobile='9200000021', password='x',
                                         kind=Hospital.SCAN_CENTER)
        scan = Scan.objects.create(center=centre, name='MRI Brain', modality='MRI',
                                   price=1000, slots=['09:00 AM'])
        self._n += 1
        Booking.objects.create(user=self.patient, scan=scan, hospital=centre, date=self.day(),
                               slot='09:00 AM', token='TW-SCAN')
        self.client.force_authenticate(user=self.admin)
        rows = self.get(self.day(), self.day(), hospital=centre).data['bookings']
        self.assertEqual(rows[0]['provider'], 'MRI Brain')

    def test_who_handled_it(self):
        person = HospitalStaff.objects.create(hospital=self.hospital, name='Lakshmi', pin_hash='x')
        self.book(status=Booking.COMPLETED, completed_by_staff=person)
        self.book(days=1, status=Booking.COMPLETED)
        a, b = self.rows(self.day(), self.day(1))
        self.assertEqual((a['handled_by'], b['handled_by']), ('Lakshmi', ''))

    def test_no_payment_row_means_nothing_paid_and_nothing_known_to_collect(self):
        self.book(booked_via='desk')
        row = self.rows(self.day(), self.day())[0]
        self.assertEqual((row['paid_online'], row['to_collect']), ('0.00', None))

    def test_unpaid_payment_is_not_money_paid(self):
        self.pay(self.book(), final='50.00', status=Payment.CREATED)
        self.assertEqual(self.rows(self.day(), self.day())[0]['paid_online'], '0.00')

    def test_refund_comes_off_paid_and_a_cancelled_visit_collects_nothing(self):
        b = self.book(status=Booking.CANCELLED)
        p = self.pay(b, final='100.00', offline='200')
        Refund.objects.create(payment=p, refund_percentage=Decimal('1.00'),
                              doctor_loss=Decimal('0'), platform_loss=Decimal('60.00'))
        row = self.rows(self.day(), self.day())[0]
        self.assertEqual((row['paid_online'], row['to_collect']), ('40.00', '0.00'))


class SummaryTests(HistoryBase):
    def test_a_no_show_collects_nothing_either(self):
        self.pay(self.book(status=Booking.NO_SHOW), final='10.00', offline='300')
        self.pay(self.book(status=Booking.COMPLETED), final='10.00', offline='100')
        data = self.get(self.day(), self.day()).data
        self.assertEqual(sorted(r['to_collect'] for r in data['bookings']), ['0.00', '100.00'])
        self.assertEqual(data['summary']['to_collect'], '100.00')

    def test_counts_and_totals(self):
        a = self.book(status=Booking.COMPLETED)
        self.pay(a, final='30.00', offline='200')
        b = self.book(days=1, status=Booking.COMPLETED)
        self.pay(b, final='20.00', offline='150')
        c = self.book(days=1, status=Booking.CANCELLED)
        self.pay(c, final='10.00', offline='999')       # cancelled: nothing to collect
        self.book(days=1, status=Booking.NO_SHOW)
        s = self.get(self.day(), self.day(1)).data['summary']
        self.assertEqual(s['total'], 4)
        self.assertEqual(s['by_status']['COMPLETED'], 2)
        self.assertEqual(s['by_status']['CANCELLED'], 1)
        self.assertEqual(s['by_status']['NO_SHOW'], 1)
        self.assertEqual(s['by_status']['CONFIRMED'], 0)
        self.assertEqual(s['paid_online'], '60.00')
        self.assertEqual(s['to_collect'], '350.00')

    def test_empty_range(self):
        data = self.get(self.day(), self.day()).data
        self.assertEqual(data['bookings'], [])
        self.assertEqual(data['summary']['total'], 0)
        self.assertEqual(data['summary']['paid_online'], '0.00')
        self.assertFalse(data['truncated'])


class CapAndQueryTests(HistoryBase):
    def test_capped_rows_say_truncated(self):
        old = views.HISTORY_MAX_ROWS
        views.HISTORY_MAX_ROWS = 3
        try:
            for i in range(5):
                self.book(days=i)
            data = self.get(self.day(), self.day(4)).data
        finally:
            views.HISTORY_MAX_ROWS = old
        self.assertTrue(data['truncated'])
        self.assertEqual(len(data['bookings']), 3)
        self.assertEqual(data['bookings'][0]['date'], self.day().isoformat())   # earliest kept
        self.assertEqual(data['summary']['total'], 3)

    def test_exactly_at_the_cap_is_not_truncated(self):
        old = views.HISTORY_MAX_ROWS
        views.HISTORY_MAX_ROWS = 3
        try:
            for i in range(3):
                self.book(days=i)
            data = self.get(self.day(), self.day(4)).data
        finally:
            views.HISTORY_MAX_ROWS = old
        self.assertFalse(data['truncated'])

    def test_query_count_does_not_grow_with_rows(self):
        person = HospitalStaff.objects.create(hospital=self.hospital, name='L', pin_hash='x')

        def add(n):
            for i in range(n):
                b = self.book(days=i % 3, status=Booking.COMPLETED, completed_by_staff=person)
                p = self.pay(b, offline='100')
                Refund.objects.create(payment=p, refund_percentage=Decimal('0.5'),
                                      doctor_loss=Decimal('1'), platform_loss=Decimal('1'))

        def count():
            self.get(self.day(), self.day(3))                  # warm the session/auth caches
            with CaptureQueriesContext(connection) as ctx:
                self.get(self.day(), self.day(3))
            return len(ctx)

        add(2)
        few = count()
        add(12)
        self.assertEqual(count(), few)
