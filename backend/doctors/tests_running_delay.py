"""Doctor Running Late: the set-delay endpoint (permissions, bounds, recipient
filtering) and the nightly reset. The notification content itself (WhatsApp
template, idempotency window) is covered in notifications/tests_doctor_delay.py.
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class SetDelayPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000101', password='x')
        self.other_hospital = Hospital.objects.create(
            name='Rainbow', city='Hyd', mobile='9000000102', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000103', fee=200, slots=['09:00 AM'])
        self.staff = User.objects.create(
            username='9000000101', mobile='9000000101', role='hospital',
            last_name=str(self.hospital.id))
        self.other_staff = User.objects.create(
            username='9000000102', mobile='9000000102', role='hospital',
            last_name=str(self.other_hospital.id))
        self.admin = User.objects.create(
            username='admin', mobile='9000000100', role='admin')

    def url(self, doc=None):
        return f'/api/doctors/{(doc or self.doctor).id}/set-delay/'

    @mock.patch('doctors.views._dispatch_doctor_delay_notifications', lambda *a: None)
    def test_owning_hospital_staff_can_set_delay(self):
        self.client.force_authenticate(self.staff)
        r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_minutes, 15)
        self.assertIsNotNone(self.doctor.delay_updated_at)

    @mock.patch('doctors.views._dispatch_doctor_delay_notifications', lambda *a: None)
    def test_admin_can_set_delay(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(self.url(), {'delay_minutes': 30}, format='json')
        self.assertEqual(r.status_code, 200, r.content)

    def test_other_hospitals_staff_cannot_set_delay(self):
        self.client.force_authenticate(self.other_staff)
        r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertEqual(r.status_code, 403, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_minutes, 0)

    def test_anonymous_is_rejected(self):
        r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertIn(r.status_code, (401, 403))

    def test_patient_role_is_rejected(self):
        patient = User.objects.create(
            username='9000000199', mobile='9000000199', role='patient')
        self.client.force_authenticate(patient)
        r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertEqual(r.status_code, 403, r.content)


class SetDelayValidationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000201', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000202', fee=200, slots=['09:00 AM'])
        self.staff = User.objects.create(
            username='9000000201', mobile='9000000201', role='hospital',
            last_name=str(self.hospital.id))
        self.client.force_authenticate(self.staff)

    def url(self):
        return f'/api/doctors/{self.doctor.id}/set-delay/'

    @mock.patch('doctors.views._dispatch_doctor_delay_notifications', lambda *a: None)
    def test_every_allowed_value_is_accepted(self):
        for minutes in (0, 5, 10, 15, 20, 30, 45, 60, 90, 120, 175, 180):
            with self.subTest(minutes=minutes):
                r = self.client.post(self.url(), {'delay_minutes': minutes}, format='json')
                self.assertEqual(r.status_code, 200, r.content)

    def test_value_outside_the_range_is_rejected(self):
        # Past the 3-hour ceiling, off the 5-minute step, or negative.
        for minutes in (7, 12, 181, 185, 200, 500, -5, -10):
            with self.subTest(minutes=minutes):
                r = self.client.post(self.url(), {'delay_minutes': minutes}, format='json')
                self.assertEqual(r.status_code, 400, r.content)

    def test_missing_delay_minutes_is_rejected(self):
        r = self.client.post(self.url(), {}, format='json')
        self.assertEqual(r.status_code, 400, r.content)

    def test_non_numeric_delay_minutes_is_rejected(self):
        r = self.client.post(self.url(), {'delay_minutes': 'soon'}, format='json')
        self.assertEqual(r.status_code, 400, r.content)

    @mock.patch('doctors.views._dispatch_doctor_delay_notifications', lambda *a: None)
    def test_clear_delay_resets_to_zero(self):
        self.client.post(self.url(), {'delay_minutes': 20}, format='json')
        r = self.client.post(self.url(), {'delay_minutes': 0}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_minutes, 0)


class SetDelayRecipientFilteringTests(TestCase):
    """notified_count and the dispatch trigger must see only today's CONFIRMED
    bookings for THIS doctor — the whole reason the endpoint returns a count is
    so the dashboard can tell the receptionist how many people were reached."""

    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000301', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000302', fee=200, slots=['09:00 AM', '09:30 AM'])
        self.other_doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Iyer', specialization='ENT',
            mobile='9000000303', fee=200, slots=['09:00 AM'])
        self.staff = User.objects.create(
            username='9000000301', mobile='9000000301', role='hospital',
            last_name=str(self.hospital.id))
        self.client.force_authenticate(self.staff)
        self.today = timezone.localdate()
        self.tomorrow = self.today + timedelta(days=1)
        self._n = 0

    def _patient(self):
        self._n += 1
        return User.objects.create(
            username=f'patient{self._n}', mobile=f'900000040{self._n}', role='patient')

    def _booking(self, doctor=None, date=None, status=Booking.CONFIRMED, slot='09:00 AM'):
        self._n += 1
        return Booking.objects.create(
            user=self._patient(), doctor=doctor or self.doctor,
            hospital=self.hospital, date=date or self.today, slot=slot,
            token=f'TW-TEST-{self._n}', status=status,
        )

    def url(self, doc=None):
        return f'/api/doctors/{(doc or self.doctor).id}/set-delay/'

    def test_counts_only_todays_confirmed_bookings_for_this_doctor(self):
        self._booking()                                              # counted
        self._booking()                                              # counted
        self._booking(status=Booking.CANCELLED)                      # wrong status
        self._booking(status=Booking.COMPLETED)                      # wrong status
        self._booking(date=self.tomorrow)                            # wrong date
        self._booking(doctor=self.other_doctor)                      # wrong doctor

        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['notified_count'], 2)
        dispatch.assert_called_once_with(self.doctor.id, 15, escalated=True, reason='')

    def test_clearing_to_zero_never_dispatches(self):
        self._booking()
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 0}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['notified_count'], 0)
        dispatch.assert_not_called()

    def test_no_eligible_bookings_skips_the_dispatch(self):
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['notified_count'], 0)
        dispatch.assert_not_called()

    # ── Escalation flag ───────────────────────────────────────────────────────
    # The WhatsApp sender suppresses a second alert inside 15 minutes. That is
    # right for a repeated click and wrong for 30 -> 60, which is the case the
    # 1-hour preset makes likely: every patient would be left believing 30.

    def test_a_growing_delay_is_flagged_as_escalated(self):
        self._booking()
        self.doctor.running_delay_minutes = 30
        self.doctor.save(update_fields=['running_delay_minutes'])

        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 60}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        dispatch.assert_called_once_with(self.doctor.id, 60, escalated=True, reason='')

    def test_the_same_delay_again_is_not_escalated(self):
        self._booking()
        self.doctor.running_delay_minutes = 30
        self.doctor.save(update_fields=['running_delay_minutes'])

        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 30}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        dispatch.assert_called_once_with(self.doctor.id, 30, escalated=False, reason='')

    def test_a_shrinking_delay_is_not_escalated(self):
        self._booking()
        self.doctor.running_delay_minutes = 60
        self.doctor.save(update_fields=['running_delay_minutes'])

        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 15}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        dispatch.assert_called_once_with(self.doctor.id, 15, escalated=False, reason='')

    def test_the_old_presets_still_work_for_installed_apps(self):
        """Shipped app builds only ever send 10/15/20/30/45/60. The timer
        widened the range; it must not have narrowed what they send."""
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications'):
            for minutes in (10, 15, 20, 30, 45, 60):
                r = self.client.post(self.url(), {'delay_minutes': minutes}, format='json')
                self.assertEqual(r.status_code, 200, r.content)
                self.doctor.refresh_from_db()
                self.assertEqual(self.doctor.running_delay_minutes, minutes)

    def test_three_hours_is_accepted_and_broadcast(self):
        self._booking()
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.url(), {'delay_minutes': 180}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['running_delay_minutes'], 180)
        dispatch.assert_called_once_with(self.doctor.id, 180, escalated=True, reason='')

    # ── Reason ────────────────────────────────────────────────────────────────

    def test_a_known_reason_is_passed_to_the_dispatch(self):
        self._booking()
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(
                self.url(), {'delay_minutes': 30, 'reason': 'surgery'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        dispatch.assert_called_once_with(
            self.doctor.id, 30, escalated=True, reason='surgery')

    def test_an_unknown_reason_is_rejected_and_changes_nothing(self):
        """Free text would land verbatim on patients' phones."""
        r = self.client.post(
            self.url(), {'delay_minutes': 30, 'reason': 'stuck in traffic lol'},
            format='json')
        self.assertEqual(r.status_code, 400, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_minutes, 0)

    # ── The reason is stored, shown on the public doctor record, and cleared ──

    def _public_reason(self):
        return APIClient().get(f'/api/doctors/{self.doctor.id}/').data['delay_reason']

    @mock.patch('doctors.views._dispatch_doctor_delay_notifications', lambda *a, **k: None)
    def test_the_reason_rides_the_public_doctor_record_with_the_delay(self):
        """The patient banner reads GET /doctors/<id>/, so the reason has to be
        stored to be shown at all; the push alone forgot it."""
        self.client.post(self.url(), {'delay_minutes': 30, 'reason': 'surgery'}, format='json')
        self.assertEqual(self._public_reason(), 'in surgery')

        # An update that names no reason (an installed app) replaces it, not keeps it.
        self.client.post(self.url(), {'delay_minutes': 45}, format='json')
        self.assertEqual(self._public_reason(), '')

        self.client.post(self.url(), {'delay_minutes': 45, 'reason': 'emergency'}, format='json')
        self.assertEqual(self._public_reason(), 'attending an emergency')

        # Clear: even a reason sent along with 0 is not kept.
        self.client.post(self.url(), {'delay_minutes': 0, 'reason': 'emergency'}, format='json')
        self.assertEqual(self._public_reason(), '')
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_reason, '')

    def test_a_leftover_reason_is_never_shown_without_an_active_delay(self):
        Doctor.objects.filter(pk=self.doctor.pk).update(running_delay_reason='surgery')
        self.assertEqual(self._public_reason(), '')

    def test_a_blank_edit_form_cannot_set_the_reason(self):
        """Only set-delay writes it; the doctor edit form must not."""
        r = self.client.patch(
            f'/api/doctors/{self.doctor.id}/',
            {'running_delay_minutes': 30, 'running_delay_reason': 'surgery',
             'delay_reason': 'in surgery'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual((self.doctor.running_delay_minutes, self.doctor.running_delay_reason), (0, ''))

    # ── Arrived: clears the flag and announces it — once ──────────────────────
    # Same fixtures as above (today / CONFIRMED / this doctor), so these live in
    # this class rather than a subclass that would re-run every test twice.

    def arrived_url(self, doc=None):
        return f'/api/doctors/{(doc or self.doctor).id}/arrived/'

    def _late(self, minutes=60):
        self.doctor.running_delay_minutes = minutes
        self.doctor.save(update_fields=['running_delay_minutes'])

    def test_clears_the_delay_and_announces_to_todays_confirmed_only(self):
        self._late()
        self._booking()                                              # counted
        self._booking(status=Booking.CANCELLED)                      # wrong status
        self._booking(date=self.tomorrow)                            # wrong date
        self._booking(doctor=self.other_doctor)                      # wrong doctor

        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.arrived_url())
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['notified_count'], 1)
        self.assertEqual(r.data['running_delay_minutes'], 0)
        dispatch.assert_called_once_with(self.doctor.id, 0, arrived=True)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_minutes, 0)

    def test_arrived_clears_the_reason_with_the_delay(self):
        self._late()
        Doctor.objects.filter(pk=self.doctor.pk).update(running_delay_reason='surgery')
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications'):
            self.client.post(self.arrived_url())
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_reason, '')

    def test_a_second_tap_announces_nothing(self):
        self._late()
        self._booking()
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            self.client.post(self.arrived_url())
            r = self.client.post(self.arrived_url())
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['notified_count'], 0)
        self.assertEqual(dispatch.call_count, 1)

    def test_a_doctor_who_was_never_late_announces_nothing(self):
        self._booking()
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.arrived_url())
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['notified_count'], 0)
        dispatch.assert_not_called()

    def test_another_hospitals_staff_cannot_mark_arrival(self):
        self._late()
        self._booking()
        other = Hospital.objects.create(
            name='Rainbow', city='Hyd', mobile='9000000399', password='x')
        intruder = User.objects.create(
            username='9000000399', mobile='9000000399', role='hospital',
            last_name=str(other.id))
        self.client.force_authenticate(intruder)
        with mock.patch('doctors.views._dispatch_doctor_delay_notifications') as dispatch:
            r = self.client.post(self.arrived_url())
        self.assertIn(r.status_code, (403, 404), r.content)
        dispatch.assert_not_called()
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.running_delay_minutes, 60)


