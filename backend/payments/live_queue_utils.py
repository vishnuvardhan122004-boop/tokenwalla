"""
backend/payments/live_queue_utils.py

The one rule for "can this ₹0 token buy the paid live queue right now" (ROADMAP
104). Model-free, so the booking serializer (which tells the web whether to show
the ₹11 card), create-order (refuse before any money moves) and verify (refund
after capture) all read the SAME answer and cannot drift.
"""
from django.conf import settings
from django.utils import timezone

LIVE_QUEUE_ACTIVE = ('CONFIRMED', 'IN_PROGRESS')


class Refusal:
    """A code and plain words. `_refund_unfulfillable_booking` reads exactly these."""
    def __init__(self, reason, message):
        self.reason, self.message = reason, message


def live_queue_problem(booking, user):
    """Why this token cannot buy the live queue right now, as a `Refusal`, or
    None. `booking` may be None."""
    if not settings.LIVE_QUEUE_PAID:
        return Refusal('live_queue_off', 'The paid live queue is not available right now.')
    if booking is None:
        return Refusal('provider_gone', 'We could not find this token.')
    if booking.user_id != user.id or booking.booked_by_shop_id:
        return Refusal('not_yours', 'This token is not on your account.')
    if booking.date != timezone.localdate():
        return Refusal('not_today', "The live queue is only for today's token.")
    if booking.status not in LIVE_QUEUE_ACTIVE:
        return Refusal('not_confirmed', 'This token is no longer waiting in the queue.')
    if booking.queue_access:
        return Refusal('already_unlocked', 'The live queue is already on for this token.')
    return None
