import logging
import threading

from datetime import date as date_cls, datetime, timedelta
from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.conf import settings
from django.db import connection, transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from hospitals.models import Hospital
from .models import Booking
from .serializers import BookingSerializer, build_queue_map
from .capacity import SlotUnavailable, _booked_count, check_slot_timing, priority_full
from .utils import _slot_minutes, queue_sort_key, WALK_IN_SLOT, clean_age, clean_day_number, haversine_m, next_day_number, SELF_CHECKIN_RADIUS_M, DESK_REMOVABLE, desk_remove_problem
from tokenwalla.pagination import OptionalPagination, StandardPagination
from tokenwalla.utils import is_valid_mobile
from tokenwalla.permissions import IsAdmin, IsHospitalStaff
from payments.refunds import (
    process_cancellation_refund, RefundNotAllowed,
)
from payments.pass_utils import on_booking_cancelled
from payments.incentive_utils import booking_earns_incentive, current_rate, name_cutoff, staff_today
from notifications.push import (
    push_booking_cancelled,
    push_booking_moved,
    push_booking_in_progress,
    push_booking_no_show,
    push_booking_on_hold,
    push_cancellation_to_hospital,
    push_new_booking_to_hospital,
)
from notifications.whatsapp import (
    send_booking_cancelled,
    send_booking_confirmation,
    send_booking_no_show,
    send_booking_on_hold,
    send_hospital_cancellation,
    send_queue_advance,
)

logger = logging.getLogger('tokenwalla')

# How far the hospital queue looks either side of today. The look-back keeps
# bookings left in an active status on a previous day visible so staff can
# close them out; the look-ahead covers the dashboard's Tomorrow and All tabs
# with room to spare. Both exist to stop the queue query growing without
# bound — see HospitalQueueView.
QUEUE_LOOKBACK_DAYS  = 7
QUEUE_LOOKAHEAD_DAYS = 30
MY_BOOKINGS_DAYS     = 90   # patient's My Bookings hides tokens older than this (ROADMAP 68)


def _whatsapp_async(send, booking, label):
    """Run one WhatsApp sender on a background thread.

    Same contract as payments.views._notify_booking_async: a Meta call can take
    up to 10s, and the booking state it describes is already committed — so it
    must never sit inside the request (the cancel view already pays for a
    synchronous Razorpay refund) and never fail it.
    """
    def _run():
        try:
            send(booking)
        except Exception as exc:
            logger.warning('%s WhatsApp failed for booking %s: %s', label, booking.id, exc)
        finally:
            # Threads get their own DB connection; close it so we don't leak.
            connection.close()

    threading.Thread(target=_run, name=f'{label}-{booking.id}', daemon=True).start()


def _claim_transition(booking, expected, new_status, **extra_fields):
    """Atomically move `booking` from one of `expected` into `new_status`.

    Returns True only if THIS caller made the change.

    Every status check in these views is an UNLOCKED read, so two requests can
    both pass one and both write. The conditional UPDATE is the whole guard:
    exactly one caller matches the expected status and gets a rowcount of 1.

    The interleaving that matters is a patient cancelling while staff act on the
    same booking. `process_cancellation_refund` holds a synchronous Razorpay
    call inside its lock (deliberately — see refunds.py), so a cancel is in
    flight for a second or more. This guard alone did NOT cover it, because the
    cancel used to refund first and change the status afterwards: a Complete in
    that window still matched CONFIRMED and won, the refund went out on a
    COMPLETED visit, the patient was told the cancel had failed, and
    run_daily_payouts skipped the booking forever (its
    `.exclude(payment__refunds__isnull=False)` guard), so the doctor was never
    ledgered. Since ROADMAP 64b the cancel flips the status FIRST, in the same
    transaction as the refund (see CancelBookingView): the staff UPDATE here
    then waits on that row and matches nothing.

    `extra_fields` rides the same conditional UPDATE (e.g. `called_at=...` when
    landing on IN_PROGRESS) so it is written iff this call actually won the race.
    """
    claimed = (Booking.objects
               .filter(pk=booking.pk, status__in=expected)
               .update(status=new_status, **extra_fields))
    if claimed:
        booking.status = new_status      # keep the in-memory copy honest
        for field, value in extra_fields.items():
            setattr(booking, field, value)
    return bool(claimed)


def _get_user_hospital_id(user):
    try:
        return int(user.last_name)
    except (ValueError, TypeError, AttributeError):
        return None


def _too_early(booking, action):
    """400 for a staff Complete / No-show that runs ahead of the booking, else None.

    ROADMAP 64b. Either status takes away the patient's cancel, and with it
    their refund, and run_daily_payouts pays the provider in full for both
    COMPLETED and NO_SHOW — so marking next week's booking either way was the
    provider keeping a patient's fee for a visit that hadn't happened yet.
      * Neither is allowed before the booking's date.
      * A no-show is also refused for a CONFIRMED booking whose slot hasn't
        started yet today: they aren't late, the slot isn't here. A held or
        called patient (ON_HOLD / IN_PROGRESS) was in the queue, so staff may
        give up on them; and a slot that doesn't parse ('Walk-in') can't be
        checked, so it stays allowed on the day.
    Completing early on the day stays allowed: the doctor ran ahead.
    """
    today = timezone.localdate()
    if booking.date > today:
        verb = 'completed' if action == 'complete' else 'marked no-show'
        return Response(
            {'message': f"This booking is for {booking.date:%d %b %Y} — it can't be "
                        f"{verb} before that day."},
            status=400)
    if action == 'no_show' and booking.date == today and booking.status == 'CONFIRMED':
        start = booking.scheduled_datetime
        if start is not None and start > timezone.now():
            return Response(
                {'message': f"The {booking.slot} slot hasn't started yet. Mark a no-show "
                            f"once the patient is actually late."},
                status=400)
    return None


# ── Patient: own bookings only ────────────────────────────────────────────────
class MyBookingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Also the tokens someone else booked FOR this patient's number ("Book
        # for someone else"), read-only: cancel, reschedule and the receipt all
        # still filter on user=request.user, so only the payer can touch them.
        # endswith also catches rows saved before the number was cleaned
        # ('+919876543210'). The is_valid_mobile guard is load-bearing: a blank
        # mobile would endswith-match every booking.
        # ponytail: unindexed LIKE scan, fine at today's volume; index
        # booked_for_mobile and drop endswith once old rows are cleaned.
        # Opt-in (?shared=1) so installed app builds, which would show Cancel on
        # a shared row and hit a 404, keep getting exactly what they got before.
        mine = Q(user=request.user)
        mobile = request.user.mobile or ''
        if (request.query_params.get('shared') == '1'
                and request.user.role == 'patient' and is_valid_mobile(mobile)):
            mine |= Q(booked_for_mobile__endswith=mobile)
        bookings = (
            Booking.objects
            .filter(mine)
            # Tokens expire after 3 months (ROADMAP 68): older ones are hidden
            # from the patient, not deleted. Hospital and admin views are
            # untouched.
            .filter(date__gte=timezone.localdate() - timedelta(days=MY_BOOKINGS_DAYS))
            .select_related('doctor', 'scan', 'hospital', 'user', 'appointment_pass',
                            'completed_by_staff', 'payment',
                            'booked_by_shop__shop_profile')
            .annotate(paid_resched_used=Count(
                'reschedule_payments', filter=Q(reschedule_payments__status='success')))
            .order_by('-created')
        )
        paginator = OptionalPagination()
        page      = paginator.paginate_queryset(bookings, request)
        rows      = bookings if page is None else page
        queue_map  = build_queue_map(rows)
        serializer = BookingSerializer(
            rows, many=True,
            context={'request': request, 'queue_map': queue_map, 'my_bookings': True}
        )
        if page is None:
            return Response(serializer.data)
        return paginator.get_paginated_response(serializer.data)


