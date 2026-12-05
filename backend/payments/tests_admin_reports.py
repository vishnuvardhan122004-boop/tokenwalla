"""
AdminReportsView (`GET /api/payment/reports/`) — the counts, and the
bookings-by-location breakdown that tells the admin which city is actually
generating volume.

Run:  python manage.py test payments.tests_admin_reports
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class AdminReportsLocationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create(
            username='boss', mobile='9000006000', role='admin')
        self.patient = User.objects.create(
            username='pat-loc', mobile='9000006001', role='patient')

        self.hyd = Hospital.objects.create(
            name='Apollo Hyd', city='Hyderabad', mobile='9000006002', password='x')
        self.blr = Hospital.objects.create(
            name='Rainbow Blr', city='Bengaluru', mobile='9000006003', password='x')

        self.doc_hyd = Doctor.objects.create(
            hospital=self.hyd, name='Rao', specialization='GP',
            mobile='9000006004', fee=200, slots=['09:00 AM'])
        self.doc_blr = Doctor.objects.create(
            hospital=self.blr, name='Iyer', specialization='GP',
            mobile='9000006005', fee=200, slots=['09:00 AM'])

        self.client.force_authenticate(self.admin)

    def book(self, doctor, hospital, n=1):
        today = timezone.localdate()
        for i in range(n):
            Booking.objects.create(
                user=self.patient, doctor=doctor, hospital=hospital,
                date=today, slot='09:00 AM', token=f'TW-LOC-{hospital.id}-{i}',
                status=Booking.CONFIRMED,
            )

    def test_by_location_groups_and_ranks_by_volume(self):
        self.book(self.doc_hyd, self.hyd, n=3)
        self.book(self.doc_blr, self.blr, n=1)

        r = self.client.get('/api/payment/reports/')
        self.assertEqual(r.status_code, 200, r.content)
        by_location = r.data['by_location']

        self.assertEqual(r.data['total'], 4)
        # Ranked, busiest city first.
        self.assertEqual(by_location[0]['city'], 'Hyderabad')
        self.assertEqual(by_location[0]['count'], 3)
        self.assertEqual(by_location[1]['city'], 'Bengaluru')
        self.assertEqual(by_location[1]['count'], 1)

    def test_fractions_sum_to_one(self):
        self.book(self.doc_hyd, self.hyd, n=3)
        self.book(self.doc_blr, self.blr, n=1)

        r = self.client.get('/api/payment/reports/')
        total_fraction = sum(row['fraction'] for row in r.data['by_location'])
        self.assertAlmostEqual(total_fraction, 1.0, places=3)

    def test_no_bookings_returns_empty_breakdown_without_dividing_by_zero(self):
        r = self.client.get('/api/payment/reports/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['total'], 0)
        self.assertEqual(r.data['by_location'], [])

    def test_hospital_with_blank_city_is_labelled_unknown(self):
        blank_city_hospital = Hospital.objects.create(
            name='No City Clinic', city='', mobile='9000006006', password='x')
        doc = Doctor.objects.create(
            hospital=blank_city_hospital, name='Blank', specialization='GP',
            mobile='9000006007', fee=200, slots=['09:00 AM'])
        self.book(doc, blank_city_hospital, n=1)

        r = self.client.get('/api/payment/reports/')
        cities = [row['city'] for row in r.data['by_location']]
        self.assertIn('Unknown', cities)


class AdminReportsCollectedTests(TestCase):
    """`collected`: booking payments taken online, minus refunds, over the
    whole table. The page used to add up every booking's amount, refunded and
    cancelled ones included."""
    setUp = AdminReportsLocationTests.setUp

    def pay(self, i, final, status='PAID'):
        from decimal import Decimal
        from payments.models import Payment
        b = Booking.objects.create(
            user=self.patient, doctor=self.doc_hyd, hospital=self.hyd,
            date=timezone.localdate(), slot='09:00 AM', token=f'TW-COL-{i}',
            status=Booking.CONFIRMED, amount=999)
        return Payment.objects.create(
            booking=b, order_id=f'order_col_{i}', payment_id=f'pay_col_{i}',
            amount=int(Decimal(final)), final_amount=Decimal(final), status=status)

    def test_collected_is_paid_minus_refunds(self):
        from decimal import Decimal
        from payments.models import Payment, Refund
        self.pay(1, '100.50')
        refunded = self.pay(2, '50.00')
        Refund.objects.create(payment=refunded, refund_percentage=Decimal('1.00'),
                              doctor_loss=Decimal('20.00'), platform_loss=Decimal('10.00'))
        self.pay(3, '70.00', status=Payment.CREATED)   # never paid
        self.pay(4, '80.00', status=Payment.FAILED)

        r = self.client.get('/api/payment/reports/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['collected'], '120.50')

    def test_collected_is_zero_with_no_payments(self):
        r = self.client.get('/api/payment/reports/')
        self.assertEqual(r.data['collected'], '0.00')


class AdminReportsByDayTests(TestCase):
    """`?date=` lists one appointment day, so the admin can call those patients."""

    setUp = AdminReportsLocationTests.setUp

    def _on(self, token, date):
        return Booking.objects.create(
            user=self.patient, doctor=self.doc_hyd, hospital=self.hyd,
            date=date, slot='09:00 AM', token=token, status=Booking.CONFIRMED)

    def test_date_lists_only_that_day_and_keeps_the_totals(self):
        from datetime import timedelta
        today = timezone.localdate()
        self._on('TW-TODAY', today)
        self._on('TW-TMRW', today + timedelta(days=1))

        r = self.client.get('/api/payment/reports/', {'date': (today + timedelta(days=1)).isoformat()})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual([b['token'] for b in r.data['bookings']], ['TW-TMRW'])
        self.assertEqual(r.data['total'], 2)

        r = self.client.get('/api/payment/reports/')
        self.assertEqual(len(r.data['bookings']), 2)

    def test_a_bad_date_is_refused(self):
        for bad in ('tomorrow', '2026-13-40'):
            r = self.client.get('/api/payment/reports/', {'date': bad})
            self.assertEqual(r.status_code, 400, bad)

    def test_a_patient_cannot_read_it(self):
        self.client.force_authenticate(self.patient)
        r = self.client.get('/api/payment/reports/', {'date': timezone.localdate().isoformat()})
        self.assertEqual(r.status_code, 403)


class AdminCallNoteTests(TestCase):
    """The admin's note from calling a patient: saved, shown on Reports, never to the patient."""

    setUp = AdminReportsLocationTests.setUp

    def _booking(self):
        return Booking.objects.create(
            user=self.patient, doctor=self.doc_hyd, hospital=self.hyd,
            date=timezone.localdate(), slot='09:00 AM', token='TW-NOTE', status=Booking.CONFIRMED)

    def test_a_note_is_saved_and_shown_on_reports(self):
        b = self._booking()
        r = self.client.patch(f'/api/payment/reports/{b.id}/note/', {'note': '  Rang, slot too far  '}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        b.refresh_from_db()
        self.assertEqual(b.call_note, 'Rang, slot too far')
        self.assertIsNotNone(b.call_note_at)

        row = self.client.get('/api/payment/reports/').data['bookings'][0]
        self.assertEqual(row['call_note'], 'Rang, slot too far')
        self.assertIsNotNone(row['call_note_at'])

    def test_a_blank_note_clears_it(self):
        b = self._booking()
        self.client.patch(f'/api/payment/reports/{b.id}/note/', {'note': 'x'}, format='json')
        self.client.patch(f'/api/payment/reports/{b.id}/note/', {'note': ''}, format='json')
        b.refresh_from_db()
        self.assertEqual((b.call_note, b.call_note_at), ('', None))

    def test_too_long_or_not_text_is_refused(self):
        b = self._booking()
        for bad in ('x' * 1001, ['a'], 5):
            r = self.client.patch(f'/api/payment/reports/{b.id}/note/', {'note': bad}, format='json')
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(self.client.patch('/api/payment/reports/999999/note/', {'note': 'x'}, format='json').status_code, 404)

    def test_the_patient_can_neither_write_nor_read_it(self):
        b = self._booking()
        self.client.patch(f'/api/payment/reports/{b.id}/note/', {'note': 'private'}, format='json')
        self.client.force_authenticate(self.patient)
        r = self.client.patch(f'/api/payment/reports/{b.id}/note/', {'note': 'mine'}, format='json')
        self.assertEqual(r.status_code, 403)

        from bookings.serializers import BookingSerializer
        self.assertNotIn('call_note', BookingSerializer(b).data)
        mine = self.client.get('/api/bookings/my/')
        self.assertEqual(mine.status_code, 200)
        self.assertIn('TW-NOTE', mine.content.decode())
        self.assertNotIn('private', mine.content.decode())


class AdminCalledTickTests(TestCase):
    """The admin's "Called" tick on Reports (ROADMAP 110): saved with who and when, never to the patient or hospital."""

    setUp = AdminReportsLocationTests.setUp

    def _booking(self):
        return Booking.objects.create(
            user=self.patient, doctor=self.doc_hyd, hospital=self.hyd,
            date=timezone.localdate(), slot='09:00 AM', token='TW-CALL', status=Booking.CONFIRMED)

    def _tick(self, b, called):
        return self.client.patch(f'/api/payment/reports/{b.id}/called/', {'called': called}, format='json')

    def test_a_tick_is_saved_with_who_and_when_and_shown_on_reports(self):
        b = self._booking()
        row = self.client.get('/api/payment/reports/').data['bookings'][0]
        self.assertEqual((row['called_at'], row['called_by']), (None, ''))

        r = self._tick(b, True)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['called_by'], 'boss')
        b.refresh_from_db()
        self.assertIsNotNone(b.admin_called_at)
        self.assertEqual(b.admin_called_by, self.admin)

        row = self.client.get('/api/payment/reports/').data['bookings'][0]
        self.assertIsNotNone(row['called_at'])
        self.assertEqual(row['called_by'], 'boss')

    def test_untick_clears_it(self):
        b = self._booking()
        self._tick(b, True)
        self.assertEqual(self._tick(b, False).status_code, 200)
        b.refresh_from_db()
        self.assertEqual((b.admin_called_at, b.admin_called_by), (None, None))
        row = self.client.get('/api/payment/reports/').data['bookings'][0]
        self.assertEqual((row['called_at'], row['called_by']), (None, ''))

    def test_not_a_true_or_false_is_refused(self):
        b = self._booking()
        for bad in ('yes', 1, None, ['x']):
            self.assertEqual(self._tick(b, bad).status_code, 400, bad)
        self.assertEqual(self.client.patch('/api/payment/reports/999999/called/', {'called': True}, format='json').status_code, 404)

    def test_a_patient_or_hospital_can_neither_set_nor_read_it(self):
        b = self._booking()
        self._tick(b, True)
        staff = User.objects.create(username='desk-call', mobile='9000006009', role='hospital')
        for who in (self.patient, staff):
            self.client.force_authenticate(who)
            self.assertEqual(self._tick(b, False).status_code, 403, who.role)
            self.assertEqual(self.client.get('/api/payment/reports/').status_code, 403, who.role)
        b.refresh_from_db()
        self.assertIsNotNone(b.admin_called_at)

        from bookings.serializers import BookingSerializer
        data = BookingSerializer(b).data
        for key in ('admin_called_at', 'admin_called_by', 'called_at', 'called_by'):
            self.assertNotIn(key, data)
        self.client.force_authenticate(self.patient)
        mine = self.client.get('/api/bookings/my/')
        self.assertEqual(mine.status_code, 200)
        self.assertIn('TW-CALL', mine.content.decode())
        self.assertNotIn('called', mine.content.decode())


