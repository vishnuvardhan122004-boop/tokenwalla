"""
backend/influencers/views.py — promo codes (ROADMAP 81).

Slice 1 is only the checkout side: asking "does this code work for me?" before
paying. The price itself is always rebuilt by create-order and verify, never
taken from here.
"""
import logging
import re
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.db.models import Count, Sum
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.models import Booking
from payments.fees import INFLUENCER_COMMISSION, _q, compute_fee_breakdown
from payments.models import Payment
from users.auth_views import check_otp_proof, clear_otp_proof
from tokenwalla.permissions import IsAdmin
from users.serializers import RegisterSerializer

from .models import Influencer, InfluencerCommission, InfluencerOldCode
from .utils import code_uses, make_code, new_code_problem, promo_problem

logger = logging.getLogger(__name__)

# Payouts are made by hand once an influencer has earned at least this much.
MIN_PAYOUT = Decimal('100.00')
INSTAGRAM_RE = re.compile(r'^[A-Za-z0-9._]{1,30}$')
UPI_RE = re.compile(r'^[A-Za-z0-9._\-]{2,}@[A-Za-z]{2,}$')


class CheckCodeView(APIView):
    """POST /api/influencers/check-code/ {code, bookedForMobile?} → 200 {valid:true}
    or 400 {code, message}. A read: it writes nothing."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        for_mobile = str(request.data.get('bookedForMobile', '') or '').strip()[:15]
        influencer, problem = promo_problem(request.data.get('code'), request.user, for_mobile)
        if problem:
            return Response(problem, status=400)
        # The saving is the same for every doctor (it comes off the platform fee
        # alone), so the page shows it without doing any tax math of its own.
        saving = compute_fee_breakdown(0, influencer=True)['influencer_saving']
        message = f'Code applied. You save ₹{saving.normalize():f}.'
        uses, left = settings.INFLUENCER_CODE_USES, None
        if uses > 1:
            # After this booking. Installed apps show `message` as it comes.
            left = uses - code_uses(influencer, request.user, for_mobile) - 1
            message += (' This is your last booking with this code.' if left == 0 else
                        f' You can use it on {left} more booking{"s" if left > 1 else ""} after this one.')
        return Response({'valid': True, 'code': influencer.code, 'saving': str(saving),
                         'uses_left': left, 'message': message})


def _clean_details(d):
    """(fields, error) from an application: Instagram ID plus a UPI id or bank
    details to be paid at. Plain-English errors; nothing is saved here."""
    insta = str(d.get('instagram_id', '') or '').strip().lstrip('@')
    upi = str(d.get('upi_id', '') or '').strip()[:100]
    bank = str(d.get('bank_details', '') or '').strip()[:500]
    if not INSTAGRAM_RE.match(insta):
        return None, 'Enter your Instagram ID, like tokenwalla.official.'
    if upi and not UPI_RE.match(upi):
        return None, 'Enter a valid UPI ID, like name@bank.'
    if not upi and not bank:
        return None, 'Add a UPI ID or your bank details so we can pay you.'
    return {'instagram_id': insta, 'upi_id': upi, 'bank_details': bank}, None


def _create_influencer(user, fields):
    """A pending influencer with a fresh code. The code is derived from the
    Instagram ID and made unique; the admin never has to invent one."""
    for _ in range(5):
        try:
            with transaction.atomic():
                return Influencer.objects.create(user=user, code=make_code(fields['instagram_id']),
                                                 **fields)
        except IntegrityError:
            if Influencer.objects.filter(user=user).exists():
                raise
    raise IntegrityError('could not make a unique code')


PENDING_MESSAGE = ('Thanks! TokenWalla will check your Instagram and approve you '
                   'within 24 hours. Log in here anytime to see your code.')


class RegisterView(APIView):
    """POST /api/influencers/register/ — a NEW person: the same OTP proof and
    password rule as a patient sign-up, plus their Instagram and payout details.
    They become an ordinary patient account with a pending influencer profile."""
    permission_classes = [AllowAny]

    def post(self, request):
        d = request.data
        mobile = str(d.get('mobile', '')).strip()
        if not check_otp_proof(mobile, str(d.get('otp_token', '')).strip() or None):
            return Response({'message': 'Please verify your mobile with OTP first.'}, status=400)
        name = ' '.join(str(d.get('name', '') or '').split())[:100]
        if not name:
            return Response({'name': ['This field is required.']}, status=400)
        fields, problem = _clean_details(d)
        if problem:
            return Response({'message': problem}, status=400)
        if get_user_model().objects.filter(mobile=mobile).exists():
            return Response({'code': 'account_exists',
                             'message': 'This number already has a TokenWalla account. '
                                        'Log in instead.'}, status=400)
        s = RegisterSerializer(data={'name': name, 'mobile': mobile,
                                     'password': d.get('password', '')})
        if not s.is_valid():
            return Response(s.errors, status=400)
        with transaction.atomic():
            user = s.save()
            _create_influencer(user, fields)
        clear_otp_proof(mobile)
        return Response({'status': Influencer.PENDING, 'message': PENDING_MESSAGE}, status=201)


class ApplyView(APIView):
    """POST /api/influencers/apply/ — someone already logged in as a patient."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if getattr(request.user, 'role', None) != 'patient':
            return Response({'message': 'Please log in with a patient account.'}, status=403)
        if Influencer.objects.filter(user=request.user).exists():
            return Response({'message': 'You have already applied.'}, status=400)
        fields, problem = _clean_details(request.data)
        if problem:
            return Response({'message': problem}, status=400)
        try:
            _create_influencer(request.user, fields)
        except IntegrityError:
            return Response({'message': 'You have already applied.'}, status=400)
        return Response({'status': Influencer.PENDING, 'message': PENDING_MESSAGE}, status=201)