class RunDailyPayoutsResetsDelayTests(TestCase):
    """The nightly ledger cron doubles as the daily reset for the delay flag."""

    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000501', password='x')

    def _doctor(self, delay):
        self._n = getattr(self, '_n', 0) + 1
        return Doctor.objects.create(
            hospital=self.hospital, name=f'Dr {self._n}', specialization='GP',
            mobile=f'900000060{self._n}', fee=200,
            running_delay_minutes=delay, delay_updated_at=timezone.now(),
        )

    def test_delayed_doctors_are_reset_to_zero(self):
        delayed = self._doctor(20)
        untouched = self._doctor(0)

        call_command('run_daily_payouts')

        delayed.refresh_from_db()
        untouched.refresh_from_db()
        self.assertEqual(delayed.running_delay_minutes, 0)
        self.assertEqual(untouched.running_delay_minutes, 0)

    def test_a_reset_failure_does_not_break_the_ledger_run(self):
        self._doctor(20)
        with mock.patch(
            'payments.management.commands.run_daily_payouts.Doctor.objects.filter',
            side_effect=RuntimeError('boom'),
        ):
            call_command('run_daily_payouts')   # must not raise

    def test_the_reason_is_reset_with_the_delay(self):
        doc = self._doctor(20)
        Doctor.objects.filter(pk=doc.pk).update(running_delay_reason='surgery')

        call_command('run_daily_payouts')

        doc.refresh_from_db()
        self.assertEqual(doc.running_delay_reason, '')