# ── Hospital: queue for own hospital only ─────────────────────────────────────
class HospitalQueueView(APIView):
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def get(self, request, hospital_id):
        user_hospital_id = _get_user_hospital_id(request.user)

        if user_hospital_id != int(hospital_id) and request.user.role != 'admin':
            return Response(
                {'message': 'You do not have access to this hospital queue.'},
                status=403
            )

        # Bound the queue to a date window.
        #
        # This filtered on hospital + status only, with no date bound and no
        # pagination — so every CONFIRMED/ON_HOLD/IN_PROGRESS booking the
        # hospital had EVER taken was serialised on every poll, and the
        # dashboard polls every 10 seconds. The set only grows: abandoned past
        # bookings never leave an active status on their own. CAPACITY.md §2
        # called this the first endpoint that would fall over.
        #
        # Not filtered to today, though the analysis suggested it — the
        # dashboard has Today / Tomorrow / All tabs (Hdashboard.js `dayFilter`)
        # and today-only would silently empty two of them. A window keeps every
        # tab working while dropping the unbounded tail.
        #
        # The look-back is deliberate: a booking left CONFIRMED or ON_HOLD from
        # a previous day is exactly what staff need to see in order to close it
        # out (the same rows the admin daily check flags as `stale_queue`).
        today = timezone.localdate()
        window_start = today - timedelta(days=QUEUE_LOOKBACK_DAYS)
        window_end   = today + timedelta(days=QUEUE_LOOKAHEAD_DAYS)

        from payments.models import ReschedulePayment

        base = (
            Booking.objects
            .filter(hospital_id=hospital_id,
                    date__gte=window_start, date__lte=window_end)
            # `hospital`, `scan` and `appointment_pass` were missing, and the
            # serializer reads all three (hospital_name/hospital_mobile,
            # provider_name on a scan booking, pass_role). Each was a query per
            # row on the endpoint every reception desk polls every 10 seconds.
            .select_related('doctor', 'scan', 'hospital', 'user', 'appointment_pass', 'completed_by_staff',
                            'payment', 'live_queue_purchase')
            # earns_incentive reads the refunds: one flat query, not one per row.
            .prefetch_related('payment__refunds')
            # can_remove reads these three (desk_remove_problem): joined or
            # annotated here so it costs no query per row.
            .annotate(has_reschedule_fee=Exists(
                ReschedulePayment.objects.filter(booking_id=OuterRef('pk'))))
        )

        # Without this the serializer takes get_queue_position's SLOW path —
        # one query per waiting patient, on every poll. build_queue_map answers
        # the whole set in three queries flat, and MyBookingsView has always
        # passed it; this endpoint never did. Only CONFIRMED/IN_PROGRESS rows
        # carry a position, so the map is built from exactly those.
        ctx = {
            'request':   request,
            'queue_map': build_queue_map(
                base.filter(status__in=('CONFIRMED', 'IN_PROGRESS'))),
            'incentive': True,
            'desk': True,        # can_remove: the Remove button
        }

        # The payee name for the desk popup (the login payload doesn't carry it).
        # Rows already hold their hospital (select_related), so an empty queue is
        # the only case that pays a query for it; the count never grows with rows.
        waiting = sorted(base.filter(status='CONFIRMED'), key=queue_sort_key)
        owner = waiting[0].hospital if waiting else Hospital.objects.filter(pk=hospital_id).first()
        return Response({
            'main_desk_name': (owner.incentive_name if owner else '') or '',
            # STAFF_NAMED_ONLY (ROADMAP 85b): the desk picker drops "main desk".
            'staff_named_only': bool(settings.STAFF_NAMED_ONLY),
            # Whether the website shows "Add walk-in" (WALK_IN_ENABLED, Railway).
            'walk_in_enabled': bool(settings.WALK_IN_ENABLED),
            # Call order, not booking order: slot time, priority first — the
            # same rule that numbers each patient's queue position.
            'waiting':    BookingSerializer(
                waiting, many=True, context=ctx
            ).data,
            'onHold':     BookingSerializer(
                base.filter(status='ON_HOLD').order_by('created'),
                many=True, context=ctx
            ).data,
            'inProgress': BookingSerializer(
                base.filter(status='IN_PROGRESS').order_by('created'),
                many=True, context=ctx
            ).data,
            'completed':  BookingSerializer(
                # By VISIT date, not booking time: ordered on -created, a visit
                # booked days ahead and completed today sorted below newer
                # bookings and fell out of the 50, out of Today's count and out
                # of the only Share-document UI (audit HD-6). ponytail: still a
                # 50-row cap, so a hospital completing 50+ a day loses the
                # oldest of today; page it if one ever does.
                base.filter(status='COMPLETED').order_by('-date', '-created')[:50],
                many=True, context=ctx
            ).data,
        })


# ── Hospital: booking history, any date range (ROADMAP 105) ──────────────────
HISTORY_MAX_DAYS = 366
HISTORY_MAX_ROWS = 5000
def _rupees(d):
    return str(Decimal(d).quantize(Decimal('0.01')))


_HISTORY_VIA = {'app': 'App', 'web': 'Website', 'desk': 'Walk-in', 'self': 'Self check-in'}