def influencer_stats(influencer):
    """The numbers an influencer sees, and the admin's list: money from the
    commission rows (what is actually owed), not guessed from bookings."""
    uses = (Booking.objects.filter(payment__influencer=influencer, payment__status=Payment.PAID)
            .exclude(status=Booking.CANCELLED))
    rows = InfluencerCommission.objects.filter(influencer=influencer)
    earned = rows.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    paid = rows.filter(paid_at__isnull=False).aggregate(t=Sum('amount'))['t'] or Decimal('0')
    return {
        'bookings': uses.count(),
        'completed': rows.count(),
        'waiting': uses.exclude(status=Booking.COMPLETED).exclude(
            status=Booking.NO_SHOW).count(),
        # Rupees still to come: every booking that can still earn and has no
        # commission row yet (booked, or completed today before the nightly
        # run). A guide, not a promise: the nightly run decides.
        'coming': str(_q(INFLUENCER_COMMISSION * uses.exclude(status=Booking.NO_SHOW)
                         .filter(influencer_commission__isnull=True)
                         .exclude(payment__refunds__isnull=False).distinct().count())),
        'earned': str(_q(earned)), 'paid': str(_q(paid)), 'owed': str(_q(earned - paid)),
    }


class MeView(APIView):
    """GET /api/influencers/me/ → {registered:false} or the profile, code and
    numbers. PATCH {upi_id, bank_details} changes where they are paid."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        inf = Influencer.objects.filter(user=request.user).first()
        if inf is None:
            return Response({'registered': False})
        recent = (Booking.objects.filter(payment__influencer=inf, payment__status=Payment.PAID)
                  .select_related('influencer_commission').order_by('-id')[:10])
        return Response({
            'registered': True, 'status': inf.status, 'code': inf.code,
            'old_codes': _old_codes(inf),
            'instagram_id': inf.instagram_id, 'upi_id': inf.upi_id,
            'bank_details': inf.bank_details,
            'codes_live': bool(settings.INFLUENCER_CODES_ENABLED),
            'commission': str(INFLUENCER_COMMISSION), 'min_payout': str(MIN_PAYOUT),
            'code_uses': settings.INFLUENCER_CODE_USES,
            'stats': influencer_stats(inf),
            # No patient details, ever: when, what became of it, what it earned.
            'recent': [{'date': str(b.date), 'status': b.status,
                        'earned': str(b.influencer_commission.amount)
                        if hasattr(b, 'influencer_commission') else '0'} for b in recent],
        })

    def patch(self, request):
        inf = Influencer.objects.filter(user=request.user).first()
        if inf is None:
            return Response({'message': 'You have not applied yet.'}, status=404)
        fields, problem = _clean_details({**request.data, 'instagram_id': inf.instagram_id})
        if problem:
            return Response({'message': problem}, status=400)
        inf.upi_id, inf.bank_details = fields['upi_id'], fields['bank_details']
        inf.save(update_fields=['upi_id', 'bank_details'])
        return self.get(request)


def _old_codes(inf):
    return list(inf.old_codes.order_by('-created').values_list('code', flat=True))


class ChangeCodeView(APIView):
    """POST /api/influencers/me/code/ {code} — a pending or approved influencer
    picks their own code, live at once. The old one keeps working for them and
    is never given to anyone else (InfluencerOldCode). Bookings, uses and
    commissions follow the influencer, not the code text, so nothing resets."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        with transaction.atomic():
            inf = Influencer.objects.select_for_update().filter(user=request.user).first()
            if inf is None:
                return Response({'message': 'You have not applied yet.'}, status=404)
            if inf.status == Influencer.REJECTED:
                return Response({'message': 'Your application was not approved, so the code '
                                            'cannot be changed.'}, status=403)
            code, problem = new_code_problem(inf, request.data.get('code'))
            if problem:
                return Response({'message': problem}, status=400)
            try:
                with transaction.atomic():
                    inf.old_codes.filter(code=code).delete()  # taking their own old one back
                    InfluencerOldCode.objects.create(influencer=inf, code=inf.code)
                    inf.code = code
                    inf.save(update_fields=['code'])
            except IntegrityError:  # someone took it a moment ago
                return Response({'message': 'This code is taken. Please choose another.'},
                                status=400)
        return MeView().get(request)


