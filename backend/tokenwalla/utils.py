"""
tokenwalla/utils.py
Shared helpers used across apps.
"""
import re
import unicodedata
from datetime import datetime, timedelta, date as date_cls
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone


# ── Passwords ────────────────────────────────────────────────────────────────

def check_password_strength(password, user=None):
    """Run AUTH_PASSWORD_VALIDATORS; return a complaint string, or None if fine.

    Django applies those validators ONLY where validate_password() is called —
    DRF serializers and plain APIViews do not run them for you — so every place
    that accepts a NEW password from a client has to call this or the settings
    are decoration. Before this existed the API enforced a 6-char minimum and
    nothing else, so "123456" and a patient's own phone number both passed.

    Pass `user` (even an unsaved instance carrying username/first_name) so the
    similarity check has something to compare against.

    Returns a message rather than raising, so each caller keeps its own
    response shape — the views here don't share one.
    """
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        return ' '.join(exc.messages)
    return None

# ── Names ────────────────────────────────────────────────────────────────────

NAME_PROBLEM = 'Please type your name in letters, like "Ramesh" or "K. Ramesh".'


def name_problem(name):
    """The website's sign-up rule (src/services/personName.js NAME_RE), on the
    server so the app and scripts follow it too: starts with a letter of any
    language, then letters, vowel signs (Telugu needs category M), spaces and
    the . ' - of initials; two or more characters. Returns a message or None.
    """
    name = str(name or '').strip()
    if len(name) < 2 or not name[0].isalpha():
        return NAME_PROBLEM
    for ch in name[1:]:
        if not (ch.isalpha() or ch.isspace() or ch in ".'-"
                or unicodedata.category(ch).startswith('M')):
            return NAME_PROBLEM
    return None

SLOT_TIME_FORMAT = '%I:%M %p'   # e.g. "09:00 AM", "12:30 PM"
BOOKING_CUTOFF_HOURS = 2        # fallback lead time, when a provider sets none
# Nobody sensibly needs more than a week of notice, and the cap is what stops a
# typo ("240" for 24) from making a doctor quietly unbookable forever.
MAX_BOOKING_CUTOFF_HOURS = 24 * 7


def cutoff_hours_for(provider):
    """How much notice this provider needs, in hours.

    A Doctor or a Scan may set its own `booking_cutoff_hours`. NULL means "use
    the platform default" — which is why the field is nullable rather than
    defaulting to 2: 0 is a legitimate setting (a walk-in clinic that wants the
    slot bookable until it starts), and a plain integer default could not tell
    "wants zero" from "never chose".
    """
    hours = getattr(provider, 'booking_cutoff_hours', None)
    return BOOKING_CUTOFF_HOURS if hours is None else hours


# Every date strip (web and app) shows today + 6, so a window past 6 would be a
# setting no patient can see the effect of. Blank (NULL) keeps that full strip.
MAX_DAYS_AHEAD = 6


def within_booking_window(provider, date_val):
    """Is `date_val` no further out than this provider's `max_days_ahead`?

    N means today through today + N (1 = today and tomorrow). NULL means no
    limit, so a provider that never chose behaves exactly as before. Only a
    NEW booking or a reschedule target is judged: a booking already sitting
    past a window that was later shortened is left alone.
    """
    days = getattr(provider, 'max_days_ahead', None)
    if days is None:
        return True
    when = parse_slot_datetime(date_val, '12:00 AM')
    if when is None:
        return True   # unparseable: is_slot_bookable already fails closed on it
    return when.date() <= timezone.localdate() + timedelta(days=days)

WEEKDAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')


def open_on_day(provider, date_val):
    """Is `date_val` one of this provider's working days ('Mon'..'Sun')?

    An empty `days` list sets no rule (open every day), the way the app's date
    strip and self check-in have always read it. Without this on the server,
    only the screens kept a patient off a closed day, and the website's date
    strip and reschedule box never did, so a patient could pay for a Sunday the
    clinic is shut.
    """
    days = getattr(provider, 'days', None) or []
    if not days:
        return True
    when = parse_slot_datetime(date_val, '12:00 AM')
    if when is None:
        return True   # unparseable: is_slot_bookable already fails closed on it
    return WEEKDAYS[when.weekday()] in days

