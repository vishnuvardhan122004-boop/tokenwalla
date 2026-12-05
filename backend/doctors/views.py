import json
from datetime import datetime, timedelta
from types import SimpleNamespace

from django.db.models import Count, F, Prefetch, Q
from django.utils import timezone

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import DELAY_REASONS, Doctor, DoctorLeave
from .serializers import DoctorSerializer
from hospitals.models import (
    Hospital, in_segment, exclude_test_hospitals, show_test_hospitals_to,
)
from payments.payout_utils import payout_target
from tokenwalla.pagination import OptionalPagination
from tokenwalla.permissions import IsHospitalStaff, IsDoctorOwnerHospitalOrAdmin
from tokenwalla.utils import claim_tap, cutoff_hours_for, is_slot_bookable, open_on_day, within_booking_window

import logging
import threading

from users.sessions import requester

# The fields that decide where a doctor's payout is sent; changing any of them
# stamps Doctor.payout_details_changed_at (ROADMAP 65b).
PAYOUT_ROUTE_FIELDS = ('payment_method', 'upi_vpa', 'bank_account_number', 'ifsc',
                       'account_holder_name', 'payout_to_hospital')

logger = logging.getLogger('tokenwalla')


def _validation_failed(errors):
    """400 for a refused doctor form. `message` is the first reason in plain
    words: the app shows `message` before `errors`, so a bare "Validation
    failed" was all a hospital ever saw. `errors` is unchanged for the web."""
    first = next(iter(errors.values()), 'Validation failed')
    if isinstance(first, (list, tuple)):
        first = first[0] if first else 'Validation failed'
    if isinstance(first, dict):     # a nested serializer's errors
        first = 'Validation failed'
    return Response({'message': str(first), 'errors': errors},
                    status=status.HTTP_400_BAD_REQUEST)


def _empty_totals():
    """Zeroed hospital-wide totals for a hospital with no doctors yet."""
    return {
        'total_collected': '0', 'doctor_fees_collected': '0', 'service_revenue': '0',
        'gateway_fees': '0', 'gst_collected': '0', 'service_total': '0',
        'offline_doctor_fee': '0', 'refunded_to_patient': '0',
        'pending_payout': '0', 'paid_amount': '0', 'doctor_count': 0,
    }


def _notify_doctor_unavailable(doctor_id, date=None, reason='', booking_ids=None):
    """Flag today's active bookings for a just-unavailable doctor as eligible for
    a free reschedule, and notify each patient (push + WhatsApp) off-thread.

    Runs in a background thread so the availability toggle responds instantly and
    slow external APIs (push/WhatsApp) can never block or fail it. Best-effort.

    `date` defaults to today (the availability toggle); a DoctorLeave passes its
    own day and optional `reason`, which only decorates the push.

    `booking_ids` replaces the date: exactly those bookings (still CONFIRMED or
    ON_HOLD when the thread runs) are flagged and told — the tokens
    `_tell_timing_change` found on a slot or a weekday that is gone.
    """
    def _run():
        from django.db import connection
        from django.utils import timezone
        from bookings.models import Booking
        from notifications.push import push_doctor_unavailable
        from notifications.whatsapp import send_doctor_unavailable
        try:
            today = date or timezone.localdate()
            held = Booking.objects.filter(doctor_id=doctor_id, status__in=['CONFIRMED', 'ON_HOLD'])
            affected = list(
                (held.filter(id__in=booking_ids) if booking_ids is not None else held.filter(date=today))
                .select_related('user', 'doctor', 'hospital')
            )
            if not affected:
                return
            # Flag them all first so the free-reschedule CTA is live even if a
            # notification send is slow or fails.
            Booking.objects.filter(id__in=[b.id for b in affected]).update(free_reschedule=True)
            for b in affected:
                b.free_reschedule = True
                try:
                    push_doctor_unavailable(b, reason)
                except Exception as exc:
                    logger.warning('doctor_unavailable push failed for booking %s: %s', b.id, exc)
                try:
                    send_doctor_unavailable(b)
                except Exception as exc:
                    logger.warning('doctor_unavailable WhatsApp failed for booking %s: %s', b.id, exc)
            logger.info('Doctor %s unavailable — notified %d patient(s) for %s', doctor_id, len(affected),
                        'a timing change' if booking_ids is not None else today)
        except Exception as exc:
            logger.exception('doctor_unavailable dispatch failed for doctor %s: %s', doctor_id, exc)
        finally:
            connection.close()

    threading.Thread(target=_run, name=f'doc-unavail-{doctor_id}', daemon=True).start()


def _timing_of(doctor):
    """The slots and working days as they stand, for `_tell_timing_change` to
    compare a save against. Take it BEFORE the save: serializer.save() updates
    the same object in place."""
    return list(doctor.slots or []), list(doctor.days or [])


def _tell_timing_change(doctor, before, skip_today=False):
    """After a doctor's slots or working days were saved, flag and tell (push +
    WhatsApp, free reschedule, through `_notify_doctor_unavailable`) the patients
    whose token sits on a slot or a weekday that this save took away. Returns
    how many were told, for the PATCH answer's `patients_told`.

    `before` is `_timing_of(doctor)` from before the save. Only what WAS open and
    now is not counts, so adding a slot or a day, reordering, or saving the same
    values again tells nobody, and a token that already sat on a closed day
    (booked before the server enforced working days) is not this edit's doing.
    Tokens from today on, CONFIRMED or ON_HOLD only. Never a walk-in (it has no
    slot of its own and `slots` never lists it) and never a token already flagged,
    since a leave day or a switch-off has told that patient. `skip_today`: this
    same save also switched the doctor off, and that alert covers today's tokens.
    """
    from bookings.models import Booking
    from bookings.utils import WALK_IN_SLOT

    old_slots, old_days = before
    gone = set(old_slots) - set(doctor.slots or [])
    if not gone and set(old_days) == set(doctor.days or []):
        return 0
    was_open = SimpleNamespace(days=old_days)       # open_on_day reads only `.days`
    today = timezone.localdate()
    held = (Booking.objects
            .filter(doctor_id=doctor.id, date__gte=today, free_reschedule=False,
                    status__in=['CONFIRMED', 'ON_HOLD'])
            .exclude(slot=WALK_IN_SLOT))
    if skip_today:
        held = held.exclude(date=today)
    ids = [pk for pk, day, slot in held.values_list('id', 'date', 'slot')
           if slot in gone or (open_on_day(was_open, day) and not open_on_day(doctor, day))]
    if ids:
        _notify_doctor_unavailable(doctor.id, reason='Timings changed', booking_ids=ids)
    return len(ids)


