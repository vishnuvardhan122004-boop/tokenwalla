from django.db.models import Q
from rest_framework import serializers

from .models import Booking
from .utils import desk_remove_problem, queue_sort_key


class BookingSerializer(serializers.ModelSerializer):
    # Reads through provider_name so a scan booking serialises its scan's name
    # here instead of a null. The key name stays `doctor_name` because installed
    # app builds read it — see the note in BookingViewSet._serialize_booking.
    doctor_name    = serializers.CharField(source='provider_name',    read_only=True)
    provider_name  = serializers.CharField(read_only=True)
    provider_kind  = serializers.SerializerMethodField()
    hospital_name  = serializers.CharField(source='hospital.name',   read_only=True)
    hospital_mobile = serializers.CharField(source='hospital.mobile', read_only=True)
    # user.first_name is the account holder's real name (set at registration).
    user_name     = serializers.CharField(source='user.first_name', read_only=True)
    # patient_name is who the appointment is *for* — the beneficiary when the
    # booking was made "for someone else", otherwise the account holder.
    patient_name  = serializers.CharField(source='patient_display_name',   read_only=True)
    patient_mobile = serializers.CharField(source='patient_display_mobile', read_only=True)
    user_mobile   = serializers.CharField(source='user.mobile',     read_only=True)
    # True when this booking was made on behalf of another person.
    is_for_other  = serializers.SerializerMethodField()
    # Additive: true on My Bookings when someone else booked this token for the
    # viewer's number. View-only: hide Cancel / Reschedule / Receipt.
    is_shared     = serializers.SerializerMethodField()
    # Additive, My Bookings only (null elsewhere, and when there is no Payment
    # row, e.g. a walk-in): the consultation fee still to pay at the clinic.
    # "0.00" = nothing due there, so the app hides its "pay at the hospital" note.
    offline_doctor_fee = serializers.SerializerMethodField()
    # My Bookings only: the shop that booked and paid for this token (ROADMAP 79).
    # Only the shop may cancel it (CancelBookingView 'shop_booking'), so the
    # customer is told to ask the shop instead of seeing a Cancel button. null
    # everywhere else and on every booking no shop made. Additive.
    booked_by_shop_name = serializers.SerializerMethodField()
    # True when an Appointment Pass paid for this booking's service fee.
    uses_pass     = serializers.SerializerMethodField()
    # Which SIDE of the pass this booking is: 'purchase' (the checkout that
    # bought it — cancelling ends the pass) or 'redeemed' (a free visit —
    # cancelling hands the credit back). The two need opposite cancel copy, so
    # `uses_pass` alone is not enough to write it.
    pass_role     = serializers.SerializerMethodField()
    queue_position = serializers.SerializerMethodField()
    # Why the doctor is away on this booking's date ("" when it is not a leave day).
    leave_reason  = serializers.SerializerMethodField()
    # How many PAID reschedules this booking still has (ROADMAP 68). Only the
    # patient who owns the booking sees a number: staff and admin lists get null
    # rather than a query per row on the 10-second queue poll.
    paid_reschedules_left = serializers.SerializerMethodField()
    # Who handled it at the desk (ROADMAP 71): the person picked at the QR scan
    # or on Complete. null = the hospital's main desk. Additive.
    completed_by_staff_id = serializers.IntegerField(read_only=True)
    completed_by_name     = serializers.SerializerMethodField()
    # ROADMAP 71b, additive: a pick was already made at the scan / Complete, and
    # whether this booking earns the staff incentive. `earns_incentive` costs a
    # refunds lookup per row, so only the hospital queue asks for it
    # (context['incentive']); every other list gets null.
    staff_picked      = serializers.SerializerMethodField()
    earns_incentive   = serializers.SerializerMethodField()
    # Priority bookings on the hospital queue (additive; null elsewhere and on
    # every non-priority row, so the 10 s poll costs no extra query): what the
    # patient paid online for the seat, and what they still settle at the desk.
    priority_paid   = serializers.SerializerMethodField()
    collect_at_desk = serializers.SerializerMethodField()
    # Share my queue (ROADMAP 84): the payer's own live link key, My Bookings only.
    live_key        = serializers.SerializerMethodField()
    # ROADMAP 104, additive: "11.00" when this token can buy the paid live queue
    # today (the server's price, My Bookings only), else null. The web shows the
    # unlock card only when it is set, so the page never guesses at the flag.
    live_queue_price = serializers.SerializerMethodField()
    # Additive: the desk's Remove button is offered (hospital queue only, null
    # elsewhere). The server's own rule, so it never offers what would be refused.
    can_remove = serializers.SerializerMethodField()

    class Meta:
        model  = Booking
        fields = [
            'id', 'token', 'status', 'date', 'slot', 'amount', 'booked_via', 'moved_by', 'moved_at',
            'payment_id', 'order_id', 'created',
            'queue_access', 'queue_position', 'free_reschedule',
            'doctor', 'doctor_name', 'scan', 'provider_name', 'provider_kind',
            'hospital', 'hospital_name', 'hospital_mobile',
            'user', 'user_name', 'patient_name', 'patient_mobile', 'user_mobile',
            'booked_for_name', 'booked_for_mobile', 'is_for_other', 'is_shared', 'offline_doctor_fee', 'booked_by_shop_name',
            'uses_pass', 'pass_role', 'is_priority', 'instructions', 'leave_reason',
            'paid_reschedules_left', 'completed_by_staff_id', 'completed_by_name',
            'staff_picked', 'earns_incentive', 'priority_paid', 'collect_at_desk', 'live_key',
            'live_queue_price', 'can_remove',
            'patient_age', 'day_number',
        ]
        read_only_fields = ['is_priority', 'instructions', 'booked_via', 'moved_by', 'moved_at', 'patient_age', 'day_number']

    def _priority_money(self, obj):
        if not (self.context.get('incentive') and obj.is_priority):
            return None
        from payments.models import Payment
        return Payment.objects.filter(booking_id=obj.pk).only('priority_fee', 'offline_doctor_fee').first()

    def get_priority_paid(self, obj):
        p = self._priority_money(obj)
        return str(p.priority_fee) if p else None

    def get_collect_at_desk(self, obj):
        p = self._priority_money(obj)
        return str(p.offline_doctor_fee) if p else None

    def get_staff_picked(self, obj):
        return obj.staff_picked_at is not None

    def get_can_remove(self, obj):
        # Only the hospital queue asks (context['desk']): it joins what the rule
        # reads, so this adds no query per row. Everywhere else: null.
        if not self.context.get('desk'):
            return None
        return desk_remove_problem(obj) is None

    def get_earns_incentive(self, obj):
        if not self.context.get('incentive'):
            return None
        from django.conf import settings
        from payments.incentive_utils import booking_earns_incentive
        # Flag off = no popup at all (ROADMAP 71c); the ledger still writes ₹0 rows.
        return bool(settings.STAFF_INCENTIVE_ENABLED and booking_earns_incentive(obj))

    def get_completed_by_name(self, obj):
        return obj.completed_by_staff.name if obj.completed_by_staff_id else None

    def get_provider_kind(self, obj):
        return 'SCAN' if obj.is_scan else 'DOCTOR'

    def get_is_for_other(self, obj):
        return bool(obj.booked_for_name)

    def get_is_shared(self, obj):
        request = self.context.get('request')
        return bool(request and getattr(request.user, 'role', None) == 'patient'
                    and request.user.id != obj.user_id)

    def get_booked_by_shop_name(self, obj):
        if not (self.context.get('my_bookings') and obj.booked_by_shop_id):
            return None
        # Same wording as CancelBookingView's refusal. select_related by MyBookingsView.
        profile = getattr(obj.booked_by_shop, 'shop_profile', None)
        return profile.shop_name if profile else 'a shop'

    def get_offline_doctor_fee(self, obj):
        if not self.context.get('my_bookings'):
            return None
        from payments.models import Payment
        try:
            return str(obj.payment.offline_doctor_fee)   # select_related by MyBookingsView
        except Payment.DoesNotExist:
            return None

    def get_uses_pass(self, obj):
        return obj.appointment_pass_id is not None

    def get_pass_role(self, obj):
        if obj.appointment_pass_id is None:
            return None
        ap = obj.appointment_pass
        return 'purchase' if ap and ap.source_booking_id == obj.id else 'redeemed'

    def get_paid_reschedules_left(self, obj):
        request = self.context.get('request')
        if request is None or request.user.id != obj.user_id:
            return None
        from payments.models import MAX_PAID_RESCHEDULES, paid_reschedules_used
        used = getattr(obj, 'paid_resched_used', None)   # MyBookingsView annotates it
        if used is None:
            used = paid_reschedules_used(obj.pk)
        return max(MAX_PAID_RESCHEDULES - used, 0)

    def get_leave_reason(self, obj):
        if obj.doctor_id is None or not obj.free_reschedule:
            return ''
        from doctors.models import DoctorLeave
        row = DoctorLeave.objects.filter(doctor_id=obj.doctor_id, date=obj.date).first()
        return row.reason if row else ''

    def get_queue_position(self, obj):
        """
        Returns the patient's position in the queue.
          0  = currently in consultation (in_progress)
          1+ = number of patients ahead + 1
          None = not in an active status
        """
        if obj.status not in ('CONFIRMED', 'IN_PROGRESS'):
            return None

        if obj.status == 'IN_PROGRESS':
            return 0

        # Fast path: view pre-computed the position map
        queue_map = self.context.get('queue_map')
        if queue_map is not None:
            return queue_map.get(obj.id)

        return waiting_position(obj)

    def get_live_key(self, obj):
        """Share my queue: a signed key to the public live page, for the payer's
        own active visit, including one booked for family (Vishnu 2026-11-24:
        the person at the clinic is who needs it; the page shows no names).
        Never on a shop booking, a shared viewer's row or any hospital
        response. Signing date+slot means a reschedule kills old links."""
        request = self.context.get('request')
        if not (self.context.get('my_bookings') and request
                and request.user.id == obj.user_id
                and obj.status in ('CONFIRMED', 'IN_PROGRESS', 'ON_HOLD')
                and obj.queue_access and not obj.booked_by_shop_id):
            return None
        return live_key_for(obj)


    def get_live_queue_price(self, obj):
        request = self.context.get('request')
        if not (self.context.get('my_bookings') and request and request.user.is_authenticated):
            return None
        from payments.fees import LIVE_QUEUE_PRICE
        from payments.live_queue_utils import live_queue_problem
        return str(LIVE_QUEUE_PRICE) if live_queue_problem(obj, request.user) is None else None


