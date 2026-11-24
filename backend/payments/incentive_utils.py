"""
backend/payments/incentive_utils.py

What counts as money earned or still owed under the staff incentive
(ROADMAP 60). One definition for the hospital's totals and the admin's pending
list, so the two can never disagree about what is owed.
"""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Count, DecimalField, Min, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from payments.fees import STAFF_INCENTIVE, STAFF_INCENTIVE_FROM
from payments.models import Payment, StaffIncentive

# THE rule for "this booking was paid a service fee online" (ROADMAP 60/71b).
# run_daily_payouts._ledger_staff_incentives and booking_earns_incentive both
# use it, so the desk's "will this earn?" and the nightly ledger cannot drift.
# `platform_fee > 0` is what keeps walk-ins, self check-ins and pass
# redemptions from ever earning anyone anything. Refunds are checked beside it.
EARNS_Q = Q(date__gte=STAFF_INCENTIVE_FROM,
            payment__status=Payment.PAID,
            payment__platform_fee__gt=0)


# How long a reward with no named staff member waits for a name while
# STAFF_NAMED_ONLY is on (Vishnu 2026-11-23). Older ones are dropped at ₹0.
STAFF_NAME_WINDOW_DAYS = 30


def name_cutoff():
    """The oldest booking date that can still be named."""
    return timezone.localdate() - timedelta(days=STAFF_NAME_WINDOW_DAYS)


def unnamed_held(hospital_id=None):
    """Rewards waiting for a name (STAFF_NAMED_ONLY): completed, earning money,
    nobody named, not yet ledgered, inside the window. Empty while the flag is
    off, because then nobody is held: the hospital's own UPI is paid."""
    from bookings.models import Booking
    if not settings.STAFF_NAMED_ONLY:
        return Booking.objects.none()
    # Money, the way the nightly run prices it: the rate stamped at completion,
    # or the flag now for a booking completed before the stamp existed.
    rate_on = Q(incentive_rate__gt=0)
    if current_rate() > 0:
        rate_on |= Q(incentive_rate__isnull=True)
    qs = (Booking.objects
          .filter(EARNS_Q, rate_on, status=Booking.COMPLETED,
                  completed_by_staff__isnull=True, staff_incentive__isnull=True,
                  date__gte=name_cutoff())
          .exclude(payment__refunds__isnull=False)
          .order_by('-date', '-id'))
    # None = every hospital (the admin leaderboard, ROADMAP 85d).
    return qs if hospital_id is None else qs.filter(hospital_id=hospital_id)


def waiting_rewards(hospital_id=None):
    """Completed visits that earn money for a named person (or, while
    STAFF_NAMED_ONLY is off, the main desk) but are not in the ledger yet.

    The ledger is written once a night (run_daily_payouts, 20:30 IST), so
    without this a reward is invisible from Complete until then, and for days
    if a run is missed. DISPLAY ONLY: annotated `rate` is what the nightly run
    will write. Payouts never read this; money moves only from StaffIncentive.
    """
    from bookings.models import Booking
    qs = (Booking.objects
          .filter(EARNS_Q, status=Booking.COMPLETED, staff_incentive__isnull=True)
          .exclude(payment__refunds__isnull=False)
          .annotate(rate=saved_rate()).filter(rate__gt=0))
    if settings.STAFF_NAMED_ONLY:     # nobody named = held, shown on its own card
        qs = qs.filter(completed_by_staff__isnull=False)
    if hospital_id is not None:
        qs = qs.filter(hospital_id=hospital_id)
    return qs


def missed_run(today=None):
    """(count, oldest date) of rewards a nightly run should already have
    recorded: still waiting and dated before yesterday (yesterday's late
    completions are tonight's). (0, None) when every run has kept up. Shared
    by admin Hospital Staff and Daily Ops so they agree."""
    today = today or timezone.localdate()
    agg = (waiting_rewards().filter(date__lt=today - timedelta(days=1))
           .aggregate(n=Count('id'), m=Min('date')))
    return agg['n'], agg['m']


def merge_daily(ledger, waiting):
    """A day-by-day list that adds waiting_rewards() to the ledger's days.

    `ledger`: rows of {booking__date, n, total}; `waiting`: a waiting_rewards()
    queryset. Returns [(date, count, amount)], newest first, so a card's day
    list adds up to its month total the moment a token is completed.
    """
    days = {d['booking__date']: [d['n'], d['total'] or Decimal('0')] for d in ledger}
    for w in waiting.order_by().values('date').annotate(n=Count('id'), total=Sum('rate')):
        day = days.setdefault(w['date'], [0, Decimal('0')])
        day[0] += w['n']
        day[1] += w['total'] or Decimal('0')
    return sorted(((d, n, t) for d, (n, t) in days.items()), reverse=True)


def current_rate() -> Decimal:
    """What a booking completed right now earns: ₹0 while the flag is off.

    Stamped on the booking at completion (Booking.incentive_rate)."""
    return STAFF_INCENTIVE if settings.STAFF_INCENTIVE_ENABLED else Decimal('0.00')


