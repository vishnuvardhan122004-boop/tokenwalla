"""A staff reward shows the moment the token is completed (ROADMAP 85d).

The ledger (StaffIncentive) is written once a night by run_daily_payouts, so a
reward used to be invisible on the admin Hospital Staff page and on the
person's My earnings until then, and for days after a missed run. These pin
that completed, not-yet-ledgered rewards show at once, credited to the named
person, and that the Payouts figures (earned / paid / unpaid) are untouched.
"""
from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from bookings.models import Booking
from hospitals.desk_staff import issue_desk_token
from payments.models import StaffIncentive
from payments.tests_staff_desk import StaffDeskBase
from payments.tests_staff_incentive import run_payouts

URL = '/api/payment/incentives/leaderboard/'


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class WaitingRewardTests(StaffDeskBase, TestCase):
    def setUp(self):
        cache.clear()
        super().setUp()
        self.today = timezone.localdate()

    def completed(self, staff, *, date=None, rate='7.00', **kw):
        b = self.book(date=date or self.today, **kw)
        Booking.objects.filter(pk=b.pk).update(completed_by_staff=staff,
                                               incentive_rate=Decimal(rate))
        return b

    def sita(self, period='month'):
        self.api.force_authenticate(self.admin)
        card = next(c for c in self.api.get(URL, {'period': period}).json()['hospitals']
                    if c['hospital_name'] == 'Apollo')
        return next(p for p in card['staff'] if p['name'] == 'Sita')

    def mine(self):
        return self.as_owner().post(f'/api/hospitals/{self.hospital.id}/staff/me/',
                                    {'token': issue_desk_token(self.night)}, format='json').json()

    def test_admin_sees_a_completed_reward_before_the_nightly_run(self):
        self.completed(self.night)
        self.completed(self.night)
        p = self.sita()
        self.assertEqual((p['waiting_count'], p['waiting_amount']), (2, '14.00'))
        # Payouts' figures are the ledger's alone, so they still match Payouts.
        self.assertEqual((p['bookings'], p['earned'], p['unpaid']), (0, '0.00', '0.00'))

    def test_after_the_run_it_moves_from_waiting_to_earned(self):
        self.completed(self.night)
        run_payouts()
        p = self.sita()
        self.assertEqual((p['waiting_count'], p['earned'], p['unpaid']), (0, '7.00', '7.00'))

    def test_nothing_waits_that_will_never_be_paid(self):
        self.completed(self.night, rate='0.00')                 # completed while the flag was off
        self.completed(self.night, platform_fee='0.00')        # pass visit: no service fee
        self.refund(self.completed(self.night))
        self.completed(self.night, status='IN_PROGRESS')       # not finished yet
        self.assertEqual(self.sita()['waiting_count'], 0)

    def test_the_period_buttons_apply_to_waiting_too(self):
        last_sunday = self.today - timedelta(days=self.today.weekday() + 1)   # after 8 Nov
        self.completed(self.night, date=last_sunday)
        self.assertEqual(self.sita('week')['waiting_count'], 0)
        self.assertEqual(self.sita('all')['waiting_count'], 1)

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_an_unnamed_reward_is_not_shown_as_the_main_desks(self):
        self.completed(None)
        self.api.force_authenticate(self.admin)
        card = next(c for c in self.api.get(URL).json()['hospitals'] if c['hospital_name'] == 'Apollo')
        self.assertTrue(all(p['waiting_count'] == 0 for p in card['staff']))

    def test_my_earnings_counts_a_day_the_nightly_run_missed(self):
        self.completed(self.night, date=self.today - timedelta(days=1))
        self.completed(self.night, date=self.today - timedelta(days=10))
        self.completed(self.latha_or_other(), date=self.today - timedelta(days=1))
        d = self.mine()
        self.assertEqual(d['periods']['week'], {'count': 1, 'amount': '7.00'})
        self.assertEqual(d['periods']['all'], {'count': 2, 'amount': '14.00'})
        self.assertFalse(StaffIncentive.objects.exists())       # display only: nothing ledgered

    def latha_or_other(self):
        return self.add_staff('Latha', 'latha@okhdfc', phone='9222222222')
