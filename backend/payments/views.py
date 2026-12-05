"""
backend/payments/views.py

The accept-payment API (Razorpay), the admin reports/receipt endpoints, and the
manual doctor-payout endpoints.

Two things shape every handler here:

  * The client is NEVER trusted for an amount or for who was paid for. Prices
    come from payments/fees.py, and /verify/ re-derives the split and binds the
    booking to the server-written order tags (see VerifyPaymentView).

  * Reschedule fees live in their own ReschedulePayment model — Payment has a
    OneToOneField to Booking, so it can't hold a second payment for the same
    booking. Both plans are idempotency-checked before any handler runs.
"""

import uuid
import logging
import threading

from datetime import datetime, timedelta, timezone as dt_timezone
from notifications.whatsapp import (
    send_booking_confirmation, send_hospital_new_booking, send_doctor_new_booking,
    send_appointment_prep,
)
from notifications.push import push_booking_confirmed, push_new_booking_to_hospital
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache
from django.db import transaction, IntegrityError, connection
from django.db.models import Count
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from bookings.models import Booking
from users.sessions import booked_via
from bookings.serializers import BookingSerializer, build_queue_map
# One definition of "can this slot take another booking", shared with the
# read-only availability endpoint. See CAPACITY.md §1 for why this has to be
# enforced here and not just in the UI.
from bookings.capacity import (
    SlotUnavailable, check_slot_available, check_slot_available_locked,
    check_scan_slot_available_locked, provider_filter,
)
from tokenwalla.permissions import IsAdmin
from tokenwalla.utils import is_valid_mobile
from hospitals.desk_staff import normalize_mobile
# Shared, single-source-of-truth Razorpay PG helpers (see payments/razorpay_utils.py).
from payments.razorpay_utils import (
    create_order, confirm_order_paid, plan_for_amount, VALID_PLAN_AMOUNTS,
    refund_payment, find_existing_refund, PaymentHeld,
)
# Server-side fee math — the client is never trusted for booking amounts.
from payments.fees import (
    compute_fee_breakdown,
    SAC_CODE, GST_RATE, PASS_PRICE, PASS_PRICE_WAS, PASS_BOOKINGS, PASS_DAYS,
    PASS_BUY, PASS_REDEEM, FULL, LIVE_QUEUE_PRICE, compute_live_queue_split,
)
from payments.pass_utils import PassUnavailable, active_pass, serialize_pass
from payments.live_queue_utils import Refusal as _Refusal, live_queue_problem as _live_queue_problem
from influencers.models import Influencer
from influencers.utils import promo_problem
from payments.models import MAX_PAID_RESCHEDULES, paid_reschedules_used

logger = logging.getLogger('tokenwalla')

# How long two identical pass redemptions are treated as one double-tap rather
# than two deliberate bookings. Wide enough to cover a slow double-click or a
# client retry, far too narrow to catch someone choosing a second family member.
PASS_REDEEM_DEDUPE_SECONDS = 15

# Who may start a booking. An allow-list, so an unknown role fails closed.
BOOKING_ROLES = ('patient', 'admin')


def _refuse_non_booking_role(request):
    """403 a hospital (or any non-patient) account before money can move.

    Every app build before 1.5.2 shows a hospital login the patient booking
    screens, and a direct API call never needed them — the UI was the only
    gate. Checked on the two doors a booking starts through: create-order (all
    paid checkouts, including the paid reschedule and the pass) and pass/redeem
    (the ₹0 one). NOT on /verify/: with create-order closed no new hospital
    order can exist, and refusing an already-captured one would strand the
    money — legacy orders reconcile as before. `message` is what both clients
    render; `code` is for a client that wants to branch on it.
    """
    if getattr(request.user, 'role', None) in BOOKING_ROLES:
        return None
    logger.warning('Booking refused for user %s with role %r.',
                   request.user.id, getattr(request.user, 'role', None))
    return Response(
        {'success': False, 'code': 'role_cannot_book',
         'message': 'This account cannot book appointments. Please log in '
                    'with a patient account to book.'},
        status=403)


def _shop_patient_problem(mobile):
    """Why a shop can't book for this mobile, or None. The customer's account is
    found by mobile or created (as the walk-in does), so a number that already
    belongs to a hospital, admin or shop — or a blocked patient — is refused."""
    from users.models import User
    user = User.objects.filter(mobile=mobile).first()
    if user is not None and user.role != 'patient':
        return 'This number belongs to a hospital, shop or admin account.'
    if user is not None and user.status != 'active':
        return "This customer's account is blocked."
    return None


def _shop_patient_user(name, mobile, consent):
    """Find or create the customer's patient account, exactly as WalkInBookingView
    does (password-less; consent becomes whatsapp_opt_in only for a NEW account —
    an existing one keeps its own setting). Raises SlotUnavailable so a mobile that
    went bad after payment takes the refund path, never a stranded capture."""
    from users.models import User
    problem = _shop_patient_problem(mobile)
    if problem:
        raise SlotUnavailable(problem, reason='patient_account')
    user = User.objects.filter(mobile=mobile).first()
    if user is None:
        try:
            with transaction.atomic():   # savepoint: a lost signup race isn't fatal
                user = User(username=mobile, mobile=mobile, first_name=name,
                            whatsapp_opt_in=consent)
                user.set_unusable_password()
                user.save()
        except IntegrityError:
            user = User.objects.get(mobile=mobile)
            if user.role != 'patient':
                raise SlotUnavailable(_shop_patient_problem(mobile) or 'Account unavailable.',
                                      reason='patient_account')
    return user


def _order_opened_at(tags):
    """When the Razorpay order was made (the patient tapped Pay), or None."""
    try:
        return datetime.fromtimestamp(int(tags['_created_at']), tz=dt_timezone.utc)
    except (KeyError, TypeError, ValueError):
        return None


def _already_holds_slot(user, provider, date_val, slot_val, for_name):
    """ROADMAP 101: a second token for the same person in a slot they already
    hold is a double payment (UPI looked failed, Pay tapped again), refused
    before any money moves. `for_name` blank = the patient themself."""
    if not Booking.objects.filter(
            user=user, date=date_val, slot=slot_val,
            status__in=(Booking.CONFIRMED, Booking.IN_PROGRESS, Booking.ON_HOLD),
            booked_for_name__iexact=for_name, **provider_filter(provider)).exists():
        return None
    who = f'{for_name} already has' if for_name else 'You already have'
    return f'{who} a token for this slot. Check My Bookings.'


def _closed_for_booking(provider, date_val, *, is_scan):
    """Why a NEW booking can't be made with this provider right now, or None.

    ROADMAP 64c. Neither money path looked at these, so a patient could pay for:
      * a provider at a facility that isn't 'active' (pending, rejected) —
        listings already hide those (ROADMAP 21), but checkout didn't check;
      * a doctor marked unavailable, for TODAY. The switch is labelled
        "Available today" and only alerts and frees today's bookings when it is
        turned off, so a booking for today made after it got neither. Future
        dates stay bookable (decided by Vishnu 2026-11-07): a hospital closes a
        future day with the per-day On leave button;
      * a scan marked unavailable (create-order already refused that; verify
        did not, so one switched off mid-checkout was still booked).
    New bookings only — never the paid or free reschedule of an existing one.
    """
    if is_scan:
        if provider.center.status != 'active' or not provider.available:
            return 'This test is not available right now.'
        return None
    if provider.hospital.status != 'active':
        return 'This doctor is not available right now.'
    if not provider.available and str(date_val) == str(timezone.localdate()):
        return f'{provider.name} is not available today. Please pick another date.'
    return None


_RESCHEDULE_CAP_MESSAGE = (
    f'You have already used all {MAX_PAID_RESCHEDULES} paid reschedules '
    f'allowed for this booking.')

# A retried /verify/ that finds the payment already refunded has no live
# SlotUnavailable to quote, only the reason code stored on the claim.
_REPLAY_MESSAGE = 'This appointment could not be booked.'


def _refund_status(reason_code):
    # An unknown slot already returned 400 before the refund path existed (it
    # just kept the money, which was the bug). Keep that status so installed
    # mobile clients see exactly what they saw before — only the refund is new.
    # The same goes for a provider deleted mid-checkout, which was a 404. The
    # genuinely new conditions, full and too-soon, get 409.
    # A reschedule of a booking no longer Confirmed was a 400 too (ROADMAP 99).
    return {'invalid_slot': 400, 'provider_gone': 404, 'not_confirmed': 400}.get(reason_code, 409)


def _refunded_text(message, amount):
    return (f'{message} Your payment of ₹{amount} has been refunded '
            f'in full — it should reach your account in 5–7 working days. '
            f'You have not lost anything; you can book again whenever you like.')


def _refunded_response(message, amount, status_code):
    return Response({
        'success': False,
        'refunded': True,
        'message': _refunded_text(message, amount),
    }, status=status_code)


def _notify_payment_refunded(user_id, text):
    """Tell a patient their payment was refunded when no screen will.

    The webhook (or the admin button) can refund while the patient has closed
    the app, so the plain-English reply to /verify/ reaches nobody. Push now;
    WhatsApp too once its template is approved (WHATSAPP_TEMPLATE_PAYMENT_REFUND
    blank = push only). Background thread, best effort: the refund is already
    done, so a failure here is logged and never changes the outcome.
    """
    def _run():
        try:
            from django.contrib.auth import get_user_model
            from notifications.push import push_to_user
            from notifications.whatsapp import send_payment_refunded
            user = get_user_model().objects.filter(pk=user_id).first()
            if user is None:
                return
            try:
                push_to_user(user, title='Payment refunded', body=text,
                             data={'screen': 'my-bookings', 'type': 'payment_refunded',
                                   'audience': 'patient'}, role='patient')
            except Exception as exc:
                logger.warning('Refund push failed for user %s: %s', user_id, exc)
            try:
                send_payment_refunded(user, text)
            except Exception as exc:
                logger.warning('Refund WhatsApp failed for user %s: %s', user_id, exc)
        except Exception as exc:
            logger.warning('Refund notice failed for user %s: %s', user_id, exc)

    threading.Thread(target=_run, daemon=True).start()


def _refund_unfulfillable_booking(*, payment_id, order_id, amount_inr, breakdown, reason, user_id,
                                  tell_patient=False, note=None):
    """Refund a captured payment for a booking we could not create.

    Reached only when the slot filled between checkout opening and the payment
    being captured. Nothing was written — the transaction rolled back — so the
    patient has paid for an appointment that does not exist.

    The refund is the FULL amount captured, deliberately. Everywhere else the
    gateway fee and GST are not returned, because Razorpay does not give them
    back to us on a refund — but that rule exists for a patient who chose to
    cancel. Here the patient did nothing wrong and receives no service at all,
    so TokenWalla absorbs that loss rather than passing it on. The amounts are
    small and the alternative is charging someone for our own defect.

    ONE OUTCOME PER PAYMENT (ROADMAP 64a). This used to refund without asking
    whether the payment had a booking, so two /verify/ calls for one order —
    one with a slot that fails, one with a slot that works — could leave it
    booked AND fully refunded, with the doctor still ledgered for the visit.
    It now claims the payment first (PaymentClaim, unique payment_id) and makes
    the Razorpay call holding that row, the way process_cancellation_refund
    holds the Payment row:
      * a BOOKING claim already there → the other request booked it; serve that
        booking and refund nothing;
      * a REFUND claim with a refund id → already refunded; say so again,
        without a second gateway call;
      * a REFUND claim without one → an earlier attempt failed; ask the gateway
        what it already holds (a timeout can hide a refund that went through),
        and refund only if it holds nothing.
    The claim row is also the database record of the refund; the
    `oversold_refund` log lines stay for grepping.

    `tell_patient` is for a refund made when the patient's phone is NOT the one
    asking (the Razorpay webhook, the admin Book button): the answer below
    goes to nobody, so the same words are pushed / WhatsApped to them instead.
    """
    from payments.models import PaymentClaim

    amount = breakdown['final_amount'] if breakdown else amount_inr
    status_code = _refund_status(reason.reason)

    with transaction.atomic():
        retry = False
        try:
            with transaction.atomic():
                claim = PaymentClaim.objects.create(
                    payment_id=payment_id, order_id=order_id or '',
                    kind=PaymentClaim.REFUND, user_id=user_id,
                    amount=amount, reason=reason.reason,
                )
        except IntegrityError:
            claim = PaymentClaim.objects.select_for_update().get(payment_id=payment_id)
            if claim.kind == PaymentClaim.BOOKING:
                existing = (Booking.objects.select_related('doctor', 'hospital')
                            .filter(payment_id=payment_id).first())
                if existing:
                    logger.warning('oversold_refund SKIPPED payment_id=%s: it already '
                                   'has booking %s.', payment_id, existing.id)
                    return _idempotent_booking_response(existing)
                # A BOOKING claim commits only with its Booking, so this should
                # not happen. Refunding on top of a claimed booking is the bug
                # this guards against, so refuse and leave it to a human.
                logger.error('oversold_refund REFUSED payment_id=%s: a BOOKING claim '
                             'exists with no booking — CHECK BY HAND.', payment_id)
                return Response({'success': False,
                                 'message': 'Booking conflict. Please contact support.'},
                                status=409)
            if claim.razorpay_refund_id:
                return _refunded_response(reason.message, claim.amount,
                                          _refund_status(claim.reason))
            retry = True
            amount = claim.amount

        try:
            # Only a retry can have a refund in flight from an earlier attempt;
            # a first attempt just created the claim, so the gateway holds none.
            refund_id = find_existing_refund(payment_id) if retry else ''
            if refund_id:
                logger.warning('oversold_refund ADOPTED payment_id=%s refund_id=%s — an '
                               'earlier attempt reached the gateway.', payment_id, refund_id)
            else:
                result = refund_payment(
                    payment_id, amount, payment_id,
                    note=note or f'TokenWalla: slot unavailable ({reason.reason})',
                )
                refund_id = (result or {}).get('id', '') or ''
        except Exception as exc:
            # The gateway call failed. The money is still ours and the patient
            # has nothing. This must be loud: it needs a human to refund by
            # hand, or the patient's next retry of /verify/ to try again. The
            # claim is kept, without a refund id, so that retry refunds.
            logger.error(
                'oversold_refund FAILED payment_id=%s amount=%s user=%s reason=%s err=%s '
                '— REFUND THIS BY HAND IN THE RAZORPAY DASHBOARD',
                payment_id, amount, user_id, reason.reason, exc,
            )
            failed_msg = (
                f'{reason.message} Your payment could not be reversed '
                f'automatically — our team has been alerted and will refund you '
                f'within 24 hours.'
            )
            # Razorpay retries the webhook, and each retry lands here again while
            # the gateway stays down: say it once a day per payment, not on every
            # retry. cache.add is "only if absent"; if the cache is lost the worst
            # case is one repeat message, never a missed one.
            if tell_patient and cache.add(f'refund-failed-notice:{payment_id}', 1, 86400):
                _notify_payment_refunded(user_id, failed_msg)
            return Response({
                'success': False,
                'refunded': False,
                'message': failed_msg,
            }, status=status_code)

        claim.razorpay_refund_id = refund_id
        claim.save(update_fields=['razorpay_refund_id'])

    logger.error(
        'oversold_refund OK payment_id=%s amount=%s user=%s reason=%s refund_id=%s',
        payment_id, amount, user_id, reason.reason, refund_id,
    )
    if tell_patient:
        _notify_payment_refunded(user_id, _refunded_text(reason.message, amount))
    return _refunded_response(reason.message, amount, status_code)


def _serialize_breakdown(b):
    """Render a fee breakdown (Decimals) as JSON-safe strings for the receipt."""
    return {
        'doctor_fee':    str(b['doctor_fee']),
        # Already inside doctor_fee (it is owed to the provider); shown apart
        # so a receipt can print consultation = doctor_fee − priority_fee.
        'priority_fee':  str(b.get('priority_fee', '0')),
        'offline_doctor_fee': str(b.get('offline_doctor_fee', '0')),
        'collection_mode':    b.get('collection_mode', 'FULL'),
        'platform_fee':  str(b['platform_fee']),
        'gateway_fee':   str(b['gateway_fee']),
        'taxable_value': str(b['taxable_value']),
        'gst_amount':    str(b['gst_amount']),
        'final_amount':  str(b['final_amount']),
        'gst_rate':      str(b['gst_rate']),
        'sac_code':      b['sac_code'],
        'pass_action':   b.get('pass_action', ''),
        # ROADMAP 72, additive: ₹ taken off the platform fee for an approved
        # shop, and the whole saving (that plus its GST), server-computed.
        'shop_discount': str(b.get('shop_discount', '0')),
        'shop_saving':   str(b.get('shop_saving', '0')),
        # ROADMAP 81, additive: the promo-code discount and the whole saving.
        'influencer_discount': str(b.get('influencer_discount', '0')),
        'influencer_saving':   str(b.get('influencer_saving', '0')),
    }


def _idempotent_booking_response(existing):
    """Idempotent success payload for a new-booking verify that has already been
    processed for this payment_id. Used both by the up-front duplicate check and
    the race-loser path (two concurrent /verify/ calls, one wins the unique
    payment_id constraint) so both return an identical shape to the client."""
    return Response({
        'success':      True,
        'token':        existing.token,
        'queue_access': existing.queue_access,
        'booking': {
            'id':           existing.id,
            'token':        existing.token,
            'doctorName':   existing.provider_name,
            'instructions': existing.instructions,
            'hospital':     existing.hospital.name,
            'date':         str(existing.date),
            'slot':         existing.slot,
            'paymentId':    existing.payment_id,
            'amount':       existing.amount,
            'queue_access': existing.queue_access,
        },
        # Additive (ROADMAP 76e): with the webhook this reply is now common,
        # and the web token page reads the pass's visits left off it.
        'pass': serialize_pass(existing.appointment_pass),
    })