def booking_earns_incentive(booking) -> bool:
    """Python twin of EARNS_Q + "no refund". Ignores status and the flag.

    Flag-blind on purpose: the nightly ledger still writes its ₹0 rows while
    STAFF_INCENTIVE_ENABLED is off. The desk popup is what checks the flag
    (bookings serializer + ScanQRView), so it stays silent while it is off.
    """
    p = getattr(booking, 'payment', None)
    return bool(p and p.status == Payment.PAID and p.platform_fee > 0
                and booking.date >= STAFF_INCENTIVE_FROM and not p.refunds.all())


def today_count(hospital_id, day, staff_id=None):
    """Earning bookings credited to one person on `day`, counted LIVE.

    The nightly ledger only writes COMPLETED bookings, so the earnings screens
    read it a day late; this counts started and finished ones as they happen,
    the same set the desk toast shows. `staff_id` None = the main desk.
    """
    return _today_qs(hospital_id, day, staff_id).count()


def _today_qs(hospital_id, day, staff_id):
    from bookings.models import Booking
    return (Booking.objects
            .filter(EARNS_Q, hospital_id=hospital_id, date=day,
                    completed_by_staff_id=staff_id,
                    status__in=(Booking.IN_PROGRESS, Booking.COMPLETED))
            .exclude(payment__refunds__isnull=False))


def saved_rate():
    """What a booking pays: the rate stamped at completion, or for one not
    completed yet (or completed before the stamp existed) the rate now, which
    is what Complete or the nightly run will stamp/use."""
    return Coalesce('incentive_rate', Value(current_rate()),
                    output_field=DecimalField(max_digits=6, decimal_places=2))


def today_amount(hospital_id, day, staff_id=None, *, unledgered=False):
    """(count, amount) of today_count's bookings, each at saved_rate(), so a
    flag flipped mid-day never re-prices visits already completed. With
    `unledgered`, only those the nightly ledger has not written yet."""
    qs = _today_qs(hospital_id, day, staff_id)
    if unledgered:
        qs = qs.filter(staff_incentive__isnull=True)
    agg = qs.aggregate(n=Count('id'), total=Sum(saved_rate()))
    return agg['n'], agg['total'] or Decimal('0')


def staff_today(booking):
    """`{name, count, amount}` for whoever the booking is credited to, today.

    Shown as a toast after a desk pick. None when this booking earns nothing.
    count = today's started/finished earning bookings of that same person (the
    main desk when none is picked); amount is 0 while the flag is off.
    """
    if not booking_earns_incentive(booking):
        return None
    staff = booking.completed_by_staff if booking.completed_by_staff_id else None
    count, amount = today_amount(booking.hospital_id, booking.date, booking.completed_by_staff_id)
    name = staff.name if staff else (booking.hospital.incentive_name or 'Main desk')
    rate = current_rate()
    # Display only (the toast); the ledger never reads this. float keeps 4.75 as 4.75.
    # amount: each visit at its saved rate, not count × today's rate.
    return {'name': name, 'count': count, 'amount': float(amount), 'per_booking': float(rate)}

# Days in each payout cycle a hospital can pick (Hospital.incentive_frequency).
# Reported as `frequency_days`; the payout DATE comes from payout_day().
CYCLE_DAYS = {'WEEKLY': 7, 'FIFTEEN_DAYS': 15, 'MONTHLY': 30}


def earned_incentives():
    """Rows that count as earned.

    `amount > 0` leaves out the ₹0 rows written while the flag was off. A
    booking refunded after it was ledgered is dropped too: no incentive is
    owed on money we gave back.
    """
    return (StaffIncentive.objects
            .filter(amount__gt=0)
            .exclude(booking__payment__refunds__isnull=False))


def unpaid_incentives():
    return earned_incentives().filter(paid_at__isnull=True)


def cycle_days(hospital) -> int:
    return CYCLE_DAYS.get(hospital.incentive_frequency, CYCLE_DAYS['MONTHLY'])


def payout_day(frequency, day):
    """The fixed payout date that covers a booking made on `day` (decided 2026-11-11).

    WEEKLY: every Thursday, for the bookings after the last Thursday up to and
    including this one. FIFTEEN_DAYS: the 15th (for the 1st-14th) and the 1st
    (for the 15th to month end). MONTHLY (and anything unknown): the 5th, for
    the previous calendar month.
    """
    if frequency == 'WEEKLY':
        return day + timedelta(days=(3 - day.weekday()) % 7)        # Thursday = 3
    nxt_month = (day.replace(day=1) + timedelta(days=32)).replace(day=1)
    if frequency == 'FIFTEEN_DAYS':
        return day.replace(day=15) if day.day < 15 else nxt_month
    return nxt_month.replace(day=5)


def next_payout(hospital):
    """`(next_date, due)` for a hospital's payout cycle.

    The payout date that covers its oldest unpaid booking (`payout_day`).
    Nothing unpaid means nothing to schedule: `(None, False)`. `due` only asks
    the admin to look: payment stays manual and nothing is paid on a date.
    """
    oldest = (unpaid_incentives().filter(hospital=hospital)
              .aggregate(m=Min('booking__date'))['m'])
    if oldest is None:
        return None, False
    nxt = payout_day(hospital.incentive_frequency, oldest)
    return nxt, timezone.localdate() >= nxt