class HospitalHistoryView(APIView):
    """Read-only register of one hospital's bookings between two dates.

    The queue shows 7 days back and 50 completed; this is the paper register
    that replaces. Same access rule as the queue. No payment or order ids and
    no call note leave here. Fires no thread, writes nothing.
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def get(self, request, hospital_id):
        if _get_user_hospital_id(request.user) != int(hospital_id) and request.user.role != 'admin':
            return Response({'message': 'You do not have access to this hospital.'}, status=403)

        try:
            start = datetime.strptime(request.query_params.get('from', ''), '%Y-%m-%d').date()
            end = datetime.strptime(request.query_params.get('to', ''), '%Y-%m-%d').date()
        except ValueError:
            return Response({'message': 'Please pick a From and a To date.'}, status=400)
        if start > end:
            return Response({'message': 'The From date must be on or before the To date.'}, status=400)
        if (end - start).days >= HISTORY_MAX_DAYS:
            return Response({'message': 'Please pick at most one year at a time.'}, status=400)

        found = list(
            Booking.objects
            .filter(hospital_id=hospital_id, date__gte=start, date__lte=end)
            .select_related('doctor', 'scan', 'user', 'completed_by_staff', 'payment')
            .prefetch_related('payment__refunds')
            .order_by('date', 'created', 'id')[:HISTORY_MAX_ROWS + 1]
        )
        truncated = len(found) > HISTORY_MAX_ROWS
        found = found[:HISTORY_MAX_ROWS]
        # Clock order inside a day ("12:30 PM" before "01:00 PM"); sorted() is
        # stable, so patients in one slot stay in the order they were made.
        found.sort(key=lambda b: (b.date, _slot_minutes(b.slot)))

        counts = {code: 0 for code, _ in Booking.STATUS}
        paid_total = collect_total = Decimal('0')
        rows = []
        for b in found:
            counts[b.status] = counts.get(b.status, 0) + 1
            pay = getattr(b, 'payment', None)      # no Payment row: a walk-in
            paid = Decimal('0')
            if pay is not None and pay.status == 'PAID':
                paid = pay.final_amount - sum((r.refund_amount for r in pay.refunds.all()), Decimal('0'))
            collect = None
            if pay is not None:
                collect = (Decimal('0') if b.status in (Booking.CANCELLED, Booking.NO_SHOW)
                           else pay.offline_doctor_fee)
                collect_total += collect
            paid_total += paid
            rows.append({
                'date': b.date.isoformat(),
                'slot': b.slot,
                'provider': b.provider_name,
                'number': str(b.day_number) if b.day_number else b.token,
                'patient_name': b.patient_display_name,
                'patient_mobile': b.patient_display_mobile,
                'patient_age': b.patient_age,
                'status': b.status,
                'booked_via': _HISTORY_VIA.get(b.booked_via, 'Online'),
                'paid_online': _rupees(paid),
                'to_collect': None if collect is None else _rupees(collect),
                'handled_by': b.completed_by_staff.name if b.completed_by_staff_id else '',
            })
        return Response({
            'from': start.isoformat(), 'to': end.isoformat(),
            'truncated': truncated,
            'summary': {
                'total': len(rows), 'by_status': counts,
                'paid_online': _rupees(paid_total), 'to_collect': _rupees(collect_total),
            },
            'bookings': rows,
        })


# ── Hospital: call next (hospital staff only) ─────────────────────────────────
class CallNextView(APIView):
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def patch(self, request, pk):
        booking          = get_object_or_404(Booking, pk=pk)
        user_hospital_id = _get_user_hospital_id(request.user)

        if user_hospital_id != booking.hospital_id and request.user.role != 'admin':
            return Response({'message': 'Access denied.'}, status=403)

        if booking.status != 'CONFIRMED':
            return Response(
                {'message': f'Cannot call a booking with status "{booking.status}".'},
                status=400
            )

        if not _claim_transition(booking, ('CONFIRMED',), 'IN_PROGRESS', called_at=timezone.now()):
            return Response(
                {'message': 'This booking was updated by someone else. Refresh and try again.'},
                status=409
            )
        logger.info('Booking %s called by hospital %s', pk, user_hospital_id)
        push_booking_in_progress(booking)  # patient "you're next" alert
        _whatsapp_async(send_queue_advance, booking, 'queue-advance')
        return Response(BookingSerializer(booking, context={'request': request}).data)


# ── Hospital: complete booking (hospital staff only) ──────────────────────────
class CompleteBookingView(APIView):
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def patch(self, request, pk):
        booking          = get_object_or_404(Booking, pk=pk)
        user_hospital_id = _get_user_hospital_id(request.user)

        if user_hospital_id != booking.hospital_id and request.user.role != 'admin':
            return Response({'message': 'Access denied.'}, status=403)

        if booking.status not in ('CONFIRMED', 'IN_PROGRESS'):
            return Response(
                {'message': f'Cannot complete a booking with status "{booking.status}".'},
                status=400
            )

        early = _too_early(booking, 'complete')
        if early:
            return early

        # Who earns the staff incentive (ROADMAP 69/71): the web's "who handled
        # this" popup sends `staff_id` (null = main desk); the vc56 app's PIN
        # flow sends a signed `staff_token`. A body naming nobody (an older
        # app) leaves the booking as it is: the person picked at the QR scan,
        # else the main payee. A bad pick is refused, never ignored: ignoring
        # it would credit the wrong person.
        extra = {}
        try:
            from hospitals.desk_staff import staff_for_request
            found, staff = staff_for_request(request.data, booking.hospital_id)
        except ValueError as exc:
            return Response({'message': str(exc), 'code': 'staff_token_invalid'}, status=400)
        if found:
            extra['completed_by_staff_id'] = staff.pk if staff else None
            extra['staff_picked_at'] = timezone.now()
        extra['incentive_rate'] = current_rate()   # the flag NOW, not at the 20:30 ledger

        if not _claim_transition(booking, ('CONFIRMED', 'IN_PROGRESS'), 'COMPLETED', **extra):
            return Response(
                {'message': 'This booking was updated by someone else. Refresh and try again.'},
                status=409
            )
        logger.info('Booking %s completed by hospital %s', pk, user_hospital_id)
        data = dict(BookingSerializer(booking, context={'request': request}).data)
        data['staff_today'] = staff_today(booking)     # ROADMAP 71b: the desk's toast
        return Response(data)


# ── Hospital: mark no-show (hospital staff only) ─────────────────────────────
class NoShowView(APIView):
    """
    Patient never turned up — drop them from the queue without completing.

    Distinct from CancelBookingView, which is the patient cancelling their own
    booking (it filters on user=request.user, so hospital staff get a 404 there).
    Recorded as NO_SHOW — a terminal, non-refundable state distinct from a
    patient-initiated CANCELLED (which may carry a partial refund).
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def patch(self, request, pk):
        booking          = get_object_or_404(Booking, pk=pk)
        user_hospital_id = _get_user_hospital_id(request.user)

        if user_hospital_id != booking.hospital_id and request.user.role != 'admin':
            return Response({'message': 'Access denied.'}, status=403)

        # ON_HOLD included: a held patient who never comes back is the most
        # obvious no-show there is, and the token modal offers the button for
        # one — it 400'd (audit HD-5). The crons still leave ON_HOLD alone;
        # this is an explicit staff action, like Hold itself.
        sources = ('CONFIRMED', 'IN_PROGRESS', 'ON_HOLD')
        if booking.status not in sources:
            return Response(
                {'message': f'Cannot mark a booking with status "{booking.status}" as no-show.'},
                status=400
            )

        early = _too_early(booking, 'no_show')
        if early:
            return early

        if not _claim_transition(booking, sources, Booking.NO_SHOW):
            return Response(
                {'message': 'This booking was updated by someone else. Refresh and try again.'},
                status=409
            )
        logger.info('Booking %s marked no-show by hospital %s', pk, user_hospital_id)
        push_booking_no_show(booking)
        _whatsapp_async(send_booking_no_show, booking, 'no-show')
        return Response(BookingSerializer(booking, context={'request': request}).data)


# ── Hospital: remove a token the desk added by mistake ───────────────────────
class DeskRemoveView(APIView):
    """
    PATCH /api/bookings/remove/<id>/ — clear a desk walk-in or self check-in that
    should never have been made (wrong doctor, typed twice, the patient left).

    Unlike NoShowView it tells the patient nothing and leaves no no-show on the
    hospital's record: the token is quietly CANCELLED. Only a ₹0 token made at the
    desk, still in the queue, with no payment of any kind on it
    (bookings.utils.desk_remove_problem, the same rule as the queue's
    `can_remove`). A token a patient paid for is No-show or the patient's own
    cancel. No push, no WhatsApp, no thread. Its day number stays taken
    (next_day_number counts cancelled rows), so it is never handed out again.
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def patch(self, request, pk):
        # The booking row is locked first, as HandledByView does, because a
        # patient's ₹11 live-queue unlock and a paid reschedule lock the same
        # row. One lands first and the rule below sees its payment; the other
        # waits, finds the token CANCELLED and refunds. Never both.
        with transaction.atomic():
            booking = Booking.objects.select_for_update().filter(pk=pk).first()
            if booking is None:
                return Response({'message': 'Booking not found.'}, status=404)
            if _get_user_hospital_id(request.user) != booking.hospital_id and request.user.role != 'admin':
                return Response({'message': 'Access denied.'}, status=403)

            problem = desk_remove_problem(booking)
            if problem:
                return Response({'message': problem}, status=400)

            if not _claim_transition(booking, DESK_REMOVABLE, Booking.CANCELLED):
                return Response(
                    {'message': 'This booking was updated by someone else. Refresh and try again.'},
                    status=409
                )
        logger.info('Booking %s removed from the queue by user %s', pk, request.user.id)
        return Response(BookingSerializer(booking, context={'request': request}).data)


# ── Hospital: hold / resume a waiting patient (hospital staff only) ───────────
class HoldBookingView(APIView):
    """
    Toggle a patient between the active queue and 'On Hold'.

    Use when a waiting patient isn't ready (stepped out) — Hold skips them so
    staff can call the next person, without cancelling the booking. Resume puts
    them back in the waiting line. This is NOT a no-show (which cancels).
        waiting -> held   (hold / skip)
        held    -> waiting (resume)
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def patch(self, request, pk):
        booking          = get_object_or_404(Booking, pk=pk)
        user_hospital_id = _get_user_hospital_id(request.user)

        if user_hospital_id != booking.hospital_id and request.user.role != 'admin':
            return Response({'message': 'Access denied.'}, status=403)

        previous = booking.status
        # Optional, additive: a client that says what it MEANS ('hold' or
        # 'resume') gets a 409 instead of a reversal when the booking has
        # already moved. As a bare toggle, a double-tapped Hold resumed the
        # patient after they had been told "your turn is on hold", and a
        # double-tapped Resume re-held them with a fresh alert (audit HD-4).
        # Builds that send no body keep the toggle.
        action = str(request.data.get('action') or '').strip().lower()
        wants = {'hold': 'CONFIRMED', 'resume': 'ON_HOLD'}
        if action and action not in wants:
            return Response({'message': 'action must be "hold" or "resume".'}, status=400)
        if action and booking.status != wants[action]:
            return Response(
                {'message': ('This patient is already on hold.' if action == 'hold'
                             else 'This patient is already back in the queue.'),
                 'status': booking.status},
                status=409)

        if booking.status == 'CONFIRMED':
            booking.status = 'ON_HOLD'
        elif booking.status == 'ON_HOLD':
            booking.status = 'CONFIRMED'
        else:
            return Response(
                {'message': f'Cannot hold/resume a booking with status "{booking.status}".'},
                status=400
            )

        if not _claim_transition(booking, (previous,), booking.status):
            return Response(
                {'message': 'This booking was updated by someone else. Refresh and try again.'},
                status=409
            )
        logger.info('Booking %s set to %s by hospital %s', pk, booking.status, user_hospital_id)
        # Only the hold direction needs an alert — a resume is followed by the
        # existing "you're next" push when staff actually call them.
        if booking.status == 'ON_HOLD':
            push_booking_on_hold(booking)
            _whatsapp_async(send_booking_on_hold, booking, 'on-hold')
        return Response(BookingSerializer(booking, context={'request': request}).data)