class AdminReportsWalkInTests(TestCase):
    """Walk-ins and self check-ins are left out of Reports, cards too;
    `?kind=walkin` shows only them, with a count per hospital, and the day
    narrows the counts as well as the list."""
    setUp = AdminReportsLocationTests.setUp

    def _b(self, token, via, hospital, doctor, date=None, status=Booking.CONFIRMED):
        Booking.objects.create(
            user=self.patient, doctor=doctor, hospital=hospital,
            date=date or timezone.localdate(), slot='09:00 AM', token=token,
            status=status, booked_via=via)

    def test_walk_ins_are_left_out_of_the_list_and_the_cards(self):
        self._b('TW-ON', 'web', self.hyd, self.doc_hyd)
        self._b('TW-DESK', 'desk', self.hyd, self.doc_hyd, status=Booking.COMPLETED)
        self._b('TW-SELF', 'self', self.blr, self.doc_blr)
        r = self.client.get('/api/payment/reports/')
        self.assertEqual([b['token'] for b in r.data['bookings']], ['TW-ON'])
        self.assertEqual((r.data['total'], r.data['completed'], r.data['waiting']), (1, 0, 1))
        self.assertEqual([c['city'] for c in r.data['by_location']], ['Hyderabad'])
        self.assertNotIn('by_hospital', r.data)

    def test_kind_walkin_lists_only_them_with_a_count_per_hospital(self):
        self._b('TW-ON', 'web', self.hyd, self.doc_hyd)
        self._b('TW-D1', 'desk', self.hyd, self.doc_hyd)
        self._b('TW-D2', 'desk', self.hyd, self.doc_hyd, status=Booking.COMPLETED)
        self._b('TW-S1', 'self', self.blr, self.doc_blr)
        r = self.client.get('/api/payment/reports/', {'kind': 'walkin'})
        self.assertEqual(sorted(b['token'] for b in r.data['bookings']),
                         ['TW-D1', 'TW-D2', 'TW-S1'])
        self.assertEqual((r.data['total'], r.data['completed'], r.data['waiting']), (3, 1, 2))
        self.assertEqual(r.data['by_hospital'], [
            {'hospital': 'Apollo Hyd', 'count': 2},
            {'hospital': 'Rainbow Blr', 'count': 1},
        ])

    def test_the_day_narrows_walk_in_counts_too(self):
        today = timezone.localdate()
        self._b('TW-TODAY', 'desk', self.hyd, self.doc_hyd, date=today)
        self._b('TW-YDAY', 'desk', self.blr, self.doc_blr,
                date=today - timezone.timedelta(days=1))
        r = self.client.get('/api/payment/reports/',
                            {'kind': 'walkin', 'date': today.isoformat()})
        self.assertEqual([b['token'] for b in r.data['bookings']], ['TW-TODAY'])
        self.assertEqual(r.data['total'], 1)
        self.assertEqual(r.data['by_hospital'], [{'hospital': 'Apollo Hyd', 'count': 1}])
