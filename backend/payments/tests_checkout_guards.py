"""
ROADMAP 64c, the payments half.

Fix 4 — a patient could pay for a doctor marked unavailable (for today), for a
provider at a facility that isn't active, or for a scan switched off between
checkout and capture. Create-order now refuses before money moves, and verify
refunds on the locked row.

Fix 5 — mark-paid summed the ledger at click time, so a row written after the
admin opened the screen was marked paid without being paid. The screen now
sends the amount it showed; a mismatch is a 409.

Fix 7 — a non-string date/slot, or a `booking` that isn't an object, raised a
500 on /verify/ after the money was captured.

Same-day cases pin the clock at 06:00 so a 03:00 PM slot is past the 2h cutoff
(CLAUDE.md trap 3); other dates come from timezone.localdate() (trap 2).

Run:  python manage.py test payments.tests_checkout_guards
"""
from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from bookings.models import Booking
from hospitals.models import Hospital
from payments.fees import compute_fee_breakdown
from payments.models import DoctorLedger, PayoutBatch
from payments.tests_integration import FUTURE_DATE, WorldMixin
from scans.models import Scan

# From the real clock, before anything is patched (patched now would recurse).
TODAY = timezone.localdate()
SIX_AM_TODAY = timezone.make_aware(datetime.combine(TODAY, time(6, 0)))
LATE_SLOT = '03:00 PM'


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class DoctorClosedTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)
        self.doctor.slots = ['09:00 AM', LATE_SLOT]
        self.doctor.save(update_fields=['slots'])
        self.amount = compute_fee_breakdown(200, 'FULL')['final_amount']
        self.tags = {'plan': 'booking', 'doctor_fee': '200', 'collection_mode': 'FULL',
                     'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id)}

    def _away(self):
        self.doctor.available = False
        self.doctor.save(update_fields=['available'])

    def _order(self, date):
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as create:
            r = self.client.post('/api/payment/create-order/',
                                 {'doctorId': self.doctor.id, 'date': date, 'slot': LATE_SLOT},
                                 format='json')
        return r, create

    def _verify(self, date, slot=LATE_SLOT, ref='pay_g'):
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, ref, self.amount, self.tags)), \
             mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_g'}) as refund:
            r = self.client.post('/api/payment/verify/', {
                'order_id': 'o_g',
                'booking': {'doctorId': self.doctor.id, 'date': date, 'slot': slot},
            }, format='json')
        return r, refund

    @mock.patch('django.utils.timezone.now', return_value=SIX_AM_TODAY)
    def test_away_today_is_refused_at_checkout(self, _now):
        self._away()
        r, create = self._order(str(TODAY))
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('not available today', r.json()['message'])
        create.assert_not_called()

    @mock.patch('django.utils.timezone.now', return_value=SIX_AM_TODAY)
    def test_away_today_after_checkout_is_refunded_at_verify(self, _now):
        self._away()
        r, refund = self._verify(str(TODAY))
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['refunded'])
        refund.assert_called_once()
        self.assertFalse(Booking.objects.filter(payment_id='pay_g').exists())

    def test_away_doctor_is_still_bookable_for_a_future_date(self):
        # Decided 2026-11-07: the switch means "today"; leave days close the future.
        self._away()
        r, create = self._order(FUTURE_DATE)
        self.assertEqual(r.status_code, 200, r.content)
        create.assert_called_once()
        r, refund = self._verify(FUTURE_DATE, slot='09:00 AM')
        self.assertEqual(r.status_code, 200, r.content)
        refund.assert_not_called()

    def test_a_doctor_at_an_inactive_hospital_is_not_found_at_checkout(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(status='pending')
        r, create = self._order(FUTURE_DATE)
        self.assertEqual(r.status_code, 404, r.content)
        create.assert_not_called()

    def test_a_hospital_deactivated_after_checkout_is_refunded(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(status='rejected')
        r, refund = self._verify(FUTURE_DATE, slot='09:00 AM')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['refunded'])
        self.assertFalse(Booking.objects.filter(payment_id='pay_g').exists())

    def test_a_non_string_date_is_not_a_500(self):
        r, _ = self._verify(20261110)
        self.assertNotEqual(r.status_code, 500, r.content)
        self.assertLess(r.status_code, 500)
        self.assertFalse(Booking.objects.filter(payment_id='pay_g').exists())

    def test_a_booking_that_is_not_an_object_is_a_400(self):
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, 'pay_x', self.amount, self.tags)):
            r = self.client.post('/api/payment/verify/',
                                 {'order_id': 'o_x', 'booking': 'x'}, format='json')
        self.assertEqual(r.status_code, 400, r.content)

    @override_settings(PASS_ENABLED=True)
    def test_pass_redeem_with_a_booking_that_is_not_an_object_is_a_400(self):
        r = self.client.post('/api/payment/pass/redeem/', {'booking': 'x'}, format='json')
        self.assertEqual(r.status_code, 400, r.content)


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class ScanClosedTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        User = get_user_model()
        self.user = User.objects.create(username='9355200001', mobile='9355200001', role='patient')
        self.centre = Hospital.objects.create(
            name='Guard Diagnostics', city='Hyd', mobile='9355200002',
            status='active', password='x', kind=Hospital.SCAN_CENTER)
        self.scan = Scan.objects.create(
            center=self.centre, name='MRI', modality='MRI', price=4500, max_per_slot=1,
            slots=['09:00 AM'], days=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            payment_collection_mode=Scan.COLLECT_SERVICE_ONLY)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        bd = compute_fee_breakdown(4500, Scan.COLLECT_SERVICE_ONLY)
        self.amount = bd['final_amount']
        self.tags = {'plan': 'booking', 'scan_id': str(self.scan.id), 'doctor_fee': '4500',
                     'collection_mode': Scan.COLLECT_SERVICE_ONLY, 'user_id': str(self.user.id)}

    def test_a_scan_switched_off_after_checkout_is_refunded(self):
        Scan.objects.filter(pk=self.scan.pk).update(available=False)
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, 'pay_scan', self.amount, self.tags)), \
             mock.patch('payments.views.refund_payment', return_value={'id': 'r'}) as refund:
            r = self.client.post('/api/payment/verify/', {
                'order_id': 'o_s',
                'booking': {'scanId': self.scan.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
            }, format='json')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertTrue(r.json()['refunded'])
        refund.assert_called_once()
        self.assertFalse(Booking.objects.filter(payment_id='pay_scan').exists())

    def test_a_scan_at_an_inactive_centre_is_not_found_at_checkout(self):
        Hospital.objects.filter(pk=self.centre.pk).update(status='pending')
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as create:
            r = self.client.post('/api/payment/create-order/', {'scanId': self.scan.id},
                                 format='json')
        self.assertEqual(r.status_code, 404, r.content)
        create.assert_not_called()


@mock.patch('payments.views._notify_doctor_payout_async', lambda b: None)
class MarkPaidExpectedAmountTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)
        DoctorLedger.objects.create(doctor=self.doctor, amount=Decimal('200.00'),
                                    reason=DoctorLedger.BOOKING_COMPLETED)
        self.admin = self.admin_client()

    def _mark(self, **extra):
        return self.admin.post('/api/payment/payouts/mark-paid/',
                               {'doctor_id': self.doctor.id, **extra}, format='json')

    def test_a_row_added_after_the_screen_loaded_is_refused(self):
        # The screen showed 200.00; the payout job has since added 150.00.
        DoctorLedger.objects.create(doctor=self.doctor, amount=Decimal('150.00'),
                                    reason=DoctorLedger.BOOKING_COMPLETED)
        r = self._mark(expected_amount='200.00')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertEqual(r.json()['current_amount'], '350.00')
        self.assertFalse(PayoutBatch.objects.exists())
        self.assertFalse(DoctorLedger.objects.filter(payout_batch__isnull=False).exists())

    def test_the_amount_on_screen_is_marked_paid(self):
        r = self._mark(expected_amount='200.00')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(PayoutBatch.objects.get().total_amount, Decimal('200.00'))

    def test_a_caller_that_sends_no_amount_behaves_as_before(self):
        self.assertEqual(self._mark().status_code, 200)

    def test_a_non_number_is_a_400(self):
        r = self._mark(expected_amount='lots')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(PayoutBatch.objects.exists())
