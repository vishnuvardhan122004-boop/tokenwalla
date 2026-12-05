"""
backend/bookings/capacity.py

Whether a doctor's slot can take one more booking.

Until now `max_per_slot` was only ever consulted by the read-only
`/slot-availability/` endpoint the UI uses to grey out full slots — which means
the cap was effectively client-side. `payments/views.py:_handle_new_booking`
created the booking *after* Razorpay captured the money and checked nothing but
`slot in doctor.slots`, so two patients racing for the last seat both paid and
both got a token. See CAPACITY.md §1.

This module is the single definition both money paths now share, and it matches
the one `slot_availability` and the reschedule path already use:

    booked = CONFIRMED + IN_PROGRESS for (doctor, date, slot)
    full   = booked >= doctor.max_per_slot

`BOOKING_CUTOFF_HOURS` is enforced here too — it was also frontend-only, so a
direct API call could book a slot that had already started.
"""
import logging

from django.db import transaction

from tokenwalla.utils import (
    cutoff_hours_for, is_slot_bookable, open_on_day, parse_slot_datetime, within_booking_window,
)

logger = logging.getLogger('tokenwalla')

# Statuses that occupy a seat. A cancelled or no-show booking frees it; a
# completed one is in the past and no longer contends for today's capacity.
OCCUPYING_STATUSES = ('CONFIRMED', 'IN_PROGRESS')


class SlotUnavailable(Exception):
    """This slot cannot take the booking. `.message` is patient-facing."""

    def __init__(self, message, *, reason):
        super().__init__(message)
        self.message = message
        self.reason = reason        # 'full' | 'too_soon' | 'too_far' | 'invalid_slot' | 'on_leave' | 'priority_full' | 'provider_gone' (raised by payments.views)


def provider_filter(provider):
    """Booking-queryset kwargs selecting THIS provider.

    A Scan and a Doctor can share an id, so the column must be chosen
    explicitly. Filtering a scan on `doctor_id` would also silently degrade to
    `doctor__isnull=True` and count every scan booking in the system — see
    Booking.provider_filter for the same trap.
    """
    from scans.models import Scan
    return {'scan_id': provider.id} if isinstance(provider, Scan) else {'doctor_id': provider.id}


def _provider_noun(provider):
    from scans.models import Scan
    return 'scan' if isinstance(provider, Scan) else 'doctor'


def _booked_count(provider, date_val, slot_val, exclude_pk=None):
    from bookings.models import Booking

    qs = Booking.objects.filter(
        **provider_filter(provider), date=date_val, slot=slot_val,
        status__in=OCCUPYING_STATUSES,
    )
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    return qs.count()


def priority_full(provider, date_val, slot_val, exclude_pk=None, *, moving=False):
    """Can this slot NOT take one more priority booking?

    A NEW priority seat needs a provider that sells priority (priority_fee and
    priority_per_slot both set — never a Scan) and a free seat.

    `moving` is a booking that already PAID for priority being rescheduled. It
    is refused only while the provider still sells priority and the seats are
    full: a hospital that switches priority off (fee 0, or 0 seats) must not
    trap the priority bookings it already sold — nothing else lets them move.
    """
    sells = getattr(provider, 'priority_fee', 0) and getattr(provider, 'priority_per_slot', 0) > 0
    if not sells:
        return not moving
    from bookings.models import Booking
    qs = Booking.objects.filter(
        **provider_filter(provider), date=date_val, slot=slot_val,
        status__in=OCCUPYING_STATUSES, is_priority=True,
    )
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    return qs.count() >= provider.priority_per_slot


def check_slot_timing(provider, date_val, slot_val, opened_at=None):
    """Raise SlotUnavailable if this date and slot are too soon or too far out.

    The date rules every booking obeys, apart from capacity. Split out of
    `check_slot_available` so the free reschedule, which keeps its own
    row-locked capacity count, shares the rule and the wording.
    """
    noun = _provider_noun(provider)

    if noun == 'doctor':
        from doctors.models import DoctorLeave
        when = parse_slot_datetime(date_val, '12:00 AM')
        if when is not None and DoctorLeave.objects.filter(
                doctor_id=provider.id, date=when.date()).exists():
            raise SlotUnavailable(
                'The doctor is on leave on this date. Please pick another date.',
                reason='on_leave')

    if not open_on_day(provider, date_val):
        raise SlotUnavailable('Closed on that day. Please pick another date.',
                              reason='closed_day')

    cutoff = cutoff_hours_for(provider)
    # A slot that was open when the patient tapped Pay (`opened_at`, the
    # Razorpay order's creation time) stays theirs until it starts: the UPI app
    # can take minutes, and refusing them for crossing the cutoff meanwhile
    # charged-then-refunded people who did nothing wrong. Capacity still applies.
    held = (opened_at is not None
            and is_slot_bookable(date_val, slot_val, cutoff, at=opened_at)
            and is_slot_bookable(date_val, slot_val, 0))
    if not held and not is_slot_bookable(date_val, slot_val, cutoff):
        raise SlotUnavailable(
            f'Slot "{slot_val}" is no longer bookable — it starts too soon. '
            f'Please pick a later slot.',
            reason='too_soon')

    if not within_booking_window(provider, date_val):
        days = provider.max_days_ahead
        span = '1 day' if days == 1 else f'{days} days'
        raise SlotUnavailable(
            f'This {noun} can only be booked up to {span} ahead. '
            f'Please pick an earlier date.',
            reason='too_far')


