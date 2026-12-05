"""
Daily Ops: the two silent-failure checks (reminders cron stopped, WhatsApp
failing for everyone).

Run:  python manage.py test payments.tests_daily_ops_health
"""
from datetime import datetime, time, timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from bookings.management.commands.mark_daily_no_shows import LOOKBACK_DAYS
from bookings.models import Booking
from bookings.utils import unswept_no_show_bookings
from notifications.models import WhatsAppLog
from payments.daily_ops import build_daily_summary
from payments.tests_daily_ops import DailyOpsMixin


def at(day, hh, mm):
    return timezone.make_aware(datetime.combine(day, time(hh, mm)))


def item(code):
    return next((i for i in build_daily_summary()['attention'] if i['code'] == code), None)


class RemindersNotRunningTests(DailyOpsMixin, TestCase):
    def setUp(self):
        self.make_world()

    def clock(self, hh, mm):
        return mock.patch('django.utils.timezone.now', return_value=at(self.today, hh, mm))

    def old(self, days=2, **kw):
        return self.add_booking(status=kw.pop('status', Booking.CONFIRMED),
                                date=self.today - timedelta(days=days), **kw)

    def test_two_day_old_confirmed_is_flagged(self):
        self.old(2)
        with self.clock(12, 0):
            got = item('reminders_not_running')
        self.assertEqual(got['count'], 1)
        self.assertEqual(got['severity'], 'high')
        self.assertIn('send_appointment_reminders', got['message'])

    def test_yesterday_flagged_after_one_am_not_before(self):
        self.old(1)
        with self.clock(0, 30):
            self.assertIsNone(item('reminders_not_running'))
        with self.clock(1, 5):
            self.assertEqual(item('reminders_not_running')['count'], 1)

    def test_other_states_and_today_never_flagged(self):
        for st in (Booking.COMPLETED, Booking.NO_SHOW, Booking.CANCELLED):
            self.old(2, status=st)
        self.add_booking(status=Booking.CONFIRMED, date=self.today)
        with self.clock(12, 0):
            self.assertIsNone(item('reminders_not_running'))

    def test_what_the_command_skips_is_not_flagged(self):
        self.old(LOOKBACK_DAYS + 1)                      # too old
        called = self.old(2)
        Booking.objects.filter(pk=called.pk).update(called_at=timezone.now())
        with self.clock(12, 0):
            self.assertIsNone(item('reminders_not_running'))

    def test_function_and_command_select_the_same_rows(self):
        wanted = [self.old(2).pk, self.old(LOOKBACK_DAYS).pk]
        self.old(LOOKBACK_DAYS + 1)
        self.old(3, status=Booking.COMPLETED)
        called = self.old(2)
        Booking.objects.filter(pk=called.pk).update(called_at=timezone.now())
        self.add_booking(status=Booking.CONFIRMED, date=self.today)
        picked = set(unswept_no_show_bookings(self.today).values_list('pk', flat=True))
        self.assertEqual(picked, set(wanted))
        with mock.patch('bookings.management.commands.mark_daily_no_shows.push_booking_no_show'), \
             mock.patch('bookings.management.commands.mark_daily_no_shows.send_booking_no_show'):
            call_command('mark_daily_no_shows', stdout=StringIO())
        swept = set(Booking.objects.filter(status=Booking.NO_SHOW).values_list('pk', flat=True))
        self.assertEqual(swept, picked)


class WhatsAppFailingTests(DailyOpsMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.now = timezone.now()

    def log(self, status, error='', age=timedelta(hours=1)):
        row = WhatsAppLog.objects.create(event_type='booking_confirmation',
                                         status=status, error=error)
        WhatsAppLog.objects.filter(pk=row.pk).update(created=self.now - age)
        return row

    def test_three_failed_of_four_is_flagged_with_newest_error(self):
        self.log('failed', 'old error', timedelta(hours=5))
        self.log('failed', 'mid error', timedelta(hours=3))
        self.log('failed', 'Invalid OAuth access token', timedelta(hours=1))
        self.log('sent')
        got = item('whatsapp_failing')
        self.assertEqual(got['count'], 3)
        self.assertEqual(got['severity'], 'high')
        self.assertIn('3 of 4', got['message'])
        self.assertIn('Invalid OAuth access token', got['message'])
        self.assertNotIn('old error', got['message'])

    def test_two_failed_is_quiet(self):
        self.log('failed'); self.log('failed')
        self.assertIsNone(item('whatsapp_failing'))

    def test_three_failed_of_ten_is_quiet(self):
        for _ in range(3):
            self.log('failed')
        for _ in range(7):
            self.log('sent')
        self.assertIsNone(item('whatsapp_failing'))

    def test_rows_older_than_a_day_are_ignored(self):
        for _ in range(5):
            self.log('failed', age=timedelta(hours=25))
        self.assertIsNone(item('whatsapp_failing'))

    def test_long_multiline_error_is_cut_to_one_line(self):
        for _ in range(2):
            self.log('failed', 'x')
        self.log('failed', 'line one\nline two\n' + 'y' * 300)
        msg = item('whatsapp_failing')['message']
        self.assertNotIn('\n', msg)
        self.assertIn('line one line two', msg)
        self.assertNotIn('y' * 121, msg)
