"""
backend/shops/views.py — stationery shops and medical stores (ROADMAP 72, 72d).

Registration, the shop's own profile/stats/bookings, and the admin's approve /
reject. Booking itself goes through the payment endpoints (create-order and
verify have a narrow shop path); cancelling goes through the existing cancel
view. Login is the ordinary /api/auth/login/.
"""
import re
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.models import Booking
from payments.fees import GST_RATE, _q
from payments.refunds import compute_refund_split, get_refund_percentage
from tokenwalla.pagination import StandardPagination
from tokenwalla.permissions import IsAdmin
from users.auth_views import check_otp_proof, clear_otp_proof
from users.serializers import RegisterSerializer

from .models import ShopProfile

PAGE_SIZE = 20


class IsShop(BasePermission):
    message = 'Shop access required.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and getattr(request.user, 'role', None) == 'shop')


def discount_applies(profile):
    """The one rule for "does this booking get ₹5 off": approved shop + flag on."""
    return bool(settings.SHOP_DISCOUNT_ENABLED and profile.status == ShopProfile.ACTIVE)


def _clean(data, key, limit):
    return ' '.join(str(data.get(key, '') or '').split())[:limit]


class ShopRegisterView(APIView):
    """POST /api/shops/register/ — same OTP proof and password rule as a
    patient sign-up. The role is set here, never read from the request. The
    shop starts `pending`; no tokens are issued — it logs in once approved."""
    permission_classes = [AllowAny]

    def post(self, request):
        d = request.data
        mobile    = str(d.get('mobile', '')).strip()
        otp_token = str(d.get('otp_token', '')).strip() or None
        if not check_otp_proof(mobile, otp_token):
            return Response({'message': 'Please verify your mobile with OTP first.'}, status=400)

        shop_name, owner = _clean(d, 'shop_name', 120), _clean(d, 'owner_name', 100)
        address, city = str(d.get('address', '') or '').strip()[:300], _clean(d, 'city', 80)
        missing = [k for k, v in (('shop_name', shop_name), ('owner_name', owner),
                                  ('address', address), ('city', city)) if not v]
        if missing:
            return Response({k: ['This field is required.'] for k in missing}, status=400)
        # Missing = stationery, so a web tab opened before 72d still registers.
        shop_type = d.get('shop_type') or ShopProfile.STATIONERY
        if shop_type not in dict(ShopProfile.TYPES):
            return Response({'shop_type': ['Pick Stationery or Medical store.']}, status=400)

        s = RegisterSerializer(data={'name': owner, 'mobile': mobile,
                                     'password': d.get('password', '')})
        if not s.is_valid():
            return Response(s.errors, status=400)
        with transaction.atomic():
            user = s.save()
            user.role = 'shop'
            user.save(update_fields=['role'])
            ShopProfile.objects.create(user=user, shop_name=shop_name, owner_name=owner,
                                       address=address, city=city, shop_type=shop_type)
        clear_otp_proof(mobile)
        return Response({'status': ShopProfile.PENDING,
                         'message': 'Thanks! TokenWalla will check your shop and approve '
                                    'it within 24 hours.'}, status=201)


class ShopMeView(APIView):
    """GET /api/shops/me/ — profile, approval status, whether the discount is
    live, and the dashboard numbers (cancelled bookings don't count)."""
    permission_classes = [IsAuthenticated, IsShop]

    def patch(self, request):
        """{whatsapp_mobile}: where the shop's WhatsApp copies go; '' = login number."""
        number = str(request.data.get('whatsapp_mobile', '')).strip()
        if number and not re.match(r'^[6-9]\d{9}$', number):
            return Response({'message': 'Enter a valid 10-digit mobile number.'}, status=400)
        profile = request.user.shop_profile
        profile.whatsapp_mobile = number
        profile.save(update_fields=['whatsapp_mobile'])
        return self.get(request)

    def get(self, request):
        profile = request.user.shop_profile
        today = timezone.localdate()
        mine = (Booking.objects.filter(booked_by_shop=request.user)
                .exclude(status=Booking.CANCELLED))
        month = mine.filter(created__date__gte=today.replace(day=1))
        # Per booking, then summed: each saving is exactly ₹5.00, and rounding
        # each row keeps the total a whole multiple.
        saved = sum((_shop_saving(*row) for row in
                     month.filter(payment__shop_discount__gt=0)
                     .values_list('payment__platform_fee', 'payment__gateway_fee',
                                  'payment__shop_discount')), Decimal('0'))
        return Response({
            'shop_name': profile.shop_name, 'owner_name': profile.owner_name,
            'city': profile.city, 'address': profile.address, 'status': profile.status,
            'shop_type': profile.shop_type,
            'discount_enabled': bool(settings.SHOP_DISCOUNT_ENABLED),
            'whatsapp_mobile': profile.effective_whatsapp_mobile,
            'whatsapp_mobile_is_login': not profile.whatsapp_mobile,
            'stats': {
                'today': mine.filter(created__date=today).count(),
                'month': month.count(),
                'saved_month': str(_q(saved)),
            },
        })


def _shop_saving(platform_fee, gateway_fee, discount):
    """What the discount really took off the total, GST included. Worked out the
    way checkout prices it (a GST of its own on each side), so the receipt's
    ₹5.00 never drifts a paisa — and it reads the stored row, so a booking made
    at an older platform fee still reports what it actually saved."""
    def total(p):
        t = p + gateway_fee
        return t + _q(t * GST_RATE)
    return total(platform_fee + discount) - total(platform_fee)