def _already_rescheduled(payment_id, plan_info):
    """Idempotent reply for a reschedule fee already used: the booking's state now."""
    from payments.models import ReschedulePayment
    booking = ReschedulePayment.objects.select_related('booking__hospital').get(
        payment_id=payment_id).booking
    return Response({
        'success': True,
        'message': 'Already rescheduled.',
        'booking': {
            'id':           booking.id,
            'token':        booking.token,
            'doctorName':   booking.provider_name,
            'instructions': booking.instructions,
            'hospital':     booking.hospital.name,
            'date':         str(booking.date),
            'slot':         booking.slot,
            'paymentId':    payment_id,
            'amount':       plan_info['fee'],
            'queue_access': booking.queue_access,
        },
    })


def _booked_for(booking_data):
    """"Book for someone else" from the client's verify body: (name, mobile).
    Blank name ⇒ self. The mobile is cleaned to 10 digits so My Bookings can
    find it on that number's account; anything that still isn't a mobile is
    kept as typed, and a mobile with no name is dropped."""
    name   = str(booking_data.get('bookedForName', '')   or '').strip()[:100]
    mobile = str(booking_data.get('bookedForMobile', '') or '').strip()[:15]
    if is_valid_mobile(normalize_mobile(mobile)):
        mobile = normalize_mobile(mobile)
    return (name, mobile) if name else ('', '')


def _fill_in_from_client(existing, request, booking_data):
    """The Razorpay webhook, or the admin Book button, can make the token from
    the order notes before the patient's own verify arrives (ROADMAP 76e).
    Those leave `booked_via` blank. When the patient's verify lands, add what
    only it knows: which client it came from, and "book for someone else".
    One UPDATE, only while booked_via is still blank, so it happens once."""
    if existing.booked_via:
        return
    updates = {'booked_via': booked_via(request)}
    name, mobile = _booked_for(booking_data)
    if name and not existing.booked_by_shop_id and not existing.booked_for_name:
        updates.update(booked_for_name=name, booked_for_mobile=mobile)
    Booking.objects.filter(pk=existing.pk, booked_via='').update(**updates)
    for field, value in updates.items():
        setattr(existing, field, value)


def _generate_token() -> str:
    """Generate a unique booking token with retry on collision."""
    for _ in range(5):
        ts    = datetime.now().strftime('%H%M%S')
        uid   = str(uuid.uuid4())[:6].upper()
        token = f'TW-{ts}-{uid}'
        if not Booking.objects.filter(token=token).exists():
            return token
    raise RuntimeError('Could not generate a unique token after 5 attempts.')


def _dispatch_booking_notifications(booking):
    """Fire WhatsApp + hospital-push alerts on a background thread.

    These are external HTTP calls (up to 10s each). Running them synchronously
    inside the verify request made the whole response take ~20s+, so the mobile
    client (25s axios timeout) — or Railway's proxy — dropped the connection and
    the patient saw "Network Error" AFTER a successful payment. Worse, when they
    lived inside transaction.atomic() a hang could roll the booking back even
    though money was taken.

    The booking is already committed by the time this runs, so both alerts are
    best-effort: any failure is logged and never surfaces to the user.
    """
    def _run():
        try:
            try:
                send_booking_confirmation(booking)
            except Exception as exc:
                logger.warning('WhatsApp confirmation send failed for booking %s: %s', booking.id, exc)
            try:
                push_booking_confirmed(booking)
            except Exception as exc:
                logger.warning('Push confirmation failed for booking %s: %s', booking.id, exc)
            try:
                send_hospital_new_booking(booking)
            except Exception as exc:
                logger.warning('WhatsApp hospital new-booking alert failed for booking %s: %s', booking.id, exc)
            try:
                # No-ops unless the hospital put a number in
                # Doctor.whatsapp_number. Rides this existing thread rather than
                # starting a seventh one, so the test patch table in CLAUDE.md is
                # unchanged — _dispatch_booking_notifications already covers it.
                send_doctor_new_booking(booking)
            except Exception as exc:
                logger.warning('WhatsApp doctor new-booking alert failed for booking %s: %s', booking.id, exc)
            try:
                push_new_booking_to_hospital(booking)
            except Exception as exc:
                logger.warning('Push new-booking alert failed for booking %s: %s', booking.id, exc)
            try:
                # Fasting, metal, clothing — whatever the centre wrote against
                # this test. No-ops for a consultation and for a scan with no
                # prep on file. Sent now rather than with the 2h reminder: an
                # 8-hour fast cannot be started two hours out.
                send_appointment_prep(booking)
            except Exception as exc:
                logger.warning('WhatsApp prep instructions failed for booking %s: %s', booking.id, exc)
        finally:
            # Threads get their own DB connection; close it so we don't leak.
            connection.close()

    threading.Thread(
        target=_run,
        name=f'booking-notify-{booking.id}',
        daemon=True,
    ).start()


def _notify_doctor_payout_async(batch):
    """Tell the doctor their payout was sent — background thread, same contract
    as _notify_booking_async: the PayoutBatch is already committed, so a failed
    or slow WhatsApp call is logged and never surfaces to the admin.
    """
    from notifications.push import push_payout_to_hospital
    from notifications.whatsapp import send_doctor_payout_paid, send_centre_payout_paid

    def _run():
        try:
            # Hospital first: it's a push (fast, no external approval), and for a
            # salaried doctor the money lands in the hospital's account anyway.
            push_payout_to_hospital(batch)
        except Exception as exc:
            logger.warning('Hospital payout push failed for batch %s: %s', batch.id, exc)
        try:
            # Exactly one of these two does anything — each returns early on the
            # payee it is not for. A centre used to get the push and nothing
            # else, because the doctor body names a doctor and their hospital.
            send_doctor_payout_paid(batch)
        except Exception as exc:
            logger.warning('Doctor payout WhatsApp failed for batch %s: %s', batch.id, exc)
        try:
            send_centre_payout_paid(batch)
        except Exception as exc:
            logger.warning('Centre payout WhatsApp failed for batch %s: %s', batch.id, exc)
        finally:
            connection.close()

    threading.Thread(
        target=_run,
        name=f'payout-notify-{batch.id}',
        daemon=True,
    ).start()


# ─────────────────────────────────────────────────────────────────────────────
# CreateOrderView  — full-fee booking orders + the paid reschedule fee
# ─────────────────────────────────────────────────────────────────────────────

class CreateOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def _customer(self, request):
        """Razorpay customer_details for the logged-in user."""
        return {
            'id':    request.user.id,
            'phone': getattr(request.user, 'mobile', '') or '',
            'name':  request.user.first_name or request.user.username,
        }

    def post(self, request):
        # A stationery shop has its own narrow door (new doctor booking only);
        # BOOKING_ROLES is deliberately NOT widened for it.
        if getattr(request.user, 'role', None) == 'shop':
            return self._create_shop_order(request)

        refused = _refuse_non_booking_role(request)
        if refused:
            return refused

        # ── New-booking checkout: the FULL patient bill is computed server-side
        #    from the doctor's consultation fee. The client sends only doctorId
        #    and is never trusted for the amount. ───────────────────────────────
        doctor_id = request.data.get('doctorId') or request.data.get('doctor_id')
        if doctor_id:
            return self._create_booking_order(request, doctor_id)

        # Scan checkout. A separate branch, not a widened one: the doctor path
        # is live and carrying real money, and every installed app build sends
        # doctorId. Nothing above this line changes shape.
        scan_id = request.data.get('scanId') or request.data.get('scan_id')
        if scan_id:
            return self._create_scan_order(request, scan_id)

        # ── Fixed-amount plan (the paid reschedule fee) ─────────────────────────
        #    The client sends `amount` in RUPEES now (Razorpay's unit), not paise.
        plan_info = plan_for_amount(request.data.get('amount', 0))
        if plan_info is None:
            allowed = [str(a) for a in VALID_PLAN_AMOUNTS]
            return Response(
                {'message': f'Invalid amount. Allowed values (₹): {allowed}'},
                status=400,
            )

        # Reject a full or expired slot BEFORE the fee is taken.
        #
        # This branch never checked capacity, so the fee was captured and the
        # slot validated afterwards. That is not a rare race — it is EVERY
        # reschedule into a full slot. Adding the locked backstop in verify
        # (see _handle_reschedule) closed the overselling but turned the common
        # case into "charged ₹5, then refused", which is worse for the patient.
        #
        # `booking_id`/`date`/`slot` are OPTIONAL, exactly as they are in
        # _create_booking_order: the mobile app ships on its own release cycle
        # and sends none of them, so an older client is unaffected and simply
        # falls through to the verify-side backstop. A client that DOES send
        # them turns nearly every collision into a clean rejection with no
        # money involved.
        resched_id = request.data.get('booking_id') or request.data.get('bookingId')
        # At most MAX_PAID_RESCHEDULES paid moves per booking (ROADMAP 68), checked
        # before any money is taken. An older app that sends no booking_id skips
        # this; _handle_reschedule re-checks under a lock and refunds.
        if plan_info['plan'] == 'reschedule' and resched_id:
            try:
                used = paid_reschedules_used(int(resched_id), user=request.user)
            except (ValueError, TypeError):
                used = 0
            if used >= MAX_PAID_RESCHEDULES:
                return Response({'message': _RESCHEDULE_CAP_MESSAGE}, status=400)
        date_val   = str(request.data.get('date', '') or '').strip()
        slot_val   = str(request.data.get('slot', '') or '').strip()
        if plan_info['plan'] == 'reschedule' and resched_id and date_val and slot_val:
            try:
                target = (Booking.objects
                          .select_related('doctor', 'scan')
                          .get(pk=int(resched_id), user=request.user))
            except (Booking.DoesNotExist, ValueError, TypeError):
                return Response({'message': 'Booking not found.'}, status=404)
            # Mirror EVERY precondition _handle_reschedule enforces, not just
            # the slot. Checking capacity but not status let a patient pay ₹5 to
            # reschedule a CANCELLED or COMPLETED booking and be refused after
            # capture — the exact charge-then-refuse shape this pre-check exists
            # to prevent, reintroduced through the door left open.
            if target.status != 'CONFIRMED':
                return Response(
                    {'message': f'Cannot reschedule a booking with status '
                                f'"{target.status}". Only confirmed bookings can '
                                f'be rescheduled.'},
                    status=400)
            provider = target.provider
            if provider is None:
                return Response({'message': 'This booking cannot be rescheduled.'},
                                status=400)
            try:
                # exclude_pk: re-picking the booking's own slot is a no-op, not
                # a collision with itself.
                check_slot_available(provider, date_val, slot_val,
                                     exclude_pk=target.pk,
                                     priority=target.is_priority, moving=True)
            except SlotUnavailable as exc:
                return Response({'message': exc.message}, status=409)

        order_id = f'tw_{uuid.uuid4().hex}'
        try:
            order = create_order(
                order_id=order_id,
                amount_rupees=plan_info['fee'],
                customer=self._customer(request),
                tags={'user_id': str(request.user.id), 'plan': plan_info['plan'],
                      # What to move where, so Razorpay's webhook can finish a
                      # reschedule whose verify never arrives (ROADMAP 76g). The
                      # website and the app both send these; an old client may not.
                      **({'booking_id': str(resched_id), 'date': date_val, 'slot': slot_val}
                         if plan_info['plan'] == 'reschedule' and resched_id and date_val and slot_val
                         else {})},
            )
        except Exception as exc:
            logger.error('Razorpay order creation failed: %s', exc)
            return Response({'message': 'Payment gateway error. Try again.'}, status=502)

        return Response({
            'order_id':  order['order_id'],
            'key':       order['key'],
            'amount':    str(plan_info['fee']),
            'currency':  'INR',
        })

    def _create_shop_order(self, request):
        """ROADMAP 72: an approved shop pays for a walk-in customer's token.

        Doctor bookings only — the pass, scans, priority, reschedules and the
        fixed-amount plans are refused here before anything is priced. The
        customer's details are bound into the order tags and re-read at verify.
        """
        import re
        from shops.models import ShopProfile
        from shops.views import discount_applies
        d = request.data
        doctor_id = d.get('doctorId') or d.get('doctor_id')
        if (not doctor_id or any(d.get(k) for k in (
                'scanId', 'scan_id', 'priority', 'buyPass', 'buy_pass', 'redeemPass',
                'redeem_pass', 'booking_id', 'bookingId', 'amount'))):
            return Response({'code': 'shop_booking_only',
                             'message': 'Shops can only book a doctor token.'}, status=400)
        profile = ShopProfile.objects.filter(user=request.user).first()
        if profile is None or profile.status != ShopProfile.ACTIVE:
            return Response({'code': 'shop_not_active',
                             'message': 'Your shop has not been approved yet.'}, status=403)
        name   = ' '.join(str(d.get('patient_name', '')).split())[:100]
        mobile = str(d.get('patient_mobile', '')).strip()
        if len(name) < 2:
            return Response({'message': "Enter the customer's name."}, status=400)
        if not re.match(r'^[6-9]\d{9}$', mobile):
            return Response({'message': 'Enter a valid 10-digit mobile number.'}, status=400)
        if not (str(d.get('date', '') or '').strip() and str(d.get('slot', '') or '').strip()):
            return Response({'message': 'Pick a date and slot.'}, status=400)
        problem = _shop_patient_problem(mobile)
        if problem:
            return Response({'message': problem}, status=400)
        # ROADMAP 72b: who gets WhatsApp. Missing = the v1 behaviour (customer).
        wa_to = d.get('whatsapp_to') or 'customer'
        consent = d.get('whatsapp_consent') is True
        if wa_to not in ('customer', 'shop', 'both'):
            return Response({'message': 'Pick who gets the WhatsApp updates.'}, status=400)
        if wa_to != 'shop' and not consent:
            return Response({'message': 'Tick the box if the customer agreed to WhatsApp '
                                        'updates, or pick Shop only.'}, status=400)
        return self._create_booking_order(
            request, doctor_id, shop=discount_applies(profile),
            patient={'name': name, 'mobile': mobile, 'wa_to': wa_to,
                     'consent': consent and wa_to != 'shop'})

    def _create_scan_order(self, request, scan_id):
        """Create a Razorpay order for a scan booking.

        Deliberately mirrors _create_booking_order — same slot pre-check, same
        fee engine, same tag-binding discipline — because the two must not be
        able to drift.

        BOTH collection modes are live, and a centre chooses per scan exactly
        as a doctor chooses per doctor. `fees.py` therefore treats a scan price
        the same way it treats a consultation fee: the provider's fee is
        GST-exempt and GST applies only to (platform + gateway). That is a
        deliberate decision to price a diagnostic service identically to a
        consultation — confirm it with the CA, because if a scan price is
        taxable the correction is in fees.py and applies to every FULL scan
        sold from here on.

        FULL means we hold the centre's money until payout, so the centre must
        have payout details on file — see payout_utils.ledger_owner.
        """
        from scans.models import Scan
        from hospitals.models import Hospital

        try:
            scan = Scan.objects.select_related('center').get(pk=scan_id)
        except (Scan.DoesNotExist, ValueError, TypeError):
            return Response({'message': 'Scan not found.'}, status=404)

        if not scan.center.sells_scans:
            # The whole flow assumes the owner is a centre. Refuse rather than
            # take money against a row that cannot be served.
            return Response({'message': 'This scan is not bookable.'}, status=400)

        # A centre that isn't active (pending, rejected) is hidden from every
        # listing; refuse here too rather than take money for it (ROADMAP 64c).
        if scan.center.status != 'active':
            return Response({'message': 'Scan not found.'}, status=404)

        if not scan.available:
            return Response({'message': 'This scan is not available right now.'}, status=409)

        date_val = str(request.data.get('date', '') or '').strip()
        slot_val = str(request.data.get('slot', '') or '').strip()
        if date_val and slot_val:
            try:
                check_slot_available(scan, date_val, slot_val)
            except SlotUnavailable as exc:
                return Response({'message': exc.message}, status=409)
            held = _already_holds_slot(request.user, scan, date_val, slot_val,
                                       _booked_for(request.data)[0])
            if held:
                return Response({'code': 'already_booked', 'message': held}, status=409)

        collection_mode = scan.payment_collection_mode
        breakdown = compute_fee_breakdown(scan.price, collection_mode)
        for_name, for_mobile = _booked_for(request.data)
        for_tags = {'for_name': for_name, 'for_mobile': for_mobile} if for_name else {}
        order_id  = f'tw_{uuid.uuid4().hex}'
        try:
            order = create_order(
                order_id=order_id,
                amount_rupees=breakdown['final_amount'],
                customer=self._customer(request),
                tags={
                    'user_id':  str(request.user.id),
                    'plan':     'booking',
                    'scan_id':  str(scan.id),
                    # Reuses the `doctor_fee` tag key on purpose: verify already
                    # rebuilds the split from it, and a second key would mean a
                    # second code path through the most safety-critical
                    # arithmetic in the system. It holds the provider's fee —
                    # here, the scan price.
                    'doctor_fee': str(scan.price),
                    'collection_mode': collection_mode,
                    'date': date_val,   # for the admin Book button (ROADMAP 76c)
                    'slot': slot_val,
                    **for_tags,         # book for someone else (ROADMAP 76f)
                },
            )
        except Exception as exc:
            logger.error('Razorpay scan-order creation failed: %s', exc)
            return Response({'message': 'Payment gateway error. Try again.'}, status=502)

        return Response({
            'order_id':  order['order_id'],
            'key':       order['key'],
            'amount':    str(breakdown['final_amount']),
            'currency':  'INR',
            'breakdown': _serialize_breakdown(breakdown),
        })

    def _create_booking_order(self, request, doctor_id, shop=False, patient=None):
        """Create a Razorpay order for the full patient bill of a new booking.

        Amount = doctor_fee + platform + gateway + GST, computed from the
        doctor's fee. The component split is returned so checkout can render an
        itemised receipt, and the quoted doctor_fee is stored in the order
        tags so verify can rebuild the exact same split and match the paid sum.
        """
        from doctors.models import Doctor
        try:
            doctor = Doctor.objects.select_related('hospital').get(pk=doctor_id)
        except (Doctor.DoesNotExist, ValueError, TypeError):
            return Response({'message': 'Doctor not found.'}, status=404)

        # ROADMAP 64c: a doctor at a facility that isn't active is hidden from
        # every listing, so to the patient it doesn't exist.
        if doctor.hospital.status != 'active':
            return Response({'message': 'Doctor not found.'}, status=404)

        # ROADMAP 65a: a fee saved negative before the serializer refused it
        # would price the checkout below TokenWalla's own service fee. Refuse
        # here — the only place a fee becomes an order — never after capture.
        if (doctor.fee or 0) < 0:
            logger.error('Checkout refused: doctor %s has a negative fee (%s).',
                         doctor.id, doctor.fee)
            return Response(
                {'message': "This doctor's fee isn't set up correctly. Please contact "
                            "the hospital."},
                status=400)

        # Reject a full or expired slot BEFORE any money moves. `date`/`slot`
        # are optional so older clients (the mobile app ships on its own
        # release cycle) keep working unchanged — they just fall through to the
        # after-capture backstop in _handle_new_booking, which refunds. Sending
        # them turns nearly every collision into a clean "slot full" message
        # with no payment involved.
        # Priority seat: opt-in per checkout, priced by the doctor's hospital.
        # An older client never sends the flag and is unaffected.
        priority = bool(request.data.get('priority'))
        if priority and not doctor.priority_fee:
            return Response({'message': 'This doctor does not offer priority booking.'},
                            status=400)

        date_val = str(request.data.get('date', '') or '').strip()
        slot_val = str(request.data.get('slot', '') or '').strip()
        # Away today (ROADMAP 64c). Only checkable when the client sends the
        # date; an older client that doesn't is caught after capture in
        # _handle_new_booking and refunded.
        if date_val:
            closed = _closed_for_booking(doctor, date_val, is_scan=False)
            if closed:
                return Response({'message': closed}, status=409)
        if date_val and slot_val:
            try:
                check_slot_available(doctor, date_val, slot_val, priority=priority)
            except SlotUnavailable as exc:
                return Response({'message': exc.message}, status=409)
            # A shop books for its customers; their repeats are the shop's call.
            held = None if shop else _already_holds_slot(
                request.user, doctor, date_val, slot_val, _booked_for(request.data)[0])
            if held:
                return Response({'code': 'already_booked', 'message': held}, status=409)

        collection_mode = doctor.payment_collection_mode
        priority_fee    = doctor.priority_fee if priority else 0

        # Appointment Pass upgrade: ₹35 in place of this visit's service fee,
        # buying a second visit's service fee inside 30 days. Opt-in per
        # checkout — an older client that never sends the flag is unaffected.
        buy_pass = bool(request.data.get('buyPass') or request.data.get('buy_pass'))
        if buy_pass and not settings.PASS_ENABLED:
            return Response({'message': 'The Appointment Pass is not on sale right now.'},
                            status=400)

        # Spending a credit at a FULL doctor. The pass still waives only the
        # SERVICE fee — the consultation fee is charged through checkout like
        # any other FULL booking, which is what makes this a real payment
        # rather than the ₹0 RedeemPassView flow (SERVICE_ONLY only; a FULL
        # doctor there is refused and pointed here).
        redeem_pass = bool(request.data.get('redeemPass') or request.data.get('redeem_pass'))
        if buy_pass and redeem_pass:
            return Response({'message': 'Choose either buying or spending a pass, not both.'},
                            status=400)
        if redeem_pass:
            if not settings.PASS_ENABLED:
                return Response({'message': 'The Appointment Pass is not available right now.'},
                                status=400)
            if collection_mode != FULL:
                return Response(
                    {'message': 'Use /api/payment/pass/redeem/ for this doctor — no '
                                'payment is needed.'},
                    status=400)
            if active_pass(request.user) is None:
                return Response(
                    {'message': 'You have no visits left on an Appointment Pass.'},
                    status=409)

        pass_action = PASS_BUY if buy_pass else (PASS_REDEEM if redeem_pass else None)

        # Promo code (ROADMAP 81): opt-in per checkout, so an older client that
        # never sends it is unaffected. Judged here, on the server, and written
        # into the order tags; verify rebuilds the price from those tags.
        influencer = None
        promo_code = str(request.data.get('promoCode') or request.data.get('promo_code')
                         or '').strip()
        if promo_code:
            if shop or patient:
                return Response({'code': 'promo_not_for_shop',
                                 'message': 'Promo codes are for patients booking for themselves.'},
                                status=400)
            if pass_action:
                return Response({'code': 'promo_with_pass',
                                 'message': 'A promo code cannot be used with an Appointment Pass.'},
                                status=400)
            influencer, problem = promo_problem(
                promo_code, request.user, _booked_for(request.data)[1])
            if problem:
                return Response(problem, status=400)

        breakdown = compute_fee_breakdown(doctor.fee, collection_mode, pass_action,
                                          priority_fee, shop=shop,
                                          influencer=bool(influencer))
        shop_tags = ({'shop': '1' if shop else '', 'shop_id': str(request.user.id),
                      'patient_name': patient['name'], 'patient_mobile': patient['mobile'],
                      'patient_consent': '1' if patient['consent'] else '',
                      'wa_to': patient['wa_to']}
                     if patient else {})
        # "Book for someone else", so the webhook books it with the right name
        # and the WhatsApp says it (ROADMAP 76f). Optional: an older client
        # sends it only at verify. Never on a shop order: its customer is
        # already in the notes, which use all 15 Razorpay allows.
        for_name, for_mobile = ('', '') if patient else _booked_for(request.data)
        for_tags = {'for_name': for_name, 'for_mobile': for_mobile} if for_name else {}
        order_id  = f'tw_{uuid.uuid4().hex}'
        try:
            order = create_order(
                order_id=order_id,
                amount_rupees=breakdown['final_amount'],
                customer=self._customer(request),
                tags={
                    'user_id':    str(request.user.id),
                    'plan':       'booking',
                    'doctor_id':  str(doctor.id),
                    # Server-written, like every other tag here: verify reads
                    # the pass off the ORDER, never off what the client re-sends.
                    'pass':       'buy' if buy_pass else ('redeem' if redeem_pass else ''),
                    # The full consultation fee (verify re-derives the online vs
                    # offline split from `collection_mode`, so store the raw fee).
                    'doctor_fee': str(doctor.fee),
                    'collection_mode': collection_mode,
                    # The price as quoted, like doctor_fee: verify charges what
                    # the patient saw, never the doctor's price at verify time.
                    'priority_fee': str(priority_fee),
                    # What the patient picked, so a payment whose verify never
                    # arrived can still be booked by an admin (ROADMAP 76c).
                    # Razorpay allows 15 notes; a shop order now uses all 15.
                    'date': date_val,
                    'slot': slot_val,
                    **shop_tags,
                    **for_tags,
                    # Only when used: a shop order already fills all 15 notes.
                    **({'influencer': str(influencer.id)} if influencer else {}),
                },
            )
        except Exception as exc:
            logger.error('Razorpay booking-order creation failed: %s', exc)
            return Response({'message': 'Payment gateway error. Try again.'}, status=502)

        return Response({
            'order_id':   order['order_id'],
            'key':        order['key'],
            'amount':     str(breakdown['final_amount']),
            'currency':   'INR',
            'breakdown':  _serialize_breakdown(breakdown),
            # Shop orders only (additive): the normal price, so the shop's bill can
            # show "Customer price" then "Stationery discount" (ROADMAP 72c).
            **({'customer_breakdown': _serialize_breakdown(compute_fee_breakdown(
                doctor.fee, collection_mode, pass_action, priority_fee))} if patient else {}),
        })