# set-delay is a timer: 0 (clear) or any multiple of 5 minutes up to 3 hours.
# Bounded and stepped rather than free input so a fat-fingered value ("500")
# 400s instead of broadcasting nonsense to every patient booked today. Every
# older preset (10/15/20/30/45/60) is a multiple of 5, so installed apps that
# still send them keep working.
DELAY_MAX_MINUTES = 180
DELAY_STEP_MINUTES = 5


def _dispatch_doctor_delay_notifications(doctor_id, delay_minutes, escalated=False,
                                         reason='', arrived=False):
    """Broadcast a running-late alert (push + WhatsApp) to today's CONFIRMED
    patients for this doctor. Off-thread for the same reason as
    _notify_doctor_unavailable above — see CLAUDE.md's background-thread table,
    this is another row in it. Best-effort: a single patient's failed send
    never blocks the rest.

    `escalated` means the delay GREW (set_delay compares against the stored
    value). It overrides send_doctor_delay_alert's 15-minute re-send guard,
    because the guard otherwise swallows the one case that matters most: staff
    clicking 30 and then 60 as the doctor keeps slipping would leave every
    patient believing 30. The guard still absorbs a same-or-smaller repeat.

    `arrived=True` is the "doctor is in" announcement: push only, because no
    WhatsApp template for it is approved yet (so it rides this same thread
    rather than adding a seventh row to CLAUDE.md's table). `reason` is a key
    of DELAY_REASONS and only decorates the push — the approved WhatsApp
    template has no slot for it.
    """
    def _run():
        from django.db import connection
        from django.utils import timezone
        from bookings.models import Booking
        from bookings.utils import parse_slot_datetime, SLOT_FORMAT
        from notifications.push import push_doctor_arrived, push_doctor_delay
        from notifications.whatsapp import send_doctor_delay_alert
        try:
            today = timezone.localdate()
            affected = list(
                Booking.objects
                .filter(doctor_id=doctor_id, date=today, status=Booking.CONFIRMED)
                .select_related('user', 'doctor', 'hospital')
            )
            for b in affected:
                if arrived:
                    try:
                        push_doctor_arrived(b)
                    except Exception as exc:
                        logger.warning('doctor_arrived push failed for booking %s: %s', b.id, exc)
                    continue
                start = parse_slot_datetime(b.date, b.slot)
                updated_time = (
                    (start + timedelta(minutes=delay_minutes)).strftime(SLOT_FORMAT)
                    if start else b.slot
                )
                try:
                    push_doctor_delay(b, delay_minutes, updated_time,
                                      DELAY_REASONS.get(reason, ''))
                except Exception as exc:
                    logger.warning('doctor_delay push failed for booking %s: %s', b.id, exc)
                try:
                    send_doctor_delay_alert(b, delay_minutes, updated_time,
                                            escalated=escalated)
                except Exception as exc:
                    logger.warning('doctor_delay WhatsApp failed for booking %s: %s', b.id, exc)
            logger.info('Doctor %s %s — notified %d patient(s) for %s', doctor_id,
                        'arrived' if arrived else f'delay set to {delay_minutes} min',
                        len(affected), today)
        except Exception as exc:
            logger.exception('doctor_delay dispatch failed for doctor %s: %s', doctor_id, exc)
        finally:
            connection.close()

    threading.Thread(target=_run, name=f'doc-delay-{doctor_id}', daemon=True).start()