def _customer_price(pay):
    """The normal price of this token: what the shop paid plus its saving
    (the discount plus its GST = ₹5.00). The slip shows this, since the
    customer pays the shop the normal price (ROADMAP 72c)."""
    if pay is None:
        return '0'
    if not pay.shop_discount:
        return str(_q(pay.final_amount))
    return str(_q(pay.final_amount + _shop_saving(
        pay.platform_fee, pay.gateway_fee, pay.shop_discount)))


def _wa_to(b):
    """Who this booking's WhatsApp goes to, for the list: shop / customer / both."""
    customer = b.user.whatsapp_opt_in
    return 'both' if (b.shop_whatsapp and customer) else 'shop' if b.shop_whatsapp else 'customer'


def _refund_preview(b):
    """What a cancel would refund right now, as the cancel itself would compute."""
    if b.status not in Booking.REFUNDABLE_STATUSES:
        return None
    p = getattr(b, 'payment', None)
    if p is None:
        return None
    return str(compute_refund_split(p, get_refund_percentage(b))['refund_pool'])


class ShopBookingsView(APIView):
    """GET /api/shops/bookings/?q=&page= — this shop's bookings, newest first,
    20 a page; `q` searches the patient's name or mobile."""
    permission_classes = [IsAuthenticated, IsShop]

    def get(self, request):
        qs = (Booking.objects.filter(booked_by_shop=request.user)
              .select_related('user', 'doctor', 'hospital', 'payment').order_by('-created'))
        q = str(request.query_params.get('q', '')).strip()
        if q:
            qs = qs.filter(Q(user__first_name__icontains=q) | Q(user__mobile__icontains=q)
                           | Q(booked_for_name__icontains=q))
        pager = StandardPagination()
        pager.page_size = PAGE_SIZE
        page = pager.paginate_queryset(qs, request, view=self)
        rows = []
        for b in page:
            pay = getattr(b, 'payment', None)
            rows.append({
                'id': b.id, 'token': b.token, 'status': b.status,
                'patient_name': b.patient_display_name, 'patient_mobile': b.user.mobile,
                'doctor_name': b.provider_name, 'hospital_name': b.hospital.name,
                'date': str(b.date), 'slot': b.slot,
                'paid': str(pay.final_amount) if pay else '0',
                'customer_price': _customer_price(pay),
                'refund_preview': _refund_preview(b),
                'whatsapp_to': _wa_to(b),
            })
        return Response({'count': pager.page.paginator.count,
                         'next': pager.get_next_link(), 'results': rows})


class ShopBookingDetailView(APIView):
    """GET /api/shops/bookings/<id>/ — everything the print slip shows."""
    permission_classes = [IsAuthenticated, IsShop]

    def get(self, request, pk):
        b = get_object_or_404(
            Booking.objects.select_related('user', 'doctor', 'hospital', 'payment'),
            pk=pk, booked_by_shop=request.user)
        pay = getattr(b, 'payment', None)
        return Response({
            'id': b.id, 'token': b.token, 'status': b.status,
            'patient_name': b.patient_display_name, 'patient_mobile': b.user.mobile,
            'doctor_name': b.provider_name,
            'hospital_name': b.hospital.name,
            'hospital_address': b.hospital.address or b.hospital.location,
            'hospital_mobile': b.hospital.mobile,
            'date': str(b.date), 'slot': b.slot,
            'instructions': b.instructions,
            'paid': str(pay.final_amount) if pay else '0',
            'customer_price': _customer_price(pay),
            'shop_name': request.user.shop_profile.shop_name,
        })


class AdminShopListView(APIView):
    """GET /api/shops/list/?status= — admin only. Counts per status come with
    every response so the tabs can show them."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        counts = {r['status']: r['n'] for r in
                  ShopProfile.objects.values('status').annotate(n=Count('id'))}
        qs = ShopProfile.objects.select_related('user').annotate(
            booking_count=Count('user__shop_bookings')).order_by('-created')
        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        return Response({
            'counts': {k: counts.get(k, 0) for k in (ShopProfile.PENDING, ShopProfile.ACTIVE,
                                                     ShopProfile.REJECTED)},
            'results': [{
                'id': s.id, 'shop_name': s.shop_name, 'owner_name': s.owner_name,
                'mobile': s.user.mobile, 'city': s.city, 'address': s.address,
                'status': s.status, 'created': s.created, 'bookings': s.booking_count,
                'shop_type': s.shop_type,
            } for s in qs],
        })


class AdminShopReviewView(APIView):
    """POST /api/shops/<id>/review/ {action: approve|reject} — admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        new = {'approve': ShopProfile.ACTIVE, 'reject': ShopProfile.REJECTED}.get(
            request.data.get('action'))
        if new is None:
            return Response({'message': 'action must be approve or reject.'}, status=400)
        try:
            profile = ShopProfile.objects.get(pk=pk)
        except ShopProfile.DoesNotExist:
            return Response({'message': 'Shop not found.'}, status=404)
        profile.status, profile.reviewed_at = new, timezone.now()
        profile.save(update_fields=['status', 'reviewed_at'])
        return Response({'id': profile.id, 'status': profile.status})