# ── Phone numbers ────────────────────────────────────────────────────────────
# A mobile is the only thing SMS/WhatsApp can reach, so it stays strict and is
# what OTP, patient notifications and the doctor payout message all use.
# A landline is a display/call-me-back number ONLY — small clinics often have
# nothing else. Kept in its own column rather than loosening `mobile`, so no
# notification path can ever try to text a landline.
MOBILE_RE   = re.compile(r'^[6-9][0-9]{9}$')
LANDLINE_RE = re.compile(r'^0[1-9][0-9]{1,3}[- ]?[0-9]{6,8}$')


def is_valid_mobile(value) -> bool:
    return bool(MOBILE_RE.fullmatch((value or '').strip()))


def is_valid_landline(value) -> bool:
    """0 + STD code (1–4 more digits) + 6–8 digit number, optional - or space."""
    return bool(LANDLINE_RE.fullmatch((value or '').strip()))


def sort_slots(slots):
    """Slots in clock order: '09:00 AM', '12:30 PM', '05:00 PM', '11:00 PM'.

    The dashboard saves slots in the order they were ticked, so a doctor page
    listed 11:00 PM before 09:30 PM. Sorting the API output fixes the website,
    the dashboard and installed apps at once. A slot that doesn't parse keeps
    its relative place after the ones that do (sorted() is stable).
    """
    def key(slot):
        try:
            return (0, datetime.strptime(str(slot).strip(), SLOT_TIME_FORMAT).time())
        except (ValueError, TypeError):
            return (1, datetime.min.time())
    return sorted(slots or [], key=key)


TAP_WINDOW = 60 * 60   # one counted page tap per visitor per page per hour


def claim_tap(request, kind, pk):
    """The cache key if this is the visitor's first tap on this page this hour, else None.

    Taps rank doctors (#266) and the counter is public, so ~300 scripted POSTs
    would buy a doctor the top spot. Per hour, not per day: carrier NAT puts
    many real patients behind one IP. The caller deletes the key on a 404 so
    random ids can't fill the cache and evict the throttle counters.
    """
    from django.core.cache import cache
    from rest_framework.throttling import BaseThrottle
    key = f'tap:{kind}:{pk}:{BaseThrottle().get_ident(request)}'
    return key if cache.add(key, 1, TAP_WINDOW) else None


def parse_slot_datetime(date_val, slot_str):
    """
    Combine a date (date object or 'YYYY-MM-DD' string) and a slot string
    like '09:00 AM' into a timezone-aware datetime in the server's TIME_ZONE.
    Returns None if either piece can't be parsed.
    """
    if isinstance(date_val, str):
        try:
            date_val = datetime.strptime(date_val, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            return None

    if not isinstance(date_val, date_cls):
        return None

    try:
        time_part = datetime.strptime((slot_str or '').strip(), SLOT_TIME_FORMAT).time()
    except (ValueError, TypeError):
        return None

    naive = datetime.combine(date_val, time_part)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def is_slot_bookable(date_val, slot_str, cutoff_hours=BOOKING_CUTOFF_HOURS, at=None):
    """
    A slot is only bookable if it starts at least `cutoff_hours` from now
    (server time, Asia/Kolkata). This naturally allows any slot on a future
    date and blocks anything on today's date that's too close / already past.

    Returns False (blocks the booking) if the slot can't be parsed at all —
    fail closed rather than silently allowing an unparseable slot through.
    """
    slot_dt = parse_slot_datetime(date_val, slot_str)
    if slot_dt is None:
        return False

    return slot_dt >= (at or timezone.now()) + timedelta(hours=cutoff_hours)

def whatsapp_recipient(mobile) -> str:
    """Meta's `to` field: an Indian mobile in full international form, no '+'.

    Sniffing the prefix is wrong here, and it fails silently. A valid Indian
    mobile can itself BEGIN with 91 — MOBILE_RE above permits 9123456789 — so
    `startswith('91')` reads the subscriber's own first two digits as a country
    code, concludes the number is already international, and hands Meta ten
    digits it cannot route. `send_template` logs and returns rather than
    raising, so those patients simply never hear from us and nothing errors.

    Length is what actually distinguishes the two cases:
        10 digits          -> a bare national number, prepend 91
        12 digits with 91  -> already international, leave it
        anything else      -> leave it alone and let the caller/Meta complain,
                              rather than inventing a country code for it
    """
    digits = re.sub(r'\D', '', str(mobile or ''))
    if len(digits) == 10:
        return f'91{digits}'
    return digits
