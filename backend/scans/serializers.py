from datetime import datetime
from rest_framework import serializers

from hospitals.models import Hospital

from tokenwalla.utils import MAX_BOOKING_CUTOFF_HOURS, MAX_DAYS_AHEAD, sort_slots
from .models import Scan, ScanReport


class ScanSerializer(serializers.ModelSerializer):
    center_name     = serializers.CharField(source='center.name',     read_only=True)
    center_city     = serializers.CharField(source='center.city',     read_only=True)
    center_location = serializers.CharField(source='center.location', read_only=True)
    center_address  = serializers.CharField(source='center.address',  read_only=True)

    image_url = serializers.SerializerMethodField()

    # The itemised patient bill for this scan, from the SAME code that prices
    # the order (payments/fees.py). Checkout renders this rather than
    # recomputing client-side, so the preview can never disagree with what the
    # server actually charges — including for SERVICE_ONLY scans, whose price is
    # settled at the centre and not online.
    fee_breakdown = serializers.SerializerMethodField()

    # NULL = "use the platform default". Bounded here rather than on the model
    # so an out-of-range value is a 400 the centre's dashboard can show.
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

    slots = serializers.ListField(child=serializers.CharField(), default=list, required=False)
    days  = serializers.ListField(child=serializers.CharField(), default=list, required=False)

    class Meta:
        model  = Scan
        fields = [
            'id', 'name', 'modality', 'keywords', 'description',
            'prep_instructions',
            'price', 'duration_minutes',
            'available', 'slots', 'days', 'max_per_slot',
            'booking_cutoff_hours', 'max_days_ahead',
            'view_count',
            'payment_collection_mode', 'fee_breakdown',
            'image', 'image_url',
            'center', 'center_name', 'center_city', 'center_location', 'center_address',
        ]
        extra_kwargs = {
            'image':             {'required': False, 'allow_null': True},
            'modality':          {'required': False, 'allow_blank': True},
            'keywords':          {'required': False, 'allow_blank': True},
            'description':       {'required': False, 'allow_blank': True},
            'prep_instructions': {'required': False, 'allow_blank': True},
            'duration_minutes':  {'required': False},
            'max_per_slot':      {'required': False},
            'available':         {'required': False},
            'price':             {'required': False},
            # Ranking signal only — a client must never be able to set it.
            'view_count':        {'read_only': True},
            # Non-sensitive: tells checkout whether the scan price is collected
            # online or at the centre. Payout details are NOT here — a centre's
            # bank/UPI lives on Hospital and is served only by the owner/admin
            # payment-details endpoint.
            'payment_collection_mode': {'required': False},
        }

    def validate_center(self, value):
        """A scan belongs to a scanning centre, not a hospital.

        Checked here rather than by a DB constraint because `kind` is mutable —
        a centre mis-registered as a hospital is fixed by flipping one column,
        and a constraint would make that flip fail against rows that already
        exist. A serializer error is also the only version of this the person
        filling in the form can actually act on.
        """
        if not value.sells_scans:
            raise serializers.ValidationError(
                f'"{value.name}" does not offer scans or tests yet. Turn on '
                f'"Scans" or "Blood tests" for this account first — a capability '
                f'that is still awaiting approval does not count.'
            )
        # And it cannot be moved to a different centre after creation: the
        # ownership check on update runs against the row's CURRENT centre, so
        # rewriting the FK would hand the scan to someone else's listing.
        # Re-sending the unchanged value is fine; only a change is refused.
        if self.instance is not None and value.pk != self.instance.center_id:
            raise serializers.ValidationError(
                'A scan cannot be moved to another centre.'
            )
        return value

    def validate_slots(self, value):
        """Every slot must parse the way booking does, or the scan is unbookable.

        is_slot_bookable fails CLOSED on a slot it cannot parse, so '10:00',
        '9 AM' or '9:00AM' saved fine, listed fine, and then refused every
        booking on every date with no error anywhere for the centre to see.
        """
        from tokenwalla.utils import SLOT_TIME_FORMAT
        cleaned, bad = [], []
        for raw in value:
            slot = str(raw).strip()
            try:
                datetime.strptime(slot, SLOT_TIME_FORMAT)
            except ValueError:
                bad.append(slot)
            else:
                cleaned.append(slot)
        if bad:
            raise serializers.ValidationError(
                f'Use times like 09:00 AM or 02:30 PM. Not understood: {", ".join(bad)}')
        return cleaned

    def validate_price(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('Price cannot be negative.')
        return value

    def validate(self, attrs):
        """FULL collection needs the centre's payout account (ROADMAP 65a).

        FULL means TokenWalla holds the scan price until a manual payout, so a
        centre with no UPI or bank on file must not switch it on (CLAUDE.md:
        never collect a fee online with no payout account). Only when switching
        ON, so a scan already at FULL keeps saving unrelated edits — the same
        rule as the doctor's priority and collection checks.
        """
        attrs = super().validate(attrs)
        from scans.models import Scan
        inst = self.instance
        if (attrs.get('payment_collection_mode') == Scan.COLLECT_FULL
                and (inst is None or inst.payment_collection_mode != Scan.COLLECT_FULL)):
            from payments.payout_utils import choose_mode
            centre = attrs.get('center') or (inst.center if inst else None)
            if centre is None or choose_mode(centre) is None:
                raise serializers.ValidationError({
                    'payment_collection_mode': (
                        'Add payout details (UPI or bank) in Payments before collecting '
                        'the full price online.'),
                })
        return attrs

    def validate_name(self, value):
        v = (value or '').strip()
        if not v:
            raise serializers.ValidationError('Scan name is required.')
        return v

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return 'https://placehold.co/150x150?text=Scan'

    def get_fee_breakdown(self, obj):
        # Local import: scans must not import payments at module load time.
        from payments.fees import compute_fee_breakdown
        b = compute_fee_breakdown(obj.price or 0, obj.payment_collection_mode)
        return {k: (str(v) if not isinstance(v, str) else v) for k, v in b.items()}

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        rep['image'] = self.get_image_url(instance)
        rep.pop('image_url', None)
        if 'slots' in rep:
            rep['slots'] = sort_slots(rep['slots'])
        return rep


class ScanReportSerializer(serializers.ModelSerializer):
    """A scan report, WITHOUT its storage URL.

    `file` is deliberately absent from `fields`. It is medical PII, and the
    storage backend's URL is a bearer token: anyone who obtains it can read the
    report, forever, with no login. Clients get `download_url` — a path on our
    own API that checks ownership on every request — and nothing else.
    """
    download_url = serializers.SerializerMethodField()
    uploaded_by_name = serializers.SerializerMethodField()
    title = serializers.CharField(required=False, allow_blank=True)
    # Who sent it and what for. Redundant inside a booking card, but the
    # My Documents list has no booking context around it — without these a
    # patient sees six rows called "Report" and cannot tell them apart.
    hospital_name = serializers.CharField(source='booking.hospital.name', read_only=True)
    provider_name = serializers.CharField(source='booking.provider_name',  read_only=True)

    class Meta:
        model  = ScanReport
        fields = ['id', 'booking', 'title', 'notes', 'created',
                  'download_url', 'uploaded_by_name',
                  'hospital_name', 'provider_name', 'original_name']
        read_only_fields = ['id', 'booking', 'created', 'original_name']

    def get_download_url(self, obj):
        return f'/api/bookings/{obj.booking_id}/reports/{obj.id}/download/'

    def get_uploaded_by_name(self, obj):
        u = obj.uploaded_by
        return (u.first_name or u.username) if u else ''
