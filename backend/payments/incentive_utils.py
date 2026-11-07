"""
backend/payments/incentive_utils.py

What counts as money earned or still owed under the staff incentive
(ROADMAP 60). One definition for the hospital's totals and the admin's pending
list, so the two can never disagree about what is owed.
"""
from payments.models import StaffIncentive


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