# ─────────────────────────────────────────────────────────────────────────────
# VerifyPaymentView  — routes to new-booking or reschedule handler
# ─────────────────────────────────────────────────────────────────────────────

# ── Paid live queue (ROADMAP 104, slice 2) ───────────────────────────────────
# A ₹0 token (self check-in, desk walk-in) pays ₹11 to see its place in the queue
# on the patient's phone. It follows the paid-reschedule pattern: its own order
# tag (plan 'live_queue', live_queue = the booking id), settled by /verify/ and the
# Razorpay webhook. It never makes a booking and never touches a Payment row.

class LiveQueueCreateOrderView(APIView):
    """POST /api/payment/live-queue/create-order/ {booking_id}: a Razorpay order
    for the ₹11 live queue. The price is the server's, the payer must own the
    token, and every refusal happens BEFORE any money moves. Additive: the app
    does not call it until slice 3."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refused = _refuse_non_booking_role(request)
        if refused:
            return refused
        try:
            booking_id = int(request.data.get('booking_id') or request.data.get('bookingId'))
        except (TypeError, ValueError):
            return Response({'message': 'Booking not found.'}, status=404)
        booking = (Booking.objects.filter(pk=booking_id, user=request.user).first())
        problem = _live_queue_problem(booking, request.user)
        if problem:
            status = {'not_yours': 404, 'provider_gone': 404, 'already_unlocked': 409}.get(
                problem.reason, 400)
            return Response({'code': problem.reason, 'message': problem.message}, status=status)

        order_id = f'tw_{uuid.uuid4().hex}'
        try:
            order = create_order(
                order_id=order_id,
                amount_rupees=LIVE_QUEUE_PRICE,
                customer={'id': request.user.id,
                          'phone': getattr(request.user, 'mobile', '') or '',
                          'name': request.user.first_name or request.user.username},
                tags={'user_id': str(request.user.id), 'plan': 'live_queue',
                      'live_queue': str(booking.id)},
            )
        except Exception as exc:
            logger.error('Razorpay live-queue order creation failed: %s', exc)
            return Response({'message': 'Payment gateway error. Try again.'}, status=502)
        return Response({
            'order_id': order['order_id'],
            'key':      order['key'],
            'amount':   str(LIVE_QUEUE_PRICE),
            'currency': 'INR',
        })


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Razorpay contract: the client sends only the order_id it checked out
        # with. The server confirms the payment with Razorpay — there is no
        # client-returned signature to trust.
        order_id = str(request.data.get('order_id', '') or '').strip()
        # 'booking' dict carries context for BOTH plans:
        #   new booking  → { doctorId, date, slot }
        #   reschedule   → { bookingId / booking_id, date, slot }
        # Not an object (a string, a list) used to raise 500 further down — on
        # /verify/ that's AFTER capture, with no booking and no refund
        # (ROADMAP 64c). Treat it as empty: the handlers then refuse it with a 400.
        booking_data = request.data.get('booking')
        if not isinstance(booking_data, dict):
            booking_data = {}

        if not order_id:
            return Response({'success': False, 'message': 'Missing order_id.'}, status=400)
        return self.verify_order(request, order_id, booking_data)

    def verify_order(self, request, order_id, booking_data, via=None):
        """Everything verify does once it has an order id. Also run, with
        request.user set to the payer, by the admin Book button and the Razorpay
        webhook (`_book_from_notes`). They pass via='' (no client): the booking's
        `booked_via` stays blank until the patient's own verify fills it in."""
        # ── 1. Confirm the payment with Razorpay (server-side) ────────────────
        held_msg = []

        def second_payment(tags):
            # ROADMAP 101: a late-approved first payment arriving after the
            # patient paid again and got a token. Not captured = Razorpay
            # returns it by itself, even while our refunds are blocked.
            from doctors.models import Doctor
            from scans.models import Scan
            try:
                if (tags.get('plan') != 'booking' or tags.get('shop_id')
                        or str(tags.get('user_id') or '') != str(request.user.id)):
                    return False
                if tags.get('scan_id'):
                    provider = Scan.objects.filter(pk=int(tags['scan_id'])).first()
                else:
                    provider = Doctor.objects.filter(pk=int(tags.get('doctor_id') or 0)).first()
                date_val = str(booking_data.get('date') or '').strip()
                slot_val = str(booking_data.get('slot') or '').strip()
                if not (provider and date_val and slot_val):
                    return False
                held = _already_holds_slot(request.user, provider, date_val, slot_val,
                                           _booked_for(booking_data)[0])
            except Exception:
                return False   # never let this check turn a good payment into a 502
            held_msg.append(held)
            return bool(held)

        try:
            paid, payment_ref, amount_rupees, tags = confirm_order_paid(order_id, hold=second_payment)
        except PaymentHeld as exc:
            text = (f'{held_msg[-1]} This second payment was not taken: it goes '
                    f'back to your account on its own within a few days. You have not lost anything.')
            logger.warning('Verify held payment %s on order %s: user %s already holds that slot.',
                           exc.payment_id, order_id, request.user.id)
            if via is not None:
                _notify_payment_refunded(request.user.id, text)
            return Response({'success': False, 'code': 'already_booked', 'held': True,
                             'message': text}, status=409)
        except Exception as exc:
            logger.error('Failed to confirm Razorpay order %s: %s', order_id, exc)
            return Response({'success': False,
                             'message': 'Could not verify order with the payment gateway.'}, status=502)

        if not paid:
            logger.warning('Razorpay order %s is not PAID — verify rejected.', order_id)
            return Response({'success': False, 'message': 'Payment not completed.'}, status=400)

        # payment_ref (cf_payment_id) is the idempotency key everywhere the old
        # razorpay_payment_id was used. There is no signature under Razorpay.
        payment_id = payment_ref
        order_plan = tags.get('plan')
        # The paid live queue (ROADMAP 104) is settled here and never books: it
        # returns before any booking code can run, for the webhook too.
        if order_plan == 'live_queue':
            return self._handle_live_queue(request, payment_id, order_id, tags,
                                           amount_rupees, via)
        plan_info  = plan_for_amount(amount_rupees)

        # New full-fee bookings carry plan='booking' in the order tags and a
        # dynamic amount. The paid reschedule fee is the one remaining
        # fixed-amount plan, resolved by rupee amount.
        if order_plan == 'booking':
            effective_plan = 'booking'
        elif plan_info:
            effective_plan = plan_info['plan']
        else:
            logger.error('Unrecognised order %s: ₹%s, plan=%s', order_id, amount_rupees, order_plan)
            return Response({'success': False, 'message': 'Invalid payment amount.'}, status=400)

        # ── 2. Bind the redemption to the order that was actually paid ───────
        #    The order_tags are written server-side at create-order time and are
        #    the ONLY trustworthy record of who paid and what for. The client
        #    re-sends its own `booking` context on verify, so it must be checked
        #    against the tags, never trusted on its own: otherwise a patient
        #    could pay a ₹200 doctor's bill and redeem it against a ₹2000
        #    doctor, who would then be ledgered a payout out of someone else's
        #    consultation fee. Same for the payer — a leaked order_id must not
        #    be redeemable by a different account.
        tag_user = str(tags.get('user_id') or '')
        if tag_user and tag_user != str(request.user.id):
            logger.error('Order %s was paid by user %s; user %s tried to redeem it.',
                         order_id, tag_user, request.user.id)
            return Response({'success': False,
                             'message': 'This payment belongs to another account.'}, status=403)

        # ── 3. Idempotency — prevent duplicate processing for all plans ───────
        #    For new bookings:  check if a Booking already has this payment_id.
        #    For reschedules:   check if a ReschedulePayment already has it.
        if effective_plan == 'reschedule':
            from payments.models import ReschedulePayment
            if ReschedulePayment.objects.filter(payment_id=payment_id).exists():
                logger.warning('Duplicate reschedule verify attempt for payment_id %s', payment_id)
                return _already_rescheduled(payment_id, plan_info)
        else:
            existing = (Booking.objects
                        .select_related('doctor', 'hospital')
                        .filter(payment_id=payment_id).first())
            if existing:
                logger.warning('Duplicate verify attempt for payment_id %s', payment_id)
                if via is None:
                    _fill_in_from_client(existing, request, booking_data)
                return _idempotent_booking_response(existing)

        # ── 4. Route to the correct handler ───────────────────────────────────
        if effective_plan == 'reschedule':
            return self._handle_reschedule(request, booking_data, payment_id, order_id, plan_info,
                                           via=via, opened_at=_order_opened_at(tags))

        # Everything else is a full-fee booking ('reschedule' returned above).
        # The doctor is whoever the ORDER was priced for — not whoever the
        # client names now. Reject a mismatch outright (rather than silently
        # substituting) so the patient isn't handed a booking with a doctor
        # they didn't choose, and pin doctorId to the tag either way.
        tag_doctor = str(tags.get('doctor_id') or '')
        claimed    = str(booking_data.get('doctorId') or '')
        if tag_doctor:
            if claimed and claimed != tag_doctor:
                logger.error('Order %s was paid for doctor %s but redeemed against %s.',
                             order_id, tag_doctor, claimed)
                return Response({'success': False,
                                 'message': 'Payment does not match the selected doctor.'},
                                status=400)
            booking_data = {**booking_data, 'doctorId': tag_doctor}

        # Same binding for a scan, and the same reason: the provider is whoever
        # the ORDER was priced for, never whoever the client names at redemption.
        # A scan order must also never be redeemed as a doctor booking — that
        # would attach a captured payment to a provider it was not priced for.
        tag_scan     = str(tags.get('scan_id') or '')
        claimed_scan = str(booking_data.get('scanId') or '')
        if tag_scan:
            if claimed_scan and claimed_scan != tag_scan:
                logger.error('Order %s was paid for scan %s but redeemed against %s.',
                             order_id, tag_scan, claimed_scan)
                return Response({'success': False,
                                 'message': 'Payment does not match the selected scan.'},
                                status=400)
            booking_data = {**booking_data, 'scanId': tag_scan, 'doctorId': None}
        elif claimed_scan:
            logger.error('Order %s carries no scan tag but was redeemed as scan %s.',
                         order_id, claimed_scan)
            return Response({'success': False,
                             'message': 'Payment does not match the selected scan.'},
                            status=400)

        # The pass, like the doctor and the payer, is whatever the ORDER says.
        buy_pass    = (tags.get('pass') == 'buy')
        redeem_pass = (tags.get('pass') == 'redeem')
        pass_action = PASS_BUY if buy_pass else (PASS_REDEEM if redeem_pass else None)
        # A stationery shop's order: the customer and the ₹5 price are whatever
        # the ORDER says (written by create-order), never the client's re-send.
        shop_patient = None
        if tags.get('shop_id'):
            if str(tags['shop_id']) != str(request.user.id):
                return Response({'success': False,
                                 'message': 'This payment belongs to another account.'},
                                status=403)
            shop_patient = {'name': tags.get('patient_name') or '',
                            'mobile': tags.get('patient_mobile') or '',
                            'consent': tags.get('patient_consent') == '1',
                            'wa_to': tags.get('wa_to') or 'customer'}
        # A promo code is whatever the ORDER says, and only on a plain booking.
        influencer_id = str(tags.get('influencer') or '')
        use_influencer = (influencer_id.isdigit() and tags.get('shop') != '1'
                          and pass_action is None)
        breakdown = compute_fee_breakdown(
            tags.get('doctor_fee') or 0,
            tags.get('collection_mode') or 'FULL',
            pass_action,
            tags.get('priority_fee') or 0,
            shop=(tags.get('shop') == '1'),
            influencer=use_influencer,
        )
        # The amount actually captured must match the split we computed —
        # otherwise the doctor's fee changed mid-checkout or the amount was
        # tampered with. Reject rather than store an inconsistent Payment.
        # Both sides are 2dp rupee Decimals, so this is an exact comparison.
        if breakdown['final_amount'] != amount_rupees:
            logger.error('Booking amount mismatch order %s: paid ₹%s vs computed ₹%s',
                         order_id, amount_rupees, breakdown['final_amount'])
            return Response({'success': False, 'message': 'Payment amount mismatch.'}, status=400)

        # A paid redemption (FULL doctor) spends a credit just like
        # RedeemPassView does — only here real money has already been captured
        # for the consultation fee. The pass must still be there at verify
        # time; it may have been spent, expired or voided in the gap between
        # opening checkout and the payment clearing. Unlike the ₹0 path, money
        # has moved, so a missing pass is refunded rather than simply refused.
        appointment_pass = None
        if redeem_pass:
            appointment_pass = active_pass(request.user)
            if appointment_pass is None:
                return _refund_unfulfillable_booking(
                    payment_id=payment_id,
                    order_id=order_id,
                    amount_inr=int(round(float(amount_rupees))),
                    breakdown=breakdown,
                    reason=PassUnavailable('Your Appointment Pass has no visits left.'),
                    user_id=request.user.id, tell_patient=(via is not None),
                )

        return self._handle_new_booking(
            request, booking_data, payment_id, order_id,
            amount_inr=int(round(float(breakdown['final_amount']))),
            # Every booking now includes live queue access — it's part of the
            # service fee, not a separate ₹15 upgrade any more.
            queue_access=True, breakdown=breakdown, buy_pass=buy_pass,
            appointment_pass=appointment_pass,
            priority=breakdown['priority_fee'] > 0,
            shop_patient=shop_patient, via=via,
            influencer_id=int(influencer_id) if use_influencer else None,
            opened_at=_order_opened_at(tags),
        )

    # ── Handler: new appointment booking ─────────────────────────────────────

    def _handle_new_booking(self, request, booking_data, payment_id, order_id,
                            amount_inr, queue_access, breakdown,
                            buy_pass=False, appointment_pass=None, priority=False,
                            shop_patient=None, via=None, influencer_id=None,
                            opened_at=None):
        """Create the booking (and its Payment) for a captured payment.

        `buy_pass` mints an Appointment Pass from this checkout;
        `appointment_pass` spends a credit from an existing one (RedeemPassView).
        Both happen INSIDE the booking's transaction on purpose — a pass minted
        or spent against a booking that then rolls back would leave the patient
        holding credits for a visit they never got, or short one they paid for.
        """
        from doctors.models import Doctor
        from payments.models import AppointmentPass, Payment, PaymentClaim
        from scans.models import Scan

        # One handler for both providers. Duplicating it would mean two copies
        # of the capacity backstop, the refund-on-failure path and the
        # idempotency guards — the three things in this file that most need to
        # stay identical.
        doctor_id = booking_data.get('doctorId')
        scan_id   = booking_data.get('scanId')
        # Both refusals come after capture: log them, or the payment shows up
        # on "Paid, no token" with nothing in the logs to say why.
        if not doctor_id and not scan_id:
            logger.warning('Verify refused order %s: no doctorId.', order_id)
            return Response({'success': False, 'message': 'doctorId is required.'}, status=400)

        date_val = str(booking_data.get('date') or '').strip()
        slot_val = str(booking_data.get('slot') or '').strip()
        if not date_val or not slot_val:
            logger.warning('Verify refused order %s: no date or slot.', order_id)
            return Response({'success': False, 'message': 'Date and slot are required.'}, status=400)

        is_scan = bool(scan_id)

        # "Book for someone else" — optional beneficiary details. Blank ⇒ self.
        booked_for_name, booked_for_mobile = _booked_for(booking_data)

        try:
            # Inside the try so a provider deleted mid-checkout takes the same
            # exit whether it is gone for this read or only by the row lock
            # below: both raise DoesNotExist, handled once at the bottom.
            if is_scan:
                provider = Scan.objects.select_related('center').get(pk=scan_id)
                hospital = provider.center
            else:
                provider = Doctor.objects.select_related('hospital').get(pk=doctor_id)
                hospital = provider.hospital

            with transaction.atomic():
                # One outcome per payment (ROADMAP 64a): claim it for a booking
                # before anything else. If a concurrent request already claimed
                # it — for a booking, or for a refund because its slot failed —
                # this raises IntegrityError and the handler below serves that
                # outcome instead. The claim rolls back with everything else if
                # the booking can't be made, so the refund path can claim it.
                # A ₹0 pass redemption captured nothing, so it claims nothing.
                if payment_id:
                    PaymentClaim.objects.create(
                        payment_id=payment_id, order_id=order_id or '',
                        kind=PaymentClaim.BOOKING, user=request.user,
                        amount=breakdown['final_amount'] if breakdown else amount_inr,
                    )

                # Capacity backstop. The money is already captured by the time
                # we get here, so this is the last line of defence against
                # overselling a slot — and the only one that survives a race.
                # Re-fetches the doctor under a row lock; see
                # bookings/capacity.py for why the lock is on the doctor and
                # not on the booking rows. Raising rolls this block back before
                # anything is created, and the handler below refunds.
                if is_scan:
                    provider = check_scan_slot_available_locked(provider.id, date_val, slot_val,
                                                                opened_at=opened_at)
                    hospital = provider.center
                else:
                    # A priority seat that filled (or a hospital that switched
                    # priority off) since checkout raises here and is refunded.
                    provider = check_slot_available_locked(provider.id, date_val, slot_val,
                                                           priority=priority, opened_at=opened_at)
                    hospital = provider.hospital

                # On the row just locked: a provider that closed between
                # checkout and capture (facility deactivated, doctor marked away
                # for today, scan switched off) is refunded like a full slot.
                closed = _closed_for_booking(provider, date_val, is_scan=is_scan)
                if closed:
                    raise SlotUnavailable(closed, reason='unavailable')

                # ROADMAP 101: a second payment already captured (two quick Pay
                # taps, or auto-capture won) for a slot this person holds.
                # Under the provider lock, so two such verifies can't both pass.
                if not shop_patient:
                    held = _already_holds_slot(request.user, provider, date_val, slot_val,
                                               booked_for_name)
                    if held:
                        raise SlotUnavailable(held, reason='duplicate')

                # Spend the credit under a row lock, and re-check what the
                # cheap is_active() read said outside the transaction — two
                # tabs redeeming the last visit at once must not both win.
                if appointment_pass is not None:
                    appointment_pass = (AppointmentPass.objects
                                        .select_for_update()
                                        .get(pk=appointment_pass.pk))
                    if not appointment_pass.is_active():
                        raise PassUnavailable(
                            'This pass has no visits left, or it has expired.')

                    # Double-tap guard. A redemption is a ₹0 booking with a
                    # blank payment_id, and the partial unique index only covers
                    # NON-blank ones — so nothing stopped two taps from spending
                    # both credits on one visit. The paid path never needed this:
                    # its unique payment_id already collapses a repeat.
                    #
                    # Checked HERE, after select_for_update on the pass, because
                    # that lock is what serialises the two callers: the loser
                    # blocks until the winner commits and therefore sees its
                    # booking. The same check before the transaction would let
                    # both callers read nothing and both proceed.
                    #
                    # A window, not a blanket ban on same-slot bookings: a
                    # patient may legitimately spend both credits on two family
                    # members in one slot (that is what booked_for_name is for).
                    # A double-tap is milliseconds apart; choosing a second
                    # person is not.
                    recent = timezone.now() - timedelta(seconds=PASS_REDEEM_DEDUPE_SECONDS)
                    if Booking.objects.filter(
                        user=request.user, date=date_val, slot=slot_val,
                        appointment_pass=appointment_pass,
                        status__in=('CONFIRMED', 'IN_PROGRESS'),
                        created__gte=recent,
                        **({'scan_id': provider.id} if is_scan
                           else {'doctor_id': provider.id}),
                    ).exists():
                        raise PassUnavailable(
                            'You already booked this slot a moment ago. Check My '
                            'Bookings before trying again.')
                    appointment_pass.used_bookings += 1
                    appointment_pass.save(update_fields=['used_bookings'])

                # A shop's booking belongs to the CUSTOMER (so every message and
                # My Bookings path reaches them); the shop is only the payer.
                booking_user = request.user
                if shop_patient:
                    booking_user = _shop_patient_user(
                        shop_patient['name'], shop_patient['mobile'], shop_patient['consent'])
                    booked_for_name = ('' if shop_patient['name'] == booking_user.first_name
                                       else shop_patient['name'])
                    booked_for_mobile = ''

                token = _generate_token()

                new_booking = Booking.objects.create(
                    user         = booking_user,
                    booked_by_shop = request.user if shop_patient else None,
                    shop_whatsapp = bool(shop_patient
                                         and shop_patient['wa_to'] in ('shop', 'both')),
                    doctor       = None if is_scan else provider,
                    scan         = provider if is_scan else None,
                    hospital     = hospital,
                    date         = date_val,
                    slot         = slot_val,
                    token        = token,
                    payment_id   = payment_id,
                    order_id     = order_id,
                    amount       = amount_inr,
                    status       = 'CONFIRMED',
                    queue_access = queue_access,
                    is_priority  = priority,
                    booked_for_name   = booked_for_name,
                    booked_for_mobile = booked_for_mobile,
                    appointment_pass  = appointment_pass,
                    booked_via   = booked_via(request) if via is None else via,
                )

                # Buying one. The purchasing booking spends the first credit,
                # so `used_bookings` starts at 1 and the FK points both ways:
                # source_booking says which booking paid for the pass, and
                # booking.appointment_pass says which pass paid for the booking.
                if buy_pass:
                    appointment_pass = AppointmentPass.objects.create(
                        user           = request.user,
                        source_booking = new_booking,
                        price          = PASS_PRICE,
                        total_bookings = PASS_BOOKINGS,
                        used_bookings  = 1,
                        expires_at     = AppointmentPass.default_expiry(),
                    )
                    new_booking.appointment_pass = appointment_pass
                    new_booking.save(update_fields=['appointment_pass'])

                # Payment has a OneToOneField → booking, so one record per booking.
                # Store the exact component split for a full-fee booking; a legacy
                # flat booking (breakdown=None) records only the total.
                payment_kwargs = dict(
                    booking    = new_booking,
                    order_id   = order_id,
                    payment_id = payment_id,
                    amount     = amount_inr,
                    status     = Payment.PAID,
                )
                if breakdown is not None:
                    payment_kwargs.update(
                        doctor_fee   = breakdown['doctor_fee'],
                        priority_fee = breakdown.get('priority_fee', 0),
                        offline_doctor_fee = breakdown.get('offline_doctor_fee', 0),
                        platform_fee = breakdown['platform_fee'],
                        gateway_fee  = breakdown['gateway_fee'],
                        gst_amount   = breakdown['gst_amount'],
                        final_amount = breakdown['final_amount'],
                        shop_discount = breakdown.get('shop_discount', 0),
                        influencer_discount = breakdown.get('influencer_discount', 0),
                        # A code deleted since the order was made keeps its discount
                        # on the Payment but no owner (no commission then).
                        influencer_id = (influencer_id if influencer_id and Influencer
                                         .objects.filter(pk=influencer_id).exists() else None),
                    )
                else:
                    payment_kwargs['final_amount'] = amount_inr
                Payment.objects.create(**payment_kwargs)

            # Notifications fire only AFTER the booking + payment are durably
            # committed, and on a background thread so slow external APIs
            # (WhatsApp/push, up to 10s each) never delay this response or roll
            # the booking back. Fixes the "Network Error after payment" timeout.
            _dispatch_booking_notifications(new_booking)

            logger.info(
                'Booking %s created for user %s %s %s',
                new_booking.id, request.user.id,
                'scan' if is_scan else 'doctor', provider.id,
            )

            return Response({
                'success':      True,
                'token':        token,
                'queue_access': queue_access,
                'booking': {
                    'id':           new_booking.id,
                    'token':        token,
                    # Key kept for the installed app builds, which read
                    # doctorName. For a scan it carries the scan's name —
                    # mislabelled but legible, the same choice made in
                    # BookingViewSet._serialize_booking.
                    'doctorName':   provider.name,
                    'instructions': new_booking.instructions,
                    'providerName': provider.name,
                    'providerKind': 'SCAN' if is_scan else 'DOCTOR',
                    'hospital':     hospital.name,
                    'date':         str(new_booking.date),
                    'slot':         new_booking.slot,
                    'isPriority':   new_booking.is_priority,
                    'paymentId':    payment_id,
                    'amount':       amount_inr,
                    'queue_access': queue_access,
                    'patientName':      new_booking.patient_display_name,
                    'bookedForName':    booked_for_name,
                    'bookedForMobile':  booked_for_mobile,
                    # Itemised fee split for the receipt (None for legacy flat bookings).
                    'breakdown':        _serialize_breakdown(breakdown) if breakdown else None,
                },
                # Additive: the pass this checkout bought, or the one it spent
                # a credit from. Absent for every ordinary booking, and ignored
                # by app builds that predate it.
                'pass': serialize_pass(appointment_pass),
            })

        except (Doctor.DoesNotExist, Scan.DoesNotExist):
            # The hospital deleted the test or doctor between checkout opening
            # and the payment clearing. A scan or doctor with no booking yet is
            # hard-deletable, and nothing records an open checkout to stop it.
            # (AppointmentPass.DoesNotExist is a different class — not caught.)
            noun = 'test' if is_scan else 'doctor'
            # A ₹0 pass redemption captured nothing: refuse, as before.
            if not payment_id:
                return Response({'success': False,
                                 'message': 'Scan not found.' if is_scan else 'Doctor not found.'},
                                status=404)
            return _refund_unfulfillable_booking(
                payment_id=payment_id, order_id=order_id, amount_inr=amount_inr,
                breakdown=breakdown,
                reason=SlotUnavailable(
                    f'This {noun} was removed by the hospital before your booking '
                    f'could be completed.', reason='provider_gone'),
                user_id=request.user.id, tell_patient=(via is not None),
            )
        except PassUnavailable as exc:
            logger.info('Pass redemption refused for user %s: %s', request.user.id, exc.message)
            # RedeemPassView's ₹0 path (payment_id blank): nothing was
            # captured, so there is nothing to refund.
            if not payment_id:
                return Response({'success': False, 'message': exc.message}, status=409)
            # A FULL-doctor paid redemption: the consultation fee was already
            # captured before this transaction opened, and the pass turned out
            # to be gone (spent elsewhere, expired, voided) by the time it ran.
            # The patient paid — give it back, same as an oversold slot.
            return _refund_unfulfillable_booking(
                payment_id=payment_id, order_id=order_id, amount_inr=amount_inr,
                breakdown=breakdown, reason=exc, user_id=request.user.id, tell_patient=(via is not None),
            )
        except SlotUnavailable as exc:
            # A pass redemption captured nothing, so there is nothing to give
            # back — and routing it through the refund path would log an
            # `oversold_refund FAILED … REFUND THIS BY HAND` alarm for a rupee
            # that was never taken. The rolled-back transaction already handed
            # the credit back.
            if not payment_id:
                return Response({'success': False, 'message': exc.message}, status=409)
            # Otherwise we took the patient's money and cannot give them the
            # appointment. Nothing was created (the atomic block rolled back),
            # so refund and say so plainly.
            return _refund_unfulfillable_booking(
                payment_id=payment_id,
                order_id=order_id,
                amount_inr=amount_inr,
                breakdown=breakdown,
                reason=exc,
                user_id=request.user.id, tell_patient=(via is not None),
            )
        except IntegrityError as exc:
            # Most likely cause: a concurrent /verify/ for the SAME payment_id
            # won the race and already committed a Booking + Payment (the unique
            # payment_id constraint rolled this one back). That's not an error —
            # serve the booking the other request created, idempotently.
            existing = (Booking.objects
                        .select_related('doctor', 'hospital')
                        .filter(payment_id=payment_id).first())
            if existing:
                logger.info('Concurrent duplicate verify for payment_id %s — '
                            'returning already-created booking %s.',
                            payment_id, existing.id)
                if via is None:
                    _fill_in_from_client(existing, request, booking_data)
                return _idempotent_booking_response(existing)
            # Or a concurrent request found its slot unavailable and claimed
            # the payment for a refund (ROADMAP 64a). This payment gets that
            # refund, never a booking on top of it. The refund path serves an
            # already-refunded claim without a second gateway call, and retries
            # one whose refund failed.
            refund_claim = (PaymentClaim.objects
                            .filter(payment_id=payment_id, kind=PaymentClaim.REFUND)
                            .first()) if payment_id else None
            if refund_claim:
                return _refund_unfulfillable_booking(
                    payment_id=payment_id, order_id=order_id,
                    amount_inr=amount_inr, breakdown=breakdown,
                    reason=SlotUnavailable(_REPLAY_MESSAGE,
                                           reason=refund_claim.reason or 'full'),
                    user_id=request.user.id, tell_patient=(via is not None),
                )
            logger.error('Booking IntegrityError: %s', exc)
            return Response({'success': False, 'message': 'Booking conflict. Please try again.'}, status=409)
        except RuntimeError as exc:
            logger.error('Token generation failed: %s', exc)
            return Response({'success': False, 'message': 'Could not generate token.'}, status=500)
        except Exception as exc:
            logger.exception('Unexpected error in _handle_new_booking: %s', exc)
            return Response({'success': False, 'message': 'Internal error.'}, status=500)

    # ── Handler: reschedule an existing booking ───────────────────────────────

    def _handle_live_queue(self, request, payment_id, order_id, tags, amount_rupees, via):
        """Settle a paid ₹11 live-queue order (ROADMAP 104).

        One unlock per booking and per payment, decided under the booking's row
        lock, with a BOOKING PaymentClaim written first so a payment is unlocked
        or refunded, never both (the same rule as ROADMAP 64a). If the unlock
        cannot be granted, the FULL ₹11 is refunded (nothing was delivered). A
        retried verify returns the same answer and never calls the gateway twice.
        Once unlocked, nothing here ever refunds it.
        """
        from payments.models import LiveQueuePurchase, PaymentClaim

        if str(tags.get('user_id') or '') != str(request.user.id):
            logger.error('Live-queue order %s was paid by user %s; user %s tried to settle it.',
                         order_id, tags.get('user_id'), request.user.id)
            return Response({'success': False,
                             'message': 'This payment belongs to another account.'}, status=403)
        if amount_rupees != LIVE_QUEUE_PRICE:
            # Same as a booking whose price changed mid-checkout: not guessed at.
            # It stays on the admin "Paid, no token" list for a human.
            logger.error('Live-queue order %s paid ₹%s, not ₹%s — left for a human.',
                         order_id, amount_rupees, LIVE_QUEUE_PRICE)
            return Response({'success': False, 'message': 'Payment amount mismatch.'}, status=400)

        def unlocked(purchase):
            return Response({'success': True, 'live_queue': True, 'queue_access': True,
                             'booking_id': purchase.booking_id,
                             'message': 'The live queue is on for your token.'})

        existing = LiveQueuePurchase.objects.filter(payment_id=payment_id).first()
        if existing:
            return unlocked(existing)

        try:
            booking_pk = int(tags.get('live_queue'))
        except (TypeError, ValueError):
            booking_pk = None
        split = compute_live_queue_split()
        problem = None
        with transaction.atomic():
            booking = (Booking.objects.select_for_update().filter(pk=booking_pk).first()
                       if booking_pk else None)
            # A concurrent verify for this payment may have finished while we waited.
            existing = LiveQueuePurchase.objects.filter(payment_id=payment_id).first()
            if existing:
                return unlocked(existing)
            problem = _live_queue_problem(booking, request.user)
            if problem is None:
                try:
                    with transaction.atomic():
                        PaymentClaim.objects.create(
                            payment_id=payment_id, order_id=order_id or '',
                            kind=PaymentClaim.BOOKING, user=request.user,
                            amount=LIVE_QUEUE_PRICE, reason='live_queue')
                except IntegrityError:
                    # This payment already has an outcome: an earlier refund.
                    problem = _Refusal('already_refunded', 'This payment was already returned.')
            if problem is None:
                purchase = LiveQueuePurchase.objects.create(
                    booking=booking, order_id=order_id or '', payment_id=payment_id,
                    amount=split['final_amount'], hospital_share=split['hospital_share'],
                    platform_fee=split['platform_fee'], gateway_fee=split['gateway_fee'],
                    gst_amount=split['gst_amount'])
                booking.queue_access = True
                booking.save(update_fields=['queue_access'])
        if problem is None:
            return unlocked(purchase)

        logger.warning('Live-queue payment %s for booking %s refunded: %s',
                       payment_id, booking_pk, problem.reason)
        return _refund_unfulfillable_booking(
            payment_id=payment_id, order_id=order_id, amount_inr=LIVE_QUEUE_PRICE,
            breakdown=None, reason=problem, user_id=request.user.id,
            tell_patient=via is not None,
            note=f'TokenWalla: live queue not unlocked ({problem.reason})')

    def _handle_reschedule(self, request, booking_data, payment_id, order_id, plan_info, via=None,
                           opened_at=None):
        """
        Reschedule an existing 'CONFIRMED' booking after the reschedule fee is verified.

        The mobile app sends:
            booking: { booking_id: <int>, date: "YYYY-MM-DD", slot: "HH:MM AM" }

        We accept both 'booking_id' (snake_case, preferred) and
        'bookingId' (camelCase, legacy) for compatibility.
        """
        from payments.models import ReschedulePayment

        # Accept both naming conventions from the app
        booking_id = (
            booking_data.get('booking_id')
            or booking_data.get('bookingId')
        )
        new_date = str(booking_data.get('date') or '').strip()
        new_slot = str(booking_data.get('slot') or '').strip()

        if not booking_id:
            return Response(
                {'success': False, 'message': 'booking_id is required for rescheduling.'},
                status=400,
            )
        if not new_date or not new_slot:
            return Response(
                {'success': False, 'message': 'New date and slot are required.'},
                status=400,
            )

        # Fetch the booking — must belong to the requesting user
        try:
            existing_booking = Booking.objects.select_related('doctor', 'scan', 'hospital').get(
                pk=int(booking_id),
                user=request.user,
            )
        except (Booking.DoesNotExist, ValueError, TypeError):
            return Response(
                {'success': False, 'message': 'Booking not found or does not belong to you.'},
                status=404,
            )

        try:
            with transaction.atomic():
                # The cap, re-checked under the booking row lock: create-order
                # only checks it when the client sends booking_id, and two
                # verifies for one booking can race. Raised BEFORE any write, so
                # the except below can refund the already-captured fee.
                locked = Booking.objects.select_for_update().get(pk=existing_booking.pk)
                # The phone's verify and Razorpay's webhook (ROADMAP 76g) can both
                # pass the check at the top for one fee. Under this lock the second
                # sees the first's row and answers as a repeat, instead of hitting
                # the unique payment_id and answering "Internal error" to a patient
                # whose reschedule went through.
                if ReschedulePayment.objects.filter(payment_id=payment_id).exists():
                    return _already_rescheduled(payment_id, plan_info)
                # Read under the lock (ROADMAP 99): the desk can call, complete or
                # hold the booking, or it can be cancelled, while the patient is
                # in the UPI app. The fee is captured, so refund it.
                if locked.status != 'CONFIRMED':
                    raise SlotUnavailable('This booking can no longer be moved.',
                                          reason='not_confirmed')
                if paid_reschedules_used(existing_booking.pk) >= MAX_PAID_RESCHEDULES:
                    raise SlotUnavailable(_RESCHEDULE_CAP_MESSAGE, reason='reschedule_cap')

                # Same capacity + cutoff guard the new-booking path and the free
                # reschedule already run. This path used to check only
                # `new_slot in doctor.slots`, so ₹5 bought a seat in a slot that
                # was already full, or one that had already started — the two
                # things check_slot_available exists to refuse.
                #
                # Locked, and `exclude_pk` so re-picking the booking's current
                # slot doesn't count it against itself. A scan booking reaches
                # here too: reading `.doctor.slots` on one raised AttributeError
                # (doctor is None) and 500'd AFTER the fee was captured.
                if existing_booking.is_scan:
                    check_scan_slot_available_locked(
                        existing_booking.scan_id, new_date, new_slot,
                        exclude_pk=existing_booking.pk, opened_at=opened_at)
                else:
                    check_slot_available_locked(
                        existing_booking.doctor_id, new_date, new_slot,
                        exclude_pk=existing_booking.pk,
                        priority=existing_booking.is_priority, moving=True,
                        opened_at=opened_at)

                # Update the booking dates
                existing_booking.date = new_date
                existing_booking.slot = new_slot
                existing_booking.save(update_fields=['date', 'slot'])

                # Record in a separate table — Payment is OneToOne so we
                # cannot reuse it for the reschedule fee.
                ReschedulePayment.objects.create(
                    booking    = existing_booking,
                    order_id   = order_id,
                    payment_id = payment_id,
                    amount     = plan_info['fee'],   # INR (12; 5 from older app builds)
                    status     = 'success',
                )

            logger.info(
                'Booking %s rescheduled → %s %s by user %s (payment %s)',
                existing_booking.id, new_date, new_slot,
                request.user.id, payment_id,
            )

            return Response({
                'success': True,
                'message': f'Appointment rescheduled to {new_date} at {new_slot}.',
                'booking': {
                    'id':           existing_booking.id,
                    'token':        existing_booking.token,
                    'doctorName':   existing_booking.provider_name,
                    'instructions': existing_booking.instructions,
                    'hospital':     existing_booking.hospital.name,
                    'date':         new_date,
                    'slot':         new_slot,
                    'paymentId':    payment_id,
                    'amount':       plan_info['fee'],
                    'queue_access': existing_booking.queue_access,
                },
            })

        except SlotUnavailable as exc:
            if exc.reason in ('reschedule_cap', 'not_confirmed'):
                # Not retryable and the money is already captured: refund it in
                # full, once (PaymentClaim makes a retried verify idempotent).
                return _refund_unfulfillable_booking(
                    payment_id=payment_id, order_id=order_id,
                    amount_inr=plan_info['fee'], breakdown=None, reason=exc,
                    user_id=request.user.id, tell_patient=(via is not None))
            # The ₹5 is captured and stays captured — deliberately. Nothing was
            # written (the atomic block rolled back), so the booking still holds
            # its ORIGINAL slot and the patient has lost nothing.
            #
            # Crucially, no ReschedulePayment row was created, so this order_id
            # is still unredeemed: the client can call /verify/ again with the
            # same order_id and a different slot, and the idempotency check at
            # the top of post() lets it straight through. The retry is free.
            # Refunding ₹5 instead would cost more in gateway fees than it
            # returns, and would leave the patient with no reschedule at all.
            logger.info('Reschedule of booking %s refused (%s); order %s left '
                        'unredeemed so it can be retried on the same fee.',
                        existing_booking.id, exc.reason, order_id)
            return Response({
                'success': False,
                # Says what happened, and deliberately does NOT promise a free
                # retry. Reusing the order is something the CLIENT has to do
                # (re-POST /verify/ with the same order_id and a different
                # slot). The website and the app from 1.5.0 (app #21) do, and
                # each appends its own "you will not be charged again" to this
                # text. An app install older than 1.5.0 shows this text alone
                # and mints a fresh ₹5 order on retry, so "still credited" here
                # would be a promise that install cannot keep. `order_id` is
                # echoed back so a client that knows how to reuse it has it.
                'message': (f'{exc.message} Your appointment was not moved, and the '
                            f'₹{plan_info["fee"]} you paid has not been used.'),
                'retryable': True,
                'order_id': order_id,
            }, status=409)
        except Exception as exc:
            logger.exception('Unexpected error in _handle_reschedule: %s', exc)
            return Response({'success': False, 'message': 'Internal error during reschedule.'}, status=500)


