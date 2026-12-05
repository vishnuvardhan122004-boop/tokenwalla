"""The 2-hour reminder job leaves a desk walk-in alone.

A walk-in's slot is the word "Walk-in", which has no clock time: the job could
only log "Could not parse slot" for it on every 10-minute run. It is left out of
the candidates instead, and a normal booking in the window is reminded as ever.

The clock is pinned (CLAUDE.md trap 3) and the date computed (trap 2).

Run:  python manage.py test notifications.tests_reminder_walk_in
"""
from datetime import datetime, time
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from bookings.models import Booking
from bookings.utils import WALK_IN_SLOT
from doctors.models import Doctor
from hospitals.models import Hospital
from users.models import User

CMD = 'notifications.management.commands.send_appointment_reminders'
TODAY = timezone.localdate()
TEN_AM = timezone.make_aware(datetime.combine(TODAY, time(10, 0)))


@mock.patch('django.utils.timezone.now', lambda: TEN_AM)
@mock.patch(f'{CMD}.push_appointment_reminder')
@mock.patch(f'{CMD}.send_appointment_reminder')
class ReminderWalkInTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username='pat', mobile='9000001701', role='patient')
        hospital = Hospital.objects.create(name='Apollo', city='Hyd', mobile='9000001702', password='x')
        self.doctor = Doctor.objects.create(hospital=hospital, name='Dr Rao', specialization='GP',
                                            mobile='9000001703', fee=200, slots=['12:00 PM'])
        self.hospital = hospital

    def book(self, slot, token):
        return Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital, date=TODAY,
            slot=slot, token=token, status=Booking.CONFIRMED, reminder_sent=False)

    def test_a_walk_in_is_not_reminded_and_logs_no_warning(self, wa, push):
        self.book(WALK_IN_SLOT, 'TW-WALKIN-1')

        with self.assertNoLogs('tokenwalla', level='WARNING'):
            call_command('send_appointment_reminders')

        wa.assert_not_called()
        push.assert_not_called()

    def test_a_normal_booking_in_the_window_is_still_reminded(self, wa, push):
        self.book(WALK_IN_SLOT, 'TW-WALKIN-2')
        due = self.book('12:00 PM', 'TW-NORMAL-1')     # two hours after the pinned 10:00 AM

        call_command('send_appointment_reminders')

        wa.assert_called_once_with(due)
        push.assert_called_once_with(due)
