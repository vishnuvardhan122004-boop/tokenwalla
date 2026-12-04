"""
backend/bookings/utils.py

Small, model-free helpers shared across the bookings app (and by the payments
refund logic). Kept import-light so it's safe to import from models.py without
risking a circular import.
"""
from datetime import datetime

from django.utils import timezone

# Matches the DEFAULT_SLOTS format used in the hospital dashboard, e.g. "09:00 AM".
SLOT_FORMAT = '%I:%M %p'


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
    created. Slot TIME, not the string — "12:30 PM" sorts before "01:00 PM".
    """
    get = b.get if isinstance(b, dict) else (lambda k: getattr(b, k))
    return (get('date'), _slot_minutes(get('slot')), not get('is_priority'), get('created'))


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


def tv_number(token):
    """What the hospital TV shows for a token: the last part of the patient's token
    ("TW-143205-A1B2C3" -> "A1B2C3"). A number, never a name or a mobile."""
    return str(token).rsplit('-', 1)[-1]