# ── Admin: all bookings (admin only) ─────────────────────────────────────────
class AllBookingsView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        paginator = StandardPagination()
        qs = (
            Booking.objects
            .all()
            .select_related('doctor', 'scan', 'hospital', 'user', 'appointment_pass', 'completed_by_staff')
            .order_by('-created')
        )
        page       = paginator.paginate_queryset(qs, request)
        # Without the map this took get_queue_position's slow path — one query
        # per CONFIRMED booking on the page, so up to 50 extra per request.
        serializer = BookingSerializer(
            page, many=True,
            context={'request': request, 'queue_map': build_queue_map(page)},
        )
        return paginator.get_paginated_response(serializer.data)


# ── Cancel booking ────────────────────────────────────────────────────────────
class CancelBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if request.user.role == 'admin':
            # An admin cancels for a patient who asked by phone (admin Reports).
            # Any booking, a shop's too, and then the SAME path as below: the
            # refund tiers, pass credit and messages are exactly what the
            # patient's own cancel at this moment would do. The refund goes back
            # on the payment that was made, so a shop booking still refunds the
            # shop. Same check as the IsAdmin permission class.
            booking = get_object_or_404(Booking, pk=pk)
        elif request.user.role == 'shop':
            # The shop paid, so the refund goes to it and only it may cancel
            # (ROADMAP 72). Same path, same refund tiers.
            booking = get_object_or_404(Booking, pk=pk, booked_by_shop=request.user)
        else:
            booking = get_object_or_404(Booking, pk=pk, user=request.user)
            if booking.booked_by_shop_id:
                profile = getattr(booking.booked_by_shop, 'shop_profile', None)
                shop = profile.shop_name if profile else 'a shop'
                return Response(
                    {'code': 'shop_booking',
                     'message': f'This token was booked at {shop}. '
                                f'Please ask the shop to cancel it.'},
                    status=400)

        if booking.status != 'CONFIRMED':
            return Response(
                {'message': f'Cannot cancel a booking with status "{booking.status}".'},
                status=400
            )

        # Change the status and issue the refund in ONE transaction, status
        # first (ROADMAP 64b). This used to refund first and flip the status
        # afterwards, so staff pressing Complete during the Razorpay call won
        # the status: the patient got a refund on a COMPLETED visit, was told
        # the booking "has already been cancelled", and run_daily_payouts —
        # which skips refunded bookings — never ledgered the doctor.
        #
        # The conditional UPDATE is the guard, and on Postgres it also
        # row-locks the booking until commit: a staff Complete / Call / No-show
        # (each a conditional UPDATE through _claim_transition) waits, then
        # matches nothing and gets its own 409. A double-submitted cancel is
        # the same: exactly one caller matches status='CONFIRMED', so the pass
        # credit is restored and the notifications go out once.
        #
        # If the gateway refund fails, the exception rolls the status back to
        # CONFIRMED, so a booking is still never cancelled without its refund —
        # the patient can retry. A refund that reached Razorpay before the
        # rollback is adopted on that retry (process_cancellation_refund asks
        # find_existing_refund first). Lock order: Booking, then Payment;
        # nothing takes them the other way round.
        #
        # Not _claim_transition: it sets booking.status = CANCELLED in memory,
        # and process_cancellation_refund would then refuse the booking as
        # already terminal. The in-memory status changes after the commit.
        try:
            with transaction.atomic():
                claimed = (Booking.objects
                           .filter(pk=booking.pk, status='CONFIRMED')
                           .update(status=Booking.CANCELLED))
                if not claimed:
                    return Response(
                        {'message': 'This booking has already been cancelled.'}, status=400)
                _, refund_info = process_cancellation_refund(booking)
        except RefundNotAllowed as exc:
            return Response({'message': str(exc)}, status=400)
        except Exception as exc:
            logger.exception('Refund failed while cancelling booking %s: %s', pk, exc)
            return Response(
                # Not "please try again": on 2026-11-21 Razorpay refused every
                # refund ("Access is forbidden") and retrying could never help.
                {'message': "We couldn't refund this right now, so the booking is still "
                            'active. Please try later or contact TokenWalla support.'},
                status=502,
            )
        booking.status = Booking.CANCELLED
        logger.info('Booking %s cancelled by %s %s (refund: %s)', pk,
                    'admin' if request.user.role == 'admin' else 'user',
                    request.user.id, refund_info)

        # Settle the Appointment Pass, if one is involved: a cancelled visit
        # that SPENT a credit gets it back, and cancelling the booking that
        # BOUGHT the pass voids the rest of it (the money is being refunded).
        # After the cancellation is committed and best-effort, like the
        # notifications below — a pass hiccup must not fail a cancellation.
        try:
            pass_result = on_booking_cancelled(booking)
        except Exception as exc:
            pass_result = None
            logger.exception('Pass settlement failed for cancelled booking %s: %s', pk, exc)
        # Settled BEFORE the notifications on purpose: both of them tell the
        # patient what happened to the pass, and a ₹0 visit has nothing else
        # worth saying.
        pass_outcome = (pass_result or {}).get('result')

        # All best-effort: the cancellation + refund are already committed, so a
        # notification failure must never turn a successful cancellation into an
        # error. Pushes are local and cheap; the WhatsApp call is threaded.
        push_booking_cancelled(booking, refund_info, pass_result)   # patient: money + pass
        push_cancellation_to_hospital(booking)         # hospital: slot is free again
        _whatsapp_async(
            lambda b: send_booking_cancelled(b, refund_info, pass_result),
            booking, 'cancellation')
        _whatsapp_async(send_hospital_cancellation, booking, 'hospital-cancellation')
        return Response({
            'message': 'Booking cancelled successfully.',
            'refund':  refund_info,
            # Kept as the bare string the web client already switches on, with
            # the detail alongside it for anything that wants the numbers.
            'pass':        pass_outcome,
            'pass_detail': pass_result,
            'booking': BookingSerializer(booking, context={'request': request}).data,
        })


