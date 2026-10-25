"""Per-provider booking window (`max_days_ahead`).

N means today through today + N. NULL means no limit, which is why the column is
nullable: a provider that never chose must behave exactly as before. The gate is
`bookings.capacity.check_slot_available`, so create-order, reschedule and the
after-capture backstop in /verify/ all share it; the tests below pin each.

Dates are computed from timezone.localdate(), never literals, and only ever
tomorrow or later, so the 2h cutoff cannot decide a result.
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.capacity import SlotUnavailable, check_slot_available
from bookings.models import Booking
from doctors.models import Doctor
from doctors.serializers import DoctorSerializer
from hospitals.models import Hospital
from payments.fees import compute_fee_breakdown
from payments.models import Payment
from scans.models import Scan
from scans.serializers import ScanSerializer
from tokenwalla.utils import MAX_DAYS_AHEAD, within_booking_window

User = get_user_model()

SLOT = '09:00 AM'


def days_out(n):
    return timezone.localdate() + timedelta(days=n)


class WorldMixin:
    def make_world(self, *, window=None):
        self.user = User.objects.create(
            username='pat', mobile='9000001301', role='patient')
        self.hospital = Hospital.objects.create(
            name='Window Clinic', city='Hindupur', mobile='9000001302',
            status='active', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000001303', fee=200, slots=[SLOT, '10:00 AM'],
            max_per_slot=5, payment_collection_mode=Doctor.COLLECT_FULL,
            max_days_ahead=window)
        self.centre = Hospital.objects.create(
            name='Window Lab', city='Hindupur', mobile='9000001304',
            status='active', password='x', kind=Hospital.SCAN_CENTER)
        self.scan = Scan.objects.create(
            center=self.centre, name='MRI Brain', modality='MRI', price=4500,
            max_per_slot=5, slots=[SLOT], max_days_ahead=window,
            days=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            payment_collection_mode=Scan.COLLECT_SERVICE_ONLY)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        return self

    def set_window(self, window):
        for provider in (self.doctor, self.scan):
            provider.max_days_ahead = window
            provider.save(update_fields=['max_days_ahead'])


# ─────────────────────────────────────────────────────────────────────────────
# The rule
# ─────────────────────────────────────────────────────────────────────────────
class WindowRuleTests(WorldMixin, TestCase):

    def setUp(self):
        self.make_world()

    def assertTooFar(self, provider, date_val):
        with self.assertRaises(SlotUnavailable) as caught:
            check_slot_available(provider, date_val, SLOT)
        self.assertEqual(caught.exception.reason, 'too_far')
        return caught.exception.message

    def test_blank_means_no_limit(self):
        """A provider that never chose books as far out as it ever could."""
        check_slot_available(self.doctor, days_out(6), SLOT)
        check_slot_available(self.doctor, days_out(30), SLOT)
        check_slot_available(self.scan, days_out(30), SLOT)

    def test_the_last_allowed_day_is_bookable_and_the_next_is_not(self):
        self.set_window(1)
        for provider in (self.doctor, self.scan):
            check_slot_available(provider, days_out(1), SLOT)        # tomorrow
            self.assertTooFar(provider, days_out(2))

    def test_a_longer_window_moves_the_edge(self):
        self.set_window(3)
        check_slot_available(self.doctor, days_out(3), SLOT)
        self.assertTooFar(self.doctor, days_out(4))

    def test_the_views_pass_a_string_and_it_works_the_same(self):
        self.set_window(1)
        check_slot_available(self.doctor, str(days_out(1)), SLOT)
        self.assertTooFar(self.doctor, str(days_out(2)))

    def test_the_message_names_the_window_in_the_singular_and_plural(self):
        self.set_window(1)
        self.assertIn('1 day ahead', self.assertTooFar(self.doctor, days_out(2)))
        self.set_window(3)
        self.assertIn('3 days ahead', self.assertTooFar(self.doctor, days_out(4)))

    def test_a_provider_without_the_attribute_still_resolves(self):
        self.assertTrue(within_booking_window(object(), days_out(30)))

    def test_the_cap_matches_the_seven_day_strip(self):
        """Every date strip shows today + 6. If a strip grows, raise this too."""
        self.assertEqual(MAX_DAYS_AHEAD, 6)


# ─────────────────────────────────────────────────────────────────────────────
# Before the money moves
# ─────────────────────────────────────────────────────────────────────────────
@mock.patch('payments.views.create_order', return_value={
    'order_id': 'order_w', 'key': 'rzp_test_key'})
class CreateOrderWindowTests(WorldMixin, TestCase):
    URL = '/api/payment/create-order/'

    def setUp(self):
        self.make_world(window=1)

    def _doctor(self, n):
        return self.client.post(self.URL, {
            'doctorId': self.doctor.id, 'date': str(days_out(n)), 'slot': SLOT,
        }, format='json')

    def _scan(self, n):
        return self.client.post(self.URL, {
            'scanId': self.scan.id, 'date': str(days_out(n)), 'slot': SLOT,
        }, format='json')

    def test_a_doctor_date_beyond_the_window_never_reaches_the_gateway(self, m_create):
        res = self._doctor(2)
        self.assertEqual(res.status_code, 409)
        self.assertIn('ahead', res.data['message'])
        m_create.assert_not_called()          # no order, so no money

    def test_a_scan_date_beyond_the_window_never_reaches_the_gateway(self, m_create):
        res = self._scan(2)
        self.assertEqual(res.status_code, 409)
        m_create.assert_not_called()

    def test_the_last_allowed_day_still_creates_the_order(self, m_create):
        self.assertEqual(self._doctor(1).status_code, 200)
        self.assertEqual(self._scan(1).status_code, 200)
        self.assertEqual(m_create.call_count, 2)

    def test_a_blank_window_is_unchanged(self, m_create):
        self.set_window(None)
        self.assertEqual(self._doctor(6).status_code, 200)

    def test_older_clients_that_omit_the_date_still_work(self, m_create):
        """The installed app may send no date; verify's backstop catches it."""
        res = self.client.post(self.URL, {'doctorId': self.doctor.id}, format='json')
        self.assertEqual(res.status_code, 200)


