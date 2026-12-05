"""
backend/bookings/utils.py

Small, model-free helpers shared across the bookings app (and by the payments
refund logic). Kept import-light so it's safe to import from models.py without
risking a circular import.
"""
from datetime import datetime, timedelta

from django.utils import timezone

# Matches the DEFAULT_SLOTS format used in the hospital dashboard, e.g. "09:00 AM".
SLOT_FORMAT = '%I:%M %p'

# A desk walk-in or a slotless doctor's booking: no clock time of its own.
WALK_IN_SLOT = 'Walk-in'


def parse_slot_datetime(date_val, slot_str):
    """Combine a date and a '09:00 AM'-style slot string into an aware datetime.

    Returns an `Asia/Kolkata` (settings.TIME_ZONE) aware datetime, or None if
    either input is missing or the slot can't be parsed. Single source of truth
    for turning a booking's (date, slot) into a real point in time — reused by
    the reminder cron and the cancellation-refund tier calculation.
    """
    if not date_val or not slot_str:
        return None
    try:
        time_part = datetime.strptime(str(slot_str).strip(), SLOT_FORMAT).time()
    except (ValueError, TypeError):
        return None
    naive = datetime.combine(date_val, time_part)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def _slot_minutes(slot_str):
    try:
        t = datetime.strptime(str(slot_str).strip(), SLOT_FORMAT)
    except (ValueError, TypeError):
        return 24 * 60          # unparseable slot: after every real one, never a crash
    return t.hour * 60 + t.minute


def queue_sort_key(b):
    """The order patients are called in: day, slot time, priority first, then
    whoever booked first. The one rule every queue view sorts by.

    `b` is a Booking or a `.values()` dict carrying date / slot / is_priority /
    day_number / created. Slot TIME, not the string — "12:30 PM" sorts before
    "01:00 PM". A walk-in has no time, so it takes the minute it was added: one
    added at 9:40 sits between the 9:30 and 10:00 slots, not behind the day's
    last online booking. Walk-ins added in the same minute go by the desk's day
    number (ROADMAP 107); online bookings have none and keep booked-first order.
    """
    get = b.get if isinstance(b, dict) else (lambda k: getattr(b, k))
    slot, created = get('slot'), get('created')
    if slot == WALK_IN_SLOT and created:
        local = timezone.localtime(created)
        # +0.5: one added at 9:00 waits after the 9:00 slot's own patients.
        minutes = local.hour * 60 + local.minute + 0.5
    else:
        minutes = _slot_minutes(slot)
    return (get('date'), minutes, not get('is_priority'),
            get('day_number') or DAY_NUMBER_MAX + 1, created)


# ── Live queue, slice 1 (ROADMAP 104) ────────────────────────────────────────
SELF_CHECKIN_RADIUS_M = 200   # how close a patient must be to the hospital's map pin


def haversine_m(lat1, lng1, lat2, lng2):
    """Metres between two points on the earth (stdlib only)."""
    import math
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(a))


def clean_age(value):
    """(age, error): an optional whole number 0-120. Blank or missing is (None, None)."""
    if value is None or str(value).strip() == '':
        return None, None
    try:
        age = int(str(value).strip())
    except ValueError:
        age = -1
    if isinstance(value, bool) or not 0 <= age <= 120:
        return None, 'Enter an age between 0 and 120, or leave it blank.'
    return age, None


DAY_NUMBER_MAX = 500


def clean_day_number(value):
    """(number, error): an optional token number 1..DAY_NUMBER_MAX. Blank is (None, None)."""
    if value is None or str(value).strip() == '':
        return None, None
    try:
        n = int(str(value).strip())
    except ValueError:
        n = 0
    if isinstance(value, bool) or not 1 <= n <= DAY_NUMBER_MAX:
        return None, f'Token number must be between 1 and {DAY_NUMBER_MAX}, or leave it blank.'
    return n, None


def next_day_number(doctor, day):
    """The next hospital token for this doctor today: 1, 2, 3 ... DAY_NUMBER_MAX.
    A cancelled number is not handed out again. Call with the doctor row locked
    (the walk-in and self check-in both do), so two desks can't take the same one.
    Past the maximum there is no number (None) and the TV falls back to the TW- token."""
    from django.db.models import Max
    from .models import Booking
    top = Booking.objects.filter(doctor=doctor, date=day).aggregate(m=Max('day_number'))['m'] or 0
    return top + 1 if top < DAY_NUMBER_MAX else None


def tv_number(token, day_number=None):
    """What the hospital TV shows for a token: its day number (walk-in, self
    check-in), else the last part of the TW- token ("TW-143205-A1B2C3" -> "A1B2C3").
    A number, never a name or a mobile."""
    return str(day_number) if day_number else str(token).rsplit('-', 1)[-1]


# ── Remove a token the desk added by mistake ─────────────────────────────────
# The statuses No-show also works on: the token is still in the queue.
DESK_REMOVABLE = ('CONFIRMED', 'IN_PROGRESS', 'ON_HOLD')


def _has_money(booking):
    """Any payment on this booking. The hospital queue joins `payment` and
    `live_queue_purchase` and annotates `has_reschedule_fee`, so for it this
    costs no query; for one booking elsewhere each is a single lookup."""
    if booking.appointment_pass_id or hasattr(booking, 'payment') or hasattr(booking, 'live_queue_purchase'):
        return True
    paid_move = getattr(booking, 'has_reschedule_fee', None)
    if paid_move is None:
        from payments.models import ReschedulePayment
        paid_move = ReschedulePayment.objects.filter(booking_id=booking.pk).exists()
    return paid_move


def desk_remove_problem(booking):
    """Why the desk may not Remove this token, in plain words, or None when it may.

    Remove is for a token the hospital made by mistake (wrong doctor, typed twice,
    the patient left): a desk walk-in or a self check-in that is still in the queue
    and has no money on it. It cancels quietly, with no message to the patient and
    no no-show on the hospital's record. A token a patient paid for keeps its refund
    rules, so it is refused here (No-show, or the patient's own cancel, is the way).

    The ONE rule: DeskRemoveView calls it, and the queue's `can_remove` is
    `desk_remove_problem(b) is None`, so the button can't offer what the server
    would refuse. A doctor's 501st token of a day has no day number
    (`next_day_number`), which is why `booked_via` counts as well.
    """
    if booking.day_number is None and booking.booked_via not in ('desk', 'self'):
        return 'Only a token added at the desk or by self check-in can be removed. Use No-show instead.'
    if booking.status not in DESK_REMOVABLE:
        return "This token is already completed, cancelled or marked no-show, so it can't be removed."
    if _has_money(booking):
        return "This token has a payment on it, so it can't be removed. Use No-show instead."
    return None


# Bounds the mark_daily_no_shows scan the same way HospitalQueueView /
# close_stale_bookings bound theirs: a booking this old was never going to be
# called anyway.
NO_SHOW_LOOKBACK_DAYS = 7


def unswept_no_show_bookings(today):
    """CONFIRMED, never-called bookings from a finished day (before `today`)
    that mark_daily_no_shows sweeps. Shared with Daily Ops, which asks the same
    question with an earlier cutoff to notice that cron has stopped."""
    from bookings.models import Booking
    return Booking.objects.filter(
        status=Booking.CONFIRMED,
        called_at__isnull=True,
        date__lt=today,
        date__gte=today - timedelta(days=NO_SHOW_LOOKBACK_DAYS),
    )