# ── Admin (slice 3) ──────────────────────────────────────────────────────────

class AdminListView(APIView):
    """GET /api/influencers/list/?status= — admin only. Counts per status come
    with every response so the tabs can show them."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        counts = {r['status']: r['n'] for r in
                  Influencer.objects.values('status').annotate(n=Count('id'))}
        qs = (Influencer.objects.select_related('user').prefetch_related('old_codes')
              .order_by('-created'))
        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        return Response({
            'counts': {k: counts.get(k, 0) for k in (Influencer.PENDING, Influencer.ACTIVE,
                                                     Influencer.REJECTED)},
            'results': [{
                'id': i.id, 'name': i.user.first_name, 'mobile': i.user.mobile,
                'instagram_id': i.instagram_id,
                'instagram_url': f'https://www.instagram.com/{i.instagram_id}/',
                'upi_id': i.upi_id, 'bank_details': i.bank_details, 'code': i.code,
                'old_codes': [o.code for o in i.old_codes.all()],
                'status': i.status, 'created': i.created, 'stats': influencer_stats(i),
            } for i in qs[:200]],
        })


class AdminReviewView(APIView):
    """POST /api/influencers/<id>/review/ {action: approve|reject} — admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        new = {'approve': Influencer.ACTIVE, 'reject': Influencer.REJECTED}.get(
            request.data.get('action'))
        if new is None:
            return Response({'message': 'action must be approve or reject.'}, status=400)
        inf = Influencer.objects.filter(pk=pk).first()
        if inf is None:
            return Response({'message': 'Influencer not found.'}, status=404)
        inf.status, inf.reviewed_at = new, timezone.now()
        inf.save(update_fields=['status', 'reviewed_at'])
        return Response({'id': inf.id, 'status': inf.status})


class AdminPayoutsView(APIView):
    """GET /api/influencers/payouts/ — who is owed, and who can be paid now
    (at least MIN_PAYOUT). Reads only; nothing here moves money."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        rows = (InfluencerCommission.objects.filter(paid_at__isnull=True)
                .values('influencer').annotate(owed=Sum('amount'), n=Count('id')))
        owed = {r['influencer']: r for r in rows}
        out = []
        for inf in Influencer.objects.filter(pk__in=owed).select_related('user'):
            amount = _q(owed[inf.pk]['owed'])
            out.append({'influencer_id': inf.id, 'code': inf.code, 'name': inf.user.first_name,
                        'mobile': inf.user.mobile, 'instagram_id': inf.instagram_id,
                        'upi_id': inf.upi_id, 'bank_details': inf.bank_details,
                        'visits': owed[inf.pk]['n'], 'owed': str(amount),
                        'payable': amount >= MIN_PAYOUT})
        out.sort(key=lambda r: Decimal(r['owed']), reverse=True)
        return Response({'min_payout': str(MIN_PAYOUT), 'results': out})


class AdminMarkPaidView(APIView):
    """POST /api/influencers/payouts/mark-paid/ {influencer_id, amount, utr}.

    Admin wired the money by hand and records it here. The amount must equal
    what is owed right now (a visit completed since the page loaded changes it
    and is refused, never silently paid short), it must reach MIN_PAYOUT, and
    the unpaid rows are locked so two taps pay once. `utr` is the hand-entered
    bank reference."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        utr = str(request.data.get('utr', '') or '').strip()[:100]
        if not utr:
            return Response({'message': 'Enter the UTR or reference of the payment.'}, status=400)
        try:
            amount = _q(Decimal(str(request.data.get('amount'))))
        except Exception:
            return Response({'message': 'Enter the amount paid.'}, status=400)
        with transaction.atomic():
            rows = list(InfluencerCommission.objects.select_for_update().filter(
                influencer_id=request.data.get('influencer_id'), paid_at__isnull=True))
            if not rows:
                return Response({'message': 'Nothing is owed to this person.'}, status=400)
            total = _q(sum((r.amount for r in rows), Decimal('0')))
            if total < MIN_PAYOUT:
                return Response({'message': f'Pay once ₹{MIN_PAYOUT} is owed. '
                                            f'Owed now: ₹{total}.'}, status=400)
            if total != amount:
                return Response({'message': f'The amount owed is now ₹{total}. '
                                            'Reload and check it.'}, status=409)
            now = timezone.now()
            InfluencerCommission.objects.filter(pk__in=[r.pk for r in rows]).update(
                paid_at=now, utr=utr)
        # After the commit and inline (the sender's own timeout bounds it): a
        # failed or slow WhatsApp must never fail or undo a payment already made.
        try:
            from notifications.whatsapp import send_influencer_paid
            send_influencer_paid(rows[0].influencer, total, len(rows), utr)
        except Exception as exc:
            logger.warning('Influencer paid WhatsApp failed for %s: %s',
                           request.data.get('influencer_id'), exc)
        return Response({'paid': str(total), 'visits': len(rows), 'utr': utr})
