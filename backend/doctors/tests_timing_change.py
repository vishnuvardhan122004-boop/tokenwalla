"""A hospital edits a doctor's slots or working days, and the patients already
holding a token on a slot or a weekday that is gone are told: the free
reschedule flag, a push and a WhatsApp, through `_notify_doctor_unavailable`
(the same alert a switched-off doctor or a leave day sends).

Every server path that writes slots or days: the dashboard's PATCH form, a PUT,
and the Django admin's change form. The PATCH answer gains `patients_told`.

Dates come from timezone.localdate() (CLAUDE.md trap 2) and the clock is pinned
at noon (trap 3). The notification thread never starts (trap 1): the selection
tests patch `_notify_doctor_unavailable` and assert what it is given; the
thread-body tests run the thread inline with the push and WhatsApp senders
patched, so nothing leaves the process.

Run:  python manage.py test doctors.tests_timing_change
"""
import json
from datetime import datetime, time, timedelta
from unittest import mock

from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.utils import WALK_IN_SLOT
from doctors.admin import DoctorAdmin
from doctors.models import Doctor
from doctors.views import _notify_doctor_unavailable
from hospitals.models import Hospital
from tokenwalla.utils import WEEKDAYS

User = get_user_model()
NOTIFY = 'doctors.views._notify_doctor_unavailable'
REASON = 'Timings changed'

# From the real clock BEFORE anything is patched: the patched timezone.now
# would recurse through localdate().
NOON_TODAY = timezone.make_aware(datetime.combine(timezone.localdate(), time(12, 0)))

SLOTS = ['09:00 AM', '10:00 AM', '11:00 AM']


def day(n):
    return timezone.localdate() + timedelta(days=n)


class TimingBase(TestCase):
    def setUp(self):
        # ~30 API calls share the 300/min user throttle with every later test.
        cache.clear()
        self.addCleanup(cache.clear)
        clock = mock.patch('django.utils.timezone.now', return_value=NOON_TODAY)
        clock.start()
        self.addCleanup(clock.stop)

        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000007101', password='x', status='active')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000007102', fee=200, slots=list(SLOTS))
        self.other_doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Sen', specialization='ENT',
            mobile='9000007103', fee=300, slots=list(SLOTS))
        self.staff = User.objects.create(
            username='9000007101', mobile='9000007101', role='hospital',
            last_name=str(self.hospital.id))
        self.patient = User.objects.create(
            username='pat71', mobile='9000007104', role='patient')
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.url = f'/api/doctors/{self.doctor.id}/'
        self._n = 0

    def book(self, date, slot='09:00 AM', status='CONFIRMED', doctor=None, **extra):
        self._n += 1
        return Booking.objects.create(
            user=self.patient, doctor=doctor or self.doctor, hospital=self.hospital,
            date=date, slot=slot, token=f'TW-TC-{self._n}', status=status, **extra)

    def save(self, **fields):
        """A JSON PATCH, the plain way an API client sends it."""
        return self.client.patch(self.url, fields, format='json')

    def set_days(self, days):
        self.doctor.days = days
        self.doctor.save(update_fields=['days'])


