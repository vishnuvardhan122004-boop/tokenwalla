"""
Run every ~10 minutes via Railway Cron Schedule:
    python manage.py send_appointment_reminders

Finds CONFIRMED bookings whose slot starts in roughly 1h50m-2h10m from now
and haven't had a reminder sent yet, then sends + flags them.
"""
import logging
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from bookings.models import Booking
from bookings.utils import WALK_IN_SLOT, parse_slot_datetime
from notifications.push import push_appointment_reminder
from notifications.whatsapp import send_appointment_reminder

logger = logging.getLogger('tokenwalla')


class Command(BaseCommand):
    help = 'Send WhatsApp reminders for appointments starting in ~2 hours.'

    def handle(self, *args, **options):
        now = timezone.now()
        window_start = now + timedelta(hours=1, minutes=50)
        window_end   = now + timedelta(hours=2, minutes=10)

        # booking.date is a local (Asia/Kolkata) calendar date, so derive the
        # candidate dates in the active timezone - not UTC. Using .date() on the
        # UTC-aware window bounds makes an evening run (when the UTC date is still
        # "yesterday") filter out appointments that fall on "tomorrow" locally.
        candidate_dates = sorted({
            timezone.localtime(window_start).date(),
            timezone.localtime(window_end).date(),
        })

        candidates = (
            Booking.objects
            .filter(
                status=Booking.CONFIRMED,
                reminder_sent=False,
                date__in=candidate_dates,
            )
            # A desk walk-in has no clock time to remind about (and the parse
            # below would log a warning for it on every run).
            .exclude(slot=WALK_IN_SLOT)
            .select_related('user', 'doctor', 'hospital')
        )

        sent_count = 0
        for booking in candidates:
            slot_dt = parse_slot_datetime(booking.date, booking.slot)
            if slot_dt is None:
                logger.warning('[reminders] Could not parse slot "%s" for booking %s', booking.slot, booking.id)
                continue

            if window_start <= slot_dt <= window_end:
                try:
                    send_appointment_reminder(booking)
                    # In-app half of the same reminder. Swallows its own errors,
                    # so a dead push token can never cost the WhatsApp send or
                    # the reminder_sent flag.
                    push_appointment_reminder(booking)
                    sent_count += 1
                except Exception as exc:
                    logger.exception('[reminders] Failed sending reminder for booking %s: %s', booking.id, exc)

        self.stdout.write(self.style.SUCCESS(f'Reminder run complete. Sent {sent_count} reminder(s).'))
