"""
Several front-desk staff per hospital (ROADMAP 69).

The hospital's own payee stays the "main desk". Extra people get a name, UPI and
a 4-digit PIN; at the desk they sign in with it, Complete carries a signed token,
and the nightly ledger credits that person. The money rules from ROADMAP 60 are
unchanged and are not re-tested here; what this holds is WHO gets credited and
WHO gets paid:

  * a PIN-less or PIN-wrong person never completes under someone else's name,
  * a bad/expired/other-hospital token is refused, never silently credited to
    the main payee,
  * mark-paid pays exactly the person it showed, nobody else's rows.

Run:  python manage.py test payments.tests_staff_desk
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from hospitals.desk_staff import issue_desk_token
from hospitals.models import HospitalStaff
from payments.fees import STAFF_INCENTIVE
from payments.models import StaffIncentive
from payments.tests_staff_incentive import DAY, UPI, World, run_payouts

NIGHT_UPI = 'sita.night@okicici'


@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class StaffDeskBase(World):
    def setUp(self):
        self.make_world()
        self.night = self.add_staff('Sita', NIGHT_UPI, phone='9111111111')

    def add_staff(self, name, upi='', *, pin='1234', phone='', hospital=None):
        from django.contrib.auth.hashers import make_password
        return HospitalStaff.objects.create(
            hospital=hospital or self.hospital, name=name, upi=upi, phone=phone,
            pin_hash=make_password(pin))

    def as_owner(self):
        self.api.force_authenticate(self.owner)
        return self.api

    def staff_url(self, *tail):
        return '/api/hospitals/%d/staff/%s' % (self.hospital.id, ''.join(f'{t}/' for t in tail))

    def complete(self, booking, token=None):
        body = {'staff_token': token} if token else {}
        return self.as_owner().patch(f'/api/bookings/complete/{booking.id}/', body, format='json')


class StaffManagementTests(StaffDeskBase, TestCase):
    def test_owner_adds_a_person_and_the_pin_is_never_returned(self):
        r = self.as_owner().post(self.staff_url(), {
            'name': 'Latha', 'upi': 'latha@okhdfc', 'phone': '9222222222', 'pin': '4321',
            'start_time': '20:00', 'end_time': '08:00'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertNotIn('pin', r.json())
        self.assertNotIn('pin_hash', r.json())
        row = HospitalStaff.objects.get(name='Latha')
        self.assertNotEqual(row.pin_hash, '4321')
        self.assertIsNotNone(row.upi_changed_at)
        names = [p['name'] for p in self.api.get(self.staff_url()).json()]
        self.assertEqual(names, ['Sita', 'Latha'])

    def test_a_bad_pin_upi_or_missing_pin_is_refused(self):
        for body in ({'name': 'A', 'pin': '12'}, {'name': 'A', 'pin': 'abcd'},
                     {'name': 'A', 'pin': '1234', 'upi': 'nope'},
                     {'name': 'A', 'pin': '1234', 'phone': '123'}, {'name': 'A'},
                     {'name': ' ', 'pin': '1234'}):
            r = self.as_owner().post(self.staff_url(), body, format='json')
            self.assertEqual(r.status_code, 400, body)

    def test_the_mobile_number_is_compulsory_on_add_and_on_edit(self):
        r = self.as_owner().post(self.staff_url(), {'name': 'A', 'pin': '1234'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('phone', r.json())
        legacy = self.add_staff('Old', pin='1111')                       # saved before the rule
        r = self.api.patch(self.staff_url(legacy.id), {'name': 'Old K'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('phone', r.json())
        r = self.api.patch(self.staff_url(legacy.id), {'phone': ''}, format='json')
        self.assertEqual(r.status_code, 400)
        r = self.api.patch(self.staff_url(legacy.id), {'phone': '9333333333'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        # Sita already has a number, so an edit without one in the body is fine.
        r = self.api.patch(self.staff_url(self.night.id), {'name': 'Sita K'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        # And a person saved without one can still sign in at the desk.
        r = self.api.post(self.staff_url(legacy.id) + 'pin/', {'pin': '1111'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)

    def test_another_hospital_a_patient_and_anonymous_are_refused(self):
        self.api.force_authenticate(self.other_owner)
        self.assertEqual(self.api.get(self.staff_url()).status_code, 403)
        self.assertEqual(self.api.post(self.staff_url(), {'name': 'X', 'pin': '1234'},
                                       format='json').status_code, 403)
        self.api.force_authenticate(self.user)
        self.assertEqual(self.api.get(self.staff_url()).status_code, 403)
        self.api.force_authenticate(None)
        self.assertEqual(self.api.get(self.staff_url()).status_code, 401)

    def test_changing_the_upi_is_stamped_and_deactivating_keeps_the_row(self):
        self.as_owner()
        r = self.api.patch(self.staff_url(self.night.id), {'upi': 'new@okaxis'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.night.refresh_from_db()
        self.assertEqual(self.night.upi, 'new@okaxis')
        stamp = self.night.upi_changed_at
        self.assertIsNotNone(stamp)
        self.api.patch(self.staff_url(self.night.id), {'name': 'Sita K'}, format='json')
        self.night.refresh_from_db()
        self.assertEqual(self.night.upi_changed_at, stamp)           # untouched fields don't re-stamp
        self.api.patch(self.staff_url(self.night.id), {'active': False}, format='json')
        self.assertEqual(self.api.get(self.staff_url()).json()[0]['active'], False)

    def test_one_hospital_cannot_edit_anothers_person(self):
        stranger = self.add_staff('Gita', hospital=self.other)
        r = self.as_owner().patch(self.staff_url(stranger.id), {'name': 'Hacked'}, format='json')
        self.assertEqual(r.status_code, 404)
        stranger.refresh_from_db()
        self.assertEqual(stranger.name, 'Gita')


class PinSignInTests(StaffDeskBase, TestCase):
    def pin(self, pin, staff=None):
        return self.as_owner().post(self.staff_url((staff or self.night).id, 'pin'),
                                    {'pin': pin}, format='json')

    def test_the_right_pin_returns_a_token_and_a_wrong_one_does_not(self):
        self.assertEqual(self.pin('9999').status_code, 400)
        r = self.pin('1234')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['token'])
        self.assertEqual(r.json()['name'], 'Sita')

    def test_five_wrong_tries_lock_even_the_right_pin_until_reset(self):
        for _ in range(5):
            self.assertEqual(self.pin('0000').status_code, 400)
        self.assertEqual(self.pin('0000').status_code, 429)
        self.assertEqual(self.pin('1234').status_code, 429)
        # The owner resetting the PIN clears the lock.
        self.api.patch(self.staff_url(self.night.id), {'pin': '5555'}, format='json')
        self.assertEqual(self.pin('5555').status_code, 200)

    def test_a_successful_sign_in_clears_the_count(self):
        for _ in range(4):
            self.pin('0000')
        self.assertEqual(self.pin('1234').status_code, 200)
        for _ in range(4):
            self.assertEqual(self.pin('0000').status_code, 400)

    def test_an_inactive_person_cannot_sign_in(self):
        self.night.active = False
        self.night.save()
        self.assertEqual(self.pin('1234').status_code, 404)


class CompleteStampsThePersonTests(StaffDeskBase, TestCase):
    def test_a_token_stamps_the_booking_and_none_leaves_it_on_the_main_payee(self):
        mine = self.book(status='CONFIRMED')
        theirs = self.book(status='CONFIRMED')
        self.assertEqual(self.complete(mine).status_code, 200)
        self.assertEqual(self.complete(theirs, issue_desk_token(self.night)).status_code, 200)
        mine.refresh_from_db(); theirs.refresh_from_db()
        self.assertIsNone(mine.completed_by_staff_id)
        self.assertEqual(theirs.completed_by_staff_id, self.night.id)
        self.assertEqual(theirs.status, 'COMPLETED')

    def test_a_bad_token_is_refused_and_the_booking_stays_open(self):
        b = self.book(status='CONFIRMED')
        r = self.complete(b, 'not-a-token')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()['code'], 'staff_token_invalid')
        b.refresh_from_db()
        self.assertEqual(b.status, 'CONFIRMED')

    def test_another_hospitals_token_is_refused(self):
        stranger = self.add_staff('Gita', hospital=self.other)
        b = self.book(status='CONFIRMED')
        self.assertEqual(self.complete(b, issue_desk_token(stranger)).status_code, 400)
        b.refresh_from_db()
        self.assertEqual(b.status, 'CONFIRMED')

    def test_a_token_dies_with_the_person_being_deactivated(self):
        token = issue_desk_token(self.night)
        self.night.active = False
        self.night.save()
        b = self.book(status='CONFIRMED')
        self.assertEqual(self.complete(b, token).status_code, 400)

    def test_an_expired_token_is_refused(self):
        token = issue_desk_token(self.night)
        b = self.book(status='CONFIRMED')
        with mock.patch('hospitals.desk_staff.TOKEN_MAX_AGE', -1):
            self.assertEqual(self.complete(b, token).status_code, 400)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class LedgerCreditsThePersonTests(StaffDeskBase, TestCase):
    def stamped(self, staff):
        b = self.book()
        Booking.objects.filter(pk=b.pk).update(completed_by_staff=staff)
        return b

    def test_each_booking_is_credited_to_who_completed_it(self):
        main = self.book()
        night = self.stamped(self.night)
        run_payouts()
        self.assertIsNone(StaffIncentive.objects.get(booking=main).staff_id)
        row = StaffIncentive.objects.get(booking=night)
        self.assertEqual((row.staff_id, row.amount, row.hospital_id),
                         (self.night.id, STAFF_INCENTIVE, self.hospital.id))

    def test_a_person_with_no_upi_is_held_not_lost_and_paid_once_they_add_one(self):
        quiet = self.add_staff('Latha', upi='')
        b = self.stamped(quiet)
        main = self.book()
        run_payouts()
        self.assertFalse(StaffIncentive.objects.filter(booking=b).exists())   # held
        self.assertTrue(StaffIncentive.objects.filter(booking=main).exists())  # others unaffected
        quiet.upi = 'latha@okhdfc'
        quiet.save()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).staff_id, quiet.id)

    def test_a_upi_cleared_after_the_scan_still_holds_the_booking(self):
        # The run lists bookings once, then locks each in turn. A UPI cleared
        # (or a desk re-pick to someone with none) in between must still hold
        # the booking, not write ₹7 to a person with nowhere to send it.
        from types import SimpleNamespace
        from django.db import transaction
        b = self.stamped(self.night)

        def atomic_after_upi_cleared(*a, **k):
            HospitalStaff.objects.filter(pk=self.night.pk).update(upi='')
            return transaction.atomic(*a, **k)

        with mock.patch('payments.management.commands.run_daily_payouts.transaction',
                        SimpleNamespace(atomic=atomic_after_upi_cleared)):
            run_payouts()
        self.assertFalse(StaffIncentive.objects.filter(booking=b).exists())   # held, not written

    def locked_models(self):
        # SQLite ignores row locks, so record which tables the run asks to lock.
        # The payee's row must be locked before its UPI is re-read: a UPI edit
        # does not touch the booking, so a booking-only lock can't stop it
        # clearing between the re-check and the write.
        from django.db.models.query import QuerySet
        seen, real = [], QuerySet.select_for_update

        def spy(qs, *a, **k):
            seen.append(qs.model.__name__)
            return real(qs, *a, **k)

        with mock.patch.object(QuerySet, 'select_for_update', spy):
            run_payouts()
        return seen

    def test_a_staff_payee_row_is_locked_before_the_recheck(self):
        b = self.stamped(self.night)
        self.assertIn('HospitalStaff', self.locked_models())
        self.assertTrue(StaffIncentive.objects.filter(booking=b).exists())

    def test_the_main_payee_hospital_row_is_locked_before_the_recheck(self):
        b = self.book()
        self.assertIn('Hospital', self.locked_models())
        self.assertTrue(StaffIncentive.objects.filter(booking=b).exists())

    def test_a_main_payee_with_no_upi_does_not_hold_a_staff_booking(self):
        self.hospital.incentive_upi = ''
        self.hospital.save()
        b = self.stamped(self.night)
        main = self.book()
        run_payouts()
        self.assertTrue(StaffIncentive.objects.filter(booking=b).exists())
        self.assertFalse(StaffIncentive.objects.filter(booking=main).exists())

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_with_the_flag_off_the_zero_row_still_names_the_person(self):
        b = self.stamped(self.night)
        run_payouts()
        row = StaffIncentive.objects.get(booking=b)
        self.assertEqual((row.amount, row.staff_id), (Decimal('0.00'), self.night.id))

    def test_a_deactivated_person_is_still_credited_and_paid(self):
        b = self.stamped(self.night)
        self.night.active = False
        self.night.save()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, STAFF_INCENTIVE)

    def test_force_deleting_a_hospital_takes_its_unpaid_staff_with_it(self):
        # No money rows, so the admin delete is allowed; the staff rows must not
        # block it (their incentives are PROTECTed, but there are none here).
        self.add_staff('Gita', hospital=self.other)
        self.api.force_authenticate(self.admin)
        r = self.api.delete(f'/api/hospitals/{self.other.id}/force-delete/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(HospitalStaff.objects.filter(name='Gita').exists())

    def test_a_staff_member_with_money_cannot_be_deleted(self):
        from django.db.models import ProtectedError
        self.stamped(self.night)
        run_payouts()
        with self.assertRaises(ProtectedError):
            self.night.delete()


ON = override_settings(STAFF_INCENTIVE_ENABLED=True)
OFF = override_settings(STAFF_INCENTIVE_ENABLED=False)


class RateStampedAtCompletionTests(StaffDeskBase, TestCase):
    """The flag when the visit was COMPLETED sets the amount, not the flag at
    the 20:30 ledger run: flipping it mid-day never re-prices finished visits."""

    def test_switched_off_after_the_visit_still_pays_it(self):
        b = self.book(status='CONFIRMED')
        with ON:
            self.assertEqual(self.complete(b).status_code, 200)
        with OFF:
            run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, STAFF_INCENTIVE)

    def test_switched_on_after_the_visit_pays_nothing_for_it(self):
        b = self.book(status='CONFIRMED')
        with OFF:
            self.assertEqual(self.complete(b).status_code, 200)
        with ON:
            run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, Decimal('0.00'))

    def test_earned_with_no_upi_stays_held_after_the_flag_goes_off(self):
        quiet = self.add_staff('Latha', upi='', phone='9222222222')
        b = self.book(status='CONFIRMED')
        with ON:
            self.assertEqual(self.complete(b, issue_desk_token(quiet)).status_code, 200)
        with OFF:
            run_payouts()
            self.assertFalse(StaffIncentive.objects.filter(booking=b).exists())   # held, not zeroed
            quiet.upi = 'latha@okhdfc'
            quiet.save()
            run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, STAFF_INCENTIVE)

    def test_the_auto_close_cron_stamps_the_rate_too(self):
        from datetime import timedelta
        from django.core.management import call_command
        from django.utils import timezone
        b = self.book(status='IN_PROGRESS')
        Booking.objects.filter(pk=b.pk).update(called_at=timezone.now() - timedelta(hours=3))
        with ON:
            call_command('close_stale_bookings', stdout=mock.MagicMock())
        with OFF:
            run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, STAFF_INCENTIVE)

    def test_a_visit_completed_before_the_stamp_follows_the_flag_as_before(self):
        b = self.book()                      # COMPLETED with incentive_rate NULL
        with ON:
            run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, STAFF_INCENTIVE)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class PayEachPersonTests(StaffDeskBase, TestCase):
    PENDING = '/api/payment/incentives/pending/'
    PAY = '/api/payment/incentives/mark-paid/'

    def setUp(self):
        super().setUp()
        for staff in (None, self.night, self.night):
            b = self.book()
            Booking.objects.filter(pk=b.pk).update(completed_by_staff=staff)
        run_payouts()
        self.api.force_authenticate(self.admin)

    def rows(self):
        return {r['staff_id']: r for r in self.api.get(self.PENDING).json()['incentives']
                if r['hospital_id'] == self.hospital.id}

    def test_pending_has_one_row_per_person_with_their_own_upi(self):
        rows = self.rows()
        self.assertEqual(set(rows), {None, self.night.id})
        self.assertEqual((rows[None]['payee_upi'], rows[None]['count'], rows[None]['amount']),
                         (UPI, 1, '7.00'))
        self.assertEqual((rows[self.night.id]['payee_name'], rows[self.night.id]['payee_upi'],
                          rows[self.night.id]['count'], rows[self.night.id]['amount']),
                         ('Sita', NIGHT_UPI, 2, '14.00'))

    @mock.patch('notifications.whatsapp.send_template', return_value={'success': True, 'message_id': 'w1'})
    def test_paying_a_person_pays_only_their_rows_and_messages_their_phone(self, send):
        r = self.api.post(self.PAY, {'hospital_id': self.hospital.id, 'staff_id': self.night.id,
                                     'utr': 'UTR9', 'expected_amount': '14.00'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['amount_paid'], '14.00')
        paid = StaffIncentive.objects.filter(paid_at__isnull=False)
        self.assertEqual(sorted(p.staff_id for p in paid), [self.night.id, self.night.id])
        self.assertEqual(StaffIncentive.objects.filter(paid_at__isnull=True).get().staff_id, None)
        self.assertEqual(send.call_args.kwargs['to_mobile'], '9111111111')
        self.assertEqual(send.call_args.kwargs['params'][0], 'Sita')

    def test_no_staff_id_pays_the_main_payee_only(self):
        r = self.api.post(self.PAY, {'hospital_id': self.hospital.id, 'utr': 'UTR1',
                                     'expected_amount': '7.00'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(StaffIncentive.objects.filter(paid_at__isnull=True).count(), 2)

    def test_the_amount_must_match_that_person_not_the_hospital_total(self):
        r = self.api.post(self.PAY, {'hospital_id': self.hospital.id, 'staff_id': self.night.id,
                                     'utr': 'U', 'expected_amount': '21.00'}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()['current_amount'], '14.00')
        self.assertFalse(StaffIncentive.objects.filter(paid_at__isnull=False).exists())

    def test_another_hospitals_person_cannot_be_named(self):
        stranger = self.add_staff('Gita', hospital=self.other)
        r = self.api.post(self.PAY, {'hospital_id': self.hospital.id, 'staff_id': stranger.id,
                                     'utr': 'U', 'expected_amount': '7.00'}, format='json')
        self.assertEqual(r.status_code, 404)

    def test_the_hospital_totals_break_down_by_person(self):
        self.api.force_authenticate(self.owner)
        body = self.api.get(f'/api/hospitals/{self.hospital.id}/incentive/').json()
        people = {p['staff_id']: p for p in body['people']}
        self.assertEqual(people[None]['name'], 'Ravi')
        self.assertEqual((people[self.night.id]['name'], people[self.night.id]['unpaid_amount']),
                         ('Sita', '14.00'))
        self.assertEqual(body['unpaid_amount'], '21.00')


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class MyEarningsTests(StaffDeskBase, TestCase):
    """A desk person sees their own earnings with the token their PIN returned."""

    def setUp(self):
        # This month's figures need a booking earlier this month, which the
        # real 1st doesn't have (the fixed setUp day only ever matched November).
        from users.tests_user_signups import pin_to_mid_month
        pin_to_mid_month(self)
        super().setUp()
        self.latha = self.add_staff('Latha', 'latha@okhdfc', phone='9222222222')
        for who in (self.night, self.night, self.latha, None):
            b = self.book(date=timezone.localdate() - timedelta(days=1))
            Booking.objects.filter(pk=b.pk).update(completed_by_staff=who)
        run_payouts()

    def mine(self, token):
        return self.as_owner().post(f'/api/hospitals/{self.hospital.id}/staff/me/',
                                    {'token': token}, format='json')

    def test_a_person_sees_only_their_own_figures(self):
        r = self.mine(issue_desk_token(self.night))
        self.assertEqual(r.status_code, 200, r.content)
        d = r.json()
        self.assertEqual(d['name'], 'Sita')
        self.assertEqual(d['month_count'], 2)
        self.assertEqual(Decimal(d['unpaid_amount']), STAFF_INCENTIVE * 2)
        self.assertEqual(sum(x['count'] for x in d['daily']), 2)
        self.assertNotIn('people', d)
        self.assertEqual(self.mine(issue_desk_token(self.latha)).json()['month_count'], 1)

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_todays_started_bookings_count_at_once_not_overnight(self):
        from django.utils import timezone
        today = timezone.localdate()
        for who, status in ((self.night, 'IN_PROGRESS'), (self.night, 'COMPLETED'),
                            (self.latha, 'IN_PROGRESS'), (self.night, 'CONFIRMED')):
            b = self.book(date=today, status=status)
            Booking.objects.filter(pk=b.pk).update(completed_by_staff=who)
        # no run_payouts(): the nightly ledger knows nothing about today yet
        d = self.mine(issue_desk_token(self.night)).json()
        self.assertEqual(d['today_count'], 2)              # CONFIRMED is not yet theirs
        self.assertEqual(Decimal(d['today_amount']), STAFF_INCENTIVE * 2)
        self.assertEqual(d['month_count'], 2)              # the ledger rows from setUp, unchanged
        self.assertEqual(self.mine(issue_desk_token(self.latha)).json()['today_count'], 1)

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_period_chips_include_todays_live_bookings_and_never_read_below_today(self):
        from django.utils import timezone
        today = timezone.localdate()
        for status in ('IN_PROGRESS', 'COMPLETED'):
            b = self.book(date=today, status=status)
            Booking.objects.filter(pk=b.pk).update(completed_by_staff=self.night)
        p = self.mine(issue_desk_token(self.night)).json()['periods']
        self.assertEqual(p['today']['count'], 2)
        self.assertEqual(Decimal(p['today']['amount']), STAFF_INCENTIVE * 2)
        self.assertEqual(p['all']['count'], 2 + 2)          # the ledger rows from setUp + today
        self.assertEqual(Decimal(p['all']['amount']), STAFF_INCENTIVE * 4)
        for k in ('week', 'month', 'all'):
            self.assertGreaterEqual(p[k]['count'], p['today']['count'], k)

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_with_the_flag_off_today_still_counts_but_earns_nothing(self):
        from django.utils import timezone
        b = self.book(date=timezone.localdate(), status='IN_PROGRESS')
        Booking.objects.filter(pk=b.pk).update(completed_by_staff=self.night)
        d = self.mine(issue_desk_token(self.night)).json()
        self.assertEqual((d['today_count'], Decimal(d['today_amount'])), (1, 0))

    def test_a_paid_batch_moves_from_waiting_to_paid(self):
        StaffIncentive.objects.filter(staff=self.night).update(paid_at='2026-11-01T10:00:00Z', utr='UTR9')
        d = self.mine(issue_desk_token(self.night)).json()
        self.assertEqual(Decimal(d['unpaid_amount']), 0)
        self.assertEqual(Decimal(d['paid_total']), STAFF_INCENTIVE * 2)
        self.assertEqual(d['payments'][0]['utr'], 'UTR9')

    def test_a_bad_missing_or_other_hospital_token_is_refused(self):
        stranger = self.add_staff('Gita', hospital=self.other)
        for tok in ('nope', '', issue_desk_token(stranger)):
            r = self.mine(tok)
            self.assertEqual(r.status_code, 400, tok)
            self.assertEqual(r.json()['code'], 'staff_token_invalid')

    def test_another_hospitals_login_cannot_read_it_even_with_a_valid_token(self):
        self.api.force_authenticate(self.other_owner)
        r = self.api.post(f'/api/hospitals/{self.hospital.id}/staff/me/',
                          {'token': issue_desk_token(self.night)}, format='json')
        self.assertEqual(r.status_code, 403)