LIVE_SALT = 'booking-live'


def live_key_for(booking):
    from django.core import signing
    return signing.dumps({'b': booking.pk, 'd': str(booking.date), 's': booking.slot}, salt=LIVE_SALT)


def waiting_position(obj):
    """1 + the CONFIRMED bookings ahead of `obj` for its provider and day, in
    queue order. One query. provider_filter, not `doctor=obj.doctor`: on a scan
    booking doctor is None, which would queue it against every scan booking."""
    waiting = (
        Booking.objects
        .filter(**obj.provider_filter, date=obj.date, status='CONFIRMED')
        .values('id', 'date', 'slot', 'is_priority', 'day_number', 'created')
    )
    waiting_ids = [r['id'] for r in sorted(waiting, key=queue_sort_key)]
    try:
        return waiting_ids.index(obj.id) + 1
    except ValueError:
        return None


def build_queue_map(bookings):
    """
    Build {booking_id: position} for a set of bookings in ONE query, instead of
    the one-query-per-row slow path in BookingSerializer.get_queue_position.

    Accepts anything iterable of Booking objects — a QuerySet, a paginator page,
    or an already-sliced queryset.

    That tolerance is the whole point. This used to require a QuerySet it could
    re-filter (`.values_list(...)`, `.filter(status=...)`), which quietly
    excluded the two callers that most needed it: AllBookingsView hands the
    serializer a paginator PAGE (a list — `.values_list` raises AttributeError)
    and AdminReportsView hands it `qs[:500]` (a slice — filtering after slicing
    raises "Cannot filter a query once a slice has been taken"). Neither could
    call this, so both silently fell back to a query per row — 50 and 500 of
    them respectively. Deriving the provider ids and the in-progress ids from
    the rows in memory removes the constraint and drops 3 queries to 1.

    Call it in the view and pass the result through the serializer context:
        queue_map = build_queue_map(bookings)
        BookingSerializer(bookings, many=True, context={'queue_map': queue_map})
    """
    rows = list(bookings)          # evaluate once, whatever shape it arrived in
    if not rows:
        return {}

    # Group by PROVIDER — (doctor_id, scan_id) — not doctor alone. Keying on
    # doctor_id only would give every scan booking the key (None, date) and
    # queue patients at unrelated centres into one another's positions.
    doctor_ids = {b.doctor_id for b in rows if b.doctor_id is not None}
    scan_ids   = {b.scan_id   for b in rows if b.scan_id   is not None}

    queue_map = {}

    # Every CONFIRMED booking for those providers — not just the ones in `rows`.
    # A patient's position depends on everyone ahead of them, including
    # bookings that fall outside the current page.
    if doctor_ids or scan_ids:
        active = (
            Booking.objects
            .filter(
                Q(doctor_id__in=doctor_ids) | Q(scan_id__in=scan_ids),
                status='CONFIRMED',
            )
            .values('id', 'doctor_id', 'scan_id', 'date', 'slot', 'is_priority', 'day_number', 'created')
        )

        # Position counters per (provider, date) group
        counters = {}
        for row in sorted(active, key=queue_sort_key):
            key = (row['doctor_id'], row['scan_id'], str(row['date']))
            counters[key] = counters.get(key, 0) + 1
            queue_map[row['id']] = counters[key]

    # in_progress bookings → position 0. Read off the rows we already hold
    # rather than asking the database a second time.
    for b in rows:
        if b.status == 'IN_PROGRESS':
            queue_map[b.id] = 0

    return queue_map