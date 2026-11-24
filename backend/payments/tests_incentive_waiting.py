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


class WaitingBase(StaffDeskBase):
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

    def latha_or_other(self):
        return self.add_staff('Latha', 'latha@okhdfc', phone='9222222222')


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class WaitingRewardTests(WaitingBase, TestCase):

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


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class WaitingOnHospitalCardTests(WaitingBase, TestCase):
    """The hospital's own incentive card (web Payments tab, the app's card)
    and My earnings' "Waiting to be paid" count it at once too."""

    def card(self):
        return self.as_owner().get(f'/api/hospitals/{self.hospital.id}/incentive/').json()

    def test_the_hospital_card_counts_it_this_month_and_waiting(self):
        self.completed(self.night)
        self.completed(None)                                    # main desk (flag off)
        d = self.card()
        self.assertEqual((d['month_count'], d['month_amount'], d['unpaid_amount']), (2, '14.00', '14.00'))
        sita = next(p for p in d['people'] if p['name'] == 'Sita')
        self.assertEqual((sita['month_count'], sita['month_amount'], sita['unpaid_amount']), (1, '7.00', '7.00'))

    def test_the_card_does_not_count_it_twice_after_the_run(self):
        self.completed(self.night)
        run_payouts()
        d = self.card()
        self.assertEqual((d['month_count'], d['unpaid_amount']), (1, '7.00'))

    def test_a_removed_person_with_a_waiting_reward_still_shows(self):
        self.completed(self.night)
        self.night.deleted_at, self.night.active = timezone.now(), False
        self.night.save()
        self.assertIn('Sita', [p['name'] for p in self.card()['people']])

    def test_a_waiting_reward_gets_its_next_payout_date(self):
        from payments.incentive_utils import payout_day
        self.assertIsNone(self.card()['next_payout_date'])      # nothing owed, nothing scheduled
        self.completed(self.night)
        self.assertEqual(self.card()['next_payout_date'],
                         str(payout_day(self.hospital.incentive_frequency, self.today)))

    def test_admin_payouts_due_stays_ledger_only(self):
        from payments.incentive_utils import next_payout
        self.completed(self.night)                              # mark-paid can't settle it yet
        self.assertEqual(next_payout(self.hospital), (None, False))

    def test_my_earnings_waiting_to_be_paid_counts_it_at_once(self):
        self.completed(self.night)
        self.completed(self.night, date=self.today - timedelta(days=1))
        self.assertEqual(self.mine()['unpaid_amount'], '14.00')
        run_payouts()
        self.assertEqual(self.mine()['unpaid_amount'], '14.00')  # moved, not doubled


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class LeaderboardHeldAndRankTests(WaitingBase, TestCase):
    """Admin sees rewards waiting for a name, and just-completed rewards count
    in the ranking and the hospital header (ROADMAP 85d, gaps 3 and 4)."""

    def apollo(self, period='month'):
        self.api.force_authenticate(self.admin)
        return next(c for c in self.api.get(URL, {'period': period}).json()['hospitals']
                    if c['hospital_name'] == 'Apollo')

    def test_just_completed_rewards_count_in_the_ranking_and_header(self):
        latha = self.latha_or_other()
        self.incentive(self.book(date=self.today), '7.00', staff=latha)     # ledgered
        self.completed(self.night)
        self.completed(self.night)                                         # 2 waiting
        card = self.apollo()
        self.assertEqual([p['name'] for p in card['staff']][:2], ['Sita', 'Latha'])
        self.assertEqual((card['earned'], card['waiting_count'], card['waiting_amount']),
                         ('7.00', 2, '14.00'))

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_admin_sees_rewards_waiting_for_a_name_with_the_last_day(self):
        old = self.today - timedelta(days=5)
        self.completed(None, date=old)
        self.completed(None)
        self.completed(None, rate='0.00')                     # earns nothing: not held
        card = self.apollo('week')                            # held shows whatever the period
        self.assertEqual((card['unnamed_count'], card['unnamed_amount']), (2, '14.00'))
        self.assertEqual(card['unnamed_name_by'], str(old + timedelta(days=30)))
        self.assertEqual(card['waiting_count'], 0)            # nobody's yet

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_naming_it_moves_it_from_held_to_that_person(self):
        b = self.completed(None)
        Booking.objects.filter(pk=b.pk).update(completed_by_staff=self.night)
        card = self.apollo()
        self.assertEqual(card['unnamed_count'], 0)
        self.assertEqual(card['waiting_count'], 1)

    def test_nothing_is_held_while_the_switch_is_off(self):
        self.completed(None)                                  # pays the main desk instead
        card = self.apollo()
        self.assertEqual((card['unnamed_count'], card['unnamed_name_by']), (0, None))


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class DailyListsAndAdminActionTests(WaitingBase, TestCase):
    """The day-by-day lists add up at once, and admin can move a just-completed
    reward or name a held one (ROADMAP 85d, gaps 1 and 2 of the second pass)."""

    DETAIL = '/api/payment/incentives/detail/'

    def detail(self, staff):
        self.api.force_authenticate(self.admin)
        return self.api.get(self.DETAIL, {'hospital_id': self.hospital.id,
                                          'staff_id': staff.id if staff else 'main'}).json()

    def test_the_hospital_cards_day_list_includes_today_at_once(self):
        self.incentive(self.book(date=self.today), '7.00', staff=self.night)   # ledgered today
        self.completed(self.night)                                          # waiting today
        self.completed(self.night, date=self.today - timedelta(days=1))
        days = self.as_owner().get(f'/api/hospitals/{self.hospital.id}/incentive/').json()['daily']
        self.assertEqual(days[:2], [
            {'date': str(self.today), 'count': 2, 'amount': '14.00'},
            {'date': str(self.today - timedelta(days=1)), 'count': 1, 'amount': '7.00'}])

    def test_my_earnings_day_list_includes_today_at_once(self):
        self.completed(self.night)
        self.completed(self.latha_or_other())                   # someone else's
        self.assertEqual(self.mine()['daily'], [{'date': str(self.today), 'count': 1, 'amount': '7.00'}])

    def test_admin_detail_lists_a_waiting_reward_outside_the_payouts_total(self):
        self.incentive(self.book(date=self.today - timedelta(days=1)), '7.00', staff=self.night)
        b = self.completed(self.night)
        d = self.detail(self.night)
        self.assertEqual([(r['booking_id'], r['state']) for r in d['rows']][0], (b.id, 'WAITING'))
        self.assertEqual(d['rows'][0]['amount'], '7.00')
        self.assertEqual(d['unpaid_amount'], '7.00')            # still matches Payouts: the ledger row only

    def test_admin_moves_a_waiting_reward_before_the_nightly_run(self):
        latha = self.latha_or_other()
        b = self.completed(self.night)
        self.api.force_authenticate(self.admin)
        r = self.api.post('/api/payment/incentives/reassign/',
                          {'booking_id': b.id, 'staff_id': latha.id}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual([x['booking_id'] for x in self.detail(latha)['rows']], [b.id])
        self.assertEqual(self.detail(self.night)['rows'], [])
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).staff_id, latha.id)

    @override_settings(STAFF_NAMED_ONLY=True)
    def test_admin_names_a_held_reward_from_another_day(self):
        b = self.completed(None, date=self.today - timedelta(days=3))
        self.api.force_authenticate(self.admin)
        held = self.api.get(f'/api/hospitals/{self.hospital.id}/staff/unnamed/').json()['bookings']
        self.assertEqual([x['id'] for x in held], [b.id])
        r = self.api.patch(f'/api/bookings/handled-by/{b.id}/', {'staff_id': self.night.id}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).staff_id, self.night.id)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class SavedRateAndMissedRunTests(WaitingBase, TestCase):
    """Today's live figures use each visit's saved rate, and admin is told when
    a nightly run was missed instead of being promised 'tonight'."""

    def test_today_is_priced_at_each_visits_saved_rate_not_the_flag_now(self):
        self.completed(self.night, rate='0.00')                  # completed while the flag was off
        self.completed(self.night)                               # completed at ₹7
        b = self.book(date=self.today, status='IN_PROGRESS')     # scanned, not completed: today's rate
        Booking.objects.filter(pk=b.pk).update(completed_by_staff=self.night)
        d = self.mine()
        self.assertEqual((d['today_count'], d['today_amount']), (3, '14.00'))
        self.assertEqual(d['periods']['today'], {'count': 3, 'amount': '14.00'})
        self.assertEqual(d['periods']['week']['amount'], '14.00')

    def test_the_desk_toast_uses_the_saved_rate_too(self):
        from payments.incentive_utils import staff_today
        self.completed(self.night, rate='0.00')
        b = self.completed(self.night)
        self.assertEqual(staff_today(Booking.objects.get(pk=b.pk))['amount'], 7.0)

    def test_today_is_not_counted_twice_once_ledgered(self):
        self.completed(self.night)
        run_payouts()
        self.assertEqual(self.mine()['periods']['week'], {'count': 1, 'amount': '7.00'})

    def board(self):
        self.api.force_authenticate(self.admin)
        return self.api.get(URL).json()

    def test_admin_is_told_when_a_nightly_run_was_missed(self):
        two_days = self.today - timedelta(days=2)
        self.completed(self.night, date=two_days)
        d = self.board()
        self.assertEqual((d['run_missed'], d['oldest_waiting']), (True, str(two_days)))

    def test_last_nights_late_completions_are_not_a_missed_run(self):
        self.completed(self.night)
        self.completed(self.night, date=self.today - timedelta(days=1))   # after yesterday's run
        d = self.board()
        self.assertEqual((d['run_missed'], d['oldest_waiting']), (False, None))


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class DailyOpsMissedRunTests(WaitingBase, TestCase):
    """Daily Ops, the screen checked every morning, flags staff rewards a
    nightly run should already have recorded, even when the doctor-ledger
    check stays quiet (most bookings owe a doctor nothing)."""

    def codes(self):
        from payments.daily_ops import build_daily_summary
        return {i['code']: i for i in build_daily_summary()['attention']}

    def settled_for_doctor(self, b):
        Booking.objects.filter(pk=b.pk).update(doctor_payout_status=Booking.PAYOUT_PAID)

    def test_a_reward_a_run_should_have_recorded_is_flagged(self):
        old = self.today - timedelta(days=3)
        self.settled_for_doctor(self.completed(self.night, date=old))
        codes = self.codes()
        self.assertNotIn('ledger_not_running', codes)           # the doctor check can't see it
        item = codes['staff_rewards_not_recorded']
        self.assertEqual((item['severity'], item['count']), ('high', 1))
        self.assertIn(old.strftime('%d %b'), item['message'])

    def test_todays_and_last_nights_rewards_are_not_flagged(self):
        self.settled_for_doctor(self.completed(self.night))
        self.settled_for_doctor(self.completed(self.night, date=self.today - timedelta(days=1)))
        self.assertNotIn('staff_rewards_not_recorded', self.codes())

    def test_once_the_run_records_it_the_flag_clears(self):
        self.settled_for_doctor(self.completed(self.night, date=self.today - timedelta(days=3)))
        run_payouts()
        self.assertNotIn('staff_rewards_not_recorded', self.codes())