# ─────────────────────────────────────────────────────────────────────────────
# The Appointment Pass — what the patient holds, and spending it
# ─────────────────────────────────────────────────────────────────────────────

class PassView(APIView):
    """Everything checkout needs to render the pass, in one call.

    Returns the offer (price, visits, window, whether it is on sale at all) as
    well as the pass the patient is currently holding, so a client never has to
    hard-code ₹35 — change the price here and both products follow.

    Open to anonymous callers so the offer can be advertised pre-login (e.g.
    the landing page); an anonymous caller obviously holds no pass, so `pass`
    is always null there rather than querying AppointmentPass with no user.
    `enabled` is still the real settings.PASS_ENABLED value for everyone —
    this endpoint is a read of the kill switch, never a way around it.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        held = active_pass(request.user) if request.user.is_authenticated else None
        return Response({
            'enabled':  bool(settings.PASS_ENABLED),
            'price':    str(PASS_PRICE),
            'original_price': str(PASS_PRICE_WAS),   # struck-out, display only
            'bookings': PASS_BOOKINGS,
            'days':     PASS_DAYS,
            'pass':     serialize_pass(held),
            # Not the pass: checkout already makes this one call, so it also
            # learns whether to show the promo box (INFLUENCER_CODES_ENABLED).
            'promo_codes_enabled': bool(settings.INFLUENCER_CODES_ENABLED),
        })


class RedeemPassView(VerifyPaymentView):
    """Book a visit against a pass credit. No money moves.

    Subclasses VerifyPaymentView for ONE reason: _handle_new_booking. That
    method holds the capacity backstop, token generation, the idempotency
    guards and the notification dispatch, and a second copy of it would be the
    single most dangerous duplication in this repo. `post` is fully overridden —
    nothing of the payment path runs here.

    SERVICE_ONLY doctors only — a FULL doctor still owes a consultation fee, so
    that redemption is a real, paid checkout (see _create_booking_order /
    VerifyPaymentView's `redeemPass` handling), not this endpoint.

    Eligibility is re-checked server-side (pass active, doctor not FULL,
    feature on). The client's opinion decides nothing.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from doctors.models import Doctor

        refused = _refuse_non_booking_role(request)
        if refused:
            return refused

        if not settings.PASS_ENABLED:
            return Response({'success': False,
                             'message': 'The Appointment Pass is not available right now.'},
                            status=400)

        booking_data = request.data.get('booking', request.data) or {}
        if not isinstance(booking_data, dict):
            booking_data = {}
        doctor_id    = booking_data.get('doctorId') or booking_data.get('doctor_id')
        if not doctor_id:
            return Response({'success': False, 'message': 'doctorId is required.'}, status=400)

        try:
            doctor = Doctor.objects.get(pk=doctor_id)
        except (Doctor.DoesNotExist, ValueError, TypeError):
            return Response({'success': False, 'message': 'Doctor not found.'}, status=404)

        # A pass covers the SERVICE fee only. This endpoint only ever handles
        # the ₹0 case (pass_eligible no longer gates that — it's universal
        # now), so a FULL doctor is refused here and pointed at checkout,
        # where /payment/create-order/ with redeemPass=true charges the
        # consultation fee through the normal Razorpay flow instead.
        if doctor.payment_collection_mode == FULL:
            return Response(
                {'success': False,
                 'message': 'This doctor collects the consultation fee online — pay via '
                            'checkout to use your pass on this visit.'},
                status=400)

        ap = active_pass(request.user)
        if ap is None:
            return Response({'success': False,
                             'message': 'You have no visits left on an Appointment Pass.'},
                            status=409)

        breakdown = compute_fee_breakdown(
            doctor.fee, doctor.payment_collection_mode, PASS_REDEEM)

        # Belt and braces: a redemption must never be worth money. If this ever
        # trips, something has changed in the fee engine and a booking is about
        # to be created for a bill nobody paid.
        if breakdown['final_amount'] != 0:
            logger.error('Pass redemption for doctor %s priced at ₹%s — refusing.',
                         doctor.id, breakdown['final_amount'])
            return Response({'success': False,
                             'message': 'This visit cannot be covered by a pass.'}, status=400)

        # payment_id is deliberately blank: no Razorpay payment exists. The
        # partial unique index on Payment.payment_id only covers non-blank
        # values, so any number of redeemed bookings can carry it.
        return self._handle_new_booking(
            request, {**booking_data, 'doctorId': str(doctor.id), 'scanId': None},
            payment_id='', order_id='',
            amount_inr=0, queue_access=True, breakdown=breakdown,
            appointment_pass=ap,
        )


# ─────────────────────────────────────────────────────────────────────────────
# AdminReportsView  — unchanged
# ─────────────────────────────────────────────────────────────────────────────

WALKIN_VIA = ('desk', 'self')  # Booking.booked_via of a ₹0 token made at the hospital


class AdminReportsView(APIView):
    """
    Admin-only reports endpoint.
    Returns a flat (non-paginated) response so the frontend can read
    data.total, data.completed, data.waiting, data.by_location, data.bookings
    directly. `bookings` is limited to the last 500 for performance;
    `by_location` is computed over the whole table, not just that slice.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        all_b = (
            Booking.objects
            .all()
            .select_related('doctor', 'scan', 'hospital', 'user', 'appointment_pass',
                            'admin_called_by')
            .order_by('-created')
        )

        # Free tokens made at the hospital (front-desk walk-ins, self check-ins)
        # are left out of everything here, cards included; `?kind=walkin` shows
        # only them, with a count per hospital, and the day filter narrows the
        # counts too, so the admin sees who is booking walk-ins and how many.
        walkin = request.query_params.get('kind') == 'walkin'
        all_b = (all_b.filter(booked_via__in=WALKIN_VIA) if walkin
                 else all_b.exclude(booked_via__in=WALKIN_VIA))
        day = request.query_params.get('date')
        parsed = None
        if day:
            from django.utils.dateparse import parse_date
            try:
                parsed = parse_date(day)
            except ValueError:
                parsed = None
            if not parsed:
                return Response({'error': 'Pick a valid date.'}, status=400)
            if walkin:
                all_b = all_b.filter(date=parsed)

        total     = all_b.count()
        completed = all_b.filter(status='COMPLETED').count()
        waiting   = all_b.filter(status='CONFIRMED').count()

        # Where bookings actually come from, by the hospital/centre's own city —
        # ranked by volume. Read off the full table rather than the 500-row
        # `recent` slice below, so a busy day at the top of the list doesn't
        # crowd out a smaller city's real share.
        by_city = (
            all_b
            .values('hospital__city')
            .annotate(count=Count('id'))
            .order_by('-count')
        )
        by_location = [
            {
                'city':     row['hospital__city'] or 'Unknown',
                'count':    row['count'],
                'fraction': round(row['count'] / total, 4) if total else 0,
            }
            for row in by_city
        ]

        # What patients paid online for bookings, minus what went back to them,
        # over the whole table. The page used to add up Booking.amount on the
        # 500 rows it had, refunded and cancelled ones included. A Refund row
        # exists only once the gateway accepted it (a failure rolls it back).
        # Paid reschedules are not in it (ReschedulePayment).
        from django.db.models import F, Sum
        from payments.daily_ops import _money
        from payments.models import Payment, Refund
        paid = (Payment.objects.filter(status=Payment.PAID)
                .aggregate(s=Sum('final_amount'))['s'])
        refunded = (Refund.objects
                    .aggregate(s=Sum(F('doctor_loss') + F('platform_loss')))['s'])
        collected = _money((paid or 0) - (refunded or 0))

        # `?date=YYYY-MM-DD` narrows the list (not the totals above, except for
        # walk-ins) to one appointment day, so the admin can ring today's or
        # tomorrow's patients without the 500 cap hiding any of them.
        if parsed and not walkin:
            all_b = all_b.filter(date=parsed)

        # ponytail: one day is capped at 500 too; page it if a day ever gets there.
        recent   = all_b[:500]
        # The map matters most here: 500 rows with no map meant up to 500
        # extra queries from get_queue_position's slow path. build_queue_map
        # takes a sliced queryset now (it used to try to re-filter its input,
        # which is why this call site passed nothing).
        bookings = BookingSerializer(
            recent, many=True,
            context={'request': request, 'queue_map': build_queue_map(recent)},
        ).data
        # The admin's call notes ride here only, never on BookingSerializer.
        for row, b in zip(bookings, recent):
            row['call_note'] = b.call_note
            row['call_note_at'] = b.call_note_at
            row['called_at'] = b.admin_called_at
            row['called_by'] = _admin_name(b.admin_called_by)

        data = {
            'total':       total,
            'completed':   completed,
            'waiting':     waiting,
            'collected':   collected,
            'by_location': by_location,
            'bookings':    bookings,
        }
        if walkin:
            data['by_hospital'] = [
                {'hospital': row['hospital__name'] or 'Unknown', 'count': row['count']}
                for row in all_b.order_by().values('hospital__name')
                .annotate(count=Count('id')).order_by('-count', 'hospital__name')
            ]
        return Response(data)


class AdminCallNoteView(APIView):
    """PATCH { note } — the admin's note from calling a booking's patient.
    Blank clears it. Admin only; patients and hospitals never see it."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, pk):
        note = request.data.get('note', '')
        if not isinstance(note, str):
            return Response({'error': 'Write the note as text.'}, status=400)
        note = note.strip()
        if len(note) > 1000:
            return Response({'error': 'Keep the note under 1000 characters.'}, status=400)
        b = Booking.objects.filter(pk=pk).first()
        if not b:
            return Response({'error': 'Booking not found.'}, status=404)
        b.call_note = note
        b.call_note_at = timezone.now() if note else None
        b.save(update_fields=['call_note', 'call_note_at'])
        return Response({'call_note': b.call_note, 'call_note_at': b.call_note_at})


def _admin_name(u):
    return (u.get_full_name() or u.username) if u else ''


class AdminCalledView(APIView):
    """PATCH { called: true|false } — the admin's "Called" tick on Reports
    (ROADMAP 110). Admin only; patients and hospitals never see it."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, pk):
        called = request.data.get('called')
        if not isinstance(called, bool):
            return Response({'error': 'Send called as true or false.'}, status=400)
        b = Booking.objects.filter(pk=pk).first()
        if not b:
            return Response({'error': 'Booking not found.'}, status=404)
        b.admin_called_at = timezone.now() if called else None
        b.admin_called_by = request.user if called else None
        b.save(update_fields=['admin_called_at', 'admin_called_by'])
        return Response({'called_at': b.admin_called_at, 'called_by': _admin_name(b.admin_called_by)})


# ─────────────────────────────────────────────────────────────────────────────
# BookingReceiptView  — GST-compliant per-booking receipt
# ─────────────────────────────────────────────────────────────────────────────

class BookingReceiptView(APIView):
    """Structured, GST-compliant receipt for a paid booking.

    Shows taxable value and GST separately, the SAC code for the taxable
    service lines, and marks the doctor consultation fee as a GST-exempt
    healthcare service. Readable by the booking's patient, the hospital's staff,
    or an admin. This is the data source for any PDF/printable receipt.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        booking = (Booking.objects
                   .select_related('doctor', 'hospital', 'user', 'payment',
                                   'appointment_pass')
                   .filter(pk=pk).first())
        if booking is None:
            return Response({'message': 'Booking not found.'}, status=404)

        # Access: owner, the booking's hospital staff, or admin.
        is_owner = booking.user_id == request.user.id
        is_admin = getattr(request.user, 'role', '') == 'admin'
        # `role == 'hospital'` guard, which every sibling ownership check in the
        # codebase applies (hospitals._is_owner_or_admin, permissions.
        # IsDoctorOwnerHospitalOrAdmin, scans._may_see_report) and this one did
        # not. User.last_name only means "the hospital I manage" for a hospital
        # account; on any other role a numeric value there is meaningless and
        # must not be read as a hospital id.
        staff_hospital = None
        if getattr(request.user, 'role', '') == 'hospital':
            try:
                staff_hospital = int(request.user.last_name)
            except (ValueError, TypeError, AttributeError):
                staff_hospital = None
        if not (is_owner or is_admin or staff_hospital == booking.hospital_id):
            return Response({'message': 'Access denied.'}, status=403)

        payment = getattr(booking, 'payment', None)
        if payment is None:
            return Response({'message': 'No payment on this booking.'}, status=404)

        # Payments from before the fee split carry only a total (migration 0005
        # left every component at 0). Itemised, that reads as ₹0 GST on a
        # taxable amount under our GSTIN — a wrong tax document — so issue none.
        if payment.final_amount > 0 and not any((
                payment.doctor_fee, payment.platform_fee,
                payment.gateway_fee, payment.gst_amount)):
            return Response({'message': 'No itemised receipt is available for this booking.'},
                            status=404)

        # An Appointment Pass shows up on two receipts: the one that BOUGHT it
        # (where ₹35 replaces the service fee) and each free visit redeemed
        # against it (where the service fee is ₹0 and was paid for earlier).
        ap        = booking.appointment_pass
        bought    = ap is not None and ap.source_booking_id == booking.id
        redeemed  = ap is not None and not bought

        gst_pct = f'{(GST_RATE * 100).normalize()}%'
        # payment.doctor_fee carries any priority fee (it is owed to the
        # provider), but only the consultation part of it is GST-exempt.
        taxable = payment.platform_fee + payment.gateway_fee + payment.priority_fee
        line_items = [
            {
                'description':   'Doctor Consultation Fee',
                'sac_code':      None,
                'taxable_value': str(payment.doctor_fee - payment.priority_fee),
                'gst_rate':      '0%',
                'gst_amount':    '0.00',
                'note':          'Healthcare service — GST exempt',
            },
            {
                'description':   (f'Appointment Pass — {ap.total_bookings} visits, '
                                  f'valid to {ap.expires_at:%d %b %Y}') if bought
                                 else 'Platform Fee',
                'sac_code':      SAC_CODE,
                'taxable_value': str(payment.platform_fee),
                'gst_rate':      gst_pct,
                'gst_amount':    None,   # GST is charged on the combined taxable value below
            },
            {
                'description':   'Payment Gateway Fee',
                'sac_code':      SAC_CODE,
                'taxable_value': str(payment.gateway_fee),
                'gst_rate':      gst_pct,
                'gst_amount':    None,
            },
        ]
        if payment.priority_fee:
            line_items.append({
                'description':   'Priority Booking Fee',
                'sac_code':      SAC_CODE,
                'taxable_value': str(payment.priority_fee),
                'gst_rate':      gst_pct,
                'gst_amount':    None,
            })

        return Response({
            'seller': {
                'name':  'TokenWalla',
                'gstin': settings.TOKENWALLA_GSTIN or None,
            },
            'receipt_no':  f'TW-{payment.id:06d}',
            'issued_at':   timezone.localtime(payment.created).strftime('%d %b %Y, %I:%M %p'),
            'payment_id':  payment.payment_id,
            'order_id':    payment.order_id,
            'status':      payment.status,
            'booking': {
                'id':        booking.id,
                'token':     booking.token,
                'doctor':    booking.provider_name,
                'hospital':  booking.hospital.name,
                'date':      str(booking.date),
                'slot':      booking.slot,
                'patient':   booking.patient_display_name,
            },
            'line_items':    line_items,
            # Which side of a pass this receipt is. `redeemed` is why a ₹0.00
            # total is legitimate rather than a broken payment.
            'pass':          ({**serialize_pass(ap),
                               'role': 'purchase' if bought else 'redeemed'}
                              if ap else None),
            'note':          ('Service fee already paid on Appointment Pass '
                              f'#{ap.id}.') if redeemed else '',
            'taxable_value': str(taxable),          # GST-taxable portion (platform + gateway + priority)
            'gst': {
                'rate':   gst_pct,
                'amount': str(payment.gst_amount),
            },
            'total': str(payment.final_amount),
        })


# ─────────────────────────────────────────────────────────────────────────────
# Doctor payouts — MANUAL. Staff wire the money themselves (own bank account)
# and mark it paid here; there is no gateway payout API involved.
# ─────────────────────────────────────────────────────────────────────────────

def _payout_row(provider_name, hospital_name, target, pay_to, amount, *,
                doctor_id=None, center_id=None, doctor=None):
    """One row of the admin payouts table.

    `target` is whoever the money is actually wired to — a Doctor, the hospital
    employing them, or a scanning centre. All three carry identically named
    payout fields, which is why this function does not care which it got.

    `payee_key` exists because `doctor_id` is null on a centre row: the admin
    page needs one stable identifier to key the table and to disable the button
    it just clicked.
    """
    from decimal import Decimal, ROUND_HALF_UP
    from payments.payout_utils import choose_mode

    mode = choose_mode(target)
    # When the account this row pays into last changed (ROADMAP 65b): the
    # target's own stamp and, for a doctor row, the doctor's — flipping
    # payout_to_hospital redirects the money too. The screen flags it for 7
    # days so a swapped account is checked before money is wired to it.
    stamps = [getattr(target, 'payout_details_changed_at', None),
              getattr(doctor, 'payout_details_changed_at', None) if doctor else None]
    stamps = [t for t in stamps if t]
    changed_at = max(stamps).isoformat() if stamps else None
    return {
        'payee_key':      f'center:{center_id}' if center_id else f'doctor:{doctor_id}',
        'doctor_id':      doctor_id,
        'center_id':      center_id,
        # Kept as `doctor_name` so the existing admin table keeps rendering; for
        # a centre row it holds the centre's name, which is what that column
        # means there.
        'doctor_name':    provider_name,
        'hospital_name':  hospital_name,
        'pay_to':         pay_to,
        'recipient_name': target.account_holder_name or target.name,
        'mode':           mode,
        # Where to actually send it — staff wire this by hand, so the page has
        # to show the account, not just the rail.
        'upi_vpa':        (target.upi_vpa or '').strip() if mode == 'UPI' else '',
        'bank_name':      (target.bank_name or '').strip() if mode == 'IMPS' else '',
        'account_number': (target.bank_account_number or '').strip() if mode == 'IMPS' else '',
        'ifsc':           (target.ifsc or '').strip() if mode == 'IMPS' else '',
        'pending_amount': str(amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        'payout_changed_at': changed_at,
    }


def _live_queue_held():
    """Per hospital: live-queue ₹5 shares waiting for a payout account, and the
    day the oldest is dropped. Read-only, from the same rows run_daily_payouts
    ledgers; a hospital that has since added an account moves to Payouts tonight."""
    from collections import OrderedDict
    from decimal import Decimal
    from payments.incentive_utils import STAFF_NAME_WINDOW_DAYS
    from payments.models import LiveQueuePurchase
    from payments.payout_utils import choose_mode
    held = OrderedDict()
    for p in (LiveQueuePurchase.objects.filter(ledgered_at__isnull=True)
              .select_related('booking__hospital').order_by('created')):
        h = p.booking.hospital
        if choose_mode(h) is not None:
            continue          # has an account: tonight's run credits it, so not held
        row = held.setdefault(h.id, {
            'hospital_id': h.id, 'hospital_name': h.name, 'amount': Decimal('0.00'), 'count': 0,
            'drops_on': str(timezone.localtime(p.created).date()
                            + timedelta(days=STAFF_NAME_WINDOW_DAYS))})
        row['amount'] += p.hospital_share
        row['count'] += 1
    return [{**r, 'amount': str(r['amount'])} for r in held.values()]


class PendingPayoutsView(APIView):
    """Admin-only: which providers currently have money owed to them.

    Aggregates unbatched DoctorLedger rows (earnings minus any absence-refund
    clawbacks) for BOTH payee kinds — doctors and scanning centres. Only
    positive net balances are shown: a provider whose clawbacks currently
    exceed their earnings owes nothing yet.

    The two groupings are separate `values()` queries rather than one, because a
    single grouping on both columns would emit a `(None, None)`-shaped key for
    whichever side is null and silently merge unrelated providers.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from django.db.models import Sum
        from doctors.models import Doctor
        from hospitals.models import Hospital
        from payments.models import DoctorLedger
        from payments.payout_utils import payout_target

        unbatched = DoctorLedger.objects.filter(payout_batch__isnull=True).order_by()
        rows = []

        doctor_totals = (unbatched.filter(doctor__isnull=False)
                         .values('doctor_id').annotate(pending_amount=Sum('amount')))
        for row in doctor_totals:
            amount = row['pending_amount']
            if amount is None or amount <= 0:
                continue
            doctor = (Doctor.objects.select_related('hospital')
                      .get(pk=row['doctor_id']))
            target = payout_target(doctor)
            rows.append(_payout_row(
                doctor.name,
                doctor.hospital.name if doctor.hospital_id else None,
                target,
                'hospital' if target is not doctor else 'doctor',
                amount,
                doctor_id=doctor.id,
                doctor=doctor,
            ))

        # A scanning centre is its own payout target: Hospital already carries
        # the payout fields, and there is no centre equivalent of a salaried
        # doctor's payout_to_hospital redirect.
        center_totals = (unbatched.filter(center__isnull=False)
                         .values('center_id').annotate(pending_amount=Sum('amount')))
        for row in center_totals:
            amount = row['pending_amount']
            if amount is None or amount <= 0:
                continue
            center = Hospital.objects.get(pk=row['center_id'])
            rows.append(_payout_row(
                center.name, None, center, 'center', amount, center_id=center.id,
            ))

        rows.sort(key=lambda r: r['doctor_name'])
        # Additive (ROADMAP 104): hospitals' ₹5 live-queue shares not yet owed
        # because there is nowhere to send them. They are dropped at ₹0 after
        # STAFF_NAME_WINDOW_DAYS, so each row says on which day.
        return Response({'payouts': rows, 'live_queue_held': _live_queue_held()})


class MarkPayoutPaidView(APIView):
    """Admin-only: record that a provider's pending balance was paid manually.

    Takes `doctor_id` OR `center_id` — a scanning centre is paid the same way a
    doctor is, from the same ledger. Locks and batches that payee's
    currently-unbatched ledger rows into one PayoutBatch(PROCESSED), and marks
    every booking behind those rows as payout-PAID. `reference` (optional) is a
    UTR / transaction note for reconciliation — nothing is sent anywhere; this
    only records that the transfer already happened outside the app.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        from decimal import Decimal
        from django.utils import timezone
        from doctors.models import Doctor
        from hospitals.models import Hospital
        from payments.models import DoctorLedger, PayoutBatch
        from payments.payout_utils import payout_target, choose_mode

        doctor_id = request.data.get('doctor_id')
        center_id = request.data.get('center_id')
        # Exactly one, mirroring the ledger's own constraint. Accepting both
        # would have to pick a winner, and picking the wrong one pays the wrong
        # account and closes out the other's ledger rows.
        if bool(doctor_id) == bool(center_id):
            return Response(
                {'message': 'Send exactly one of doctor_id or center_id.'}, status=400)

        doctor = center = None
        if doctor_id:
            try:
                doctor = Doctor.objects.select_related('hospital').get(pk=doctor_id)
            except (Doctor.DoesNotExist, ValueError, TypeError):
                return Response({'message': 'Doctor not found.'}, status=404)
            target   = payout_target(doctor)
            payee_q  = {'doctor_id': doctor.id}
            batch_kw = {'doctor': doctor}
            idem_key = f'doctor_{doctor.id}'
        else:
            # No `sells_scans` gate: money ledgered while a centre sold scans is
            # still owed after it pauses them, and PendingPayoutsView lists it
            # regardless — the gate made it un-markable, so a wired payment
            # could never be recorded (and invited paying twice). A hospital
            # with no centre ledger rows gets "no pending payout" below.
            try:
                center = Hospital.objects.get(pk=center_id)
            except (Hospital.DoesNotExist, ValueError, TypeError):
                return Response({'message': 'Centre not found.'}, status=404)
            target   = center
            payee_q  = {'center_id': center.id}
            batch_kw = {'center': center}
            idem_key = f'center_{center.id}'

        reference = str(request.data.get('reference', '') or '').strip()[:100]

        expected = None
        raw_expected = request.data.get('expected_amount')
        if raw_expected not in (None, ''):
            from decimal import InvalidOperation
            try:
                expected = Decimal(str(raw_expected))
                if not expected.is_finite():
                    raise InvalidOperation
                expected = expected.quantize(Decimal('0.01'))
            except (InvalidOperation, ValueError, TypeError):
                return Response({'message': 'expected_amount must be a number.'}, status=400)

        with transaction.atomic():
            rows = list(
                DoctorLedger.objects
                .select_for_update()
                .filter(payout_batch__isnull=True, **payee_q)
            )
            total = sum((r.amount for r in rows), Decimal('0'))
            if not rows or total <= 0:
                return Response({'message': 'This provider has no pending payout.'}, status=400)

            # ROADMAP 64c: the rows are summed at click time, so a ledger row
            # run_daily_payouts wrote AFTER the admin opened the screen (and
            # wired the amount it showed) would be marked paid without being
            # paid. The screen sends what it showed; a mismatch is refused, as
            # MarkIncentivesPaidView already does. Optional, so a caller that
            # doesn't send it behaves exactly as before.
            if expected is not None and total.quantize(Decimal('0.01')) != expected:
                return Response(
                    {'message': 'The amount owed has changed. Reload and check it again.',
                     'current_amount': str(total.quantize(Decimal('0.01')))},
                    status=409)

            mode = choose_mode(target) or PayoutBatch.OTHER
            idem = f'manual_{idem_key}_{timezone.now():%Y%m%d%H%M%S}'

            batch = PayoutBatch.objects.create(
                total_amount=total, payout_mode=mode,
                status=PayoutBatch.PROCESSED,
                razorpay_payout_id=reference,
                idempotency_key=idem,
                **batch_kw,
            )
            entry_ids = [r.id for r in rows]
            DoctorLedger.objects.filter(id__in=entry_ids).update(payout_batch=batch)

            # Only bookings whose EARNING was settled here. A booking whose
            # sole row in this batch is an ABSENCE_REFUND clawback was never
            # credited: record_absence_refund writes the negative row and
            # deliberately leaves doctor_payout_status PENDING, waiting for the
            # cron to write the matching +fee row.
            #
            # Marking it PAID here removed it from that cron's
            # `status=COMPLETED, doctor_payout_status=PENDING` filter forever,
            # so the +fee row was never written and the doctor was docked the
            # fee with nothing to net it against — short by exactly one
            # consultation fee, silently and permanently. Leaving it PENDING
            # lets the cron write the earning, which nets to zero across the
            # two batches.
            booking_ids = [r.booking_id for r in rows
                           if r.booking_id and r.reason in DoctorLedger.EARNINGS]
            Booking.objects.filter(id__in=booking_ids).update(
                doctor_payout_status=Booking.PAYOUT_PAID)

        logger.info('Payout batch %s: %s paid ₹%s manually (ref=%s)',
                    batch.id, batch.payee_label, total, reference or '—')

        # Tell the provider their money went out. Best-effort and off the
        # request thread: the payout is already recorded, so a slow or failing
        # Meta call must never fail the admin's "mark paid" action.
        # The FKs are attached from objects already fetched here so the
        # background thread doesn't lazy-load them on its own connection.
        batch.doctor = doctor
        batch.center = center
        _notify_doctor_payout_async(batch)

        return Response({
            'success': True,
            'batch_id': batch.id,
            'doctor_id': doctor.id if doctor else None,
            'center_id': center.id if center else None,
            'amount_paid': str(total),
        })

# ─────────────────────────────────────────────────────────────────────────────
# Staff incentive payouts (ROADMAP 60) — manual, like the doctor payouts
# ─────────────────────────────────────────────────────────────────────────────

class PendingIncentivesView(APIView):
    """Admin-only: per hospital, the staff incentive currently owed and to whom."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from decimal import Decimal
        from django.db.models import Count, Sum
        from hospitals.models import Hospital
        from payments.incentive_utils import cycle_days, next_payout, unpaid_incentives

        # One row per PERSON (ROADMAP 69): the hospital's main payee
        # (staff_id null) and each extra staff member are paid separately.
        totals = (unpaid_incentives().order_by()
                  .values('hospital_id', 'staff_id').annotate(n=Count('id'), total=Sum('amount')))
        hospitals = Hospital.objects.in_bulk([t['hospital_id'] for t in totals])
        from hospitals.models import HospitalStaff
        people = HospitalStaff.objects.in_bulk([t['staff_id'] for t in totals if t['staff_id']])
        rows = []
        for t in totals:
            h = hospitals[t['hospital_id']]
            s = people.get(t['staff_id'])
            next_date, due = next_payout(h)
            rows.append({
                'hospital_id':    h.id,
                'hospital_name':  h.name,
                'staff_id':       t['staff_id'],
                'count':          t['n'],
                'amount':         str(t['total'].quantize(Decimal('0.01'))),
                'payee_name':     s.name if s else h.incentive_name,
                'payee_upi':      s.upi if s else h.incentive_upi,
                'payee_phone':    s.phone if s else h.incentive_phone,
                'payee_removed':  bool(s and s.deleted_at),
                'upi_changed_at': s.upi_changed_at if s else h.incentive_upi_changed_at,
                'frequency':        h.incentive_frequency,
                'frequency_days':   cycle_days(h),
                'next_payout_date': str(next_date) if next_date else None,
                'due':              due,
            })
        rows.sort(key=lambda r: (r['hospital_name'], r['staff_id'] or 0))
        return Response({'incentives': rows})


class MarkIncentivesPaidView(APIView):
    """Admin-only: record that a hospital's staff incentive was paid by hand.

    `{hospital_id, staff_id?, utr, expected_amount}`. `staff_id` names the person
    being paid (ROADMAP 69); absent or null means the hospital's main payee, so a
    screen that predates staff still pays exactly who it showed. The amount is NEVER taken from the
    request: the unpaid rows are re-summed under a lock and `expected_amount` is
    only compared with that sum, so a stale screen cannot stamp money it did not
    show (409). A blank `utr` is refused. Nothing is sent anywhere; this records
    a transfer that already happened.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        from decimal import Decimal, InvalidOperation
        from django.core.exceptions import ObjectDoesNotExist
        from hospitals.models import Hospital
        from payments.incentive_utils import unpaid_incentives
        from payments.models import StaffIncentive

        try:
            hospital = Hospital.objects.get(pk=request.data.get('hospital_id'))
        except (Hospital.DoesNotExist, ValueError, TypeError):
            return Response({'message': 'Hospital not found.'}, status=404)

        staff = None
        if request.data.get('staff_id') not in (None, ''):
            try:
                staff = hospital.desk_staff.get(pk=request.data.get('staff_id'))
            except (ObjectDoesNotExist, ValueError, TypeError):
                return Response({'message': 'Staff member not found.'}, status=404)

        utr = str(request.data.get('utr') or '').strip()[:100]
        if not utr:
            return Response({'message': 'Enter the UTR of the payment.'}, status=400)

        try:
            expected = Decimal(str(request.data.get('expected_amount')))
            if not expected.is_finite():
                raise InvalidOperation
        except (InvalidOperation, ValueError, TypeError):
            return Response({'message': 'expected_amount is required.'}, status=400)

        with transaction.atomic():
            # Lock only the incentive rows (the subquery's tables are not locked).
            rows = list(
                StaffIncentive.objects.select_for_update()
                .filter(pk__in=unpaid_incentives().filter(hospital=hospital, staff=staff).values('pk')))
            total = sum((r.amount for r in rows), Decimal('0'))
            if not rows:
                return Response({'message': 'This hospital has no incentive owed.'}, status=400)
            if total != expected.quantize(Decimal('0.01')):
                return Response(
                    {'message': 'The amount owed has changed. Reload and check it again.',
                     'current_amount': str(total)}, status=409)
            StaffIncentive.objects.filter(pk__in=[r.pk for r in rows]).update(
                paid_at=timezone.now(), utr=utr)

        logger.info('Staff incentive: hospital %s staff %s paid ₹%s (%s rows, utr=%s)',
                    hospital.id, staff.id if staff else 'main', total, len(rows), utr)

        # Tell the staff person, best-effort and after the commit. Inline rather
        # than on a thread (the sender's own timeout bounds it): a failed or slow
        # WhatsApp must never fail or undo a payment that already happened.
        try:
            from notifications.whatsapp import send_staff_incentive_paid
            send_staff_incentive_paid(hospital, total, len(rows), utr, staff=staff)
        except Exception as exc:
            logger.warning('Staff incentive WhatsApp failed for hospital %s: %s', hospital.id, exc)
        return Response({'success': True, 'hospital_id': hospital.id,
                         'staff_id': staff.id if staff else None,
                         'amount_paid': str(total), 'count': len(rows)})


def _incentive_person(hospital, raw, allow_removed=True):
    """(ok, staff) for an admin `staff_id`: '', None or 'main' = main payee.

    `allow_removed=False` refuses a deleted person (reassigning to them)."""
    if raw in (None, '', 'main', 'null'):
        return True, None
    try:
        people = hospital.desk_staff if allow_removed else hospital.desk_staff.filter(deleted_at__isnull=True)
        return True, people.get(pk=int(raw))
    except Exception:
        return False, None


class IncentiveDetailView(APIView):
    """Admin-only: every incentive row behind one person's figure (ROADMAP 71).

    GET /api/payment/incentives/detail/?hospital_id=&staff_id=  (staff_id
    absent/'main' = the main payee). Last 120 days by booking date, newest
    first, each with WHO handled the booking, so the unpaid total on the
    Payouts row can be checked booking by booking before the transfer. The
    patient appears by first name only; no mobile, no full name.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from datetime import timedelta
        from decimal import Decimal
        from hospitals.models import Hospital
        from payments.incentive_utils import earned_incentives, waiting_rewards
        from payments.models import StaffIncentive

        try:
            hospital = Hospital.objects.get(pk=request.query_params.get('hospital_id'))
        except (Hospital.DoesNotExist, ValueError, TypeError):
            return Response({'message': 'Hospital not found.'}, status=404)
        ok, staff = _incentive_person(hospital, request.query_params.get('staff_id'))
        if not ok:
            return Response({'message': 'Staff member not found.'}, status=404)

        since = timezone.localdate() - timedelta(days=120)
        earned_ids = set(earned_incentives().filter(hospital=hospital, staff=staff,
                                                    booking__date__gte=since)
                         .values_list('pk', flat=True))
        rows = (StaffIncentive.objects.filter(hospital=hospital, staff=staff, booking__date__gte=since)
                .select_related('booking', 'booking__doctor', 'booking__scan', 'booking__user')
                .order_by('-booking__date', '-booking__id'))
        out = []
        for r in rows:
            b = r.booking
            if r.pk in earned_ids:
                state = 'PAID' if r.paid_at else 'UNPAID'
            else:
                state = 'ZERO' if r.amount == 0 else 'REFUNDED'
            first = (b.patient_display_name or '').split(' ')[0]
            out.append({
                'booking_id': b.id, 'token': b.token, 'date': str(b.date), 'slot': b.slot,
                'provider': b.provider_name, 'patient_first_name': first,
                'amount': str(r.amount.quantize(Decimal('0.01'))), 'state': state,
                'paid_at': r.paid_at, 'utr': r.utr,
            })
        # Completed, not yet in the nightly ledger (ROADMAP 85d): listed so a
        # wrong pick can be moved today. WAITING is left out of unpaid_amount,
        # which must still match the Payouts row it is checked against.
        for b in (waiting_rewards(hospital.pk).filter(completed_by_staff=staff, date__gte=since)
                  .select_related('doctor', 'scan', 'user')):
            out.append({
                'booking_id': b.id, 'token': b.token, 'date': str(b.date), 'slot': b.slot,
                'provider': b.provider_name,
                'patient_first_name': (b.patient_display_name or '').split(' ')[0],
                'amount': str(b.rate.quantize(Decimal('0.01'))), 'state': 'WAITING',
                'paid_at': None, 'utr': '',
            })
        out.sort(key=lambda o: (o['date'], o['booking_id']), reverse=True)
        unpaid = sum((Decimal(o['amount']) for o in out if o['state'] == 'UNPAID'), Decimal('0'))
        return Response({
            'hospital_id': hospital.id, 'hospital_name': hospital.name,
            'staff_id': staff.id if staff else None,
            'payee_name': staff.name if staff else (hospital.incentive_name or 'Main desk'),
            'payee_upi': staff.upi if staff else hospital.incentive_upi,
            'payee_phone': staff.phone if staff else hospital.incentive_phone,
            'removed': bool(staff and staff.deleted_at),
            'unpaid_amount': str(unpaid.quantize(Decimal('0.01'))),
            'rows': out,
            # Everyone this booking could be moved to (the reassign dropdown).
            'people': [{'staff_id': None, 'name': hospital.incentive_name or 'Main desk'}] + [
                {'staff_id': p.id, 'name': p.name}
                for p in hospital.desk_staff.filter(deleted_at__isnull=True)],
        })


class IncentiveLeaderboardView(APIView):
    """Admin-only: every hospital's desk staff, ranked by what they earned.

    GET /api/payment/incentives/leaderboard/?period=week|month|all (default
    month; by booking date, week from Monday). One card per hospital: the main
    desk payee plus every HospitalStaff row, removed people included and
    flagged. `bookings` counts the bookings that earned money: ₹0 rows (written
    while STAFF_INCENTIVE_ENABLED was off, or stamped ₹0 by a cron without the
    flag) and refunded ones count for nothing, the `earned_incentives` rule, so
    counts and `unpaid` match Payouts.
    Read-only: staff are edited through /api/hospitals/<pk>/staff/, paid
    through Payouts.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from datetime import timedelta
        from decimal import Decimal
        from django.db.models import Count, Min, Q, Sum
        from hospitals.models import Hospital, HospitalStaff
        from payments.incentive_utils import earned_incentives

        period = request.query_params.get('period', 'month')
        today = timezone.localdate()
        since = {'week': today - timedelta(days=today.weekday()),
                 'month': today.replace(day=1), 'all': None}.get(period, 'bad')
        if since == 'bad':
            return Response({'message': 'period must be week, month or all.'}, status=400)

        rows = earned_incentives()
        if since:
            rows = rows.filter(booking__date__gte=since)
        zero = Decimal('0')
        totals = {(t['hospital_id'], t['staff_id']): t for t in (
            rows.order_by().values('hospital_id', 'staff_id').annotate(
                n=Count('id', distinct=True), earned=Sum('amount'),
                paid=Sum('amount', filter=Q(paid_at__isnull=False))))}

        # Completed since the last nightly run (ROADMAP 85d): shown at once, kept
        # apart from earned/paid/unpaid so those still match Payouts.
        from payments.incentive_utils import (STAFF_NAME_WINDOW_DAYS, missed_run, saved_rate,
                                              unnamed_held, waiting_rewards)
        waiting = waiting_rewards()
        # A reward a nightly run should already have recorded means a run was
        # missed (Railway unpaid 21-24 Nov did exactly this): say so on the page
        # instead of promising "tonight". Daily Ops says it too.
        missed_n, oldest_waiting = missed_run(today)
        run_missed = bool(missed_n)
        if since:
            waiting = waiting.filter(date__gte=since)
        waits = {(w['hospital_id'], w['completed_by_staff_id']): w for w in (
            waiting.order_by().values('hospital_id', 'completed_by_staff_id')
            .annotate(n=Count('id'), total=Sum('rate')))}

        # Held for a name (STAFF_NAMED_ONLY): nobody's yet, dropped at ₹0 after
        # STAFF_NAME_WINDOW_DAYS, so shown whatever the period. Empty while off.
        held = {u['hospital_id']: u for u in (
            unnamed_held().order_by().values('hospital_id')
            .annotate(n=Count('id'), total=Sum(saved_rate()), oldest=Min('date')))}

        def money(v):
            return str((v or zero).quantize(Decimal('0.01')))

        def person(h, s):
            t = totals.get((h.id, s.id if s else None), {})
            w = waits.get((h.id, s.id if s else None), {})
            earned, paid = t.get('earned') or zero, t.get('paid') or zero
            return {
                'staff_id': s.id if s else None,
                'name': s.name if s else (h.incentive_name or 'Main desk'),
                'main_desk': s is None,
                'phone': s.phone if s else h.incentive_phone,
                'upi': s.upi if s else h.incentive_upi,
                'removed': bool(s and s.deleted_at),
                'active': s.active if s else True,
                'bookings': t.get('n', 0),
                'earned': money(earned), 'paid': money(paid), 'unpaid': money(earned - paid),
                'waiting_count': w.get('n', 0), 'waiting_amount': money(w.get('total')),
            }

        staff_by_h = {}
        for s in HospitalStaff.objects.all():
            staff_by_h.setdefault(s.hospital_id, []).append(s)
        out = []
        for h in Hospital.objects.exclude(status='rejected').order_by('name'):
            people = [person(h, None)] + [person(h, s) for s in staff_by_h.get(h.id, [])]
            # The main desk only shows when it is set up or has earned something.
            if not (h.incentive_name or h.incentive_upi or people[0]['bookings']
                    or people[0]['waiting_count']):
                people = people[1:]
            # Ranked by ledger + just completed, so a reward counts the moment
            # the token is completed; earned/paid/unpaid stay the ledger's.
            people.sort(key=lambda p: (-(Decimal(p['earned']) + Decimal(p['waiting_amount'])),
                                       -(p['bookings'] + p['waiting_count']), p['name'].lower()))
            u = held.get(h.id, {})
            out.append({
                'hospital_id': h.id, 'hospital_name': h.name, 'city': h.city,
                'earned': money(sum((Decimal(p['earned']) for p in people), zero)),
                'bookings': sum(p['bookings'] for p in people),
                'waiting_count': sum(p['waiting_count'] for p in people),
                'waiting_amount': money(sum((Decimal(p['waiting_amount']) for p in people), zero)),
                'unnamed_count': u.get('n', 0),
                'unnamed_amount': money(u.get('total')),
                # The last day the oldest one can still be named.
                'unnamed_name_by': (str(u['oldest'] + timedelta(days=STAFF_NAME_WINDOW_DAYS))
                                    if u else None),
                'staff': people,
            })
        out.sort(key=lambda c: (-(Decimal(c['earned']) + Decimal(c['waiting_amount'])),
                                -(c['bookings'] + c['waiting_count']), c['hospital_name'].lower()))
        return Response({'period': period, 'since': str(since) if since else None,
                         'run_missed': run_missed,
                         'oldest_waiting': str(oldest_waiting) if run_missed else None,
                         'hospitals': out})


class ReassignIncentiveView(APIView):
    """Admin-only: credit a booking to the person who really handled it.

    POST {booking_id, staff_id|null}. The desk popup has no PIN (ROADMAP 71), so
    a wrong name will be picked sometimes; this fixes it before the money goes
    out. Refused once that booking's incentive is paid (the money already left
    to someone; settle that by hand). The person must belong to the booking's
    hospital. Moves the booking's `completed_by_staff` and, when the nightly run
    has already written it, the unpaid incentive row, together under a lock.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        from payments.models import StaffIncentive
        try:
            booking_id = int(request.data.get('booking_id'))
        except (ValueError, TypeError):
            return Response({'message': 'booking_id is required.'}, status=400)
        with transaction.atomic():
            try:
                booking = Booking.objects.select_for_update().select_related('hospital').get(pk=booking_id)
            except Booking.DoesNotExist:
                return Response({'message': 'Booking not found.'}, status=404)
            ok, staff = _incentive_person(booking.hospital, request.data.get('staff_id'), allow_removed=False)
            if not ok:
                return Response({'message': 'Staff member not found.'}, status=404)
            upi = staff.upi if staff else booking.hospital.incentive_upi
            if not (upi or '').strip():
                who = staff.name if staff else (booking.hospital.incentive_name or 'the main desk')
                return Response({'message': f'Add a UPI for {who} first, so there is somewhere to pay it.'},
                                status=400)
            row = StaffIncentive.objects.select_for_update().filter(booking=booking).first()
            if row and row.paid_at:
                return Response({'message': 'This booking\'s incentive is already paid; it cannot be moved.'},
                                status=409)
            before = booking.completed_by_staff_id
            Booking.objects.filter(pk=booking.pk).update(completed_by_staff=staff)
            if row:
                StaffIncentive.objects.filter(pk=row.pk).update(staff=staff)
        logger.info('Staff incentive: booking %s moved from staff %s to %s by admin %s',
                    booking.id, before or 'main', staff.id if staff else 'main', request.user.id)
        return Response({'success': True, 'booking_id': booking.id,
                         'staff_id': staff.id if staff else None})


# ─────────────────────────────────────────────────────────────────────────────
# Daily ops summary — the one screen checked before deciding what to do today
# ─────────────────────────────────────────────────────────────────────────────

class DailyOpsSummaryView(APIView):
    """Admin-only, READ-ONLY snapshot of today: bookings, money collected,
    what's owed to doctors, and anything that needs a human.

    Payouts are manual by design, so this exists to make the daily human check
    fast — it never moves money and never writes a row. The heavy lifting is in
    payments/daily_ops.py so the numbers are testable without HTTP.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from payments.daily_ops import build_daily_summary
        return Response(build_daily_summary(gateway=True))


class PaidNoTokenView(APIView):
    """Admin-only, READ-ONLY: patients whose money Razorpay took in the last
    `days` (default 30) but who have no token — no booking, reschedule or
    refund on our side for that payment (ROADMAP 76b). It never moves money:
    a refund or a hand-made booking is done by Vishnu, as before.

    Razorpay is the only record of these payments (verify never wrote a row),
    so this asks the gateway, then drops every payment we did handle.
    """
    permission_classes = [IsAuthenticated, IsAdmin]
    GRACE = timedelta(minutes=10)   # a checkout still verifying is not stranded

    def get(self, request):
        from payments.models import (LiveQueuePurchase, PaidNoTokenDone, Payment, PaymentClaim,
                                     ReschedulePayment)
        from payments.razorpay_utils import order_notes, recent_paid_payments
        from doctors.models import Doctor
        from scans.models import Scan
        from users.models import User

        try:
            days = min(max(int(request.query_params.get('days', 30)), 1), 90)
        except ValueError:
            days = 30
        now = timezone.now()
        try:
            paid = recent_paid_payments((now - timedelta(days=days)).timestamp())
            cutoff = (now - self.GRACE).timestamp()
            ids = [p['payment_id'] for p in paid if p['created_at'] <= cutoff]
            handled = (set(Payment.objects.filter(payment_id__in=ids).values_list('payment_id', flat=True))
                       | set(ReschedulePayment.objects.filter(payment_id__in=ids).values_list('payment_id', flat=True))
                       | set(PaymentClaim.objects.filter(payment_id__in=ids).values_list('payment_id', flat=True))
                       | set(LiveQueuePurchase.objects.filter(payment_id__in=ids).values_list('payment_id', flat=True)))
            stranded = [p for p in paid if p['payment_id'] in ids and p['payment_id'] not in handled]
            # Rows an admin already dealt with (ROADMAP 76d) leave the list.
            done = set(PaidNoTokenDone.objects.filter(
                order_id__in=[p['order_id'] for p in stranded]).values_list('order_id', flat=True))
            stranded = [p for p in stranded if p['order_id'] not in done]
            for p in stranded:
                p['notes'] = order_notes(p['order_id'])
        except Exception as exc:
            logger.error('Paid-no-token check failed: %s', exc)
            return Response({'message': 'Could not reach Razorpay. Try again.'}, status=502)

        rows = []
        for p in sorted(stranded, key=lambda p: -p['created_at']):
            n = p['notes']
            user = User.objects.filter(pk=n.get('user_id') or n.get('shop_id') or None).first()
            doctor = Doctor.objects.select_related('hospital').filter(pk=n.get('doctor_id') or None).first()
            scan = Scan.objects.select_related('center').filter(pk=n.get('scan_id') or None).first()
            if p['status'] == 'authorized':
                state = 'Not captured. Razorpay returns it to the patient on its own in a few days.'
            elif p['refunded'] >= p['amount']:
                state = 'Refunded.'
            elif p['refunded'] > 0:
                state = f'Part refunded (₹{p["refunded"]}). Check it.'
            else:
                state = 'Money taken. Refund it in Razorpay or book the token by hand.'
            rows.append({
                'payment_id':  p['payment_id'],
                'order_id':    p['order_id'],
                'paid_at':     datetime.fromtimestamp(p['created_at'], tz=timezone.get_current_timezone()).isoformat(),
                'amount':      str(p['amount']),
                'refunded':    str(p['refunded']),
                'needs_action': p['status'] == 'captured' and p['refunded'] < p['amount'],
                'state':       state,
                'what':        ('Booking' if n.get('plan') == 'booking'
                             else 'Live queue' if n.get('plan') == 'live_queue' else 'Reschedule'),
                'patient_name':   n.get('patient_name') or (user and (user.get_full_name() or user.username)) or '',
                'patient_mobile': n.get('patient_mobile') or (user and user.mobile) or p['contact'],
                'provider':    (doctor and doctor.name) or (scan and scan.name) or '',
                'hospital':    (doctor and doctor.hospital.name) or (scan and scan.center.name) or '',
                # Additive (ROADMAP 76c): what the patient picked, and whether
                # the Book button can make the token. Older orders hold no date.
                'date':        n.get('date') or '',
                'slot':        n.get('slot') or '',
                'can_book':    bool(n.get('date') and n.get('slot') and p['refunded'] == 0
                                    and (n.get('plan') == 'booking'
                                         or (n.get('plan') == 'reschedule' and n.get('booking_id')))),
            })
        return Response({
            'days': days, 'count': len(rows), 'payments': rows,
            # Additive (ROADMAP 76d): still needing a refund or a token, and
            # dealt with (booked, refunded or marked done) in the same window.
            'open': sum(1 for r in rows if r['needs_action']),
            'done': PaidNoTokenDone.objects.filter(done_at__gte=now - timedelta(days=days)).count(),
        })


def _book_from_notes(request, order_id):
    """Make the token for a paid order from its own notes (ROADMAP 76c/76e):
    the date and slot saved at create-order, the payer in `user_id`. Runs verify
    as the payer, so it gets the same capture, price check, slot lock, refund-if-
    full and WhatsApp as any booking, and is idempotent with the patient's own
    verify. Returns a Response; 502 means Razorpay couldn't be reached."""
    from payments.razorpay_utils import order_notes
    from users.models import User
    try:
        notes = order_notes(order_id)
    except Exception as exc:
        logger.error('Book from notes: could not read order %s: %s', order_id, exc)
        return Response({'success': False, 'message': 'Could not reach Razorpay. Try again.'},
                        status=502)
    plan = notes.get('plan')
    if plan == 'live_queue':
        # The paid live queue (ROADMAP 104): unlock it as the payer. Never a booking.
        payer = User.objects.filter(pk=notes.get('user_id') or None).first()
        if payer is None or not notes.get('live_queue'):
            return Response({'success': False,
                             'message': 'This payment cannot be settled. Refund it in Razorpay.'},
                            status=400)
        request.user = payer
        return VerifyPaymentView().verify_order(request, order_id, {}, via='')
    if (plan not in ('booking', 'reschedule') or not notes.get('date') or not notes.get('slot')
            or (plan == 'reschedule' and not notes.get('booking_id'))):
        return Response({'success': False,
                         'message': 'This payment has no date or slot saved. Refund it in Razorpay, '
                                    'or ask the patient and book by hand.'}, status=400)
    payer = User.objects.filter(pk=notes.get('user_id') or None).first()
    if payer is None:
        return Response({'success': False, 'message': 'The patient account is gone. Refund it in Razorpay.'},
                        status=400)
    # verify_order reads the payer off request.user, as the real verify does.
    request.user = payer
    if plan == 'reschedule':
        # A paid reschedule (ROADMAP 76g): move that booking, as its owner.
        return VerifyPaymentView().verify_order(
            request, order_id, {'booking_id': notes['booking_id'],
                                'date': notes['date'], 'slot': notes['slot']}, via='')
    return VerifyPaymentView().verify_order(
        request, order_id, {'date': notes['date'], 'slot': notes['slot'],
                            'bookedForName': notes.get('for_name', ''),
                            'bookedForMobile': notes.get('for_mobile', '')}, via='')


class BookPaidNoTokenView(APIView):
    """Admin-only (ROADMAP 76c): make the token for a paid order whose verify
    never arrived. Runs verify itself AS THE PAYER, so the token goes through
    the same capture, price check, slot lock, refund-if-full and WhatsApp as
    any booking, and a second press (or a late real verify) is idempotent.
    The date and slot come from the order notes, never from the admin."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        order_id = str(request.data.get('order_id') or '').strip()
        if not order_id:
            return Response({'success': False, 'message': 'Missing order_id.'}, status=400)
        admin = request.user
        logger.info('Admin %s is booking paid order %s.', admin.id, order_id)
        res = _book_from_notes(request, order_id)
        # Counted as done (ROADMAP 76d): booked, or refunded because the slot was gone.
        from payments.models import PaidNoTokenDone, PaymentClaim
        how = (PaidNoTokenDone.BOOKED if res.data.get('success')
               else PaidNoTokenDone.REFUNDED if PaymentClaim.objects.filter(
                   order_id=order_id, kind=PaymentClaim.REFUND).exists()
               else None)
        if how:
            PaidNoTokenDone.objects.get_or_create(order_id=order_id,
                                                  defaults={'how': how, 'done_by': admin})
        return res


class MarkPaidNoTokenDoneView(APIView):
    """Admin-only (ROADMAP 76d): "I refunded this in Razorpay, or booked it by
    hand". Takes the row off the Paid, no token list and counts it as done.
    Moves no money; pressing it twice is harmless."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        from payments.models import PaidNoTokenDone
        order_id = str(request.data.get('order_id') or '').strip()
        if not order_id:
            return Response({'success': False, 'message': 'Missing order_id.'}, status=400)
        PaidNoTokenDone.objects.get_or_create(
            order_id=order_id, defaults={'how': PaidNoTokenDone.MANUAL, 'done_by': request.user})
        logger.info('Admin %s marked paid-no-token order %s done.', request.user.id, order_id)
        return Response({'success': True})


_OWED_WHY = {
    'full': 'The slot filled up while they paid.',
    'duplicate': 'They had already paid for this slot.',
    'unavailable': 'The doctor or hospital was not available.',
    'provider_gone': 'The doctor was removed while they paid.',
    'reschedule_cap': 'They had used all their paid reschedules.',
    'not_confirmed': 'The booking was no longer confirmed.',
    'live_queue': 'The live queue could not be unlocked.',
    'pass_unavailable': 'Their Appointment Pass had no visits left.',
    'too_soon': 'The slot was too close to start.',
    'too_far': 'The date was too far ahead.',
    'on_leave': 'The doctor was on leave that day.',
    'closed_day': 'The clinic was closed that day.',
    'invalid_slot': 'That time was no longer one of the doctor\'s slots.',
    'priority_full': 'The priority seats were already taken.',
    'patient_account': 'The patient account could not book.',
}


class RefundsOwedView(APIView):
    """Admin-only, database only (no Razorpay call, so it works while Razorpay
    is down): refunds a patient was promised that Razorpay refused."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from payments.models import PaymentClaim
        claims = (PaymentClaim.objects.filter(kind=PaymentClaim.REFUND, razorpay_refund_id='',
                                              amount__gt=0)
                  .select_related('user').order_by('-created'))
        rows = [{
            'payment_id': c.payment_id, 'order_id': c.order_id, 'amount': str(c.amount),
            'reason': c.reason,
            'why': _OWED_WHY.get(c.reason, 'The booking could not be made.'),
            'created': c.created.isoformat(),
            'patient_name': (c.user.get_full_name() or c.user.username) if c.user else '',
            'patient_mobile': c.user.mobile if c.user else '',
        } for c in claims]
        return Response({'count': len(rows), 'refunds': rows})


class RefundsOwedDoneView(APIView):
    """Admin-only: "this refund is made". Records it, never moves money and
    never calls refund_payment.

    The claim gets a non-blank refund id (Razorpay's own if it holds one, else
    `manual:<note>` for a refund paid by hand), so a later /verify/ or webhook
    retry answers "already refunded" instead of refunding a second time."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        from payments.models import PaymentClaim
        payment_id = str(request.data.get('payment_id') or '').strip()
        note = str(request.data.get('note') or '').strip()[:80]
        with transaction.atomic():
            claim = (PaymentClaim.objects.select_for_update()
                     .filter(payment_id=payment_id, kind=PaymentClaim.REFUND).first())
            if not claim:
                return Response({'success': False, 'message': 'No such refund.'}, status=404)
            if claim.razorpay_refund_id:
                return Response({'success': True, 'already': True})
            try:
                refund_id = find_existing_refund(payment_id) or ''
            except Exception as exc:
                logger.warning('refunds-owed: Razorpay lookup failed for %s: %s', payment_id, exc)
                refund_id = ''
            if not refund_id:
                if not note:
                    return Response({'success': False, 'message': (
                        'Razorpay shows no refund for this payment. Type the UTR or a note '
                        'saying how you paid it back.')}, status=400)
                refund_id = f'manual:{note}'
            claim.razorpay_refund_id = refund_id
            claim.save(update_fields=['razorpay_refund_id'])
        logger.info('Admin %s marked refund owed %s as made (%s).', request.user.id, payment_id, refund_id)
        return Response({'success': True, 'refund_id': refund_id})


class RazorpayWebhookView(APIView):
    """Razorpay tells the SERVER a payment went through (ROADMAP 76e), so a
    token no longer depends on the patient's phone calling /verify/ (a reloaded
    tab, a closed app). Events: `order.paid` and `payment.authorized`. Signed
    with RAZORPAY_WEBHOOK_SECRET; unsigned or wrongly signed calls are refused.
    It only books through `_book_from_notes` (verify, as the payer), so the
    patient's own verify, arriving before or after, gets the same one token.
    Answers 2xx unless Razorpay couldn't be reached, so Razorpay retries only that.
    """
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []   # Razorpay's retries must never be 429'd; the signature is the gate

    EVENTS = ('order.paid', 'payment.authorized', 'payment.captured')

    def post(self, request):
        import json
        from payments.razorpay_utils import webhook_signature_ok
        if not settings.RAZORPAY_WEBHOOK_SECRET:
            return Response({'detail': 'Webhook not configured.'}, status=503)
        body = request.body
        if not webhook_signature_ok(body, request.META.get('HTTP_X_RAZORPAY_SIGNATURE', '')):
            logger.warning('Razorpay webhook refused: bad signature.')
            return Response({'detail': 'Bad signature.'}, status=400)
        try:
            payload = json.loads(body)
            event = payload.get('event')
            order_id = (((payload.get('payload') or {}).get('payment') or {})
                        .get('entity') or {}).get('order_id') or ''
        except (ValueError, AttributeError):
            return Response({'detail': 'Bad payload.'}, status=400)
        if event not in self.EVENTS or not order_id:
            return Response({'detail': 'Ignored.'})
        res = _book_from_notes(request, order_id)
        logger.info('Razorpay webhook %s for order %s: %s %s', event, order_id,
                    res.status_code, (res.data or {}).get('message') or (res.data or {}).get('token', ''))
        if res.status_code == 502:
            return Response({'detail': 'Razorpay unreachable; retry.'}, status=502)
        return Response({'detail': 'Done.'})
