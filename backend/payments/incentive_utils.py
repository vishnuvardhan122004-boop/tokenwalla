"""
backend/payments/incentive_utils.py

What counts as money earned or still owed under the staff incentive
(ROADMAP 60). One definition for the hospital's totals and the admin's pending
list, so the two can never disagree about what is owed.
"""
from datetime import timedelta

from django.db.models import Max, Min
from django.utils import timezone

from payments.models import StaffIncentive

# Days in each payout cycle a hospital can pick (Hospital.incentive_frequency).
# MONTHLY is 30 days: a fixed length keeps "next payout" a plain date sum.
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


def next_payout(hospital):
    """`(next_date, due)` for a hospital's payout cycle.

    The cycle runs from the last payment, or, before any, from the oldest unpaid
    row. Nothing unpaid means nothing to schedule: `(None, False)`. `due` only
    asks the admin to look: payment stays manual and nothing is paid on a date.
    """
    unpaid = unpaid_incentives().filter(hospital=hospital)
    last_paid = (StaffIncentive.objects.filter(hospital=hospital, paid_at__isnull=False)
                 .aggregate(m=Max('paid_at'))['m'])
    anchor = last_paid or unpaid.aggregate(m=Min('created_at'))['m']
    if not unpaid.exists() or anchor is None:
        return None, False
    nxt = timezone.localtime(anchor).date() + timedelta(days=cycle_days(hospital))
    return nxt, timezone.localdate() >= nxt
