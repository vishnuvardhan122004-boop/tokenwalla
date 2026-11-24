"""
STAFF_NAMED_ONLY (ROADMAP 85b, Vishnu 2026-11-23): no "main desk".

  * off (default): nothing changes, an unnamed booking pays the hospital's UPI,
  * on: an unnamed booking that earns money is HELD (no ledger row), listed at
    /hospitals/<pk>/staff/unnamed/, and can be named on a later day inside the
    30-day window; once named, the nightly run pays that person,
  * on: an unnamed booking older than the window is dropped with a ₹0 row,
  * the queue and the scan say whether the main desk is gone.

Run:  python manage.py test payments.tests_staff_named_only
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from payments.models import StaffIncentive
from payments.tests_staff_desk import StaffDeskBase
from payments.tests_staff_incentive import DAY, run_payouts

RECENT = lambda: timezone.localdate() - timedelta(days=3)   # noqa: E731


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class NamedOnlyLedgerTests(StaffDeskBase, TestCase):
    @override_settings(STAFF_NAMED_ONLY=False)
    def test_off_an_unnamed_booking_still_pays_the_hospital(self):
        b = self.book(date=RECENT())
        run_payouts()
        row = StaffIncentive.objects.get(booking=b)
        self.assertEqual((row.staff_id, row.amount), (None, Decimal('7.00')))

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_on_an_unnamed_booking_is_held_and_a_named_one_is_paid(self):
        held = self.book(date=RECENT())
        named = self.book(date=RECENT())
        named.completed_by_staff = self.night
        named.save()
        run_payouts()
        self.assertFalse(StaffIncentive.objects.filter(booking=held).exists())
        row = StaffIncentive.objects.get(booking=named)
        self.assertEqual((row.staff_id, row.amount), (self.night.id, Decimal('7.00')))

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_on_an_unnamed_booking_past_the_window_is_dropped_at_zero(self):
        old = self.book(date=DAY)
        with mock.patch('payments.management.commands.run_daily_payouts.name_cutoff',
                        return_value=DAY + timedelta(days=1)):
            run_payouts()
        row = StaffIncentive.objects.get(booking=old)
        self.assertEqual((row.staff_id, row.amount), (None, Decimal('0.00')))

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_on_naming_a_held_booking_on_a_later_day_pays_that_person(self):
        b = self.book(date=RECENT())
        run_payouts()
        r = self.as_owner().patch(f'/api/bookings/handled-by/{b.id}/', {'staff_id': self.night.id}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        run_payouts()
        row = StaffIncentive.objects.get(booking=b)
        self.assertEqual((row.staff_id, row.amount), (self.night.id, Decimal('7.00')))


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class NamingRulesTests(StaffDeskBase, TestCase):
    def name(self, booking, staff_id):
        return self.as_owner().patch(f'/api/bookings/handled-by/{booking.id}/', {'staff_id': staff_id}, format='json')

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_a_past_booking_cannot_be_set_back_to_nobody(self):
        self.assertEqual(self.name(self.book(date=RECENT()), None).status_code, 400)

    @override_settings(STAFF_NAMED_ONLY=False)
    def test_off_a_past_booking_stays_today_only(self):
        self.assertEqual(self.name(self.book(date=RECENT()), self.night.id).status_code, 400)

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_on_a_past_booking_already_named_cannot_be_moved_here(self):
        b = self.book(date=RECENT())
        b.completed_by_staff = self.night
        b.save()
        other = self.add_staff('Lata', 'lata@okaxis', phone='9222222222')
        self.assertEqual(self.name(b, other.id).status_code, 400)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class UnnamedListTests(StaffDeskBase, TestCase):
    def listed(self, client=None):
        r = (client or self.as_owner()).get(self.staff_url('unnamed'))
        self.assertEqual(r.status_code, 200, r.content)
        return [x['id'] for x in r.json()['bookings']]

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_lists_only_held_rewards_at_this_hospital(self):
        held = self.book(date=RECENT())
        named = self.book(date=RECENT())
        named.completed_by_staff = self.night
        named.save()
        self.refund(self.book(date=RECENT()))
        self.book(date=RECENT(), platform_fee='0.00')                 # a pass visit earns nothing
        self.book(date=RECENT(), status='CONFIRMED')                  # not finished
        self.book(date=RECENT(), hospital=self.other)                 # someone else's
        self.assertEqual(self.listed(), [held.id])
        self.assertEqual(self.as_owner().get(self.staff_url('unnamed')).json()['window_days'], 30)

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_a_ledgered_booking_leaves_the_list(self):
        b = self.book(date=RECENT())
        self.incentive(b, amount='0.00')
        self.assertEqual(self.listed(), [])

    @override_settings(STAFF_NAMED_ONLY=False)
    def test_empty_while_the_switch_is_off(self):
        self.book(date=RECENT())
        self.assertEqual(self.listed(), [])

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_another_hospital_cannot_read_it(self):
        self.api.force_authenticate(self.other_owner)
        self.assertEqual(self.api.get(self.staff_url('unnamed')).status_code, 403)


@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class DeskIsToldTests(StaffDeskBase, TestCase):
    def test_queue_and_scan_follow_the_switch(self):
        b = self.book(status='CONFIRMED', date=timezone.localdate())
        for on in (False, True):
            with override_settings(STAFF_NAMED_ONLY=on):
                q = self.as_owner().get(f'/api/bookings/queue/{self.hospital.id}/').json()
                s = self.as_owner().get(f'/api/bookings/scan/{b.token}/').json()
                self.assertIs(q['staff_named_only'], on)
                self.assertIs(s['staff_named_only'], on)