# ── Hospital/Admin: doctor-absence refund on an already-completed booking ─────
class AbsenceRefundView(APIView):
    """Doctor didn't show but the booking was already marked COMPLETED.

    Writes a negative adjustment to the doctor's ledger (netted against their
    next payout) instead of reversing an already-sent payout. Hospital staff for
    the booking's hospital, or an admin, may trigger it.
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def post(self, request, pk):
        booking          = get_object_or_404(Booking, pk=pk)
        user_hospital_id = _get_user_hospital_id(request.user)
        if user_hospital_id != booking.hospital_id and request.user.role != 'admin':
            return Response({'message': 'Access denied.'}, status=403)

        # CLOSED (ROADMAP 64c, decided by Vishnu 2026-11-07). This clawed the
        # doctor's fee back with a negative ledger row but refunded the patient
        # nothing, so TokenWalla would have kept a consultation fee for a visit
        # that never happened. No web screen calls it. The route stays, so an
        # old client gets this message rather than a 404, and nothing is
        # written. refunds.record_absence_refund and the ABSENCE_REFUND reason
        # stay: existing rows are still read by the payout summary and the
        # payout job. A real missed visit is handled by TokenWalla support.
        logger.warning('Absence refund refused (endpoint closed) for booking %s by user %s',
                       pk, request.user.id)
        return Response(
            {'message': 'This action is no longer available. Contact TokenWalla support '
                        'if a doctor missed a visit.'},
            status=410)


# ── Reschedule booking (FREE path) ────────────────────────────────────────────
class RescheduleBookingView(APIView):
    """
    Free, no-payment reschedule. Only permitted when the booking was flagged
    `free_reschedule` — which happens when the hospital marks the doctor
    unavailable (see doctors.views.DoctorViewSet.partial_update). Every other
    reschedule goes through the paid ₹5 flow (payments._handle_reschedule), so
    this endpoint can't be used to dodge that fee. The flag is consumed on use.
    """
    permission_classes = [IsAuthenticated]
    consume_free_flag = True

    def get_booking(self, request, pk):
        return get_object_or_404(Booking, pk=pk, user=request.user)

    def date_problem(self, booking, new_date):
        return None

    def after_move(self, request, booking):
        pass

    def not_eligible(self, booking):
        if not booking.free_reschedule:
            return Response(
                {'message': 'This booking is not eligible for a free reschedule.'},
                status=403
            )

    def patch(self, request, pk):
        booking = self.get_booking(request, pk)

        if booking.status != 'CONFIRMED':
            return Response(
                {'message': 'Only confirmed bookings can be rescheduled.'},
                status=400
            )

        refusal = self.not_eligible(booking)
        if refusal:
            return refusal

        # str(...) first: a non-string date or slot raised a 500 (ROADMAP 64c).
        new_date = str(request.data.get('date') or '').strip()
        new_slot = str(request.data.get('slot') or '').strip()

        if not new_date:
            return Response({'message': 'Date is required.'}, status=400)
        if not new_slot:
            return Response({'message': 'Slot is required.'}, status=400)

        if new_slot not in booking.provider_slots:
            return Response(
                {'message': f'Slot "{new_slot}" is not available for this doctor.'},
                status=400
            )

        # The date rules a new booking and the paid reschedule obey: not in the
        # past or inside the cutoff, not past the provider's booking window.
        # Judged before anything is written, so a refusal leaves the one-time
        # waiver unspent.
        try:
            check_slot_timing(booking.provider, new_date, new_slot)
        except SlotUnavailable as exc:
            return Response({'message': exc.message}, status=400)
        refusal = self.date_problem(booking, new_date)
        if refusal:
            return refusal

        # Don't let a reschedule overflow a slot's capacity. Mirror the same
        # definition slot_availability uses (waiting + in_progress vs
        # doctor.max_per_slot), and do the count → save atomically so two
        # simultaneous reschedules can't both slip past a nearly-full slot.
        # Exclude this booking itself so re-picking its current slot is a no-op.
        with transaction.atomic():
            # Lock the provider row first (ROADMAP 64c), as
            # check_slot_available_locked does. Locking only the bookings
            # already in the slot can't stop two concurrent moves into the last
            # seat: each counts the same rows, neither sees the other's insert.
            if booking.is_scan:
                from scans.models import Scan
                Scan.objects.select_for_update().get(pk=booking.scan_id)
            else:
                from doctors.models import Doctor
                Doctor.objects.select_for_update().get(pk=booking.doctor_id)
            booked = (
                Booking.objects
                .select_for_update()
                .filter(
                    **booking.provider_filter,
                    date=new_date,
                    slot=new_slot,
                    status__in=['CONFIRMED', 'IN_PROGRESS'],
                )
                .exclude(pk=booking.pk)
                .count()
            )
            if booked >= booking.provider_max_per_slot:
                return Response(
                    {'message': f'Slot "{new_slot}" on {new_date} is full. Please pick another slot.'},
                    status=400
                )
            # A priority booking keeps its priority, so it needs a free
            # priority seat in the new slot too.
            if booking.is_priority and priority_full(
                    booking.provider, new_date, new_slot, exclude_pk=booking.pk,
                    moving=True):
                return Response(
                    {'message': f'Priority seats for "{new_slot}" on {new_date} are taken. '
                                f'Please pick another slot.'},
                    status=400
                )

            booking.date = new_date
            booking.slot = new_slot
            if self.consume_free_flag:
                booking.free_reschedule = False  # one-time waiver, consumed
            booking.save(update_fields=['date', 'slot', 'free_reschedule'])
            self.after_move(request, booking)
        logger.info('Booking %s free-rescheduled by user %s', pk, request.user.id)

        return Response({
            'message': 'Appointment rescheduled successfully.',
            'booking': BookingSerializer(booking, context={'request': request}).data,
        })


class StaffRescheduleView(RescheduleBookingView):
    """PATCH /api/bookings/staff-reschedule/<id>/  {date, slot}

    The front desk or admin moves a waiting patient to another day or slot.
    Free: no fee, and the patient's own free-reschedule waiver is left alone.
    Same date, slot, capacity and priority rules as the patient's reschedule.
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]
    consume_free_flag = False

    def get_booking(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)
        if request.user.role != 'admin' and _get_user_hospital_id(request.user) != booking.hospital_id:
            raise PermissionDenied('Access denied.')
        return booking

    def not_eligible(self, booking):
        return None

    def date_problem(self, booking, new_date):
        # The provider's working days ('Mon'..'Sun'); an empty list sets no rule.
        days = booking.provider.days or []
        try:
            weekday = date_cls.fromisoformat(new_date).strftime('%a')
        except ValueError:
            return Response({'message': 'Please pick a valid date.'}, status=400)
        if days and weekday not in days:
            return Response({'message': 'Closed on that day. Please pick another date.'}, status=400)
        return None

    def after_move(self, request, booking):
        booking.moved_by = 'admin' if request.user.role == 'admin' else 'hospital'
        booking.moved_at = timezone.now()
        booking.save(update_fields=['moved_by', 'moved_at'])
        transaction.on_commit(lambda: _whatsapp_async(_notify_moved, booking, 'staff-reschedule'))


def _notify_moved(booking):
    """Tell the patient their token moved: push, and the confirmation WhatsApp
    (an approved template) carrying the new date and slot."""
    push_booking_moved(booking)
    send_booking_confirmation(booking)