def check_slot_available(provider, date_val, slot_val, *, exclude_pk=None,
                         priority=False, moving=False, opened_at=None):
    """Raise SlotUnavailable if this slot can't take another booking.

    `provider` is a Doctor or a Scan — both carry `slots` and `max_per_slot`,
    and capacity means the same thing for each. Capacity is per SCAN, not per
    centre: an MRI has one machine and fills at one booking, while the blood
    draw running at the same time is different equipment.

    Read-only and unlocked — use before taking any money, so the common
    collision is a clean rejection with no payment involved. For the
    after-capture backstop use `check_slot_available_locked`, which closes the
    race this one cannot.
    """
    noun = _provider_noun(provider)

    if slot_val not in (provider.slots or []):
        raise SlotUnavailable(
            f'Invalid slot for this {noun}.', reason='invalid_slot')

    check_slot_timing(provider, date_val, slot_val, opened_at)

    if _booked_count(provider, date_val, slot_val, exclude_pk) >= provider.max_per_slot:
        raise SlotUnavailable(
            f'Slot "{slot_val}" on {date_val} is full. Please pick another slot.',
            reason='full')

    # A priority seat is one of the slot's ordinary seats, so it needs both a
    # free seat (above) and a free priority seat.
    if priority and priority_full(provider, date_val, slot_val, exclude_pk, moving=moving):
        raise SlotUnavailable(
            f'Priority seats for "{slot_val}" on {date_val} are taken. Pick another '
            f'slot' + ('.' if moving else ', or book this one without priority.'),
            reason='priority_full')


def check_slot_available_locked(doctor_id, date_val, slot_val, *, exclude_pk=None,
                                priority=False, moving=False, opened_at=None):
    """The same check, serialised against concurrent bookings. Returns the Doctor.

    MUST be called inside `transaction.atomic()`.

    Locking the *doctor row* rather than the matching bookings is deliberate.
    `SELECT ... FOR UPDATE` on the booking rows only locks rows that already
    exist, so two concurrent INSERTs for the last seat would both count N-1 and
    both succeed — the phantom-insert case, which is exactly the race we're
    trying to close. Taking a row lock on the doctor serialises every booking
    attempt for that doctor: the second transaction blocks until the first
    commits, then counts it and is correctly rejected.

    Contention is per doctor, which is the right granularity — two patients
    booking different doctors never wait on each other.
    """
    from doctors.models import Doctor

    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError(
            'check_slot_available_locked must run inside transaction.atomic()')

    doctor = Doctor.objects.select_for_update().select_related('hospital').get(pk=doctor_id)
    check_slot_available(doctor, date_val, slot_val, exclude_pk=exclude_pk,
                         priority=priority, moving=moving, opened_at=opened_at)
    return doctor


def check_scan_slot_available_locked(scan_id, date_val, slot_val, *, exclude_pk=None,
                                     opened_at=None):
    """The scan equivalent. Returns the Scan, with its centre selected.

    MUST run inside `transaction.atomic()`.

    Locks the SCAN row, for exactly the reason the doctor version locks the
    doctor row: `SELECT ... FOR UPDATE` on the matching booking rows only locks
    rows that already exist, so two concurrent INSERTs for the last seat would
    both count N-1 and both succeed. Contention is per scan, which is the right
    granularity — an MRI filling up must not block the blood draw.
    """
    from scans.models import Scan

    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError(
            'check_scan_slot_available_locked must run inside transaction.atomic()')

    scan = Scan.objects.select_for_update().select_related('center').get(pk=scan_id)
    check_slot_available(scan, date_val, slot_val, exclude_pk=exclude_pk,
                         opened_at=opened_at)
    return scan
