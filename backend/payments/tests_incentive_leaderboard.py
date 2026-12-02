"""Admin Hospital Staff page: each hospital's desk staff ranked by earnings.

GET /api/payment/incentives/leaderboard/ (admin only). Read-only; the money
figures must agree with Payouts (refunded bookings earn nothing).
"""
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from payments.tests_staff_desk import StaffDeskBase

URL = '/api/payment/incentives/leaderboard/'


class LeaderboardTests(StaffDeskBase, TestCase):
    def setUp(self):
        cache.clear()
        super().setUp()
        self.today = timezone.localdate()
        self.api.force_authenticate(self.admin)

    def credit(self, staff=None, *, date=None, amount='7.00', paid=False, hospital=None):
        b = self.book(date=date or self.today, hospital=hospital)
        return self.incentive(b, amount, staff=staff,
                              paid_at=timezone.now() if paid else None)

    def card(self, data, name):
        return next(c for c in data['hospitals'] if c['hospital_name'] == name)

    def test_only_an_admin_can_see_it(self):
        self.api.force_authenticate(self.owner)
        self.assertEqual(self.api.get(URL).status_code, 403)
        self.api.force_authenticate(None)
        self.assertEqual(self.api.get(URL).status_code, 401)

    def test_staff_are_ranked_top_earner_first_with_paid_and_unpaid(self):
        latha = self.add_staff('Latha', 'latha@okhdfc', phone='9222222222')
        for _ in range(3):
            self.credit(latha)
        self.credit(self.night, paid=True)
        self.credit(None)
        self.credit(None)
        apollo = self.card(self.api.get(URL).json(), 'Apollo')
        self.assertEqual([p['name'] for p in apollo['staff']], ['Latha', 'Ravi', 'Sita'])
        top = apollo['staff'][0]
        self.assertEqual((top['bookings'], top['earned'], top['paid'], top['unpaid']),
                         (3, '21.00', '0.00', '21.00'))
        self.assertEqual((top['phone'], top['upi']), ('9222222222', 'latha@okhdfc'))
        sita = apollo['staff'][2]
        self.assertEqual((sita['paid'], sita['unpaid']), ('7.00', '0.00'))
        self.assertTrue(apollo['staff'][1]['main_desk'])
        self.assertEqual((apollo['earned'], apollo['bookings']), ('42.00', 6))

    def test_hospitals_are_ranked_by_what_their_staff_earned(self):
        self.credit(None, hospital=self.other)
        data = self.api.get(URL).json()
        self.assertEqual([c['hospital_name'] for c in data['hospitals']][:2], ['Rainbow', 'Apollo'])

    def test_a_refunded_booking_earns_nothing(self):
        row = self.credit(self.night)
        self.refund(row.booking)
        sita = self.card(self.api.get(URL).json(), 'Apollo')['staff']
        sita = next(p for p in sita if p['name'] == 'Sita')
        self.assertEqual((sita['bookings'], sita['earned'], sita['unpaid']), (0, '0.00', '0.00'))

    def test_a_zero_rupee_row_is_not_counted_so_it_matches_payouts(self):
        # The cron stamped auto-closed visits ₹0 (18-21 Nov, WORKLOG 2026-11-21):
        # they earn nothing and never show in Payouts, so they mustn't here.
        self.credit(self.night)
        self.credit(self.night, amount='0.00')
        apollo = self.card(self.api.get(URL).json(), 'Apollo')
        sita = next(p for p in apollo['staff'] if p['name'] == 'Sita')
        self.assertEqual((sita['bookings'], sita['earned']), (1, '7.00'))
        self.assertEqual(apollo['bookings'], 1)

    def test_a_removed_person_still_shows_flagged(self):
        self.credit(self.night)
        self.night.deleted_at, self.night.active = timezone.now(), False
        self.night.save()
        sita = next(p for p in self.card(self.api.get(URL).json(), 'Apollo')['staff']
                    if p['name'] == 'Sita')
        self.assertTrue(sita['removed'])
        self.assertEqual(sita['earned'], '7.00')

    @mock.patch('django.utils.timezone.localdate')
    def test_the_period_buttons_filter_by_booking_date(self, localdate):
        wed = self.today - timedelta(days=self.today.weekday()) + timedelta(days=2)
        if wed.day < 10:          # keep "last week" inside this month
            wed += timedelta(days=14)
        localdate.return_value = wed
        self.credit(self.night, date=wed)                                   # this week
        self.credit(self.night, date=wed - timedelta(days=7))               # this month
        self.credit(self.night, date=wed.replace(day=1) - timedelta(days=1))  # last month

        def sita(period):
            staff = self.card(self.api.get(URL, {'period': period}).json(), 'Apollo')['staff']
            return next(p for p in staff if p['name'] == 'Sita')['bookings']

        self.assertEqual((sita('week'), sita('month'), sita('all')), (1, 2, 3))
        self.assertEqual(self.api.get(URL).json()['period'], 'month')
        self.assertEqual(self.api.get(URL, {'period': 'year'}).status_code, 400)

    def test_a_hospital_with_no_staff_still_has_a_card_to_add_staff_to(self):
        self.other.incentive_name = self.other.incentive_upi = ''
        self.other.save()
        rainbow = self.card(self.api.get(URL).json(), 'Rainbow')
        self.assertEqual(rainbow['staff'], [])

    def test_a_rejected_hospital_is_left_out(self):
        self.other.status = 'rejected'
        self.other.save()
        names = [c['hospital_name'] for c in self.api.get(URL).json()['hospitals']]
        self.assertNotIn('Rainbow', names)
