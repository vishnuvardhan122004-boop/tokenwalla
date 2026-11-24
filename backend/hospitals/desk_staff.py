"""Extra front-desk staff for the staff incentive (ROADMAP 69).

The hospital's own payee (Hospital.incentive_*) is the "main desk". Each person
added here has a name, UPI, WhatsApp number (required) and hours, and a 4-digit
PIN. At the desk a person picks their name and enters the PIN; the server
returns a signed token and the web sends it with Complete, which stamps the
booking so the nightly ledger credits that person. No new account type: the
hospital still signs in once, with its own password.

The PIN only has to stop one person completing bookings under another's name,
so it is 4 digits, hashed, and locked after 5 wrong tries in 15 minutes.
"""
import logging

from django.contrib.auth.hashers import check_password, make_password
from django.core import signing
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from tokenwalla.utils import is_valid_mobile
from users.models import RateCounter

from .models import Hospital, HospitalStaff
from .serializers import HospitalPaymentDetailsSerializer
from .views import _is_owner_or_admin

logger = logging.getLogger('tokenwalla')

TOKEN_SALT = 'desk-staff'
TOKEN_MAX_AGE = 12 * 3600          # one shift; they pick their name again after
PIN_TRIES, PIN_WINDOW = 5, 15 * 60


def issue_desk_token(staff):
    return signing.dumps({'s': staff.pk, 'h': staff.hospital_id}, salt=TOKEN_SALT)


def normalize_mobile(value):
    """A pasted '+91 98765-43210', '098765 43210' or '91 9876543210' → '9876543210'.

    Only separators and a leading country/trunk prefix are dropped; whatever is
    left still has to pass is_valid_mobile (10 digits, starting 6-9).
    """
    digits = ''.join(ch for ch in str(value or '') if ch.isdigit())
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith('0'):
        digits = digits[1:]
    return digits


def staff_from_pick(raw, hospital_id):
    """The person picked in the "who handled this" popup (ROADMAP 71), no PIN.

    `None` / '' / 'main' = the hospital's main desk payee → returns None. Any
    other value must be an active, not-deleted person of THIS hospital, or it
    raises ValueError: a stale or forged id is refused, never credited to the
    main payee or to someone else's hospital.
    """
    if raw in (None, '', 'main'):
        return None
    try:
        return HospitalStaff.objects.get(pk=int(raw), hospital_id=hospital_id,
                                         active=True, deleted_at__isnull=True)
    except (HospitalStaff.DoesNotExist, ValueError, TypeError):
        raise ValueError('That staff member is not available any more. Pick again.')


def staff_for_request(data, hospital_id):
    """(found, staff) from a scan/Complete body.

    `staff_id` (the popup, no PIN) wins over `staff_token` (the PIN flow the
    vc56 app still sends). found=False means the body named nobody, so the
    caller leaves whatever is already on the booking alone.
    """
    if 'staff_id' in data:
        return True, staff_from_pick(data.get('staff_id'), hospital_id)
    token = data.get('staff_token')
    if token:
        return True, staff_from_token(token, hospital_id)
    return False, None