class TimingChangeBase(TimingBase):
    """The notifier is a mock, so the tests read what the view decided to tell."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch(NOTIFY)
        self.notify = patcher.start()
        self.addCleanup(patcher.stop)

    def assert_told(self, *bookings, response=None):
        """The one timing call carried exactly these tokens (none: no call)."""
        if not bookings:
            self.notify.assert_not_called()
        else:
            self.notify.assert_called_once()
            args, kwargs = self.notify.call_args
            self.assertEqual(args, (self.doctor.id,))
            self.assertEqual(kwargs['reason'], REASON)
            self.assertEqual(sorted(kwargs['booking_ids']), sorted(b.id for b in bookings))
        if response is not None:
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(response.json()['patients_told'], len(bookings))


class RemovedSlotTests(TimingChangeBase):
    def test_removing_a_slot_tells_that_slots_tokens_from_today_on(self):
        a = self.book(day(1), '09:00 AM')
        b = self.book(day(2), '09:00 AM', status='ON_HOLD')
        today = self.book(day(0), '09:00 AM')
        self.book(day(1), '10:00 AM')                  # a slot that stays

        r = self.save(slots=['10:00 AM', '11:00 AM'])

        self.assert_told(a, b, today, response=r)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.slots, ['10:00 AM', '11:00 AM'])

    def test_moving_the_morning_session_to_the_evening_tells_the_morning(self):
        morning = [self.book(day(1), '09:00 AM'), self.book(day(3), '09:00 AM')]
        self.book(day(1), '10:00 AM')

        r = self.save(slots=['05:00 PM', '10:00 AM', '11:00 AM'])

        self.assert_told(*morning, response=r)

    def test_removing_every_slot_tells_every_future_token_but_no_walk_in(self):
        tokens = [self.book(day(1), s) for s in SLOTS]
        self.book(day(1), WALK_IN_SLOT)

        r = self.save(slots=[])

        self.assert_told(*tokens, response=r)

    def test_yesterday_and_finished_or_cancelled_tokens_are_left_alone(self):
        self.book(day(-1), '09:00 AM')
        for status in ('CANCELLED', 'COMPLETED', 'NO_SHOW', 'IN_PROGRESS', 'PENDING'):
            self.book(day(1), '09:00 AM', status=status)

        r = self.save(slots=['10:00 AM', '11:00 AM'])

        self.assert_told(response=r)

    def test_walk_ins_other_doctors_and_already_told_tokens_are_left_alone(self):
        self.book(day(0), WALK_IN_SLOT)
        self.book(day(1), WALK_IN_SLOT)
        self.book(day(1), '09:00 AM', doctor=self.other_doctor)
        self.book(day(1), '09:00 AM', free_reschedule=True)   # a leave day told them

        r = self.save(slots=['10:00 AM', '11:00 AM'])

        self.assert_told(response=r)

    def test_adding_a_slot_reordering_or_saving_the_same_values_tells_nobody(self):
        self.book(day(1), '09:00 AM')
        self.book(day(1), '11:00 AM')

        for slots in (SLOTS + ['12:00 PM'], list(reversed(SLOTS)), list(SLOTS)):
            r = self.save(slots=slots)
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(r.json()['patients_told'], 0)
        r = self.save(fee=250)                         # an edit that touches neither
        self.assertEqual(r.json()['patients_told'], 0)
        self.notify.assert_not_called()

    def test_a_token_on_a_slot_the_doctor_never_had_is_not_this_edits_doing(self):
        self.book(day(1), '07:00 AM')                  # not in SLOTS

        r = self.save(slots=['10:00 AM', '11:00 AM'])

        self.assert_told(response=r)

    def test_nothing_changed_costs_no_query(self):
        from doctors.views import _tell_timing_change, _timing_of
        with self.assertNumQueries(0):
            self.assertEqual(_tell_timing_change(self.doctor, _timing_of(self.doctor)), 0)
        self.notify.assert_not_called()

    def test_a_refused_save_tells_nobody_and_changes_nothing(self):
        self.book(day(1), '09:00 AM')

        r = self.save(slots=['10:00 AM'], fee=-5)

        self.assertEqual(r.status_code, 400, r.content)
        self.assertNotIn('patients_told', r.json())
        self.notify.assert_not_called()
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.slots, SLOTS)

    def test_the_dashboards_form_shape_works_too(self):
        """The dashboard sends multipart FormData with slots and days as JSON text."""
        a = self.book(day(1), '09:00 AM')
        self.book(day(1), '10:00 AM')

        r = self.client.patch(self.url, {
            'name': 'Dr Rao', 'fee': '200', 'days': json.dumps(list(WEEKDAYS)),
            'slots': json.dumps(['10:00 AM', '11:00 AM']),
        }, format='multipart')

        self.assert_told(a, response=r)
        self.assertEqual(r.json()['name'], 'Dr Rao')   # the answer keeps every old key


class ClosedWeekdayTests(TimingChangeBase):
    def test_closing_a_weekday_tells_the_tokens_on_it_from_today_on(self):
        self.set_days(list(WEEKDAYS))
        closing = day(3)
        name = WEEKDAYS[closing.weekday()]
        on_it = [self.book(closing, '09:00 AM'),
                 self.book(closing + timedelta(days=7), '10:00 AM')]
        self.book(day(4), '09:00 AM')                  # another weekday

        r = self.save(days=[d for d in WEEKDAYS if d != name])

        self.assert_told(*on_it, response=r)

    def test_going_from_every_day_to_a_list_closes_the_days_left_out(self):
        self.assertEqual(self.doctor.days, [])         # no rule: open every day
        week = [self.book(day(n), '09:00 AM') for n in range(7)]
        keep = WEEKDAYS[day(0).weekday()]

        r = self.save(days=[keep])

        self.assert_told(*week[1:], response=r)        # today's weekday stays open

    def test_closing_today_tells_todays_tokens_but_never_a_walk_in(self):
        todays = self.book(day(0), '09:00 AM')
        self.book(day(0), WALK_IN_SLOT)
        tomorrow = WEEKDAYS[day(1).weekday()]

        r = self.save(days=[tomorrow])

        self.assert_told(todays, response=r)

    def test_opening_days_or_going_back_to_every_day_tells_nobody(self):
        keep = WEEKDAYS[day(0).weekday()]
        self.set_days([keep])
        for n in range(1, 8):
            self.book(day(n), '09:00 AM')                # legacy tokens on closed days

        for days in (list(WEEKDAYS), [], [keep, WEEKDAYS[day(2).weekday()]]):
            self.set_days([keep])
            self.assertEqual(self.save(days=days).json()['patients_told'], 0)
        self.notify.assert_not_called()

    def test_a_token_already_on_a_closed_day_is_not_this_edits_doing(self):
        shut = day(3)
        self.set_days([d for d in WEEKDAYS if d != WEEKDAYS[shut.weekday()]])
        legacy = self.book(shut, '09:00 AM')           # booked before days were enforced
        self.assertEqual(self.save(days=list(self.doctor.days)).json()['patients_told'], 0)
        self.notify.assert_not_called()

        newly = self.book(day(4), '09:00 AM')
        second = WEEKDAYS[day(4).weekday()]
        r = self.save(days=[d for d in self.doctor.days if d != second])

        self.assert_told(newly, response=r)
        self.assertNotIn(legacy.id, self.notify.call_args.kwargs['booking_ids'])

    def test_a_token_on_a_removed_slot_and_a_closed_day_is_told_once(self):
        both = self.book(day(3), '09:00 AM')
        only_slot = self.book(day(4), '09:00 AM')

        r = self.save(slots=['10:00 AM', '11:00 AM'],
                      days=[d for d in WEEKDAYS if d != WEEKDAYS[day(3).weekday()]])

        self.assert_told(both, only_slot, response=r)
        self.assertEqual(len(self.notify.call_args.kwargs['booking_ids']), 2)


class SwitchedOffInTheSameSaveTests(TimingChangeBase):
    def test_todays_tokens_are_left_to_the_switch_off_alert(self):
        self.book(day(0), '09:00 AM')
        tomorrow = self.book(day(1), '09:00 AM')

        r = self.save(available=False, slots=['10:00 AM', '11:00 AM'])

        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.notify.call_args_list, [
            mock.call(self.doctor.id),                                    # today, as before
            mock.call(self.doctor.id, reason=REASON, booking_ids=[tomorrow.id]),
        ])
        self.assertEqual(r.json()['patients_told'], 1)

    def test_the_switch_off_alone_sends_exactly_the_call_it_always_did(self):
        self.book(day(0), '09:00 AM')

        r = self.save(name='Dr Rao', available=False)   # the edit form's way

        self.assertEqual(r.json()['patients_told'], 0)
        self.notify.assert_called_once_with(self.doctor.id)

    def test_the_card_toggle_is_untouched(self):
        self.client.patch(self.url, {'available': False}, format='json')
        self.notify.assert_called_once_with(self.doctor.id)


class OtherWritePathTests(TimingChangeBase):
    def put(self, **over):
        body = {'hospital': self.hospital.id, 'name': 'Dr Rao', 'specialization': 'GP',
                'mobile': '9000007102', 'slots': list(SLOTS), 'days': [], **over}
        return self.client.put(self.url, body, format='json')

    def test_a_put_that_removes_a_slot_tells_too(self):
        a = self.book(day(1), '09:00 AM')
        self.book(day(1), '10:00 AM')

        r = self.put(slots=['10:00 AM', '11:00 AM'])

        self.assert_told(a)
        self.assertEqual(r.status_code, 200, r.content)

    def test_a_put_that_changes_neither_tells_nobody_and_one_that_switches_off_alerts(self):
        self.book(day(0), '09:00 AM')
        self.assertEqual(self.put().status_code, 200)
        self.notify.assert_not_called()

        self.assertEqual(self.put(available=False).status_code, 200)
        self.notify.assert_called_once_with(self.doctor.id)

    def test_the_django_admin_change_form_tells_too(self):
        a = self.book(day(1), '09:00 AM')
        self.book(day(1), '10:00 AM')
        edited = Doctor.objects.get(pk=self.doctor.pk)
        edited.slots = ['10:00 AM', '11:00 AM']          # what the form has put on `obj`

        DoctorAdmin(Doctor, site).save_model(None, edited, None, True)

        self.assert_told(a)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.slots, ['10:00 AM', '11:00 AM'])

    def test_adding_a_doctor_in_the_admin_tells_nobody(self):
        new = Doctor(hospital=self.hospital, name='Dr New', specialization='GP',
                     mobile='9000007105', slots=['09:00 AM'])

        DoctorAdmin(Doctor, site).save_model(None, new, None, False)

        self.assertTrue(Doctor.objects.filter(name='Dr New').exists())
        self.notify.assert_not_called()


def _run_inline(target=None, name=None, daemon=None):
    """Stand-in for threading.Thread: .start() runs the target now, in the test."""
    return mock.Mock(start=target)


@mock.patch('django.db.connection')                       # never close the test connection
@mock.patch('doctors.views.threading.Thread', side_effect=_run_inline)
@mock.patch('notifications.whatsapp.send_doctor_unavailable')
@mock.patch('notifications.push.push_doctor_unavailable')
class ThreadBodyTests(TimingBase):
    """The real thread body, run inline (CLAUDE.md trap 1)."""

    def test_booking_ids_flags_and_tells_exactly_those_bookings(self, push, wa, thread, conn):
        a = self.book(day(1), '09:00 AM')
        b = self.book(day(2), '10:00 AM', status='ON_HOLD')
        not_asked = self.book(day(1), '09:00 AM')
        cancelled_since = self.book(day(1), '09:00 AM', status='CANCELLED')

        _notify_doctor_unavailable(self.doctor.id, reason=REASON,
                                   booking_ids=[a.id, b.id, cancelled_since.id])

        flagged = set(Booking.objects.filter(free_reschedule=True).values_list('id', flat=True))
        self.assertEqual(flagged, {a.id, b.id})
        self.assertFalse(Booking.objects.get(pk=not_asked.id).free_reschedule)
        self.assertEqual({c.args[0].id for c in push.call_args_list}, {a.id, b.id})
        self.assertTrue(all(c.args[1] == REASON for c in push.call_args_list))
        self.assertEqual({c.args[0].id for c in wa.call_args_list}, {a.id, b.id})

    def test_without_booking_ids_it_is_still_the_days_active_bookings(self, push, wa, thread, conn):
        today = self.book(day(0), '09:00 AM')
        held = self.book(day(0), '10:00 AM', status='ON_HOLD')
        tomorrow = self.book(day(1), '09:00 AM')
        done = self.book(day(0), '11:00 AM', status='COMPLETED')

        _notify_doctor_unavailable(self.doctor.id)

        self.assertEqual(set(Booking.objects.filter(free_reschedule=True).values_list('id', flat=True)),
                         {today.id, held.id})
        self.assertEqual({c.args[0].id for c in wa.call_args_list}, {today.id, held.id})
        self.assertTrue(all(c.args[1] == '' for c in push.call_args_list))

        _notify_doctor_unavailable(self.doctor.id, day(1), 'Conference')   # a leave day
        self.assertTrue(Booking.objects.get(pk=tomorrow.id).free_reschedule)
        self.assertFalse(Booking.objects.get(pk=done.id).free_reschedule)
        self.assertEqual(push.call_args.args[1], 'Conference')

    def test_a_dashboard_save_flags_and_tells_the_removed_slot_only(self, push, wa, thread, conn):
        a = self.book(day(1), '09:00 AM')
        kept = self.book(day(1), '10:00 AM')

        r = self.client.patch(self.url, {
            'slots': json.dumps(['10:00 AM', '11:00 AM']), 'days': json.dumps([]),
        }, format='multipart')

        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['patients_told'], 1)
        self.assertTrue(Booking.objects.get(pk=a.id).free_reschedule)
        self.assertFalse(Booking.objects.get(pk=kept.id).free_reschedule)
        push.assert_called_once()
        self.assertEqual(push.call_args.args[0].id, a.id)
        self.assertEqual(push.call_args.args[1], REASON)
        wa.assert_called_once()
        self.assertEqual(wa.call_args.args[0].id, a.id)

    def test_a_token_flagged_by_an_earlier_save_is_not_told_again(self, push, wa, thread, conn):
        a = self.book(day(1), '09:00 AM')
        self.save(slots=['10:00 AM', '11:00 AM'])        # told once
        self.assertTrue(Booking.objects.get(pk=a.id).free_reschedule)
        self.save(slots=list(SLOTS))                     # the hospital puts the slot back
        self.save(slots=['10:00 AM', '11:00 AM'])        # and takes it away again

        push.assert_called_once()
        wa.assert_called_once()


class GarbledTimingsRefusedTests(TimingBase):
    """A slots or days value that isn't a JSON list is refused (400) and saves
    nothing. It used to be saved as [] — which would now also tell every booked
    patient their slot was gone."""

    @mock.patch(NOTIFY)
    def test_garbled_slots_or_days_are_refused_and_nothing_changes(self, notify):
        self.set_days(['Mon'])
        self.book(day(1))
        for field in ('slots', 'days'):
            r = self.client.patch(self.url, {field: '[not json'}, format='multipart')
            self.assertEqual(r.status_code, 400, (field, r.content))
            self.assertIn('could not be read', r.json()['message'])
        self.doctor.refresh_from_db()
        self.assertEqual((self.doctor.slots, self.doctor.days), (SLOTS, ['Mon']))
        notify.assert_not_called()
