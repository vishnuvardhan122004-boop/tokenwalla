"""
backend/influencers/utils.py

The two rules a promo code is judged by, in one place so create-order and the
code-check endpoint can never disagree (ROADMAP 81).
"""
import re
import secrets

from django.conf import settings
from django.db.models import Q

from bookings.models import Booking

from .models import Influencer, InfluencerOldCode

CODE_RE = re.compile(r'^[A-Z0-9]{4,12}$')
# Words a code may not contain: it could pass for TokenWalla itself, a doctor
# or hospital, or promise something we don't give.
BLOCKED_WORDS = ('TOKENWALLA', 'TOKENWALA', 'ADMIN', 'FREE', 'DOCTOR', 'HOSPITAL',
                 'SUPPORT', 'OFFICIAL', 'RAZORPAY')


def code_taken(code):
    """True when `code` is anyone's code now or was anyone's before."""
    return (Influencer.objects.filter(code=code).exists()
            or InfluencerOldCode.objects.filter(code=code).exists())


def make_code(instagram_id):
    """A promo code from an Instagram ID: letters and digits, upper case, at
    most 12 long, with a random number added when it is already taken."""
    base = re.sub(r'[^A-Z0-9]', '', str(instagram_id or '').upper())[:12] or 'TW'
    code = base
    while code_taken(code):
        code = f'{base[:9]}{secrets.randbelow(900) + 100}'
    return code


def find_active(code):
    """The approved influencer who owns `code`, or None. Case and spaces ignored."""
    code = ''.join(str(code or '').split()).upper()
    if not code:
        return None
    inf = Influencer.objects.filter(code=code, status=Influencer.ACTIVE).first()
    if inf is None:  # a code they changed away from still works for them
        old = InfluencerOldCode.objects.filter(
            code=code, influencer__status=Influencer.ACTIVE).select_related('influencer').first()
        inf = old.influencer if old else None
    return inf


def new_code_problem(influencer, code):
    """(clean code, None) when `influencer` may switch to `code`, otherwise
    (None, plain-English message). Their own old code may be taken back."""
    code = ''.join(str(code or '').split()).upper()
    if not CODE_RE.match(code):
        return None, 'Use 4 to 12 letters and numbers, no spaces or symbols.'
    if code == influencer.code:
        return None, 'That is already your code.'
    if any(w in code for w in BLOCKED_WORDS):
        return None, 'This code is not allowed. Please choose another.'
    if Influencer.objects.filter(code=code).exists() or (
            InfluencerOldCode.objects.filter(code=code)
            .exclude(influencer=influencer).exists()):
        return None, 'This code is taken. Please choose another.'
    return code, None


def is_first_booking(user, for_mobile=''):
    """True when neither the payer nor the person the token is for has any
    earlier booking. A cancelled one doesn't count (nothing was used); every
    other status does, however it was booked. Matches by account AND by mobile,
    so booking "for someone else" can't dodge it."""
    mobiles = {m for m in (getattr(user, 'mobile', ''), for_mobile) if m}
    who = Q(user=user) | Q(user__mobile__in=mobiles) | Q(booked_for_mobile__in=mobiles)
    return not Booking.objects.filter(who).exclude(status=Booking.CANCELLED).exists()


def code_uses(influencer, user, for_mobile=''):
    """How many of this patient's bookings already used `influencer`'s code. A
    cancelled one gives the use back; matched by account AND mobile, as
    is_first_booking is, so booking "for someone else" can't dodge it."""
    mobiles = {m for m in (getattr(user, 'mobile', ''), for_mobile) if m}
    who = Q(user=user) | Q(user__mobile__in=mobiles) | Q(booked_for_mobile__in=mobiles)
    return (Booking.objects.filter(who, payment__influencer=influencer)
            .exclude(status=Booking.CANCELLED).count())


def promo_problem(code, user, for_mobile=''):
    """(influencer, None) when the code works for this patient right now,
    otherwise (None, {'code': ..., 'message': ...}) in plain English."""
    if not settings.INFLUENCER_CODES_ENABLED:
        return None, {'code': 'promo_off',
                      'message': 'Promo codes are not available right now.'}
    influencer = find_active(code)
    if influencer is None:
        return None, {'code': 'promo_invalid', 'message': 'This promo code is not valid.'}
    # Your own code (or a token booked for yourself through someone else) earns
    # you ₹5 off AND ₹5 commission: TokenWalla would pay out ~₹10 on one visit.
    mobiles = {getattr(user, 'mobile', ''), for_mobile} - {''}
    if influencer.user_id == getattr(user, 'id', None) or influencer.user.mobile in mobiles:
        return None, {'code': 'promo_own', 'message': "You can't use your own code."}
    uses = settings.INFLUENCER_CODE_USES
    if uses == 1:
        # The original rule (ROADMAP 81): a patient's first booking, any code.
        if not is_first_booking(user, for_mobile):
            return None, {'code': 'promo_not_first',
                          'message': 'This code is only for a first booking.'}
    elif code_uses(influencer, user, for_mobile) >= uses:
        return None, {'code': 'promo_used_up',
                      'message': f"You've already used this code {uses} times."}
    return influencer, None