# ── QR Scan — FIXED ──────────────────────────────────────────────────────────
class HandledByView(APIView):
    """PATCH /api/bookings/handled-by/<id>/  {staff_id: <id>|null}  (ROADMAP 71c)

    The desk's 10-second "Change" after a mis-tapped pick. Same access as
    Complete. Only today's started/finished booking, and only until the nightly
    ledger has written its StaffIncentive row (409 then: admin "Move to").
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def patch(self, request, pk):
        from payments.models import StaffIncentive
        from hospitals.desk_staff import staff_from_pick
        with transaction.atomic():
            booking = get_object_or_404(Booking.objects.select_for_update(), pk=pk)
            if _get_user_hospital_id(request.user) != booking.hospital_id and request.user.role != 'admin':
                return Response({'message': 'Access denied.'}, status=403)
            # A held reward (STAFF_NAMED_ONLY, ROADMAP 85b) can be NAMED on a
            # later day, inside the window. Anything else stays today-only.
            naming_held = (settings.STAFF_NAMED_ONLY and booking.completed_by_staff_id is None
                           and booking.status == 'COMPLETED' and booking.date >= name_cutoff()
                           and request.data.get('staff_id') not in (None, ''))
            if booking.date != timezone.localdate() and not naming_held:
                return Response({'message': 'Only today\'s bookings can be changed.'}, status=400)
            if booking.status not in ('IN_PROGRESS', 'COMPLETED'):
                return Response({'message': f'Cannot change a booking with status "{booking.status}".'}, status=400)
            if StaffIncentive.objects.filter(booking=booking).exists():
                return Response({'message': 'Too late: this is already recorded. Ask admin to move it.'}, status=409)
            if 'staff_id' not in request.data:     # never read a missing key as "main desk"
                return Response({'message': 'staff_id is required (null = main desk).'}, status=400)
            try:
                staff = staff_from_pick(request.data.get('staff_id'), booking.hospital_id)
            except ValueError as exc:
                return Response({'message': str(exc), 'code': 'staff_token_invalid'}, status=400)
            before = booking.completed_by_staff_id
            booking.completed_by_staff = staff
            booking.staff_picked_at = timezone.now()
            booking.save(update_fields=['completed_by_staff', 'staff_picked_at'])
        logger.info('Staff incentive: booking %s handled-by changed from %s to %s by user %s',
                    booking.id, before or 'main', staff.id if staff else 'main', request.user.id)
        return Response({'booking_id': booking.id,
                         'completed_by_staff_id': staff.id if staff else None,
                         'completed_by_name': staff.name if staff else None,
                         'staff_today': staff_today(booking)})


class ScanQRView(APIView):
    """
    GET  /api/bookings/scan/<token>/  → verify QR, return booking details
    POST /api/bookings/scan/<token>/  → mark booking as in_progress (attended)
 
    Both require: authenticated hospital staff (or admin).
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]
 
    # Explicitly allow both methods — DRF only allows methods with handlers
    http_method_names = ['get', 'post', 'head', 'options']
 
    # ── Internal helpers ──────────────────────────────────────────────────────
 
    @staticmethod
    def _get_hospital_id(user):
        """
        Hospital ID is stored as a string in user.last_name.
        Set there by HospitalRegisterView and HospitalLoginView.
        Returns int or None.
        """
        try:
            return int(user.last_name)
        except (ValueError, TypeError, AttributeError):
            return None
 
    @staticmethod
    def _serialize_booking(booking):
        """Consistent payload used by both GET and POST responses."""
        # Queue position: how many patients are ahead (incl. this one) for the
        # same doctor + date + slot who are still waiting. Helps hospital staff
        # understand where the patient stands. None once no longer waiting.
        # Priority seats go first (bookings.utils.queue_sort_key): a priority
        # booking counts only earlier priority ones; a normal booking counts
        # every priority one plus earlier normal ones.
        queue_position = None
        if booking.status == 'CONFIRMED':
            ahead = Q(is_priority=True, created__lte=booking.created)
            if not booking.is_priority:
                ahead = Q(is_priority=True) | Q(created__lte=booking.created)
            queue_position = (
                Booking.objects
                .filter(
                    ahead,
                    **booking.provider_filter,
                    date=booking.date,
                    slot=booking.slot,
                    status='CONFIRMED',
                )
                .count()
            )

        return {
            'id':             booking.id,
            'token':          booking.token,
            'status':         booking.status,
            # Who the appointment is for — the beneficiary when booked for
            # someone else, else the account holder.
            'patient_name':   booking.patient_display_name,
            'patient_mobile': booking.patient_display_mobile,
            'booked_by_name': booking.user.first_name or booking.user.username,
            'is_for_other':   bool(booking.booked_for_name),
            # The doctor_* keys are kept and kept POPULATED for a scan booking
            # (name → scan name, specialization → modality, fee → price). They
            # are API contract: build 36 reads them and would render an empty
            # card, or crash, on a null. A patient who books a scan on the web
            # and then opens the old app sees "MRI Brain / MRI / ₹4500" under a
            # "doctor" label — mislabelled, but true and legible. The provider_*
            # keys below are the correct names for new clients.
            'doctor_name':    booking.provider_name,
            'specialization': booking.provider_detail,
            'doctor_fee':     booking.provider_fee,
            'provider_name':  booking.provider_name,
            'provider_kind':  'SCAN' if booking.is_scan else 'DOCTOR',
            'scan_id':        booking.scan_id,
            'hospital_name':  booking.hospital.name,
            'date':           str(booking.date),
            'slot':           booking.slot,
            'amount':         booking.amount,
            'queue_position': queue_position,
            'queue_access':   booking.queue_access,
            'payment_id':     booking.payment_id or '',
            'created':        booking.created.strftime('%d %b %Y, %I:%M %p'),
            # ROADMAP 71b, additive: should the desk ask who handled it?
            'earns_incentive': bool(settings.STAFF_INCENTIVE_ENABLED and booking_earns_incentive(booking)),
            'staff_picked':    booking.staff_picked_at is not None,
        }
 
    def _fetch_booking(self, token):
        """Fetch booking with all related objects in one query."""
        try:
            return (
                Booking.objects
                # 'scan' included: _serialize_booking reads provider_name /
                # provider_detail / provider_fee, all of which touch .scan on a
                # scan booking.
                .select_related('user', 'doctor', 'scan', 'hospital', 'payment')
                .get(token=token)
            ), None
        except Booking.DoesNotExist:
            return None, Response(
                {'valid': False, 'message': f'No booking found for token "{token}".'},
                status=404,
            )
 
    def _check_access(self, request, booking):
        """Returns None if allowed, a 403 Response if denied."""
        if request.user.role == 'admin':
            return None   # admins can scan any hospital
        hospital_id = self._get_hospital_id(request.user)
        if hospital_id is None or hospital_id != booking.hospital_id:
            return Response(
                {'valid': False, 'message': 'This token belongs to a different hospital.'},
                status=403,
            )
        return None
 
    # ── GET ───────────────────────────────────────────────────────────────────
 
    def get(self, request, token):
        """
        Look up a booking by token. No status change.
        Frontend uses this to display booking info before confirming attendance.
 
        Response 200:
          { valid: true, already_done: bool, booking: {...} }
        Response 404:
          { valid: false, message: "..." }
        Response 403:
          { valid: false, message: "..." }
        """
        booking, err = self._fetch_booking(token)
        if err:
            return err
 
        access_err = self._check_access(request, booking)
        if access_err:
            return access_err
 
        already_done = booking.status in ('IN_PROGRESS', 'COMPLETED', 'CANCELLED', 'NO_SHOW')
 
        return Response({
            'valid':        True,
            'already_done': already_done,
            'booking':      self._serialize_booking(booking),
            'main_desk_name': booking.hospital.incentive_name or '',
            'staff_named_only': bool(settings.STAFF_NAMED_ONLY),
        })
 
    # ── POST ──────────────────────────────────────────────────────────────────
 
    def post(self, request, token):
        """
        Mark booking as in_progress (patient has arrived).
 
        Response 200:
          { success: true, message: "...", booking: {...} }
        Response 409 (already attended):
          { success: false, already_done: true, message: "...", booking: {...} }
        Response 400 (cancelled):
          { success: false, message: "..." }
        Response 404 / 403:
          { success: false, message: "..." }
        """
        booking, err = self._fetch_booking(token)
        if err:
            return err
 
        access_err = self._check_access(request, booking)
        if access_err:
            return access_err
 
        # ── Guard: cancelled / no-show bookings cannot be attended ──
        if booking.status in ('CANCELLED', 'NO_SHOW'):
            msg = ('This booking was cancelled.' if booking.status == 'CANCELLED'
                   else 'This booking was marked no-show.')
            return Response(
                {'success': False, 'message': msg},
                status=400,
            )
 
        # ── Guard: already attended ──
        if booking.status in ('IN_PROGRESS', 'COMPLETED'):
            msg = (
                'Patient is already In Consultation.'
                if booking.status == 'IN_PROGRESS'
                else 'This patient has already completed their visit.'
            )
            return Response(
                {
                    'success':      False,
                    'already_done': True,
                    'message':      msg,
                    'booking':      self._serialize_booking(booking),
                },
                status=409,
                            )
 
        # ── Guard: not a confirmed booking (e.g. PENDING payment) ──
        # Fell through to the claim below and came back "already scanned".
        if booking.status not in ('CONFIRMED', 'ON_HOLD'):
            return Response(
                {'success': False,
                 'message': f'This booking is not confirmed (status "{booking.status}").'},
                status=400,
            )

        # ── Mark as in_progress ──
        # Same atomic claim as the staff transitions. Losing the race here
        # means someone else already advanced this booking, which is exactly
        # what the already_done contract above describes — so reuse it rather
        # than inventing a second shape for installed apps to learn.
        # ON_HOLD is a source: a held patient who steps back in and shows their
        # QR goes straight in. It was told "Already Attended" (audit HD-5).
        # The front-desk person who scanned and accepted (ROADMAP 71), picked in
        # the web's popup. Absent (the app, an older web) changes nothing.
        extra = {}
        try:
            from hospitals.desk_staff import staff_for_request
            found, staff = staff_for_request(request.data, booking.hospital_id)
        except ValueError as exc:
            return Response({'success': False, 'message': str(exc),
                             'code': 'staff_token_invalid'}, status=400)
        if found:
            extra['completed_by_staff_id'] = staff.pk if staff else None
            extra['staff_picked_at'] = timezone.now()

        if not _claim_transition(booking, ('CONFIRMED', 'ON_HOLD'), 'IN_PROGRESS',
                                 called_at=timezone.now(), **extra):
            booking.refresh_from_db()
            return Response({
                'success':      False,
                'already_done': True,
                'message':      'This token was already scanned.',
                'booking':      self._serialize_booking(booking),
            }, status=409)

        logger.info(
            'QR scan: booking %s → in_progress by user %s (hospital %s)',
            booking.id, request.user.id, self._get_hospital_id(request.user),
        )
        push_booking_in_progress(booking)  # patient "you're next" alert
        _whatsapp_async(send_queue_advance, booking, 'queue-advance')

        patient = booking.patient_display_name
        return Response({
            'success': True,
            'message': f'✅ {patient} marked as In Consultation.',
            'booking': self._serialize_booking(booking),
            'staff_today': staff_today(booking),     # ROADMAP 71b: the desk's toast
        })
 