@mock.patch('payments.views.create_order', return_value={
    'order_id': 'order_r', 'key': 'rzp_test_key'})
class RescheduleWindowTests(WorldMixin, TestCase):
    """A reschedule target is judged; the booking's own (older) date is not."""

    URL = '/api/payment/create-order/'

    def setUp(self):
        self.make_world(window=1)
        self.booking = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital,
            date=days_out(1), slot=SLOT, token='TW-WIN-1', status='CONFIRMED')

    def _order(self, n):
        return self.client.post(self.URL, {
            'amount': 5, 'booking_id': self.booking.id,
            'date': str(days_out(n)), 'slot': '10:00 AM',
        }, format='json')

    def test_moving_beyond_the_window_is_refused_before_the_fee_is_taken(self, m_create):
        res = self._order(3)
        self.assertEqual(res.status_code, 409)
        m_create.assert_not_called()

    def test_moving_inside_the_window_still_creates_the_order(self, m_create):
        self.assertEqual(self._order(1).status_code, 200)
        m_create.assert_called_once()


# ─────────────────────────────────────────────────────────────────────────────
# After the money moves: the window shrank during checkout
# ─────────────────────────────────────────────────────────────────────────────
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class VerifyWindowTests(WorldMixin, TestCase):
    """The patient paid for a date, then the hospital shortened its window.

    Same rule as an oversold slot: the whole captured amount comes back and no
    booking is written. The notification dispatch is stubbed because /verify/
    fires WhatsApp on a background thread that outlives the test.
    """

    URL = '/api/payment/verify/'

    def setUp(self):
        self.make_world(window=1)
        self.breakdown = compute_fee_breakdown(Decimal('200'), 'FULL')

    def _verify(self, n):
        return self.client.post(self.URL, {
            'order_id': 'order_w',
            'booking': {
                'doctorId': self.doctor.id, 'date': str(days_out(n)), 'slot': SLOT,
            },
        }, format='json')

    def _captured(self):
        return (
            True, 'pay_win_1', self.breakdown['final_amount'],
            {
                'user_id': str(self.user.id), 'plan': 'booking',
                'doctor_id': str(self.doctor.id), 'doctor_fee': '200',
                'collection_mode': 'FULL',
            },
        )

    @mock.patch('payments.views.refund_payment', return_value={'id': 'rfnd_w'})
    @mock.patch('payments.views.confirm_order_paid')
    def test_a_date_now_beyond_the_window_is_refunded_in_full(self, m_confirm, m_refund):
        m_confirm.return_value = self._captured()

        res = self._verify(3)

        self.assertEqual(res.status_code, 409)
        self.assertTrue(res.data['refunded'])
        args = m_refund.call_args[0]
        self.assertEqual(args[0], 'pay_win_1')
        self.assertEqual(args[1], self.breakdown['final_amount'])
        self.assertEqual(Booking.objects.filter(user=self.user).count(), 0)
        self.assertEqual(Payment.objects.filter(payment_id='pay_win_1').count(), 0)

    @mock.patch('payments.views.refund_payment')
    @mock.patch('payments.views.confirm_order_paid')
    def test_a_date_inside_the_window_books_normally(self, m_confirm, m_refund):
        m_confirm.return_value = self._captured()

        res = self._verify(1)

        self.assertEqual(res.status_code, 200)
        m_refund.assert_not_called()
        self.assertEqual(Booking.objects.filter(user=self.user).count(), 1)