class DoctorViewSet(viewsets.ModelViewSet):
    serializer_class = DoctorSerializer
    # The global default (PageNumberPagination, PAGE_SIZE=50) silently capped
    # this list at 50 doctors, and no client reads `next` — so doctor 51 would
    # simply not exist to a patient, on the website and in the app, with no
    # error. Answer with the whole list unless the caller asks for a page.
    pagination_class = OptionalPagination
    # Reads are public; any write (create/update/partial_update/destroy) requires
    # an authenticated hospital-staff or admin account. Without this, the
    # class-level default let anonymous callers create, edit, and delete doctors
    # (and wipe their booking history). See get_permissions() below.
    permission_classes = [AllowAny]

    # Verbs that are safe to expose to the public (patients browsing doctors).
    _PUBLIC_ACTIONS = {'list', 'retrieve', 'slot_availability', 'record_view'}

    def get_permissions(self):
        """Public read, authenticated hospital/admin write.

        Custom @action methods (booking_summary, force_delete) declare their own
        permission_classes and enforce an explicit admin check inside the handler,
        so they are left to DRF's per-action resolution.
        """
        if self.action in self._PUBLIC_ACTIONS:
            return [AllowAny()]
        if self.action == 'create':
            # No object yet — ownership of the target hospital is enforced
            # inside create() against the submitted `hospital` field.
            return [IsAuthenticated(), IsHospitalStaff()]
        if self.action in ('update', 'partial_update', 'destroy'):
            # IsDoctorOwnerHospitalOrAdmin runs per-object in get_object(), so a
            # hospital can't edit/delete another hospital's doctor.
            return [IsAuthenticated(), IsHospitalStaff(), IsDoctorOwnerHospitalOrAdmin()]
        return super().get_permissions()

    def get_queryset(self):
        # Popular first, then id. The id tiebreak keeps the order total, which
        # pagination needs — ordering by view_count alone would let rows shuffle
        # between pages as counts change mid-browse.
        #
        # Clients re-rank what they receive (availability and city matter more
        # than popularity), but ordering here too means page 1 holds the most
        # popular doctors once there are more than PAGE_SIZE of them.
        # booking_count: completed visits, one aggregate for the whole list (a
        # ranking signal next to view_count; read-only, additive on the API).
        qs = (Doctor.objects.select_related('hospital')
              .annotate(booking_count=Count('bookings', filter=Q(bookings__status='COMPLETED')))
              .order_by('-view_count', 'id'))
        hospital_id = self.request.query_params.get('hospital')
        if hospital_id:
            qs = qs.filter(hospital_id=hospital_id)
        # Internal demo/test hospitals are not patient-facing. Left visible,
        # their doctors show up in the public browse list next to real ones —
        # and the demo doctor is the only row in the system set to collect the
        # FULL consultation fee, so a patient could be charged hundreds of
        # rupees for an appointment that does not exist, and we would then owe
        # a payout against it. Staff and admins still see them.
        if not show_test_hospitals_to(getattr(self.request, 'user', None)):
            qs = exclude_test_hospitals(qs, field='hospital__name')
            # ROADMAP 21: HospitalListView has always filtered status='active',
            # this did not. A hospital sitting at 'pending' (registered, never
            # approved) or 'rejected' kept every one of its doctors in the
            # public browse list — the facility hidden, the provider bookable.
            #
            # Gated on the same staff/admin predicate as the [TEST] rule, not
            # applied flat, because src/ADMIN/Hospitals.js drives its doctor
            # list, edit and delete through THIS queryset while listing
            # pending and rejected hospitals from /hospitals/admin/all/.
            # Filtering unconditionally would 404 an admin out of cleaning up
            # a rejected facility's doctors. A non-active facility's own staff
            # gain nothing here — HospitalLoginView 403s them at login.
            qs = qs.filter(hospital__status='active')

        # A scanning centre has Scans, not Doctors, so this should normally
        # match nothing. It is here because "should" is not a guarantee: a
        # centre mis-registered as a hospital, or one that added a doctor before
        # its kind was corrected, would otherwise leak a bookable row into the
        # installed app builds — which is exactly the failure the [TEST] filter
        # above was added for, after it happened in production on 2026-08-11.
        qs = in_segment(qs, Hospital.SEG_CONSULT, prefix='hospital__')
        # One query for every doctor's upcoming leave days instead of one per
        # doctor (the list serializer's leave_dates was an N+1: 100 extra
        # queries per /doctors/ page, the busiest public read).
        return qs.prefetch_related(Prefetch(
            'leaves',
            queryset=DoctorLeave.objects.filter(date__gte=timezone.localdate()).order_by('date'),
            to_attr='upcoming_leaves'))

    # ── Popularity ────────────────────────────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='view', permission_classes=[AllowAny])
    def record_view(self, request, pk=None):
        """Count one patient opening this doctor's page.

        Public and unauthenticated on purpose — most browsing happens before
        login, and a signal that only counted logged-in patients would rank the
        wrong doctors.

        A single atomic UPDATE via F(), not read-modify-write: two patients
        opening the same page at once would otherwise both read N and write
        N+1, losing a count. No row lock is needed because the database does
        the arithmetic.

        Deliberately NOT folded into retrieve(): that endpoint is also polled by
        the hospital dashboard and the admin screens, which would inflate the
        count with staff traffic and rank whichever doctor staff edit most.

        Returns 204 with no body. The clients fire this and ignore the result,
        so there is nothing worth serialising back. A repeat from the same
        visitor within the hour is a 204 that counts nothing (claim_tap).
        """
        key = claim_tap(request, 'doctor', pk)
        if key is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        updated = Doctor.objects.filter(pk=pk).update(view_count=F('view_count') + 1)
        if not updated:
            from django.core.cache import cache
            cache.delete(key)
            return Response({'message': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ── Slot availability ─────────────────────────────────────────────────────

    @action(detail=True, methods=['get'], url_path='slot-availability')
    def slot_availability(self, request, pk=None):
        """
        GET /api/doctors/<id>/slot-availability/?date=YYYY-MM-DD

        Returns per-slot booking counts:
            { "09:00 AM": { "booked": 2, "max": 10, "full": false, "too_soon": false } }

        A slot is also marked 'full' — the same flag the web + mobile UI
        already use to grey out / strike-through a slot and block selection —
        if it starts within BOOKING_CUTOFF_HOURS (2h) of right now. This means
        patients can no longer book a slot that's about to happen, without
        needing any frontend changes.

        Only counts bookings with status 'CONFIRMED' or 'IN_PROGRESS'.

        `priority_left` (additive): priority seats still free in the slot, 0
        when the doctor sells none or the slot is full.
        """
        from bookings.models import Booking
        from django.db.models import Count

        doctor = self.get_object()
        date = request.query_params.get('date', '').strip()

        if not date:
            return Response(
                {'error': 'date query param is required (YYYY-MM-DD)'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            datetime.strptime(date, '%Y-%m-%d')
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Expected YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        counts = (
            Booking.objects
            .filter(doctor=doctor, date=date, status__in=['CONFIRMED', 'IN_PROGRESS'])
            .values('slot')
            .annotate(count=Count('id'), priority=Count('id', filter=Q(is_priority=True)))
        )
        booked_map   = {row['slot']: row['count'] for row in counts}
        priority_map = {row['slot']: row['priority'] for row in counts}

        # Beyond max_days_ahead nothing is bookable. Marked `full` as well so an
        # installed app, which has never heard of `too_far`, greys the slots out.
        too_far = not within_booking_window(doctor, date)
        # A day the doctor doesn't work: closed (full + closed_day) for old clients too.
        closed_day = not open_on_day(doctor, date)
        # A leave day is closed the same way (full + on_leave) for old clients.
        leave = DoctorLeave.objects.filter(doctor=doctor, date=date).first()
        on_leave = leave is not None
        result = {}
        for slot in (doctor.slots or []):
            booked = booked_map.get(slot, 0)
            capacity_full = booked >= doctor.max_per_slot
            too_soon = not is_slot_bookable(date, slot, cutoff_hours_for(doctor))
            result[slot] = {
                'booked': booked,
                'max': doctor.max_per_slot,
                'too_soon': too_soon,
                'too_far': too_far,
                'closed_day': closed_day,
                'on_leave': on_leave,
                'leave_reason': leave.reason if leave else '',
                'full': capacity_full or too_soon or too_far or on_leave or closed_day,
                'priority_left': 0 if (capacity_full or too_soon or too_far or on_leave or closed_day
                                       or not doctor.priority_fee)
                                 else max(0, doctor.priority_per_slot - priority_map.get(slot, 0)),
            }
        return Response(result)

    # ── Booking summary (admin only) ──────────────────────────────────────────

    @action(
        detail=True,
        methods=['get'],
        url_path='booking-summary',
        permission_classes=[IsAuthenticated],
    )
    def booking_summary(self, request, pk=None):
        """
        GET /api/doctors/<id>/booking-summary/
        Admin only — returns booking counts for a doctor.
        Used by the admin frontend before showing the delete confirmation modal.
        """
        from bookings.models import Booking

        if not (request.user.is_authenticated and
                getattr(request.user, 'role', None) == 'admin'):
            return Response({'message': 'Admin access required.'}, status=403)

        doctor = self.get_object()
        qs = Booking.objects.filter(doctor=doctor)
        return Response({
            'total': qs.count(),
            'active': qs.filter(status__in=['CONFIRMED', 'IN_PROGRESS']).count(),
            'waiting': qs.filter(status='CONFIRMED').count(),
            'in_progress': qs.filter(status='IN_PROGRESS').count(),
            'completed': qs.filter(status='COMPLETED').count(),
            'cancelled': qs.filter(status='CANCELLED').count(),
        })

    # ── Force delete (admin only) ─────────────────────────────────────────────

    @action(
        detail=True,
        methods=['delete'],
        url_path='force-delete',
        permission_classes=[IsAuthenticated],
    )
    def force_delete(self, request, pk=None):
        """
        DELETE /api/doctors/<id>/force-delete/
        Admin only — cancels all active bookings, deletes all booking records,
        then deletes the doctor. Bypasses the on_delete=PROTECT guard.
        """
        from bookings.models import Booking
        from django.db import transaction

        if not (request.user.is_authenticated and
                getattr(request.user, 'role', None) == 'admin'):
            return Response({'message': 'Admin access required.'}, status=403)

        doctor = self.get_object()

        from payments.models import financial_rows_for
        blocking = financial_rows_for(doctor=doctor)
        if blocking:
            detail = ', '.join(f'{n} {label}' for label, n in blocking.items())
            return Response({
                'message': (
                    f'Refusing to delete: this would destroy {detail}. '
                    'Those rows are the record that money was collected, that '
                    'GST was charged on it, and that payouts were wired — they '
                    'must outlive the provider. Deactivate instead.'
                ),
                'blocking': blocking,
            }, status=409)

        with transaction.atomic():
            cancelled = Booking.objects.filter(
                doctor=doctor,
                status__in=['CONFIRMED', 'IN_PROGRESS'],
            ).update(status='CANCELLED')

            total_deleted = Booking.objects.filter(doctor=doctor).delete()[0]

            name = doctor.name
            doctor.delete()

        return Response({
            'message': (
                f'{name} deleted. '
                f'{cancelled} active booking(s) were cancelled. '
                f'{total_deleted} total booking records removed.'
            ),
            'cancelled_bookings': cancelled,
            'deleted_records': total_deleted,
        })

    # ── Payout / payment details (owning hospital or admin) ───────────────────

    @action(
        detail=True,
        methods=['get', 'put', 'patch'],
        url_path='payment-details',
        permission_classes=[IsAuthenticated, IsHospitalStaff, IsDoctorOwnerHospitalOrAdmin],
    )
    def payment_details(self, request, pk=None):
        """
        GET  /api/doctors/<id>/payment-details/  — read this doctor's payout/KYC details.
        PUT  /api/doctors/<id>/payment-details/  — update them (owning hospital or admin).

        Sensitive bank/UPI details are served ONLY here (never on the public
        doctor list/detail), gated to the owning hospital or an admin via
        IsDoctorOwnerHospitalOrAdmin, which get_object() enforces per-object.
        """
        from .serializers import DoctorPaymentDetailsSerializer

        doctor = self.get_object()  # runs object-level owner/admin permission

        if request.method == 'GET':
            return Response(DoctorPaymentDetailsSerializer(doctor).data)

        serializer = DoctorPaymentDetailsSerializer(doctor, data=request.data, partial=True)
        if not serializer.is_valid():
            return _validation_failed(serializer.errors)
        # Stamp a change to WHERE this doctor's money goes (ROADMAP 65b): the
        # admin Payouts screen flags it for 7 days so a swapped account is
        # checked with the hospital before anyone wires money to it. A first
        # fill-in from blank counts — that's the moment to check it.
        stamp = {}
        if any(serializer.validated_data.get(f, getattr(doctor, f)) != getattr(doctor, f)
               for f in PAYOUT_ROUTE_FIELDS):
            stamp['payout_details_changed_at'] = timezone.now()
            logger.info('Payout details changed for doctor %s by %s',
                        doctor.id, requester(request))
        serializer.save(**stamp)
        logger.info('Payment details updated for doctor %s', doctor.id)
        return Response(serializer.data)

    # ── Payment summary for a hospital's doctors (owning hospital or admin) ────

    @action(
        detail=False,
        methods=['get'],
        url_path='payment-summary',
        permission_classes=[IsAuthenticated, IsHospitalStaff],
    )
    def payment_summary(self, request):
        """
        GET /api/doctors/payment-summary/?hospital=<id>

        Per-doctor money tracker for the hospital dashboard's Doctor Payments
        page: appointments, amount collected, doctor earnings, TokenWalla service
        revenue, pending payout, paid-out amount and last payout date — plus
        hospital-wide totals for the summary cards. Owning hospital or admin only.
        """
        from django.db.models import Sum, Count, Max
        from bookings.models import Booking
        from payments.models import Payment, DoctorLedger, PayoutBatch, Refund

        hospital_id = request.query_params.get('hospital')
        if not hospital_id:
            return Response({'message': 'hospital query param is required.'}, status=400)

        user = request.user
        is_admin = getattr(user, 'role', None) == 'admin' or user.is_staff
        if not is_admin and str(getattr(user, 'last_name', '')) != str(hospital_id):
            return Response({'message': 'You can only view your own hospital.'}, status=403)

        # select_related('hospital'): payout_target() reads it for salaried doctors.
        doctors = list(Doctor.objects.filter(hospital_id=hospital_id)
                       .select_related('hospital').order_by('name'))
        if not doctors:
            return Response({'doctors': [], 'totals': _empty_totals()})

        # ── Aggregate in a handful of grouped queries (not per-doctor loops) ──
        def _index(rows, key):
            return {r[key]: r for r in rows}

        pay_rows = _index(
            Payment.objects
            .filter(booking__doctor__hospital_id=hospital_id, status=Payment.PAID)
            .values('booking__doctor_id')
            .annotate(
                collected=Sum('final_amount'),
                earnings=Sum('doctor_fee'),
                offline=Sum('offline_doctor_fee'),
                service=Sum('platform_fee'),
                gateway=Sum('gateway_fee'),
                gst=Sum('gst_amount'),
                paid_appointments=Count('id'),
            ),
            'booking__doctor_id',
        )
        appt_rows = _index(
            Booking.objects
            .filter(doctor__hospital_id=hospital_id)
            .values('doctor_id')
            .annotate(appointments=Count('id')),
            'doctor_id',
        )
        # Clawbacks for doctor no-shows (negative rows). Counted whether or not
        # they've been batched: a batch's total_amount is already net of any
        # clawback inside it, so `earnings + adjustments - paid` nets out either
        # way — see the pending derivation below.
        adjust_rows = _index(
            DoctorLedger.objects
            .filter(doctor__hospital_id=hospital_id,
                    reason=DoctorLedger.ABSENCE_REFUND)
            .values('doctor_id')
            .annotate(adjustments=Sum('amount')),
            'doctor_id',
        )
        # Cancellation refunds — collected online, then given back to the
        # patient. Both slices leave us: the doctor's share is never owed to the
        # doctor, and the platform's share is not our revenue. (Gateway fee and
        # GST are never refunded, so they need no netting.)
        refund_rows = _index(
            Refund.objects
            .filter(payment__booking__doctor__hospital_id=hospital_id)
            .values('payment__booking__doctor_id')
            .annotate(refunded=Sum('doctor_loss'),
                      service_refunded=Sum('platform_loss')),
            'payment__booking__doctor_id',
        )
        paid_rows = _index(
            PayoutBatch.objects
            .filter(doctor__hospital_id=hospital_id, status=PayoutBatch.PROCESSED)
            .values('doctor_id')
            .annotate(paid=Sum('total_amount'), last=Max('created_at')),
            'doctor_id',
        )

        def _num(v):
            return str(v if v is not None else 0)

        rows = []
        t_collected = t_doctor_fees = t_service = t_pending = t_paid = 0
        t_gateway = t_gst = t_offline = t_refunded = 0
        for d in doctors:
            p  = pay_rows.get(d.id, {})
            a  = appt_rows.get(d.id, {})
            ad = adjust_rows.get(d.id, {})
            rf = refund_rows.get(d.id, {})
            pd = paid_rows.get(d.id, {})

            online    = p.get('collected') or 0   # Σ final_amount (paid via TokenWalla)
            earnings  = p.get('earnings') or 0     # Σ doctor_fee captured ONLINE (FULL mode)
            offline   = p.get('offline') or 0      # Σ consultation fee collected at hospital
            gateway   = p.get('gateway') or 0
            gst       = p.get('gst') or 0
            adjust    = ad.get('adjustments') or 0   # ≤ 0
            refunded  = rf.get('refunded') or 0
            svc_back  = rf.get('service_refunded') or 0
            paid      = pd.get('paid') or 0
            last      = pd.get('last')

            # Our platform fee, net of the share handed back on cancellations.
            # Never negative: a refund's platform_loss is a percentage of that
            # same payment's platform_fee (see payments.refunds).
            service   = (p.get('service') or 0) - svc_back

            # What is still owed to this doctor. Derived from the fees actually
            # COLLECTED online, not from ledger rows: a ledger row only appears
            # once the nightly payout run has seen the visit COMPLETED, so a
            # ledger-driven "pending" read ₹0 while real money sat with us, and
            # fees already inside a QUEUED (not yet PROCESSED) batch showed up in
            # neither column. As a remainder this always holds:
            #   doctor_fee_online == pending_payout + paid_amount
            #                        + refunded_from_doctor_fee
            owed    = earnings + adjust - refunded
            pending = max(owed - paid, 0)

            # Doctor's consultation fee collected across BOTH rails (online for
            # FULL bookings, offline at the hospital for Service-Fee-Only ones),
            # less whatever went back to the patient on a cancellation.
            doctor_fees = earnings + offline - refunded
            # Grand total that changed hands: everything paid online PLUS the
            # consultation fee collected offline at the hospital, MINUS the whole
            # refunded pool. Netting each slice where it landed is what keeps the
            # remainder below equal to platform + gateway + GST.
            total = online + offline - refunded - svc_back

            # Everything the patient paid TokenWalla on top of the consultation
            # fee. Charged to the PATIENT — never deducted from the doctor or
            # billed to the hospital.
            #
            # Derived as the REMAINDER, not as platform+gateway+gst: legacy
            # pre-split payments carry a final_amount with every component field
            # at 0 (the old flat ₹15 booking fee, all of it ours), so summing
            # components silently dropped them and left the page showing a gap
            # nobody could account for. As a remainder this always holds:
            #   total_collected == doctor_fees_collected + service_total
            service_total = max(total - doctor_fees, 0)

            t_collected  += total
            t_doctor_fees += doctor_fees
            t_service    += service
            t_gateway    += gateway
            t_gst        += gst
            t_offline    += offline
            t_refunded   += refunded + svc_back
            t_pending    += pending
            t_paid       += paid

            # A salaried doctor is paid into the HOSPITAL's account, so "are the
            # payout details set?" must ask the target, not the doctor — else the
            # dashboard nags for bank details that would never be used.
            target = payout_target(d)

            rows.append({
                'id':               d.id,
                'name':             d.name,
                'specialization':   d.specialization,
                'fee':              d.fee,
                'collection_mode':  d.payment_collection_mode,
                'payment_method':   d.payment_method,
                'payout_to_hospital': d.payout_to_hospital,
                'has_payout_details': bool(target.upi_vpa or target.bank_account_number),
                'appointments':     a.get('appointments', 0),
                'paid_appointments': p.get('paid_appointments', 0),
                'total_collected':  _num(total),          # gross (online + offline)
                'online_collected': _num(online),         # captured via TokenWalla
                'doctor_fees_collected': _num(doctor_fees),
                'doctor_fee_online':     _num(earnings),  # captured by us → payable
                'offline_doctor_fee':    _num(offline),   # collected at the hospital
                'refunded_to_patient':   _num(refunded + svc_back),  # whole pool
                'refunded_from_doctor_fee': _num(refunded),           # …its doctor slice
                'refunded_from_service':    _num(svc_back),           # …and ours
                'service_revenue':  _num(service),          # platform fee alone
                'gateway_fee':      _num(gateway),
                'gst_collected':    _num(gst),
                'service_total':    _num(service_total),    # platform + gateway + GST
                'pending_payout':   _num(pending),
                'paid_amount':      _num(paid),
                'last_payout_date': last.isoformat() if last else None,
            })

        return Response({
            'doctors': rows,
            'totals': {
                'total_collected':       _num(t_collected),
                'doctor_fees_collected': _num(t_doctor_fees),
                'offline_doctor_fee':    _num(t_offline),
                'refunded_to_patient':   _num(t_refunded),
                'service_revenue':       _num(t_service),
                'gateway_fees':          _num(t_gateway),
                'gst_collected':         _num(t_gst),
                'service_total':         _num(max(t_collected - t_doctor_fees, 0)),
                'pending_payout':        _num(t_pending),
                'paid_amount':           _num(t_paid),
                'doctor_count':          len(doctors),
            },
        })

    # ── Doctor Running Late (owning hospital or admin) ─────────────────────────

    @action(
        detail=True,
        methods=['post'],
        url_path='set-delay',
        permission_classes=[IsAuthenticated, IsHospitalStaff, IsDoctorOwnerHospitalOrAdmin],
    )
    def set_delay(self, request, pk=None):
        """
        POST /api/doctors/<id>/set-delay/
        Body: { "delay_minutes": 0 or a multiple of 5 up to 180,
                "reason": "" | "surgery" | "emergency" | "on_the_way" }

        Sets the doctor's running-late status and broadcasts it (push +
        WhatsApp, off-thread) to today's CONFIRMED patients. `delay_minutes=0`
        clears the flag without sending a broadcast — there's no "running 0
        minutes late" message to send (use `arrived/` to announce the doctor
        is in). Sending the current value again re-pings by push; WhatsApp's
        15-minute guard still suppresses a same-or-smaller repeat.

        Returns `notified_count`: how many patients were queued for
        notification (best-effort — sends happen off-thread, so this counts
        eligibility, not confirmed delivery).
        """
        from django.utils import timezone
        from bookings.models import Booking

        doctor = self.get_object()  # runs object-level owner/admin permission

        raw = request.data.get('delay_minutes')
        try:
            delay_minutes = int(raw)
        except (TypeError, ValueError):
            return Response(
                {'message': 'delay_minutes is required and must be an integer.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not (0 <= delay_minutes <= DELAY_MAX_MINUTES
                and delay_minutes % DELAY_STEP_MINUTES == 0):
            return Response(
                {'message': f'delay_minutes must be 0 (clear) or a multiple of '
                            f'{DELAY_STEP_MINUTES} up to {DELAY_MAX_MINUTES}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reason = str(request.data.get('reason', '') or '').strip()
        if reason and reason not in DELAY_REASONS:
            return Response(
                {'message': f'reason must be one of {sorted(DELAY_REASONS)}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Read before the write: a delay that GREW has to reach patients even
        # inside the WhatsApp sender's 15-minute re-send window, or 30 → 60 as
        # the doctor keeps slipping leaves everyone believing 30.
        escalated = delay_minutes > doctor.running_delay_minutes

        doctor.running_delay_minutes = delay_minutes
        doctor.delay_updated_at = timezone.now()
        doctor.running_delay_reason = reason if delay_minutes > 0 else ''
        doctor.save(update_fields=['running_delay_minutes', 'delay_updated_at',
                                   'running_delay_reason'])

        notified_count = 0
        if delay_minutes > 0:
            notified_count = Booking.objects.filter(
                doctor=doctor, date=timezone.localdate(), status=Booking.CONFIRMED,
            ).count()
            if notified_count:
                _dispatch_doctor_delay_notifications(
                    doctor.id, delay_minutes, escalated=escalated, reason=reason)

        logger.info('Doctor %s delay set to %s min by user %s (reason=%r)',
                    doctor.id, delay_minutes, request.user.id, reason)
        return Response({
            'id': doctor.id,
            'running_delay_minutes': doctor.running_delay_minutes,
            'delay_updated_at': doctor.delay_updated_at,
            'notified_count': notified_count,
        })

    @action(
        detail=True,
        methods=['post'],
        url_path='arrived',
        permission_classes=[IsAuthenticated, IsHospitalStaff, IsDoctorOwnerHospitalOrAdmin],
    )
    def arrived(self, request, pk=None):
        """
        POST /api/doctors/<id>/arrived/   (no body)

        The doctor is in: clears the running-late flag and tells today's
        CONFIRMED patients (push only — no approved WhatsApp template yet).
        A no-op with `notified_count: 0` when no delay is active, so a double
        tap, or a doctor who was never marked late, announces nothing. The
        clear is a compare-and-set, so two simultaneous taps notify once.
        """
        from django.utils import timezone
        from bookings.models import Booking

        doctor = self.get_object()  # runs object-level owner/admin permission
        cleared = Doctor.objects.filter(
            pk=doctor.pk, running_delay_minutes__gt=0,
        ).update(running_delay_minutes=0, delay_updated_at=timezone.now(),
                 running_delay_reason='')

        notified_count = 0
        if cleared:
            notified_count = Booking.objects.filter(
                doctor=doctor, date=timezone.localdate(), status=Booking.CONFIRMED,
            ).count()
            if notified_count:
                _dispatch_doctor_delay_notifications(doctor.id, 0, arrived=True)

        logger.info('Doctor %s arrived (delay cleared=%s) by user %s — %d notified',
                    doctor.id, bool(cleared), request.user.id, notified_count)
        return Response({
            'id': doctor.id,
            'running_delay_minutes': 0,
            'notified_count': notified_count,
        })

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _prepare_data(self, raw):
        """
        Normalise multipart/form-data sent from the React dashboard / mobile app.
        Handles both QueryDict (multipart) and plain dict (JSON body).

        IMPORTANT: When a file is uploaded, DRF merges the uploaded file object
        directly into `request.data` (via QueryDict.update(files)). Calling
        `raw.copy()` on a QueryDict triggers Django's __deepcopy__, which tries
        to copy.deepcopy() every value — including open file handles
        (BufferedRandom), which cannot be pickled/deepcopied and crashes with:
            TypeError: cannot pickle 'BufferedRandom' instances

        Fix: rebuild the QueryDict manually using setlist() (no deepcopy),
        re-referencing the same original values — including file objects —
        without ever calling .copy() on a dict that may contain files.
        """
        from django.http import QueryDict

        if hasattr(raw, 'lists'):
            # QueryDict (multipart or urlencoded) — safe manual rebuild, no deepcopy
            data = QueryDict('', mutable=True)
            for key, values in raw.lists():
                data.setlist(key, list(values))
        else:
            # Plain dict (JSON body) — shallow copy is fine, no file objects possible
            data = dict(raw)

        # slots & days: JSON string → list
        for list_field in ('slots', 'days'):
            raw_val = data.get(list_field)
            if raw_val is not None and isinstance(raw_val, str):
                try:
                    decoded = json.loads(raw_val)
                    if isinstance(decoded, list):
                        if hasattr(data, 'setlist'):
                            data.setlist(list_field, decoded)
                        else:
                            data[list_field] = decoded
                    else:
                        raise ValueError(f'{list_field} JSON must be a list')
                except (json.JSONDecodeError, ValueError):
                    # Refuse, never save []: an empty `slots` would wipe the
                    # doctor's timings AND tell every booked patient their slot
                    # is gone (_tell_timing_change).
                    from rest_framework.exceptions import ValidationError
                    raise ValidationError({
                        'message': f"The doctor's {'timings' if list_field == 'slots' else 'working days'} "
                                   f'could not be read. Please try again.',
                        'errors': {list_field: ['Must be a JSON list.']},
                    })

        # available: string → bool
        avail = data.get('available')
        if avail is not None and isinstance(avail, str):
            data['available'] = avail.lower() not in ('false', '0', 'no', '')

        # numeric fields
        int_fields = (('experience', 0), ('max_per_slot', 10))
        float_fields = (('fee', 0.0),)

        for field, default in int_fields:
            val = data.get(field)
            if val is not None:
                try:
                    data[field] = int(val)
                except (ValueError, TypeError):
                    data[field] = default

        for field, default in float_fields:
            val = data.get(field)
            if val is not None:
                try:
                    data[field] = float(val)
                except (ValueError, TypeError):
                    data[field] = default

        return data

    # ── ViewSet action overrides ──────────────────────────────────────────────

    def create(self, request, *args, **kwargs):
        data = self._prepare_data(request.data)

        # A hospital account may only add doctors under its OWN hospital; admins
        # (or staff) may create for any hospital.
        user = request.user
        if not (getattr(user, 'role', None) == 'admin' or user.is_staff):
            own_hospital_id = str(getattr(user, 'last_name', '') or '')
            if str(data.get('hospital', '')) != own_hospital_id:
                return Response(
                    {'message': 'You can only add doctors to your own hospital.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        serializer = self.get_serializer(data=data)
        if not serializer.is_valid():
            logger.warning('Doctor create validation failed: %s', serializer.errors)
            return _validation_failed(serializer.errors)

        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        incoming = request.data
        incoming_keys = set(incoming.keys())

        # Fast-path: availability-only toggle
        # Handles plain JSON { "available": true/false } from the dashboard toggle;
        # skips _prepare_data so slots are never accidentally overwritten.
        if incoming_keys == {'available'}:
            raw_val = incoming.get('available')
            new_val = (
                raw_val
                if isinstance(raw_val, bool)
                else str(raw_val).lower() not in ('false', '0', 'no', '')
            )
            was_available = instance.available
            instance.available = new_val
            instance.save(update_fields=['available'])

            logger.info('Doctor %s availability set to %s', instance.id, new_val)

            # Became unavailable → notify today's booked patients + offer a free
            # reschedule. Only on a true→false transition, so re-saving 'off'
            # doesn't re-notify.
            if was_available and not new_val:
                _notify_doctor_unavailable(instance.id)

            return Response(DoctorSerializer(instance).data)

        # Full / partial form update (multipart FormData)
        data = self._prepare_data(incoming)

        serializer = self.get_serializer(instance, data=data, partial=True)
        if not serializer.is_valid():
            logger.warning('Doctor %s update validation failed: %s', instance.id, serializer.errors)
            return _validation_failed(serializer.errors)

        self.perform_update(serializer)
        # `patients_told` is additive: how many patients booked on a slot or a
        # day this save removed were told (0 for any other edit).
        return Response({**serializer.data, 'patients_told': self.patients_told})

    def perform_update(self, serializer):
        """Every doctor edit ends here: the dashboard's PATCH form and a PUT
        (nothing in the website or the app sends one, but it is routed and writes
        the same slots and days). Once it is saved, tell the patients it affects:
        today's tokens when the doctor was just switched off, and any token left
        on a slot or a weekday that is gone. Sets `self.patients_told` (the
        second count) for `partial_update`'s answer."""
        doctor = serializer.instance
        was_available, was_timing = doctor.available, _timing_of(doctor)
        super().perform_update(serializer)
        # The Edit Doctor form has its own Available switch and always takes
        # this path, so switching a doctor off there skipped the patient alert
        # and the free reschedule the card toggle sends (audit HD-2).
        went_off = was_available and not doctor.available
        if went_off:
            _notify_doctor_unavailable(doctor.id)
        self.patients_told = _tell_timing_change(doctor, was_timing, skip_today=went_off)

    @action(
        detail=True,
        methods=['post', 'delete'],
        url_path='leave',
        permission_classes=[IsAuthenticated, IsHospitalStaff, IsDoctorOwnerHospitalOrAdmin],
    )
    def leave(self, request, pk=None):
        """
        POST   /api/doctors/<id>/leave/            { "date": "YYYY-MM-DD", "reason": "" }
        DELETE /api/doctors/<id>/leave/?date=YYYY-MM-DD

        Closes ONE day for this doctor (today or later, inside max_days_ahead):
        nobody can book or reschedule onto it, and patients already booked that
        day get the free-reschedule flag + push + WhatsApp. Posting a day that
        is already closed changes nothing and notifies nobody. DELETE reopens
        the day; it does not clear free_reschedule on bookings already flagged,
        because those patients were told. Returns { date, reason, affected }.
        """
        from django.utils import timezone
        from bookings.models import Booking

        doctor = self.get_object()  # runs object-level owner/admin permission
        raw = request.data.get('date') if request.method == 'POST' else request.query_params.get('date')
        try:
            day = datetime.strptime(str(raw or '').strip(), '%Y-%m-%d').date()
        except ValueError:
            return Response({'message': 'date is required (YYYY-MM-DD).'},
                            status=status.HTTP_400_BAD_REQUEST)

        if request.method == 'DELETE':
            DoctorLeave.objects.filter(doctor=doctor, date=day).delete()
            logger.info('Doctor %s leave on %s removed by user %s', doctor.id, day, request.user.id)
            return Response(status=status.HTTP_204_NO_CONTENT)

        if day < timezone.localdate():
            return Response({'message': 'That date has already passed.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if not within_booking_window(doctor, day.isoformat()):
            return Response({'message': f'That date is past how far ahead patients can book '
                                        f'({doctor.max_days_ahead} days).'},
                            status=status.HTTP_400_BAD_REQUEST)
        reason = str(request.data.get('reason', '') or '').strip()
        if len(reason) > 120:
            return Response({'message': 'reason must be 120 characters or fewer.'},
                            status=status.HTTP_400_BAD_REQUEST)

        row, created = DoctorLeave.objects.get_or_create(
            doctor=doctor, date=day, defaults={'reason': reason})
        affected = Booking.objects.filter(
            doctor=doctor, date=day, status__in=['CONFIRMED', 'ON_HOLD']).count()
        if created and affected:
            _notify_doctor_unavailable(doctor.id, day, reason)
        logger.info('Doctor %s leave on %s set by user %s — %d affected',
                    doctor.id, day, request.user.id, affected)
        return Response({'date': day.isoformat(), 'reason': row.reason, 'affected': affected})

    def destroy(self, request, *args, **kwargs):
        """
        Delete a doctor — the hospital dashboard's trash button (web and app).

        - 409 while ANY booking is still live (pending, waiting, in progress or
          on hold). The list was CONFIRMED / IN_PROGRESS only, so a held patient
          holding a paid token had their booking and Payment deleted unrefunded.
        - 409 if the doctor has any money history or any shared patient
          document. Deleting the bookings to get past Booking.doctor PROTECT
          cascades into Payment, Refund, ReschedulePayment, DoctorLedger,
          PayoutBatch and ScanReport — the GST record, hand-entered payout UTRs
          and patients' prescriptions, gone behind a 204. The same guard
          (financial_rows_for) already covered force-delete and both admins;
          this path was never wired to it.
        - Otherwise (a doctor added by mistake, or with only unpaid walk-in
          history) the historical bookings go with it, as before.
        """
        from bookings.models import Booking
        from django.db import transaction
        from django.db.models import ProtectedError
        from payments.models import financial_rows_for
        from scans.models import ScanReport

        instance = self.get_object()
        active = Booking.objects.filter(
            doctor=instance,
            status__in=Booking.REFUNDABLE_STATUSES,
        ).exists()

        if active:
            return Response(
                {
                    'error': 'Cannot delete a doctor with active bookings. '
                             'Please complete or cancel them first.',
                    'message': 'Cannot delete a doctor with active bookings. '
                               'Please complete or cancel them first.',
                },
                status=status.HTTP_409_CONFLICT,
            )

        blocking = financial_rows_for(doctor=instance)
        documents = ScanReport.objects.filter(booking__doctor=instance).count()
        if documents:
            blocking['shared documents'] = documents
        if blocking:
            detail = ', '.join(f'{n} {label}' for label, n in blocking.items())
            msg = (f'This doctor has history that must be kept ({detail}), so '
                   'they cannot be deleted. Mark the doctor Unavailable instead.')
            return Response({'error': msg, 'message': msg, 'blocking': blocking},
                            status=status.HTTP_409_CONFLICT)

        try:
            with transaction.atomic():
                # Remove historical bookings first so PROTECT doesn't block.
                Booking.objects.filter(doctor=instance).delete()
                self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    'error': 'This doctor has linked records and cannot be deleted.',
                    'message': 'This doctor has linked records and cannot be deleted.',
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)