# ── Hospital: front-desk walk-in token ───────────────────────────────────────
# A doctor with no slots takes walk-ins only; their bookings carry this slot.
# parse_slot_datetime reads it as None, so reminders and refund tiers skip it,
# and queue_sort_key queues it at the minute it was added. WALK_IN_SLOT itself
# lives in bookings.utils.


class WalkInBookingView(APIView):
    """POST /api/bookings/walk-in/ — the reception desk gives a token to a
    patient standing at the counter: today, a doctor of this hospital, ₹0.

    The patient pays at the desk, so there is no Payment row and nothing for
    TokenWalla to bill; run_daily_payouts settles such a booking at ₹0.

    The patient's account is found by mobile or created password-less (they
    sign in later with an OTP, which LoginView already accepts). That is what
    makes every existing queue message — confirmation, you're next, called,
    hold — reach their phone with no walk-in special case.

    `whatsapp_consent` must be `true` to send the confirmation. A new account
    stores it as its whatsapp_opt_in; an existing account keeps its own
    setting (an opt-out made in the app still wins).
    """
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def post(self, request):
        import re
        from doctors.models import Doctor
        from payments.views import _generate_token
        from users.models import User

        d = request.data
        name    = ' '.join(str(d.get('name', '')).split())[:100]
        mobile  = str(d.get('mobile', '')).strip()
        consent = d.get('whatsapp_consent') is True

        if len(name) < 2:
            return Response({'message': "Enter the patient's name."}, status=400)
        if not re.match(r'^[6-9]\d{9}$', mobile):
            return Response({'message': 'Enter a valid 10-digit mobile number.'}, status=400)
        try:
            doctor_id = int(d.get('doctor_id'))
        except (TypeError, ValueError):
            return Response({'message': 'Pick a doctor.'}, status=400)

        age, age_error = clean_age(d.get('patient_age'))
        if age_error:
            return Response({'message': age_error}, status=400)

        number, number_error = clean_day_number(d.get('day_number'))
        if number_error:
            return Response({'message': number_error}, status=400)

        hospital_id = _get_user_hospital_id(request.user)
        today = timezone.localdate()
        with transaction.atomic():
            # The doctor-row lock the paid paths take (capacity.
            # check_slot_available_locked), so two desks adding the last seat
            # can't both see it free. Not that function itself: it also
            # enforces the 2h online-booking cutoff, and a walk-in is now.
            doctor = (Doctor.objects.select_for_update()
                      .filter(pk=doctor_id, hospital_id=hospital_id).first())
            if doctor is None:
                return Response({'message': 'Doctor not found at this hospital.'}, status=404)
            if not doctor.available:
                return Response({'message': f'{doctor.name} is marked unavailable.'}, status=400)

            slot = str(d.get('slot', '')).strip()
            # No slot sent (the website, ROADMAP 107) = the Walk-in line, never full.
            # A slot sent (installed apps) keeps the old rules below.
            if not doctor.slots or not slot:
                slot = WALK_IN_SLOT
            elif slot not in doctor.slots:
                return Response({'message': "Pick one of this doctor's slots."}, status=400)
            elif d.get('override_full') is not True:
                booked = _booked_count(doctor, today, slot)
                if booked >= doctor.max_per_slot:
                    return Response({
                        'code': 'slot_full',
                        'message': f'{slot} is full ({booked} of {doctor.max_per_slot}).',
                    }, status=409)

            if number is not None and Booking.objects.filter(
                    doctor=doctor, date=today, day_number=number).exists():
                # Any status: a cancelled number is never handed out again.
                return Response({
                    'code': 'number_taken',
                    'message': f'Token {number} is already given today. Leave it blank for the next number.',
                }, status=400)

            user = User.objects.filter(mobile=mobile).first()
            if user is not None and user.role != 'patient':
                return Response({'message': 'This number belongs to a hospital or admin account.'},
                                status=400)
            if user is not None and user.status != 'active':
                return Response({'message': "This patient's account is blocked."}, status=400)
            if user is None:
                user = User(username=mobile, mobile=mobile, first_name=name,
                            whatsapp_opt_in=consent)
                user.set_unusable_password()
                user.save()

            booking = Booking.objects.create(
                user=user, doctor=doctor, hospital_id=doctor.hospital_id,
                date=today, slot=slot, token=_generate_token(),
                # ROADMAP 104: with LIVE_QUEUE_PAID on, a ₹0 token has no live
                # view until its ₹11 is paid; off (default) it keeps it, as before.
                status=Booking.CONFIRMED, queue_access=not settings.LIVE_QUEUE_PAID,
                # They're at the counter; the 2h-before reminder would be noise.
                reminder_sent=True,
                # The phone's owner may be booking for a child or parent.
                booked_for_name='' if name == user.first_name else name,
                booked_via='desk', patient_age=age,
                day_number=number or next_day_number(doctor, today),
            )

        if consent:
            _whatsapp_async(send_booking_confirmation, booking, 'walk-in')
        return Response(BookingSerializer(booking, context={'request': request}).data, status=201)


# ── Self check-in at reception (ROADMAP 59) ──────────────────────────────────
# A patient scans the hospital's "Scan to get your token" poster, picks one of
# today's doctors, proves their mobile with an OTP and gets a ₹0 token, the
# same booking the desk walk-in makes. Staff do nothing: it lands in Waiting
# with a "Self check-in" tag (booked_via='self'). The Railway switch
# SELF_CHECKIN decides who has it: off (default), optional (each hospital's
# Profile switch, also its pause) or on (every hospital).

SELF_CHECKIN_LATE_MINUTES = 60   # a slot that started up to an hour ago is still offered
SELF_ACTIVE = (Booking.CONFIRMED, Booking.IN_PROGRESS, Booking.ON_HOLD)


def _self_checkin_hospital(pk):
    """The hospital, if a patient may see its check-in page: active, not a
    [TEST] fixture. None otherwise (the page then says not found)."""
    from hospitals.models import exclude_test_hospitals
    return exclude_test_hospitals(Hospital.objects.filter(pk=pk, status='active')).first()


def _self_checkin_slots(doctor, today, now):
    """Today's slots a patient at reception may take: seats left, and not
    started more than an hour ago. A doctor with no slots has one walk-in queue."""
    from tokenwalla.utils import parse_slot_datetime
    if not doctor.slots:
        return [WALK_IN_SLOT]
    late = now - timedelta(minutes=SELF_CHECKIN_LATE_MINUTES)
    out = []
    for slot in doctor.slots:
        start = parse_slot_datetime(today, slot)
        if start is None or start < late:
            continue
        if _booked_count(doctor, today, slot) < doctor.max_per_slot:
            out.append(slot)
    return out


def _self_checkin_doctors(hospital, today):
    """Doctors a patient may check in with today: available, working today, not on leave."""
    from doctors.models import Doctor, DoctorLeave
    day = today.strftime('%a')
    on_leave = set(DoctorLeave.objects.filter(date=today, doctor__hospital=hospital)
                   .values_list('doctor_id', flat=True))
    return [d for d in Doctor.objects.filter(hospital=hospital, available=True).order_by('name')
            if d.id not in on_leave and (not d.days or day in d.days)]


class SelfCheckinInfoView(APIView):
    """GET /api/bookings/self-checkin/<hospital_id>/ — public. What the poster's
    page shows: the hospital, whether check-in is on, today's doctors and the
    slots still open. Reads only."""
    permission_classes = []
    authentication_classes = []

    def get(self, request, hospital_id):
        hospital = _self_checkin_hospital(hospital_id)
        if hospital is None:
            return Response({'message': 'Hospital not found.'}, status=404)
        body = {'hospital': {'id': hospital.id, 'name': hospital.name, 'city': hospital.city},
                'enabled': hospital.self_checkin_open, 'doctors': []}
        if hospital.self_checkin_open:
            today, now = timezone.localdate(), timezone.now()
            for d in _self_checkin_doctors(hospital, today):
                slots = _self_checkin_slots(d, today, now)
                body['doctors'].append({'id': d.id, 'name': d.name, 'fee': d.fee,
                                        'specialization': d.specialization, 'slots': slots})
        return Response(body)