# ─────────────────────────────────────────────────────────────────────────────
# What an installed app sees
# ─────────────────────────────────────────────────────────────────────────────
class SlotAvailabilityWindowTests(WorldMixin, TestCase):
    """Beyond the window every slot reads `full`, so an app that has never
    heard of `too_far` still greys it out instead of offering a refused date."""

    def setUp(self):
        self.make_world(window=1)

    def _slots(self, kind, n):
        provider = self.doctor if kind == 'doctors' else self.scan
        res = self.client.get(
            f'/api/{kind}/{provider.id}/slot-availability/?date={days_out(n)}')
        self.assertEqual(res.status_code, 200, res.content)
        return res.json()

    def test_beyond_the_window_every_slot_is_full_and_flagged_too_far(self):
        for kind in ('doctors', 'scans'):
            for info in self._slots(kind, 2).values():
                self.assertTrue(info['too_far'])
                self.assertTrue(info['full'])

    def test_inside_the_window_nothing_is_flagged(self):
        for kind in ('doctors', 'scans'):
            for info in self._slots(kind, 1).values():
                self.assertFalse(info['too_far'])
                self.assertFalse(info['full'])

    def test_a_blank_window_never_flags(self):
        self.set_window(None)
        for info in self._slots('doctors', 6).values():
            self.assertFalse(info['too_far'])


# ─────────────────────────────────────────────────────────────────────────────
# The dashboard form's input
# ─────────────────────────────────────────────────────────────────────────────
class WindowSerializerBoundsTests(TestCase):
    """Bounded in the serializer so a typo is a 400 the form can show, not a
    window nobody can see the effect of."""

    def field(self, serializer):
        return serializer().fields['max_days_ahead']

    def test_blank_and_the_whole_range_are_accepted(self):
        for serializer in (DoctorSerializer, ScanSerializer):
            field = self.field(serializer)
            self.assertIsNone(field.run_validation(None))
            self.assertEqual(field.run_validation(1), 1)
            self.assertEqual(field.run_validation(MAX_DAYS_AHEAD), MAX_DAYS_AHEAD)

    def test_zero_and_beyond_the_strip_are_refused(self):
        from rest_framework.exceptions import ValidationError
        for serializer in (DoctorSerializer, ScanSerializer):
            for bad in (0, MAX_DAYS_AHEAD + 1):
                with self.assertRaises(ValidationError):
                    self.field(serializer).run_validation(bad)
