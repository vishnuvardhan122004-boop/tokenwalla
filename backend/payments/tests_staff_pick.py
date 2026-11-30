"""
Pick who handled a booking, no PIN; delete a desk person; check the payout (ROADMAP 71).

  * the QR scan and Complete take `staff_id` (null = main desk) from the popup;
    a stale, deleted, inactive or other-hospital id is refused, never credited
    to someone else; a Complete naming nobody keeps the scan's pick,
  * Delete removes a person nobody ever credited, and only HIDES one who was
    credited, so the money owed to them is still in admin Payouts,
  * the staff mobile is cleaned (+91, spaces) and checked, and two people on
    one hospital can't share it,
  * admin sees every booking behind a person's amount, and can move a booking
    to the right person until it is paid.

Run:  python manage.py test payments.tests_staff_pick
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from bookings.models import Booking
from hospitals.desk_staff import issue_desk_token
from hospitals.models import HospitalStaff
from payments.incentive_utils import booking_earns_incentive
from payments.models import Payment, StaffIncentive
from payments.tests_staff_desk import NIGHT_UPI, StaffDeskBase
from payments.tests_staff_incentive import DAY, run_payouts


@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
@mock.patch('bookings.views.push_booking_in_progress', lambda *a, **k: None)
class PickAtScanAndCompleteTests(StaffDeskBase, TestCase):
    def scan(self, booking, body=None):
        return self.as_owner().post(f'/api/bookings/scan/{booking.token}/', body or {}, format='json')

    def done(self, booking, body):
        return self.as_owner().patch(f'/api/bookings/complete/{booking.id}/', body, format='json')

    def test_the_scan_pick_is_kept_by_a_complete_that_names_nobody(self):
        b = self.book(status='CONFIRMED')
        self.assertEqual(self.scan(b, {'staff_id': self.night.id}).status_code, 200)
        b.refresh_from_db()
        self.assertEqual((b.status, b.completed_by_staff_id), ('IN_PROGRESS', self.night.id))
        self.assertEqual(self.done(b, {}).status_code, 200)       # an older app
        b.refresh_from_db()
        self.assertEqual((b.status, b.completed_by_staff_id), ('COMPLETED', self.night.id))

    def test_complete_can_change_the_pick_and_null_means_the_main_desk(self):
        b = self.book(status='CONFIRMED')
        self.scan(b, {'staff_id': self.night.id})
        self.assertEqual(self.done(b, {'staff_id': None}).status_code, 200)
        b.refresh_from_db()
        self.assertIsNone(b.completed_by_staff_id)

    def test_the_queue_says_who_handled_it(self):
        b = self.book(status='CONFIRMED', date=timezone.localdate())
        self.done(b, {'staff_id': self.night.id})
        r = self.as_owner().get(f'/api/bookings/queue/{self.hospital.id}/')
        self.assertEqual(r.status_code, 200)
        done = [x for x in r.json()['completed'] if x['id'] == b.id]
        self.assertEqual((done[0]['completed_by_name'], done[0]['completed_by_staff_id']),
                         ('Sita', self.night.id))

    def test_a_bad_pick_is_refused_and_nothing_moves(self):
        gone = self.add_staff('Old', phone='9222222222')
        gone.active = False
        gone.save()
        stranger = self.add_staff('Gita', hospital=self.other, phone='9333333333')
        for bad in (gone.id, stranger.id, 999999, 'abc'):
            b = self.book(status='CONFIRMED')
            r = self.scan(b, {'staff_id': bad})
            self.assertEqual(r.status_code, 400, bad)
            self.assertEqual(r.json()['code'], 'staff_token_invalid')
            self.assertEqual(self.done(b, {'staff_id': bad}).status_code, 400, bad)
            b.refresh_from_db()
            self.assertEqual(b.status, 'CONFIRMED')

    def test_the_vc56_app_pin_token_still_works(self):
        b = self.book(status='CONFIRMED')
        self.assertEqual(self.done(b, {'staff_token': issue_desk_token(self.night)}).status_code, 200)
        b.refresh_from_db()
        self.assertEqual(b.completed_by_staff_id, self.night.id)

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_the_nightly_ledger_credits_the_person_picked_at_the_scan(self):
        b = self.book(status='CONFIRMED')
        self.scan(b, {'staff_id': self.night.id})
        self.done(b, {})
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).staff_id, self.night.id)


class DeleteStaffTests(StaffDeskBase, TestCase):
    def test_a_person_never_credited_is_hidden_not_removed(self):
        p = self.add_staff('Temp', phone='9444444444')
        r = self.as_owner().delete(self.staff_url(p.id))
        self.assertEqual(r.json(), {'deleted': True, 'kept_for_payouts': False})
        p.refresh_from_db()                          # hidden, never removed (no race with a pick)
        self.assertIsNotNone(p.deleted_at)
        self.assertNotIn(p.id, [x['id'] for x in self.as_owner().get(self.staff_url()).json()])

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_a_credited_person_is_hidden_but_still_owed(self):
        b = self.book()
        Booking.objects.filter(pk=b.pk).update(completed_by_staff=self.night)
        run_payouts()
        r = self.as_owner().delete(self.staff_url(self.night.id))
        self.assertEqual(r.json()['kept_for_payouts'], True)
        self.night.refresh_from_db()
        self.assertIsNotNone(self.night.deleted_at)
        self.assertFalse(self.night.active)
        # gone from the hospital's list and the desk picker…
        ids = [s['id'] for s in self.as_owner().get(self.staff_url()).json()]
        self.assertNotIn(self.night.id, ids)
        self.assertEqual(self.as_owner().patch(self.staff_url(self.night.id), {'name': 'x'},
                                               format='json').status_code, 404)
        nb = self.book(status='CONFIRMED')
        self.assertEqual(self.as_owner().patch(f'/api/bookings/complete/{nb.id}/',
                                               {'staff_id': self.night.id}, format='json').status_code, 400)
        # …but admin Payouts still owes them.
        self.api.force_authenticate(self.admin)
        rows = [x for x in self.api.get('/api/payment/incentives/pending/').json()['incentives']
                if x['staff_id'] == self.night.id]
        self.assertEqual((rows[0]['amount'], rows[0]['payee_removed']), ('7.00', True))

    def test_another_hospital_cannot_delete(self):
        self.api.force_authenticate(self.other_owner)
        self.assertEqual(self.api.delete(self.staff_url(self.night.id)).status_code, 403)
        self.assertTrue(HospitalStaff.objects.filter(pk=self.night.pk).exists())


class StaffPhoneRuleTests(StaffDeskBase, TestCase):
    def add(self, phone):
        return self.as_owner().post(self.staff_url(), {'name': 'Asha', 'phone': phone, 'pin': '4321'},
                                    format='json')

    def test_a_pasted_number_is_cleaned(self):
        for raw in ('+91 98765 43210', '098765-43210', '919876543210'):
            HospitalStaff.objects.filter(name='Asha').delete()
            r = self.add(raw)
            self.assertEqual(r.status_code, 201, raw)
            self.assertEqual(r.json()['phone'], '9876543210')

    def test_wrong_numbers_are_refused(self):
        for raw in ('12345', '5876543210', '98765432101', 'abcdefghij'):
            self.assertEqual(self.add(raw).status_code, 400, raw)

    def test_two_people_cannot_share_a_number_but_a_deleted_one_frees_it(self):
        r = self.add('9111111111')                      # Sita's
        self.assertEqual(r.status_code, 400)
        self.assertIn('Sita', r.json()['phone'][0])
        self.night.deleted_at = self.night.created_at
        self.night.save()
        self.assertEqual(self.add('9111111111').status_code, 201)

    # ROADMAP 92: the front-desk payee was copied into Staff with their own
    # number (migration 0023), so that number must be allowed on a staff row.
    def test_the_old_front_desk_payees_number_is_allowed(self):
        type(self.hospital).objects.filter(pk=self.hospital.pk).update(incentive_phone='+91 98000 00001')
        r = self.add('9800000001')
        self.assertEqual(r.status_code, 201, r.content)

    def test_editing_a_person_keeps_their_own_number(self):
        r = self.as_owner().patch(self.staff_url(self.night.id), {'phone': '9111111111', 'name': 'Sita N'},
                                  format='json')
        self.assertEqual(r.status_code, 200)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class AdminDetailAndReassignTests(StaffDeskBase, TestCase):
    DETAIL = '/api/payment/incentives/detail/'
    MOVE = '/api/payment/incentives/reassign/'

    def setUp(self):
        super().setUp()
        self.b1, self.b2 = self.book(), self.book()
        Booking.objects.filter(pk=self.b2.pk).update(completed_by_staff=self.night)
        run_payouts()
        self.api.force_authenticate(self.admin)

    def test_detail_lists_each_booking_and_its_sum_is_the_pending_amount(self):
        d = self.api.get(self.DETAIL, {'hospital_id': self.hospital.id, 'staff_id': self.night.id}).json()
        self.assertEqual([r['booking_id'] for r in d['rows']], [self.b2.id])
        self.assertEqual((d['rows'][0]['state'], d['unpaid_amount'], d['payee_upi']),
                         ('UNPAID', '7.00', NIGHT_UPI))
        pending = [x for x in self.api.get('/api/payment/incentives/pending/').json()['incentives']
                   if x['staff_id'] == self.night.id][0]
        self.assertEqual(pending['amount'], d['unpaid_amount'])
        main = self.api.get(self.DETAIL, {'hospital_id': self.hospital.id, 'staff_id': 'main'}).json()
        self.assertEqual([r['booking_id'] for r in main['rows']], [self.b1.id])
        self.assertNotIn('patient_mobile', main['rows'][0])

    def test_detail_is_admin_only(self):
        self.api.force_authenticate(self.owner)
        self.assertEqual(self.api.get(self.DETAIL, {'hospital_id': self.hospital.id}).status_code, 403)

    def test_reassign_moves_booking_and_unpaid_row_together(self):
        r = self.api.post(self.MOVE, {'booking_id': self.b1.id, 'staff_id': self.night.id}, format='json')
        self.assertEqual(r.status_code, 200)
        self.b1.refresh_from_db()
        self.assertEqual(self.b1.completed_by_staff_id, self.night.id)
        self.assertEqual(StaffIncentive.objects.get(booking=self.b1).staff_id, self.night.id)

    def test_reassign_to_a_person_with_no_upi_is_refused(self):
        gopi = self.add_staff('Gopi', phone='9555555555')
        HospitalStaff.objects.filter(pk=gopi.pk).update(upi='')
        r = self.api.post(self.MOVE, {'booking_id': self.b2.id, 'staff_id': gopi.id}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('UPI', r.json()['message'])
        self.assertEqual(StaffIncentive.objects.get(booking=self.b2).staff_id, self.night.id)

    def test_reassign_is_refused_once_paid_and_for_another_hospitals_person(self):
        StaffIncentive.objects.filter(booking=self.b1).update(paid_at=self.b1.created, utr='U1')
        self.assertEqual(self.api.post(self.MOVE, {'booking_id': self.b1.id, 'staff_id': None},
                                       format='json').status_code, 409)
        stranger = self.add_staff('Gita', hospital=self.other, phone='9333333333')
        self.assertEqual(self.api.post(self.MOVE, {'booking_id': self.b2.id, 'staff_id': stranger.id},
                                       format='json').status_code, 404)
        self.assertEqual(StaffIncentive.objects.get(booking=self.b2).staff_id, self.night.id)

    def test_reassign_refuses_a_deleted_person_like_the_people_list_does(self):
        HospitalStaff.objects.filter(pk=self.night.pk).update(deleted_at=timezone.now(), active=False)
        r = self.api.post(self.MOVE, {'booking_id': self.b1.id, 'staff_id': self.night.id}, format='json')
        self.assertEqual(r.status_code, 404)
        self.b1.refresh_from_db()
        self.assertIsNone(self.b1.completed_by_staff_id)


# ROADMAP 71b ----------------------------------------------------------------
def _on_day(day):
    """Pin 'today' for staff_today without touching the rest of Django."""
    return mock.patch('payments.incentive_utils.timezone', mock.Mock(localdate=lambda: day))


@override_settings(STAFF_INCENTIVE_ENABLED=True)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
@mock.patch('bookings.views.push_booking_in_progress', lambda *a, **k: None)
class EarnsAndTodayTests(StaffDeskBase, TestCase):
    def test_the_desk_rule_and_the_nightly_ledger_agree_on_every_case(self):
        cases = {
            'paid': self.book(),
            'walk-in (no payment)': self.book(paid=False),
            'pass (fee waived)': self.book(platform_fee='0.00'),
            'unpaid': self.book(pay_status=Payment.CREATED),
            'before the cut-over': self.book(date=DAY - timedelta(days=400)),
        }
        refunded = self.book()
        self.refund(refunded)
        cases['refunded'] = refunded
        expected = {k: booking_earns_incentive(b) for k, b in cases.items()}
        self.assertEqual([k for k, v in expected.items() if v], ['paid'])
        run_payouts()
        for k, b in cases.items():
            self.assertEqual(StaffIncentive.objects.filter(booking=b).exists(), expected[k], k)

    def test_scan_get_and_the_queue_carry_the_flags_with_flat_queries(self):
        walk = self.book(status='CONFIRMED', paid=False, date=timezone.localdate())
        paid = self.book(status='CONFIRMED', date=timezone.localdate())
        got = self.as_owner().get(f'/api/bookings/scan/{paid.token}/').json()
        self.assertEqual((got['booking']['earns_incentive'], got['booking']['staff_picked']), (True, False))
        self.assertFalse(self.api.get(f'/api/bookings/scan/{walk.token}/').json()['booking']['earns_incentive'])

        url = f'/api/bookings/queue/{self.hospital.id}/'
        with CaptureQueriesContext(connection) as few:
            rows = self.api.get(url).json()['waiting']
        self.assertEqual({r['id']: r['earns_incentive'] for r in rows}, {walk.id: False, paid.id: True})
        for _ in range(5):
            self.refund(self.book(status='CONFIRMED', date=timezone.localdate()))
        with CaptureQueriesContext(connection) as many:
            self.api.get(url)
        self.assertEqual(len(few), len(many))

    def test_a_scan_pick_sets_staff_picked_and_the_toast_numbers(self):
        a, b = self.book(status='CONFIRMED'), self.book(status='CONFIRMED')
        with _on_day(DAY):
            r = self.as_owner().post(f'/api/bookings/scan/{a.token}/', {'staff_id': self.night.id}, format='json')
            self.assertEqual(r.json()['staff_today'], {'name': 'Sita', 'count': 1, 'amount': 7, 'per_booking': 7})
            r = self.api.post(f'/api/bookings/scan/{b.token}/', {'staff_id': self.night.id}, format='json')
            self.assertEqual(r.json()['staff_today'], {'name': 'Sita', 'count': 2, 'amount': 14, 'per_booking': 7})
        a.refresh_from_db()
        self.assertIsNotNone(a.staff_picked_at)

    def test_main_desk_pick_counts_as_picked_and_a_scan_naming_nobody_does_not(self):
        main, nobody = self.book(status='CONFIRMED'), self.book(status='CONFIRMED')
        with _on_day(DAY):
            self.as_owner().post(f'/api/bookings/scan/{main.token}/', {'staff_id': None}, format='json')
            r = self.api.post(f'/api/bookings/scan/{nobody.token}/', {}, format='json')
        main.refresh_from_db()
        nobody.refresh_from_db()
        self.assertIsNone(main.completed_by_staff_id)
        self.assertIsNotNone(main.staff_picked_at)
        self.assertIsNone(nobody.staff_picked_at)
        self.assertEqual(r.json()['staff_today']['name'], 'Ravi')     # the main payee, 1 for the main desk
        self.assertEqual(r.json()['staff_today']['count'], 2)

    def test_complete_returns_staff_today_and_a_non_earning_booking_none(self):
        b = self.book(status='IN_PROGRESS')
        walk = self.book(status='IN_PROGRESS', paid=False)
        with _on_day(DAY):
            r = self.as_owner().patch(f'/api/bookings/complete/{b.id}/', {'staff_id': self.night.id}, format='json')
            self.assertEqual(r.json()['staff_today'], {'name': 'Sita', 'count': 1, 'amount': 7, 'per_booking': 7})
            self.assertTrue(r.json()['staff_picked'])
            r = self.api.patch(f'/api/bookings/complete/{walk.id}/', {'staff_id': self.night.id}, format='json')
        self.assertIsNone(r.json()['staff_today'])

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_amount_is_zero_while_the_flag_is_off(self):
        b = self.book(status='IN_PROGRESS')
        with _on_day(DAY):
            r = self.as_owner().patch(f'/api/bookings/complete/{b.id}/', {'staff_id': self.night.id}, format='json')
        self.assertEqual(r.json()['staff_today'], {'name': 'Sita', 'count': 1, 'amount': 0, 'per_booking': 0})


@override_settings(STAFF_INCENTIVE_ENABLED=True, WHATSAPP_TEMPLATE_STAFF_WEEKLY='staff_incentive_weekly')
class WeeklySummaryTests(StaffDeskBase, TestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        type(self.hospital).objects.filter(pk=self.hospital.pk).update(incentive_phone='9444444444')
        self.monday = DAY + timedelta(days=(7 - DAY.weekday()) % 7 or 7)
        self.mine = [self.book(), self.book()]
        Booking.objects.filter(pk=self.mine[0].pk).update(completed_by_staff=self.night)
        self.refunded = self.book()
        self.refund(self.refunded)
        self.book(date=DAY - timedelta(days=14))                    # an older week

    def run_on(self, day):
        send = mock.Mock(return_value={'success': True, 'message_id': 'm'})
        with mock.patch('notifications.whatsapp.send_template', send), \
                mock.patch('payments.management.commands.run_daily_payouts.timezone.localdate',
                           return_value=day):
            run_payouts()
        return send

    def test_monday_sends_each_person_last_weeks_total_once(self):
        send = self.run_on(self.monday)
        sent = {c.kwargs['to_mobile']: c.kwargs['params'] for c in send.call_args_list}
        self.assertEqual(set(sent), {'9111111111', '9444444444'})    # Sita, and the main payee
        self.assertEqual(sent['9111111111'][:4], ['Sita', '7.00', '1', 'Apollo'])
        self.assertEqual(sent['9444444444'][:4], ['Ravi', '7.00', '1', 'Apollo'])   # refund excluded
        self.assertEqual(self.run_on(self.monday).call_count, 0)     # a rerun does not message twice

    def test_a_failed_send_is_retried_by_a_rerun(self):
        with mock.patch('notifications.whatsapp.send_template', side_effect=RuntimeError('timeout')), \
                mock.patch('payments.management.commands.run_daily_payouts.timezone.localdate',
                           return_value=self.monday):
            run_payouts()
        self.assertEqual(self.run_on(self.monday).call_count, 2)

    def test_not_monday_or_a_blank_template_sends_nothing(self):
        self.assertEqual(self.run_on(self.monday + timedelta(days=1)).call_count, 0)
        cache.clear()
        with override_settings(WHATSAPP_TEMPLATE_STAFF_WEEKLY=''):
            self.assertEqual(self.run_on(self.monday).call_count, 0)


# ROADMAP 71c ----------------------------------------------------------------
class FlagOffNoPopupTests(StaffDeskBase, TestCase):
    """While the incentive is off the desk never asks; the ledger still writes ₹0 rows."""

    def _flags(self, b):
        scan = self.as_owner().get(f'/api/bookings/scan/{b.token}/').json()
        queue = self.api.get(f'/api/bookings/queue/{self.hospital.id}/').json()['waiting']
        return scan['booking']['earns_incentive'], [r['earns_incentive'] for r in queue if r['id'] == b.id][0]

    def test_flag_off_means_false_on_the_scan_get_and_the_queue(self):
        b = self.book(status='CONFIRMED', date=timezone.localdate())
        with override_settings(STAFF_INCENTIVE_ENABLED=False):
            self.assertEqual(self._flags(b), (False, False))
            self.assertTrue(booking_earns_incentive(b))               # the helper stays flag-blind
        with override_settings(STAFF_INCENTIVE_ENABLED=True):
            self.assertEqual(self._flags(b), (True, True))

    @override_settings(STAFF_INCENTIVE_ENABLED=False)
    def test_the_ledger_still_writes_a_zero_row_while_off(self):
        b = self.book()
        run_payouts()
        self.assertEqual(StaffIncentive.objects.get(booking=b).amount, 0)

    def test_queue_and_scan_get_name_the_main_desk_payee(self):
        b = self.book(status='CONFIRMED', date=timezone.localdate())
        self.assertEqual(self.as_owner().get(f'/api/bookings/queue/{self.hospital.id}/').json()['main_desk_name'],
                         self.hospital.incentive_name)
        self.assertEqual(self.api.get(f'/api/bookings/scan/{b.token}/').json()['main_desk_name'],
                         self.hospital.incentive_name)


@override_settings(STAFF_INCENTIVE_ENABLED=True)
class HandledByTests(StaffDeskBase, TestCase):
    def url(self, b):
        return f'/api/bookings/handled-by/{b.id}/'

    def change(self, b, staff_id):
        return self.as_owner().patch(self.url(b), {'staff_id': staff_id}, format='json')

    def today(self, **kw):
        return self.book(status=kw.pop('status', 'IN_PROGRESS'), date=timezone.localdate(), **kw)

    def test_change_the_pick_then_back_to_the_main_desk(self):
        b = self.today()
        r = self.change(b, self.night.id)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json(), {'booking_id': b.id, 'completed_by_staff_id': self.night.id,
                                    'completed_by_name': 'Sita',
                                    'staff_today': {'name': 'Sita', 'count': 1, 'amount': 7, 'per_booking': 7}})
        b.refresh_from_db()
        self.assertEqual(b.completed_by_staff_id, self.night.id)
        self.assertIsNotNone(b.staff_picked_at)
        r = self.change(b, None)                                      # null = main desk
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.json()['completed_by_staff_id'], r.json()['staff_today']['name']), (None, 'Ravi'))
        b.refresh_from_db()
        self.assertIsNone(b.completed_by_staff_id)

    def test_a_body_without_staff_id_is_refused_not_read_as_main_desk(self):
        b = self.today()
        self.change(b, self.night.id)
        r = self.as_owner().patch(self.url(b), {}, format='json')
        self.assertEqual(r.status_code, 400)
        b.refresh_from_db()
        self.assertEqual(b.completed_by_staff_id, self.night.id)

    @override_settings(STAFF_INCENTIVE_ENABLED=True)
    def test_staff_today_keeps_a_fractional_rate(self):
        with mock.patch('payments.incentive_utils.STAFF_INCENTIVE', Decimal('4.75')):
            b, c = self.today(), self.today()
            self.change(b, self.night.id)
            t = self.change(c, self.night.id).json()['staff_today']
        self.assertEqual((t['amount'], t['per_booking']), (9.5, 4.75))

    def test_completed_is_allowed_and_staff_today_is_recomputed(self):
        a, b = self.today(status='COMPLETED'), self.today()
        self.change(a, self.night.id)
        self.assertEqual(self.change(b, self.night.id).json()['staff_today']['count'], 2)
        self.assertEqual(self.change(a, None).json()['staff_today']['count'], 1)
        self.assertEqual(self.change(b, None).json()['staff_today']['count'], 2)

    def test_another_hospital_is_refused(self):
        b = self.today()
        self.api.force_authenticate(self.other_owner)
        self.assertEqual(self.api.patch(self.url(b), {'staff_id': None}, format='json').status_code, 403)

    def test_not_today_and_not_started_are_400(self):
        old = self.book(status='COMPLETED', date=timezone.localdate() - timedelta(days=1))
        self.assertEqual(self.change(old, None).status_code, 400)
        self.assertEqual(self.change(self.today(status='CONFIRMED'), None).status_code, 400)

    def test_409_once_the_ledger_has_written_the_row(self):
        b = self.today(status='COMPLETED')
        self.incentive(b)
        self.assertEqual(self.change(b, self.night.id).status_code, 409)
        b.refresh_from_db()
        self.assertIsNone(b.completed_by_staff_id)

    def test_a_deleted_inactive_or_other_hospital_person_is_400(self):
        b = self.today()
        gone = self.add_staff('Gone', phone='9444444444')
        HospitalStaff.objects.filter(pk=gone.pk).update(deleted_at=timezone.now(), active=False)
        off = self.add_staff('Off', phone='9555555555')
        HospitalStaff.objects.filter(pk=off.pk).update(active=False)
        stranger = self.add_staff('Gita', hospital=self.other, phone='9333333333')
        for sid in (gone.id, off.id, stranger.id, 99999):
            r = self.change(b, sid)
            self.assertEqual((r.status_code, r.json()['code']), (400, 'staff_token_invalid'), sid)
        b.refresh_from_db()
        self.assertIsNone(b.completed_by_staff_id)