class SelfCheckinView(APIView):
    """POST /api/bookings/self-checkin/ — take today's token at reception.

    Body: doctor_id, slot, whatsapp_consent, and, unless signed in as a patient,
    mobile + otp_token (from /auth/otp/verify/) + name for a new number. A new
    number gets a password-less account (as the desk walk-in makes) and the
    response carries a login so the token page opens straight away.

    One active token per patient per doctor per day: a second scan answers 409
    `already` with the token they hold.
    """
    permission_classes = []

    def post(self, request):
        import re
        from doctors.models import Doctor
        from payments.views import _generate_token
        from users.auth_views import check_otp_proof, clear_otp_proof
        from users.models import User
        from users.serializers import UserSerializer
        from users.sessions import issue_tokens

        d = request.data
        consent = d.get('whatsapp_consent') is True
        try:
            doctor_id = int(d.get('doctor_id'))
        except (TypeError, ValueError):
            return Response({'message': 'Pick a doctor.'}, status=400)

        signed_in = getattr(request.user, 'is_authenticated', False)
        if signed_in:
            if request.user.role != 'patient':
                return Response({'message': 'Sign in as a patient to take a token.'}, status=403)
            mobile = request.user.mobile
        else:
            mobile = str(d.get('mobile', '')).strip()
            otp_token = str(d.get('otp_token', '')).strip()
            if not re.match(r'^[6-9]\d{9}$', mobile):
                return Response({'message': 'Enter a valid 10-digit mobile number.'}, status=400)
            # The nonce only, never the legacy flag: a new path has no old installs to carry.
            if not otp_token or not check_otp_proof(mobile, otp_token):
                return Response({'code': 'otp_required',
                                 'message': 'Verify your mobile with the OTP first.'}, status=401)
        name = ' '.join(str(d.get('name', '')).split())[:100]
        age, age_error = clean_age(d.get('patient_age'))
        if age_error:
            return Response({'message': age_error}, status=400)

        today, now = timezone.localdate(), timezone.now()
        with transaction.atomic():
            doctor = (Doctor.objects.select_for_update().select_related('hospital')
                      .filter(pk=doctor_id).first())
            hospital = doctor and _self_checkin_hospital(doctor.hospital_id)
            if hospital is None:
                return Response({'message': 'Doctor not found.'}, status=404)
            if not hospital.self_checkin_open:
                return Response({'code': 'paused',
                                 'message': 'Self check-in is off here. Please ask at the desk.'}, status=409)
            # At the hospital, not at home (ROADMAP 104): the phone must be within
            # 200 m of the map pin. Browser location can be faked; this stops the
            # casual case, not a determined one.
            try:
                lat, lng = float(d.get('lat')), float(d.get('lng'))
            except (TypeError, ValueError):
                lat = lng = None
            if lat is None or not (-90 <= lat <= 90 and -180 <= lng <= 180):
                return Response({'code': 'too_far', 'message': 'Please scan this at the hospital.'},
                                status=403)
            if haversine_m(lat, lng, hospital.latitude, hospital.longitude) > SELF_CHECKIN_RADIUS_M:
                return Response({'code': 'too_far', 'message': 'Please scan this at the hospital.'},
                                status=403)
            if doctor not in _self_checkin_doctors(hospital, today):
                return Response({'message': f'{doctor.name} is not seeing patients today.'}, status=409)
            slot = str(d.get('slot', '')).strip() or (WALK_IN_SLOT if not doctor.slots else '')
            if slot not in _self_checkin_slots(doctor, today, now):
                return Response({'code': 'slot_full',
                                 'message': 'That time is full or over. Pick another.'}, status=409)

            user = request.user if signed_in else User.objects.filter(mobile=mobile).first()
            if user is not None and user.role != 'patient':
                return Response({'message': 'This number belongs to a hospital or admin account.'},
                                status=400)
            if user is not None and user.status != 'active':
                return Response({'message': 'This account is blocked.'}, status=400)
            if user is None:
                if len(name) < 2:
                    return Response({'code': 'name_required', 'message': 'Enter your name.'}, status=400)
                user = User(username=mobile, mobile=mobile, first_name=name, whatsapp_opt_in=consent)
                user.set_unusable_password()
                user.save()

            held = (Booking.objects.filter(user=user, doctor=doctor, date=today, status__in=SELF_ACTIVE)
                    .first())
            if held is not None:
                return Response({'code': 'already', 'message': 'You already have a token for today.',
                                 'booking': BookingSerializer(held, context={'request': request}).data},
                                status=409)

            booking = Booking.objects.create(
                user=user, doctor=doctor, hospital_id=doctor.hospital_id,
                date=today, slot=slot, token=_generate_token(),
                status=Booking.CONFIRMED, queue_access=not settings.LIVE_QUEUE_PAID,  # ROADMAP 104
                reminder_sent=True,      # they're at reception already
                booked_via='self', patient_age=age,
                day_number=next_day_number(doctor, today),
            )

        body = {'booking': BookingSerializer(booking, context={'request': request}).data}
        if not signed_in:
            clear_otp_proof(mobile)
            r = issue_tokens(user, request)
            body.update(access=str(r.access_token), refresh=str(r), user=UserSerializer(user).data)
        if consent:
            _whatsapp_async(send_booking_confirmation, booking, 'walk-in')
        # Reception may have the queue closed: tell the hospital's devices.
        _whatsapp_async(push_new_booking_to_hospital, booking, 'self check-in push')
        return Response(body, status=201)


# ── Share my queue (ROADMAP 84) ──────────────────────────────────────────────
# A patient sends family a link; the page shows where they are in the queue,
# with no login. The key is signed (unforgeable) and carries the booking's
# date and slot, so a reschedule kills old links.

from rest_framework.throttling import AnonRateThrottle


class QueueLiveThrottle(AnonRateThrottle):
    scope = 'queue_live'


class QueueLiveView(APIView):
    """GET /api/bookings/live/<key>/ — public. Exactly these fields, nothing
    about the patient: provider, hospital, date, slot, state, position (only
    once the desk is working through TokenWalla today), doctor delay."""
    permission_classes = []
    authentication_classes = []
    throttle_classes = [QueueLiveThrottle]

    def get(self, request, key):
        from django.core import signing
        from doctors.serializers import DoctorSerializer
        from .serializers import LIVE_SALT, waiting_position

        done = {'state': 'done'}
        try:
            data = signing.loads(key, salt=LIVE_SALT)
            b = (Booking.objects.select_related('doctor', 'scan', 'hospital')
                 .filter(pk=data['b']).first())
        except (signing.BadSignature, KeyError, TypeError, ValueError):
            b = None
        if b is None or str(b.date) != data.get('d') or b.slot != data.get('s'):
            return self._send(done)

        today = timezone.localdate()
        body = {
            'provider_name': b.doctor.name if b.doctor_id else (b.scan.name if b.scan_id else ''),
            'provider_kind': 'DOCTOR' if b.doctor_id else 'SCAN',
            'hospital_name': b.hospital.name if b.hospital_id else '',
            'city': b.hospital.city if b.hospital_id else '',
            'date': str(b.date), 'slot': b.slot,
            'doctor_id': b.doctor_id, 'scan_id': b.scan_id,
            'queue_position': None, 'delay_minutes': 0, 'delay_reason': '',
        }
        if b.date < today or b.status not in ('CONFIRMED', 'IN_PROGRESS', 'ON_HOLD'):
            body['state'] = 'done'
        elif b.date > today:
            body['state'] = 'upcoming'
        elif b.status == 'IN_PROGRESS':
            body['state'] = 'with_doctor'
        elif b.status == 'ON_HOLD':
            body['state'] = 'on_hold'
        else:
            body['state'] = 'waiting'
            # The number is right only if the desk runs today's queue on TokenWalla.
            desk_live = Booking.objects.filter(**b.provider_filter, date=today,
                                               status__in=('IN_PROGRESS', 'COMPLETED')).exists()
            if desk_live:
                body['queue_position'] = waiting_position(b)
            if b.doctor_id and b.doctor.running_delay_minutes > 0:
                body['delay_minutes'] = b.doctor.running_delay_minutes
                body['delay_reason'] = DoctorSerializer().get_delay_reason(b.doctor)
        return self._send(body)

    @staticmethod
    def _send(body):
        r = Response(body)
        r['Cache-Control'] = 'no-store'
        return r
