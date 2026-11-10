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


def staff_from_token(token, hospital_id):
    """The active HospitalStaff a desk token names, or raises ValueError.

    Used by Complete. A bad, expired or other-hospital token is an error, never a
    silent fall-back to the main payee: that would credit the wrong person.
    """
    try:
        data = signing.loads(token, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
        staff = HospitalStaff.objects.get(pk=data['s'], hospital_id=data['h'], active=True)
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
        v = (value or '').strip()
        if v and not is_valid_mobile(v):
            raise serializers.ValidationError('Enter a valid 10-digit mobile number.')
        return v

    def validate(self, attrs):
        # Compulsory on add and on every edit. A person saved before this rule
        # with no number keeps signing in at the desk until someone edits them.
        phone = attrs.get('phone', getattr(self.instance, 'phone', ''))
        if not phone:
            raise serializers.ValidationError({'phone': ['Enter a 10-digit mobile number.']})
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
        return Response(HospitalStaffSerializer(hospital.desk_staff.all(), many=True).data)

    def post(self, request, pk):
        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        s = HospitalStaffSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        pin = s.validated_data.pop('pin', None)
        if not pin:
            return Response({'pin': ['Set a 4-digit PIN.']}, status=400)
        staff = s.save(hospital=hospital, pin_hash=make_password(pin),
                       upi_changed_at=timezone.now() if s.validated_data.get('upi') else None)
        return Response(HospitalStaffSerializer(staff).data, status=201)


class HospitalStaffDetailView(APIView):
    """PATCH /api/hospitals/<pk>/staff/<sid>/ — edit, reset the PIN, or deactivate."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk, sid):
        hospital, err = _owned_hospital(request, pk)
        if err:
            return err
        try:
            staff = hospital.desk_staff.get(pk=sid)
        except HospitalStaff.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)
        s = HospitalStaffSerializer(staff, data=request.data, partial=True)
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
            staff = hospital.desk_staff.get(pk=sid, active=True)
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
