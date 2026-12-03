"""
backend/payments/razorpay_utils.py

Single source of truth for the Razorpay Payment Gateway logic shared between
payments.CreateOrderView and payments.VerifyPaymentView (new bookings and the
reschedule fee). Keeping order creation, payment confirmation and plan
pricing in ONE place means checkout and verify can never silently drift
apart. (Replaces
cashfree_utils.py — we're back on Razorpay for patient checkout; doctor
payouts are handled manually, not via a gateway payout API.)

Same shape as the old cashfree_utils.py so callers barely change:

  * Money moves through this module in RUPEES (Decimal) — only right at the
    Razorpay API boundary do we convert to/from paise, Razorpay's unit.

  * There is no client-returned signature to trust either. Razorpay Checkout
    DOES hand the browser a signature, but we ignore it and instead confirm
    the order server-side (fetch the order + its payments and check for a
    captured payment) — confirm_order_paid() is the money-critical gate,
    exactly like the Cashfree version. This also means the frontend contract
    (send only order_id to /verify/) didn't need to change.

This module imports no app models, so it is safe to import from any app
without risking a circular import.
"""
import hashlib
import hmac
import logging
import os
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

import razorpay

logger = logging.getLogger('tokenwalla')

TWO_PLACES = Decimal('0.01')


