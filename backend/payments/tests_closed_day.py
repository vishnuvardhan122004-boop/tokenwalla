"""A doctor's or test's working days are a server rule (ROADMAP 112).

Before this only the screens kept a patient off a closed day: the app greyed it
out, the website's date strip and reschedule box did not, and every booking path
(create-order, verify, both reschedules) took the money. Dates come from
timezone.localdate() (CLAUDE.md trap 2); the closed day is a date 3 days out,
and the provider works every other weekday.

Run:  python manage.py test payments.tests_closed_day
"""
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from bookings.capacity import SlotUnavailable, check_slot_timing
from bookings.models import Booking
from payments.fees import compute_fee_breakdown
from payments.tests_integration import WorldMixin
from scans.models import Scan
from tokenwalla.utils import WEEKDAYS, open_on_day

CLOSED = timezone.localdate() + timedelta(days=3)
OPEN = CLOSED + timedelta(days=1)
WORK_DAYS = [d for d in WEEKDAYS if d != WEEKDAYS[CLOSED.weekday()]]
SLOT = '09:00 AM'


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class ClosedDayTests(WorldMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.make_actors(fee=200)
        self.doctor.slots = [SLOT, '10:00 AM']
        self.doctor.days = WORK_DAYS
        self.doctor.save(update_fields=['slots', 'days'])
        self.amount = compute_fee_breakdown(200, 'FULL')['final_amount']
        self.tags = {'plan': 'booking', 'doctor_fee': '200', 'collection_mode': 'FULL',
                     'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id)}

    def _order(self, date):
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as create:
            r = self.client.post('/api/payment/create-order/',
                                 {'doctorId': self.doctor.id, 'date': str(date), 'slot': SLOT},
                                 format='json')
        return r, create

    def test_open_on_day_reads_the_working_days(self):
        self.assertFalse(open_on_day(self.doctor, CLOSED))
        self.assertFalse(open_on_day(self.doctor, str(CLOSED)))
        self.assertTrue(open_on_day(self.doctor, OPEN))
        self.doctor.days = []                       # no rule: open every day
        self.assertTrue(open_on_day(self.doctor, CLOSED))

    def test_every_booking_path_refuses_a_closed_day(self):
        with self.assertRaises(SlotUnavailable) as cm:
            check_slot_timing(self.doctor, str(CLOSED), SLOT)
        self.assertEqual(cm.exception.reason, 'closed_day')
        check_slot_timing(self.doctor, str(OPEN), SLOT)

    def test_checkout_refuses_a_closed_day_before_any_money(self):
        r, create = self._order(CLOSED)
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('Closed on that day', r.json()['message'])
        create.assert_not_called()
        r, create = self._order(OPEN)
        self.assertEqual(r.status_code, 200, r.content)

    def test_a_closed_day_paid_for_anyway_is_refunded_at_verify(self):
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, 'pay_c', self.amount, self.tags)), \
             mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_c'}) as refund:
            r = self.client.post('/api/payment/verify/', {
                'order_id': 'o_c',
                'booking': {'doctorId': self.doctor.id, 'date': str(CLOSED), 'slot': SLOT},
            }, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        refund.assert_called_once()
        self.assertFalse(Booking.objects.filter(payment_id='pay_c').exists())

    def test_free_reschedule_onto_a_closed_day_is_refused(self):
        b = Booking.objects.create(user=self.user, doctor=self.doctor, hospital=self.hospital,
                                   date=OPEN, slot=SLOT, token='TW-C-1', status='CONFIRMED',
                                   free_reschedule=True)
        r = self.client.patch(f'/api/bookings/reschedule/{b.id}/',
                              {'date': str(CLOSED), 'slot': '10:00 AM'}, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        b.refresh_from_db()
        self.assertEqual(b.date, OPEN)
        self.assertTrue(b.free_reschedule)

    def test_slot_availability_marks_a_closed_day_full(self):
        r = self.client.get(f'/api/doctors/{self.doctor.id}/slot-availability/?date={CLOSED}')
        self.assertEqual(r.status_code, 200)
        for info in r.json().values():
            self.assertTrue(info['closed_day'])
            self.assertTrue(info['full'])        # installed apps grey it out too
            self.assertEqual(info['priority_left'], 0)
        r = self.client.get(f'/api/doctors/{self.doctor.id}/slot-availability/?date={OPEN}')
        self.assertFalse(r.json()[SLOT]['closed_day'])
        self.assertFalse(r.json()[SLOT]['full'])

    def test_a_scan_closed_that_day_is_marked_and_refused(self):
        from hospitals.models import Hospital
        Hospital.objects.filter(pk=self.hospital.pk).update(status='active', svc_scans=Hospital.CAP_ACTIVE)
        scan = Scan.objects.create(center=self.hospital, name='X-ray', price=300,
                                   slots=[SLOT], days=WORK_DAYS)
        r = self.client.get(f'/api/scans/{scan.id}/slot-availability/?date={CLOSED}')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()[SLOT]['closed_day'])
        self.assertTrue(r.json()[SLOT]['full'])
        with self.assertRaises(SlotUnavailable):
            check_slot_timing(scan, str(CLOSED), SLOT)
