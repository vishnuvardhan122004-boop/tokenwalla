import re

from rest_framework import serializers

from tokenwalla.permissions import IsDoctorOwnerHospitalOrAdmin
from tokenwalla.utils import (
    MAX_BOOKING_CUTOFF_HOURS, MAX_DAYS_AHEAD, is_valid_landline, is_valid_mobile, sort_slots,
)

from .models import DELAY_REASONS, Doctor


class DoctorSerializer(serializers.ModelSerializer):
    # Patient-facing text ('in surgery'), '' when no delay is active or none was
    # given. Read-only; set through the set-delay action, never the edit form.
    delay_reason = serializers.SerializerMethodField()
    # Upcoming days off, [{date, reason}]. Read-only; set through the leave action.
    leave_dates = serializers.SerializerMethodField()

    hospital_name     = serializers.CharField(source="hospital.name",     read_only=True)
    hospital_location = serializers.CharField(source="hospital.location", read_only=True)
    hospital_mobile   = serializers.CharField(source="hospital.mobile",   read_only=True)
    hospital_address  = serializers.CharField(source="hospital.address",  read_only=True)
    # Insurance the hospital says it takes (ROADMAP 109). Read-only, additive.
    hospital_insurance_schemes = serializers.ListField(source="hospital.insurance_schemes", read_only=True)
    hospital_insurance_other   = serializers.CharField(source="hospital.insurance_other",   read_only=True)

    # Read-only fields for returning full Cloudinary URLs
    image_url          = serializers.SerializerMethodField()
    hospital_image_url = serializers.SerializerMethodField()

    # The itemised patient bill for this doctor, computed by the SAME code that
    # prices the order (payments/fees.py). Checkout renders this rather than
    # recomputing client-side, so the preview can never disagree with what the
    # server actually charges — including for SERVICE_ONLY doctors, whose
    # consultation fee is collected at the clinic and not online.
    fee_breakdown = serializers.SerializerMethodField()
    # The same bill with a priority seat added (None when the doctor sells
    # none), so checkout shows the GST-inclusive price without computing it.
    priority_fee_breakdown = serializers.SerializerMethodField()

    slots = serializers.ListField(
        child=serializers.CharField(),
        default=list,
        required=False,
    )

    days = serializers.ListField(
        child=serializers.CharField(),
        default=list,
        required=False,
    )

    # NULL = "use the platform default". Bounded here rather than on the model
    # so an out-of-range value is a 400 the dashboard can show, not a 500.
    booking_cutoff_hours = serializers.IntegerField(
        required=False, allow_null=True,
        min_value=0, max_value=MAX_BOOKING_CUTOFF_HOURS,
        help_text='Hours of notice needed before a slot starts. Blank = platform default (2h).',
    )

    # NULL = no limit. 1 = today and tomorrow only.
    max_days_ahead = serializers.IntegerField(
        required=False, allow_null=True,
        min_value=1, max_value=MAX_DAYS_AHEAD,
        help_text='How many days ahead a patient may book. Blank = the full 7-day strip.',
    )

    # Completed visits; annotated by the list queryset, absent elsewhere.
    booking_count = serializers.IntegerField(read_only=True)

    class Meta:
        model  = Doctor
        fields = [
            "id", "name", "specialization", "keywords", "experience",
            "mobile", "landline", "whatsapp_number",
            "available", "fee", "slots", "days", "max_per_slot",
            "priority_fee", "priority_per_slot", "priority_fee_breakdown",
            "booking_cutoff_hours", "max_days_ahead",
            "view_count", "booking_count",
            "payment_collection_mode", "fee_breakdown",
            "image", "hospital_image",
            "image_url", "hospital_image_url",
            "hospital", "hospital_name", "hospital_mobile", "hospital_location", "hospital_address", "city",
            "hospital_insurance_schemes", "hospital_insurance_other",
            "running_delay_minutes", "delay_updated_at", "delay_reason",
            "instructions", "leave_dates",
        ]
        extra_kwargs = {
            "image":          {"required": False, "allow_null": True, "write_only": False},
            "hospital_image": {"required": False, "allow_null": True, "write_only": False},
            "keywords":       {"required": False, "allow_blank": True},
            # Shown to the patient on their token page; public like the rest.
            "instructions":   {"required": False, "allow_blank": True, "max_length": 1000},
            "city":          {"required": False, "allow_blank": True},
            # One of mobile / landline is required — see validate() below.
            "mobile":         {"required": False, "allow_blank": True},
            "landline":       {"required": False, "allow_blank": True},
            # Optional — blank means "don't WhatsApp this doctor about bookings".
            # Readable only by the owning hospital / admin (to_representation).
            "whatsapp_number": {"required": False, "allow_blank": True},
            "experience":     {"required": False},
            "max_per_slot":   {"required": False},
            "priority_fee":      {"required": False},
            "priority_per_slot": {"required": False},
            # Ranking signal only — a client must never be able to set it.
            "view_count":     {"read_only": True},
            "available":      {"required": False},
            "fee":            {"required": False},
            # Non-sensitive: tells patients/checkout whether the consultation fee
            # is paid online or at the clinic. Bank/UPI details are NOT here —
            # they live in DoctorPaymentDetailsSerializer (owner/admin only).
            "payment_collection_mode": {"required": False},
            # Set only via the dedicated set-delay action, never through the
            # regular doctor edit form.
            "running_delay_minutes": {"read_only": True},
            "delay_updated_at":      {"read_only": True},
        }

    def validate_hospital(self, value):
        """A doctor cannot be moved to a different hospital after creation.

        `hospital` has to stay writable for create (DoctorViewSet.create checks
        it against the caller's own hospital), but the object-level permission
        on update is evaluated against the row's CURRENT owner — so without this
        a hospital could PATCH one of its own doctors, payout account and all,
        into someone else's listing and lose edit rights on the way out.
        Re-sending the unchanged value is fine; only a change is refused.
        """
        if self.instance is not None and value.pk != self.instance.hospital_id:
            raise serializers.ValidationError(
                'A doctor cannot be moved to another hospital.'
            )
        return value

    # ROADMAP 65a. `fee` is a plain IntegerField with no minimum, so a typo
    # like -200 saved, and checkout then charged less than TokenWalla's own
    # service fee: fee -20 priced a FULL booking at 5.37, with platform fee and
    # GST recorded that were never collected and -20 ledgered to the doctor.
    # Same wording as ScanSerializer.validate_price. 0 stays allowed (free
    # consultations are real); no upper limit is imposed.
    def validate_fee(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('Fee cannot be negative.')
        return value

    def validate_max_per_slot(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('Patients per slot cannot be negative.')
        return value

    def validate_experience(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('Experience cannot be negative.')
        return value

    def validate(self, attrs):
        # Merge over the instance so a PATCH that touches neither number still
        # validates against the resulting state, not just what was sent.
        inst   = self.instance
        mobile   = (attrs.get("mobile",   getattr(inst, "mobile", "")   if inst else "") or "").strip()
        landline = (attrs.get("landline", getattr(inst, "landline", "") if inst else "") or "").strip()
        whatsapp = (attrs.get("whatsapp_number",
                              getattr(inst, "whatsapp_number", "") if inst else "") or "").strip()

        errors = {}
        if mobile and not is_valid_mobile(mobile):
            errors["mobile"] = "Enter a valid 10-digit Indian mobile number."
        # Same rule as `mobile`: WhatsApp only reaches a real handset, and a typo
        # here is silent — the doctor simply never hears about a booking.
        if whatsapp and not is_valid_mobile(whatsapp):
            errors["whatsapp_number"] = "Enter a valid 10-digit Indian mobile number."
        if landline and not is_valid_landline(landline):
            errors["landline"] = "Enter a valid landline with the STD code, e.g. 08812-234567."
        # A doctor patients cannot reach at all is not worth listing — but which
        # kind of number it is, is the clinic's business.
        if not mobile and not landline:
            errors["mobile"] = "Enter a mobile number or a landline."

        # Priority money is collected online and owed to the provider, so —
        # exactly like FULL collection — it needs somewhere to send it.
        # Checked only when the request SENDS a price, and the payout check
        # only when it switches priority ON: re-running it on every save of a
        # doctor that already sells priority would lock every unrelated edit
        # (slots, fee, days) the moment payout details changed, from clients
        # that never show this field at all.
        priority_fee = attrs.get("priority_fee") or 0
        if priority_fee:
            from payments.fees import PRIORITY_FEE_MAX, PRIORITY_FEE_MIN
            from payments.payout_utils import choose_mode, payout_target
            switching_on = inst is None or not inst.priority_fee
            if not PRIORITY_FEE_MIN <= priority_fee <= PRIORITY_FEE_MAX:
                errors["priority_fee"] = (f"Priority fee must be ₹{PRIORITY_FEE_MIN}–"
                                          f"₹{PRIORITY_FEE_MAX}, or 0 to switch it off.")
            elif switching_on and (inst is None or choose_mode(payout_target(inst)) is None):
                # A UPI saved on the hospital's profile only counts once the
                # doctor is set to be paid into the hospital's account.
                errors["priority_fee"] = ("Add payout details (UPI or bank) for this doctor "
                                          "in Payments, or set them to be paid into the "
                                          "hospital's account, before turning on priority "
                                          "booking.")

        # FULL collection holds the consultation fee until a manual payout, so
        # — like priority above — it needs somewhere to send it (ROADMAP 65a;
        # CLAUDE.md: never collect a fee online with no payout account on
        # file). Checked only when switching ON, so a doctor already at FULL
        # keeps saving unrelated edits. A new doctor can't have payout details
        # yet, so it is created SERVICE_ONLY and switched in Payments.
        if attrs.get("payment_collection_mode") == Doctor.COLLECT_FULL:
            from payments.payout_utils import choose_mode, payout_target
            if inst is None:
                errors["payment_collection_mode"] = (
                    "Save the doctor first, then turn on online fee collection in Payments.")
            elif (inst.payment_collection_mode != Doctor.COLLECT_FULL
                  and choose_mode(payout_target(inst)) is None):
                errors["payment_collection_mode"] = (
                    "Add payout details (UPI or bank) in Payments before collecting "
                    "the fee online.")
        if errors:
            raise serializers.ValidationError(errors)

        if "mobile" in attrs:
            attrs["mobile"] = mobile
        if "landline" in attrs:
            attrs["landline"] = landline
        if "whatsapp_number" in attrs:
            attrs["whatsapp_number"] = whatsapp
        return attrs

    def get_delay_reason(self, obj):
        if obj.running_delay_minutes <= 0:
            return ''
        return DELAY_REASONS.get(obj.running_delay_reason, '')

    def get_leave_dates(self, obj):
        from django.utils import timezone
        # DoctorViewSet prefetches this as `upcoming_leaves`; other callers
        # (no prefetch) fall back to the one query.
        leaves = getattr(obj, 'upcoming_leaves', None)
        if leaves is None:
            leaves = obj.leaves.filter(date__gte=timezone.localdate()).order_by('date')
        return [{'date': l.date.isoformat(), 'reason': l.reason} for l in leaves]

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return 'https://placehold.co/150x150?text=Doctor'

    def get_hospital_image_url(self, obj):
        if obj.hospital_image:
            return obj.hospital_image.url
        return 'https://placehold.co/1200x350?text=Hospital'

    def get_fee_breakdown(self, obj):
        # Local import: doctors must not import payments at module load time.
        from payments.fees import compute_fee_breakdown
        b = compute_fee_breakdown(obj.fee or 0, obj.payment_collection_mode)
        return {k: (str(v) if not isinstance(v, str) else v) for k, v in b.items()}

    def get_priority_fee_breakdown(self, obj):
        if not obj.priority_fee:
            return None
        from payments.fees import compute_fee_breakdown
        b = compute_fee_breakdown(obj.fee or 0, obj.payment_collection_mode,
                                  priority_fee=obj.priority_fee)
        return {k: (str(v) if not isinstance(v, str) else v) for k, v in b.items()}

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        # Replace image fields with full Cloudinary URLs in response
        rep['image']          = self.get_image_url(instance)
        rep['hospital_image'] = self.get_hospital_image_url(instance)
        # Remove the extra url fields
        rep.pop('image_url', None)
        rep.pop('hospital_image_url', None)
        if 'slots' in rep:
            rep['slots'] = sort_slots(rep['slots'])
        # The doctor's own handset is not public. This serializer feeds the
        # anonymous doctor list/detail, so the number is stripped for everyone
        # except the hospital that entered it (and admins), who need to read it
        # back to edit the form. Fail CLOSED: no request in context (e.g. the
        # availability-toggle fast path in DoctorViewSet.update, which
        # serialises without one) means hide it.
        request = self.context.get('request')
        if not (request and IsDoctorOwnerHospitalOrAdmin().has_object_permission(
                request, None, instance)):
            rep.pop('whatsapp_number', None)
        return rep


class DoctorPaymentDetailsSerializer(serializers.ModelSerializer):
    """Payout / KYC details a hospital manages for one of its doctors.

    SEPARATE from DoctorSerializer on purpose: bank/UPI details are sensitive and
    must never leak on the public doctor list/detail endpoints. Only served by
    the owner-hospital / admin `payment-details` action.

    The spec's field names (upi_id / account_number / ifsc_code) map onto the
    existing model columns the payout utils already read (upi_vpa /
    bank_account_number / ifsc) so payouts keep working with no data migration.
    """
    upi_id         = serializers.CharField(source="upi_vpa",             required=False, allow_blank=True)
    account_number = serializers.CharField(source="bank_account_number", required=False, allow_blank=True)
    ifsc_code      = serializers.CharField(source="ifsc",                required=False, allow_blank=True)

    class Meta:
        model  = Doctor
        fields = [
            "id", "name", "fee",
            "payment_collection_mode",
            "payment_method",
            "payout_to_hospital",
            "upi_id",
            "account_holder_name",
            "bank_name",
            "account_number",
            "ifsc_code",
            "payout_notes",
        ]
        read_only_fields = ["id", "name", "fee"]
        extra_kwargs = {
            "payment_collection_mode": {"required": False},
            "payment_method":          {"required": False, "allow_blank": True},
            "payout_to_hospital":      {"required": False},
            "account_holder_name":     {"required": False, "allow_blank": True},
            "bank_name":               {"required": False, "allow_blank": True},
            "payout_notes":            {"required": False, "allow_blank": True},
        }

    def validate_ifsc_code(self, value):
        v = (value or "").strip().upper()
        if v and not re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", v):
            raise serializers.ValidationError(
                "Enter a valid 11-character IFSC (e.g. HDFC0001234)."
            )
        return v

    def validate_upi_id(self, value):
        v = (value or "").strip()
        if v and not re.fullmatch(r"[\w.\-]{2,256}@[a-zA-Z]{2,64}", v):
            raise serializers.ValidationError("Enter a valid UPI ID (e.g. name@bank).")
        return v

    def validate(self, attrs):
        # Merge incoming values over the instance so partial updates validate
        # against the resulting state, not just the fields present in the request.
        inst = self.instance
        method = attrs.get("payment_method", getattr(inst, "payment_method", "") if inst else "")
        upi    = attrs.get("upi_vpa",             getattr(inst, "upi_vpa", "") if inst else "")
        acct   = attrs.get("bank_account_number", getattr(inst, "bank_account_number", "") if inst else "")
        ifsc   = attrs.get("ifsc",                getattr(inst, "ifsc", "") if inst else "")
        holder = attrs.get("account_holder_name", getattr(inst, "account_holder_name", "") if inst else "")
        to_hospital = attrs.get(
            "payout_to_hospital",
            getattr(inst, "payout_to_hospital", False) if inst else False)

        # Switching FULL collection ON needs a payout account that exists after
        # THIS save (ROADMAP 65a) — src/hospital/HPayments.js sends the mode and
        # the details in one PUT, so check the merged values, not the instance.
        # A doctor already at FULL is not re-checked here.
        mode = attrs.get("payment_collection_mode",
                         getattr(inst, "payment_collection_mode", "") if inst else "")
        already_full = bool(inst) and inst.payment_collection_mode == Doctor.COLLECT_FULL
        if mode == Doctor.COLLECT_FULL and not already_full:
            from payments.payout_utils import choose_mode
            if to_hospital:
                has_account = bool(inst and inst.hospital_id and choose_mode(inst.hospital))
            else:
                has_account = bool((upi or "").strip()
                                   or ((acct or "").strip() and (ifsc or "").strip()))
            if not has_account:
                raise serializers.ValidationError({
                    "payment_collection_mode": (
                        "Add payout details (UPI or bank) in Payments before collecting "
                        "the fee online."),
                })

        # Salaried doctor: paid into the HOSPITAL's account, so this doctor's own
        # instrument is never read. Demanding it would block the save on a field
        # the UI has (correctly) hidden — and a stale payment_method left over
        # from before the switch is exactly how that happens.
        if to_hospital:
            return attrs

        if method == Doctor.UPI and not (upi or "").strip():
            raise serializers.ValidationError(
                {"upi_id": "UPI ID is required when the payout method is UPI."}
            )
        if method == Doctor.BANK:
            missing = {}
            if not (acct or "").strip():
                missing["account_number"] = "Account number is required for a bank payout."
            if not (ifsc or "").strip():
                missing["ifsc_code"] = "IFSC is required for a bank payout."
            if not (holder or "").strip():
                missing["account_holder_name"] = "Account holder name is required for a bank payout."
            if missing:
                raise serializers.ValidationError(missing)
        return attrs