def _q2(amount) -> Decimal:
    return Decimal(str(amount)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


# Server is the source of truth for prices — never trust the client for amounts.
# Keyed in RUPEES. 'reschedule' does NOT create a new Booking; it's the only
# fixed-amount plan left now that checkout collects the full bill (consultation
# fee + platform + gateway + GST) and every booking includes queue access. The
# old ₹15 'queue_view' upgrade was retired with that change.
VALID_PLAN_AMOUNTS = {
    Decimal('12.00'): {'fee': 12, 'queue_access': False, 'plan': 'reschedule'},
    # ₹5 was the reschedule fee until 2026-11-10 (ROADMAP 68). It stays ONLY
    # because installed app builds hard-code 5 and an already-paid held ₹5
    # order must still redeem. Remove it once the app release that sends ₹12
    # has rolled out — the ROADMAP 68 checkbox tracks that.
    Decimal('5.00'): {'fee': 5, 'queue_access': False, 'plan': 'reschedule'},
}

_client = None


def _log_failed_response(response, *args, **kwargs):
    """Log status, x-request-id and body of any failed gateway call.

    The SDK raises with only `error.description`, so a bare "Access is
    forbidden" (refunds, 21 Nov 2026) left Razorpay support nothing to look up.
    Logs no headers but the request id, never the auth. Must not raise.
    """
    try:
        if response.status_code >= 400:
            logger.warning(
                'razorpay_http_error %s %s -> %s x-request-id=%s body=%s',
                response.request.method, response.request.path_url,
                response.status_code,
                response.headers.get('x-request-id', '—'),
                (response.text or '')[:300])
    except Exception:
        pass


def get_client():
    """Lazily build and reuse a single Razorpay client across requests.

    Refuses to build a LIVE client while DEBUG is on. Razorpay has no sandbox
    for live credentials, so a local checkout against an `rzp_live_` key
    charges a real card — and local testing is the normal way this repo gets
    exercised. Every real gateway call routes through here, so this one guard
    covers order creation, confirmation and refunds alike. Set
    ALLOW_LIVE_RAZORPAY=1 to override deliberately.
    """
    global _client
    if _client is None:
        if (settings.DEBUG
                and settings.RAZORPAY_KEY_ID.startswith('rzp_live_')
                and os.environ.get('ALLOW_LIVE_RAZORPAY') != '1'):
            raise ImproperlyConfigured(
                'Refusing to use a LIVE Razorpay key with DEBUG=True — a local '
                'checkout would charge a real card. Put the rzp_test_ pair in '
                'backend/.env (then `touch tokenwalla/settings.py`), or set '
                'ALLOW_LIVE_RAZORPAY=1 if you really mean it.'
            )
        _client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        _client.session.hooks['response'].append(_log_failed_response)
    return _client


def checkout_key() -> str:
    """The public key id Razorpay Checkout needs client-side. Safe to expose —
    it's the id half of the key pair, not the secret."""
    return settings.RAZORPAY_KEY_ID


def plan_for_amount(amount_rupees):
    """Resolve a fixed-amount plan (currently only 'reschedule') by rupee
    amount, or None. Tolerant of int/str/Decimal inputs."""
    return VALID_PLAN_AMOUNTS.get(_q2(amount_rupees))


def create_order(*, order_id, amount_rupees, customer, tags=None):
    """Create a Razorpay order for `amount_rupees` (rupees).

    Razorpay assigns its own order id (there's no supply-your-own-id option
    like Cashfree's), so `order_id` is passed through only as the `receipt`
    field for our own traceability. `tags` (plan, doctor_id, doctor_fee, …)
    are stored as order `notes` so verify can rebuild the same context.

    `customer` isn't sent to Razorpay (unlike Cashfree, an order needs no
    customer_details) — it's accepted for interface parity with the caller.

    Returns {'order_id', 'key'}. Raises on any gateway error.
    """
    order = get_client().order.create({
        'amount':   int(_q2(amount_rupees) * 100),   # paise
        'currency': 'INR',
        'receipt':  str(order_id),
        'notes':    {k: str(v) for k, v in (tags or {}).items()},
    })
    return {'order_id': order['id'], 'key': checkout_key()}


class PaymentHeld(Exception):
    """An authorized payment deliberately NOT captured (ROADMAP 101): Razorpay
    returns an uncaptured payment to the patient by itself."""

    def __init__(self, payment_id):
        super().__init__(payment_id)
        self.payment_id = payment_id


def confirm_order_paid(order_id, hold=None):
    """Server-side confirmation of a Razorpay payment — the new 'verify'.

    Fetches the order and, when a payment against it was captured (or was
    authorized and is captured here — see below), that
    payment's id. Returns (paid: bool, payment_ref: str, amount_rupees:
    Decimal, tags: dict). Raises on any gateway/network error — callers must
    wrap in try/except and treat a failure as "could not verify" (502), never
    as success.
    """
    client = get_client()
    order  = client.order.fetch(order_id)

    amount_rupees = _q2(Decimal(order.get('amount') or 0) / 100)
    tags          = dict(order.get('notes') or {})
    # Not a note (a shop order already uses all 15): when the order was made,
    # i.e. when the patient tapped Pay. Verify honours a slot open at that time.
    if order.get('created_at'):
        tags['_created_at'] = order['created_at']

    items = client.order.payments(order_id).get('items') or []
    payment_ref = next((str(p['id']) for p in items if p.get('status') == 'captured'), '')

    # Checkout says "paid" once the bank AUTHORIZES — the patient's money has
    # already left. Capture can follow seconds or minutes later (UPI lag, a
    # late authorization Razorpay won't auto-capture), and a verify landing in
    # that gap used to be refused for good: debited, no token. Capture it
    # ourselves. Only one payment per order is captured; a second authorized
    # one is left for Razorpay to auto-refund.
    if not payment_ref:
        authorized = next((p for p in items if p.get('status') == 'authorized'), None)
        if authorized:
            pid = str(authorized['id'])
            # `hold(tags)` true = this payment must not be taken (a second one
            # for a slot the patient already holds); raise before capturing.
            if hold is not None and hold(tags):
                raise PaymentHeld(pid)
            try:
                client.payment.capture(pid, authorized['amount'], {'currency': 'INR'})
            except Exception:
                # Auto-capture may have won the race. Anything else is a real
                # failure — raise, so verify answers 502 and the client retries.
                if client.payment.fetch(pid).get('status') != 'captured':
                    raise
            logger.info('Captured authorized payment %s on order %s at verify.', pid, order_id)
            payment_ref = pid

    paid = bool(payment_ref)
    return paid, payment_ref, amount_rupees, tags


def _payments_since(since_ts):
    """Every payment attempt since `since_ts` (unix), raw. Read-only. Raises on a gateway error."""
    client, items, skip = get_client(), [], 0
    while True:
        page = client.payment.all({'from': int(since_ts), 'count': 100, 'skip': skip}).get('items') or []
        items += page
        if len(page) < 100 or skip >= 900:   # ponytail: 1000-payment cap, page further if volume grows
            break
        skip += 100
    return items


def checkout_dropoffs(since_ts):
    """(tried, never_paid): how many people, by phone number, tried to pay since
    `since_ts` (unix), and how many of them never got through. Read-only. For
    the Daily Ops warning (ROADMAP 97). Raises on a gateway error."""
    tried, paid = set(), set()
    for p in _payments_since(since_ts):
        who = str(p.get('contact') or '')
        if not who or not p.get('order_id'):
            continue
        tried.add(who)
        if p.get('status') in ('authorized', 'captured', 'refunded'):
            paid.add(who)
    return len(tried), len(tried - paid)


def recent_paid_payments(since_ts):
    """Checkout payments since `since_ts` (unix) that took the patient's money:
    `authorized` or `captured`. Read-only. Amounts in rupees. For the admin
    "paid, no token" list (ROADMAP 76b). Raises on a gateway error."""
    out = []
    for p in _payments_since(since_ts):
        if p.get('status') not in ('authorized', 'captured') or not p.get('order_id'):
            continue
        out.append({
            'payment_id': str(p['id']),
            'order_id':   str(p['order_id']),
            'status':     p['status'],
            'amount':     _q2(Decimal(p.get('amount') or 0) / 100),
            'refunded':   _q2(Decimal(p.get('amount_refunded') or 0) / 100),
            'created_at': int(p.get('created_at') or 0),
            'contact':    str(p.get('contact') or ''),
        })
    return out


def order_notes(order_id):
    """The server-written tags of one order (user_id, doctor_id, …)."""
    return dict(get_client().order.fetch(order_id).get('notes') or {})


def find_existing_refund(payment_id) -> str:
    """Id of any refund Razorpay already holds against this payment, or ''.

    Exists because `refund_payment` raising does NOT mean the refund failed to
    happen — a gateway timeout can leave Razorpay having processed it while our
    caller sees an exception and rolls back the Refund row. The patient then
    retries, our idempotency check finds no row, and a SECOND refund goes out.

    Asking the gateway what it already holds turns that retry into a
    reconciliation. One booking is only ever refunded once here (see
    process_cancellation_refund's one-row-per-payment rule), so ANY refund found
    against this payment is ours and must be adopted rather than duplicated.

    Failing soft on purpose: if this lookup itself errors we return '' and the
    caller proceeds to refund. Refusing to refund because a diagnostic call
    failed would strand a patient's money over a transient network fault, which
    is the worse of the two errors.
    """
    try:
        resp = get_client().payment.fetch_multiple_refund(payment_id) or {}
        for item in (resp.get('items') or []):
            rid = str(item.get('id', '') or '')
            if rid:
                return rid
    except Exception:
        logger.warning('Could not list existing refunds for payment %s; '
                       'proceeding as if none exist.', payment_id)
    return ''


def refund_payment(payment_id, amount_rupees, refund_id, note=None):
    """Issue a (partial or full) refund on a captured Razorpay payment.

    `payment_id` is the captured Razorpay payment id (NOT the order id —
    Razorpay refunds are per-payment). `refund_id` is only used for logging;
    our own DB-level lock (payments.refunds.process_cancellation_refund)
    is what stops a double refund, not a gateway idempotency key. Returns a
    normalised {'id': <razorpay_refund_id>}. Raises on any gateway/network
    error — the caller decides whether to proceed.
    """
    resp = get_client().payment.refund(payment_id, {
        'amount': int(_q2(amount_rupees) * 100),   # paise
        'notes':  {'reason': note or 'TokenWalla refund', 'refund_id': str(refund_id)},
    })
    return {'id': str(resp.get('id', '') or '')}


def webhook_signature_ok(body: bytes, signature: str) -> bool:
    """Razorpay signs each webhook body with HMAC-SHA256 of the webhook secret
    (the X-Razorpay-Signature header). False when either is missing."""
    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