def staff_from_token(token, hospital_id):
    """The active HospitalStaff a desk token names, or raises ValueError.

    Used by Complete. A bad, expired or other-hospital token is an error, never a
    silent fall-back to the main payee: that would credit the wrong person.
    """
    try:
        data = signing.loads(token, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
        staff = HospitalStaff.objects.get(pk=data['s'], hospital_id=data['h'], active=True,
                                          deleted_at__isnull=True)
    except (signing.BadSignature, HospitalStaff.DoesNotExist, KeyError, TypeError):
        raise ValueError('Staff sign-in expired. Pick your name and enter your PIN again.')
    if staff.hospital_id != hospital_id:
        raise ValueError('That staff member belongs to a different hospital.')
    return staff


class HospitalStaffSerializer(serializers.ModelSerializer):
    # write-only; hashed in the view, never returned
    pin = serializers.RegexField(r'^\d{4}$', write_only=True, required=False,
                                 error_messages={'invalid': 'The PIN must be exactly 4 digits.'})
    start_time = serializers.TimeField(required=False, allow_null=True)
    end_time = serializers.TimeField(required=False, allow_null=True)

    class Meta:
        model = HospitalStaff
        fields = ['id', 'name', 'upi', 'upi_changed_at', 'phone', 'start_time', 'end_time',
                  'active', 'pin']
        read_only_fields = ['id', 'upi_changed_at']
        extra_kwargs = {'upi': {'required': False, 'allow_blank': True},
                        'phone': {'required': False, 'allow_blank': True}}

    def validate_name(self, value):
        v = value.strip()
        if not v:
            raise serializers.ValidationError('Enter a name.')
        return v

    def validate_upi(self, value):
        # The same format rule as the hospital's own payee UPI.
        return HospitalPaymentDetailsSerializer().validate_upi_id(value)

    def validate_phone(self, value):
        if not str(value or '').strip():
            return ''
        v = normalize_mobile(value)
        if not is_valid_mobile(v):
            raise serializers.ValidationError(
                'Enter a 10-digit Indian mobile number starting with 6, 7, 8 or 9.')
        return v

    def validate(self, attrs):
        # Compulsory on add and on every edit. A person saved before this rule
        # with no number keeps working at the desk until someone edits them.
        phone = attrs.get('phone', getattr(self.instance, 'phone', ''))
        if not phone:
            raise serializers.ValidationError({'phone': ['Enter a 10-digit mobile number.']})
        # Two people on one number means one "you've been paid" WhatsApp goes
        # to the wrong person. Deleted people don't count.
        hospital = self.context.get('hospital')
        if hospital and 'phone' in attrs:
            clash = (hospital.desk_staff.filter(phone=phone, deleted_at__isnull=True)
                     .exclude(pk=getattr(self.instance, 'pk', None)))
            if clash.exists():
                raise serializers.ValidationError(
                    {'phone': [f'{clash.first().name} already uses this number.']})
            if phone == normalize_mobile(hospital.incentive_phone):
                raise serializers.ValidationError(
                    {'phone': [f'{hospital.incentive_name or "The main desk payee"} already uses this number.']})
        return attrs


def _owned_hospital(request, pk):
    try:
        hospital = Hospital.objects.get(pk=pk)
    except Hospital.DoesNotExist:
        return None, Response({'message': 'Not found.'}, status=404)
    if not _is_owner_or_admin(request.user, hospital):
        return None, Response({'message': 'You can only manage your own hospital.'}, status=403)
    return hospital, None


class HospitalStaffListView(APIView):
    """GET (list, incl. inactive) / POST (add) /api/hospitals/<pk>/staff/."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        return Response(HospitalStaffSerializer(
            hospital.desk_staff.filter(deleted_at__isnull=True), many=True).data)

    def post(self, request, pk):
        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        s = HospitalStaffSerializer(data=request.data, context={'hospital': hospital})
        s.is_valid(raise_exception=True)
        pin = s.validated_data.pop('pin', None)
        if not pin:
            return Response({'pin': ['Set a 4-digit PIN.']}, status=400)
        staff = s.save(hospital=hospital, pin_hash=make_password(pin),
                       upi_changed_at=timezone.now() if s.validated_data.get('upi') else None)
        return Response(HospitalStaffSerializer(staff).data, status=201)


class HospitalStaffUnnamedView(APIView):
    """GET /api/hospitals/<pk>/staff/unnamed/ — rewards waiting for a name.

    While STAFF_NAMED_ONLY is on, a completed booking that earns money and has
    nobody named is held (ROADMAP 85b). The dashboard lists them so the desk can
    name who handled each one (PATCH /bookings/handled-by/<id>/). `[]` while
    the flag is off. Read only."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from payments.incentive_utils import STAFF_NAME_WINDOW_DAYS, unnamed_held
        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        rows = unnamed_held(hospital.pk).select_related('doctor', 'scan', 'user')[:200]
        return Response({
            'window_days': STAFF_NAME_WINDOW_DAYS,
            'bookings': [{
                'id': b.id, 'token': b.token, 'date': str(b.date), 'slot': b.slot,
                'patient_name': b.patient_display_name,
                'provider_name': (b.doctor.name if b.doctor_id else getattr(b.scan, 'name', '')) or '',
            } for b in rows],
        })


class HospitalStaffDetailView(APIView):
    """PATCH /api/hospitals/<pk>/staff/<sid>/ — edit, reset the PIN, or deactivate.
    DELETE — remove the person (ROADMAP 71); see `delete`."""
    permission_classes = [IsAuthenticated]

    def _get(self, request, pk, sid):
        hospital, err = _owned_hospital(request, pk)
        if err:
            return None, None, err
        try:
            return hospital, hospital.desk_staff.get(pk=sid, deleted_at__isnull=True), None
        except HospitalStaff.DoesNotExist:
            return None, None, Response({'message': 'Not found.'}, status=404)

    def delete(self, request, pk, sid):
        """Gone from the hospital's lists and the desk picker.

        Always HIDDEN (`deleted_at`, inactive), never removed: a hard delete
        raced a pick in flight (the desk tapping the name as the owner deletes
        it wrote a dangling FK, a 500 on the scan). A pick that lands in that
        instant is credited to the hidden person, who is paid like any other.
        `kept_for_payouts` still says whether money is involved, for the note.
        """
        from django.db import transaction
        from payments.models import StaffIncentive
        hospital, staff, err = self._get(request, pk, sid)
        if err:
            return err
        with transaction.atomic():
            staff = HospitalStaff.objects.select_for_update().get(pk=staff.pk)
            used = (StaffIncentive.objects.filter(staff=staff).exists()
                    or staff.completed_bookings.exists())
            staff.deleted_at = timezone.now()
            staff.active = False
            staff.save(update_fields=['deleted_at', 'active'])
        logger.info('Desk staff %s deleted (hidden; money involved: %s) (hospital %s)', sid, used, hospital.pk)
        return Response({'deleted': True, 'kept_for_payouts': used})

    def patch(self, request, pk, sid):
        hospital, staff, err = self._get(request, pk, sid)
        if err:
            return err
        s = HospitalStaffSerializer(staff, data=request.data, partial=True,
                                    context={'hospital': hospital})
        s.is_valid(raise_exception=True)
        extra = {}
        pin = s.validated_data.pop('pin', None)
        if pin:
            extra['pin_hash'] = make_password(pin)
            RateCounter.reset(f'deskpin:{staff.pk}')
        # A changed UPI is stamped so the admin sees a recent redirect before
        # paying (as for the main payee); the VPA stays out of the log.
        if s.validated_data.get('upi', staff.upi) != staff.upi:
            extra['upi_changed_at'] = timezone.now()
            logger.info('Desk staff %s UPI changed (hospital %s)', staff.pk, hospital.pk)
        staff = s.save(**extra)
        return Response(HospitalStaffSerializer(staff).data)


class HospitalStaffPinView(APIView):
    """POST /api/hospitals/<pk>/staff/<sid>/pin/ {pin} → {token, name}."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, sid):
        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        try:
            staff = hospital.desk_staff.get(pk=sid, active=True, deleted_at__isnull=True)
        except HospitalStaff.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)
        key = f'deskpin:{staff.pk}'
        allowed, _ = RateCounter.bump(key, limit=PIN_TRIES, window_seconds=PIN_WINDOW)
        if not allowed:
            return Response({'message': 'Too many wrong PINs. Try again in 15 minutes, '
                                        'or ask the hospital owner to reset it.'}, status=429)
        if not check_password(str(request.data.get('pin') or ''), staff.pin_hash):
            return Response({'message': 'Wrong PIN.'}, status=400)
        RateCounter.reset(key)
        return Response({'token': issue_desk_token(staff), 'name': staff.name})


class HospitalStaffEarningsView(APIView):
    """POST /api/hospitals/<pk>/staff/me/ {token} — one desk person's own earnings.

    The token is the one their PIN returned at the desk, so a person sees only
    their own figures, never a colleague's. It still needs the hospital's login
    (owner or admin), as every staff endpoint does. POST, so the token never
    lands in a URL or an access log. Counts and totals only: no booking, patient
    or token number leaves this view, the same rule as /incentive/.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        from datetime import timedelta
        from decimal import Decimal
        from django.conf import settings
        from django.db.models import Count, Sum
        from payments.fees import STAFF_INCENTIVE
        from payments.incentive_utils import (earned_incentives, merge_daily, today_count,
                                              unpaid_incentives, waiting_rewards)
        from payments.models import StaffIncentive

        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        try:
            staff = staff_from_token(str(request.data.get('token') or ''), hospital.pk)
        except ValueError as e:
            return Response({'message': str(e), 'code': 'staff_token_invalid'}, status=400)

        def money(v):
            return str((v or Decimal('0')).quantize(Decimal('0.01')))

        today = timezone.localdate()
        live = today_count(hospital.pk, today, staff.pk)
        first = today.replace(day=1)
        next_first = (first + timedelta(days=32)).replace(day=1)
        mine = earned_incentives().filter(hospital=hospital, staff=staff)
        month = mine.filter(booking__date__gte=first, booking__date__lt=next_first) \
                    .aggregate(n=Count('id'), total=Sum('amount'))
        unpaid = unpaid_incentives().filter(hospital=hospital, staff=staff).aggregate(total=Sum('amount'))
        # Completed but not in the nightly ledger yet (ROADMAP 85d): already
        # theirs, so "Waiting to be paid" counts it at once. Display only.
        mine_waiting = waiting_rewards(hospital.pk).filter(completed_by_staff=staff)
        w_unpaid = mine_waiting.aggregate(total=Sum('rate'))['total'] or Decimal('0')
        paid_rows = StaffIncentive.objects.filter(hospital=hospital, staff=staff, paid_at__isnull=False)
        daily = (mine.filter(booking__date__gt=today - timedelta(days=30))
                 .order_by().values('booking__date')
                 .annotate(n=Count('id'), total=Sum('amount')).order_by('-booking__date'))
        payments = (paid_rows.order_by().values('paid_at', 'utr')
                    .annotate(n=Count('id'), total=Sum('amount')).order_by('-paid_at')[:12])
        # Period chips (Today / 7 days / This month / All): the ledger plus any
        # of today's live bookings it has not caught up with yet, so a chip never
        # reads lower than Today. Additive: the fields above are unchanged.
        extra = max(live - mine.filter(booking__date=today).count(), 0)
        extra_amt = STAFF_INCENTIVE * extra if settings.STAFF_INCENTIVE_ENABLED else Decimal('0')

        # Earlier days the nightly ledger has not written yet (a missed run):
        # completed and credited to this person, so they count at once.
        waiting = waiting_rewards(hospital.pk).filter(completed_by_staff=staff, date__lt=today)

        def period(qs, since=None):
            agg = qs.aggregate(n=Count('id'), total=Sum('amount'))
            w = (waiting.filter(date__gte=since) if since else waiting).aggregate(
                n=Count('id'), total=Sum('rate'))
            return {'count': agg['n'] + extra + w['n'],
                    'amount': money((agg['total'] or Decimal('0')) + extra_amt + (w['total'] or Decimal('0')))}

        week_from = today - timedelta(days=6)
        periods = {
            'today': {'count': live, 'amount': money(STAFF_INCENTIVE * live if settings.STAFF_INCENTIVE_ENABLED else Decimal('0'))},
            'week':  period(mine.filter(booking__date__gte=week_from), week_from),
            'month': period(mine.filter(booking__date__gte=first, booking__date__lt=next_first), first),
            'all':   period(mine),
        }
        return Response({
            'periods':       periods,
            'name':          staff.name,
            'enabled':       bool(settings.STAFF_INCENTIVE_ENABLED),
            'per_booking':   str(STAFF_INCENTIVE),
            'upi_set':       bool((staff.upi or '').strip()),
            # Live, unlike everything below (the nightly ledger): today's
            # started and finished bookings, so a pick shows up at once.
            'today_count':   live,
            'today_amount':  money(STAFF_INCENTIVE * live if settings.STAFF_INCENTIVE_ENABLED else Decimal('0')),
            'month_count':   month['n'],
            'month_amount':  money(month['total']),
            'unpaid_amount': money((unpaid['total'] or Decimal('0')) + w_unpaid),
            'paid_total':    money(paid_rows.aggregate(total=Sum('amount'))['total']),
            'daily': [{'date': str(d), 'count': n, 'amount': money(t)} for d, n, t in merge_daily(
                daily, mine_waiting.filter(date__gt=today - timedelta(days=30)))],
            'payments': [{'paid_at': p['paid_at'], 'utr': p['utr'], 'count': p['n'],
                          'amount': money(p['total'])} for p in payments],
        })
