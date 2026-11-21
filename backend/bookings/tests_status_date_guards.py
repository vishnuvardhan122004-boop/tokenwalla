"""
ROADMAP 64b: the staff status changes that move money.

Fix 2 — a hospital could mark a FUTURE booking no-show or completed. Either
one takes away the patient's cancel (and so their refund), and
run_daily_payouts pays the provider in full for both COMPLETED and NO_SHOW.
A no-show is now refused before its slot has started (for a CONFIRMED booking
on the day) and both are refused before the booking's date.

Fix 3 — a patient cancelling while staff pressed Complete: the cancel refunded
first and changed the status afterwards, so a Complete landing during the
Razorpay call won the status. The patient got a refund on a completed visit,
was told the booking "has already been cancelled", and the doctor was never
ledgered. The cancel now changes the status and refunds in one transaction,
status first.

Dates come from timezone.localdate() (CLAUDE.md trap 2); the same-day cases pin
the clock at noon (trap 3).

Run:  python manage.py test bookings.tests_status_date_guards
"""
from datetime import datetime, time, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import compute_fee_breakdown
from payments.models import Payment, Refund

User = get_user_model()


# Computed once from the real clock, BEFORE anything is patched: the patched
# timezone.now would otherwise recurse through localdate().
NOON_TODAY = timezone.make_aware(datetime.combine(timezone.localdate(), time(12, 0)))


@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class StatusGuardBase(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Guard Clinic', city='Hyd', mobile='9355100001', password='x', status='active')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Guard', specialization='GP',
            mobile='9355100002', fee=200, slots=['09:00 AM', '03:00 PM'],
            payment_collection_mode=Doctor.COLLECT_FULL)
        self.patient = User.objects.create(username='9355100003', mobile='9355100003',
                                           role='patient')
        self.staff = User.objects.create(username='9355100001', mobile='9355100001',
                                         role='hospital', last_name=str(self.hospital.id))
        self.staff_client = APIClient()
        self.staff_client.force_authenticate(self.staff)
        self.patient_client = APIClient()
        self.patient_client.force_authenticate(self.patient)
        self._n = 0

    def _booking(self, *, days=0, slot='09:00 AM', status=Booking.CONFIRMED, paid=False):
        self._n += 1
        booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate() + timedelta(days=days), slot=slot,
            token=f'TW-GUARD-{self._n}', status=status, amount=225)
        if paid:
            bd = compute_fee_breakdown(200, 'FULL')
            Payment.objects.create(
                booking=booking, order_id=f'o{self._n}', payment_id=f'pay_guard_{self._n}',
                amount=225, doctor_fee=bd['doctor_fee'], platform_fee=bd['platform_fee'],
                gateway_fee=bd['gateway_fee'], gst_amount=bd['gst_amount'],
                final_amount=bd['final_amount'], status=Payment.PAID)
        return booking

    def _no_show(self, booking):
        return self.staff_client.patch(f'/api/bookings/no-show/{booking.id}/')

    def _complete(self, booking):
        return self.staff_client.patch(f'/api/bookings/complete/{booking.id}/')


class FutureStatusGuardTests(StatusGuardBase):
    """Fix 2: a staff status change can't run ahead of the booking's day/slot."""

    def test_future_no_show_is_refused(self):
        b = self._booking(days=3)
        r = self._no_show(b)
        self.assertEqual(r.status_code, 400, r.content)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.CONFIRMED)

    def test_future_complete_is_refused(self):
        b = self._booking(days=3)
        r = self._complete(b)
        self.assertEqual(r.status_code, 400, r.content)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.CONFIRMED)

    @mock.patch('django.utils.timezone.now', return_value=NOON_TODAY)
    def test_no_show_before_todays_slot_starts_is_refused(self, _now):
        b = self._booking(slot='03:00 PM')
        r = self._no_show(b)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('03:00 PM', r.json()['message'])

    @mock.patch('django.utils.timezone.now', return_value=NOON_TODAY)
    def test_no_show_after_todays_slot_started_is_allowed(self, _now):
        b = self._booking(slot='09:00 AM')
        self.assertEqual(self._no_show(b).status_code, 200)

    @mock.patch('django.utils.timezone.now', return_value=NOON_TODAY)
    def test_on_hold_no_show_on_the_day_is_allowed_even_before_the_slot(self, _now):
        # A held patient was in the queue; staff giving up on them is real.
        b = self._booking(slot='03:00 PM', status=Booking.ON_HOLD)
        self.assertEqual(self._no_show(b).status_code, 200)

    @mock.patch('django.utils.timezone.now', return_value=NOON_TODAY)
    def test_completing_early_on_the_day_is_allowed(self, _now):
        # The doctor ran ahead of the slot times.
        b = self._booking(slot='03:00 PM')
        self.assertEqual(self._complete(b).status_code, 200)

    def test_yesterdays_booking_can_be_no_showed_or_completed(self):
        self.assertEqual(self._no_show(self._booking(days=-1)).status_code, 200)
        self.assertEqual(self._complete(self._booking(days=-1)).status_code, 200)


@mock.patch('payments.razorpay_utils.find_existing_refund', return_value='')
class CancelRaceTests(StatusGuardBase):
    """Fix 3: a cancel and a staff Complete can't both win."""

    def test_complete_during_the_refund_call_loses(self, _find):
        b = self._booking(days=3, paid=True)
        inner = {}

        def gateway(**kwargs):
            # Staff press Complete while the Razorpay refund is in flight.
            inner['complete'] = self._complete(b)
            return {'id': 'rfnd_race'}

        with mock.patch('payments.razorpay_utils.refund_payment', side_effect=gateway):
            r = self.patient_client.patch(f'/api/bookings/cancel/{b.id}/')

        self.assertEqual(r.status_code, 200, r.content)
        # Refused either way: here (one connection) its first status read
        # already sees CANCELLED → 400; on Postgres it reads CONFIRMED, waits on
        # the cancel's row lock, then its conditional UPDATE matches nothing → 409.
        self.assertIn(inner['complete'].status_code, (400, 409), inner['complete'].content)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.CANCELLED)
        self.assertEqual(Refund.objects.filter(payment__booking=b).count(), 1)

    def test_a_failed_refund_leaves_the_booking_confirmed(self, _find):
        b = self._booking(days=3, paid=True)
        with mock.patch('payments.razorpay_utils.refund_payment',
                        side_effect=RuntimeError('gateway down')):
            r = self.patient_client.patch(f'/api/bookings/cancel/{b.id}/')

        self.assertEqual(r.status_code, 502, r.content)
        # Says the booking still stands and where to go, not just "try again".
        self.assertIn('booking is still active', r.json()['message'])
        self.assertIn('contact TokenWalla support', r.json()['message'])
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.CONFIRMED)
        self.assertFalse(Refund.objects.filter(payment__booking=b).exists())

    def test_a_double_cancel_refunds_once(self, _find):
        b = self._booking(days=3, paid=True)
        with mock.patch('payments.razorpay_utils.refund_payment',
                        return_value={'id': 'rfnd_once'}) as refund:
            first = self.patient_client.patch(f'/api/bookings/cancel/{b.id}/')
            second = self.patient_client.patch(f'/api/bookings/cancel/{b.id}/')

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(refund.call_count, 1)
