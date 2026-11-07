"""
users/google_auth.py — "Continue with Google" for patients.

Every TokenWalla account is keyed on a verified mobile (User.USERNAME_FIELD):
the token SMS, the WhatsApp updates and the OTP login all hang off it. Google
gives us an email and a permanent account id (`sub`), never a phone. So Google
is a second way INTO an account, not a different kind of account:

  1. POST /api/auth/google/        { credential }
       The client sends the ID token Google handed it. We verify it here (the
       signature against Google's keys, issuer, audience = one of OUR client
       IDs, expiry). A `sub` we already know → signed in, same response as
       /auth/login/. An unknown one → { needs_mobile, link_token }.

  2. POST /api/auth/google/link/   { link_token, mobile, otp_token }
       After the usual /auth/otp/request/ + /auth/otp/verify/. The OTP proves
       the number; the link token proves the Google account. That number's
       existing account gets the Google account linked to it, or, if the number
       is new, a patient account is created on it. Signed in either way.

Nothing is ever matched on email. The `email` on a User was never verified, and
"a Google account with that address" is not proof of owning a TokenWalla account.

Patients only for now. A hospital or admin number is refused at step 2, and a
Google account somehow linked to one is refused at step 1. Hospital staff are
the next slice (linked from inside the dashboard, many per hospital).

Mobile app: the same two endpoints. The app's Android/iOS client IDs go into
GOOGLE_OAUTH_CLIENT_IDS next to the Web one. Nothing here is website-specific.
"""
import logging
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.db import IntegrityError, transaction
from django.utils import timezone
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .auth_views import check_otp_proof, clear_otp_proof
from .models import GoogleIdentity
from .serializers import UserSerializer
from .sessions import issue_tokens, requester

logger = logging.getLogger('tokenwalla')
User = get_user_model()

# The link token is the only thing carrying "this caller holds Google account X"
# from step 1 to step 2. Ten minutes is time to type a number and wait for an
# SMS, and short enough that a leaked one is useless soon after.
LINK_TOKEN_MAX_AGE = 10 * 60
LINK_SALT = 'users.google_auth.link'

MOBILE_RE = re.compile(r'^[6-9]\d{9}$')


class GoogleAuthRateThrottle(AnonRateThrottle):
    scope = 'google_auth'


class GoogleTokenInvalid(Exception):
    pass


def verify_google_credential(credential):
    """The verified claims of a Google ID token, or GoogleTokenInvalid.

    verify_oauth2_token checks the RS256 signature against Google's current
    keys, `exp`, and that `iss` is accounts.google.com. `audience` (a list is
    accepted) pins it to our own client IDs: without that, an ID token any
    other site obtained for its user would sign that user in here.
    """
    try:
        claims = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            audience=list(settings.GOOGLE_OAUTH_CLIENT_IDS),
            clock_skew_in_seconds=10,
        )
    except ValueError as exc:            # bad signature, expired, wrong aud/iss
        raise GoogleTokenInvalid(str(exc)) from exc
    except Exception as exc:             # transport: couldn't fetch Google's keys
        logger.warning('Google ID token verification failed to run: %s', exc)
        raise GoogleTokenInvalid('verification unavailable') from exc
    if not claims.get('sub'):
        raise GoogleTokenInvalid('no sub')
    return claims


def _not_configured():
    return Response({'message': 'Google sign-in is not available right now.'}, status=503)


def _blocked():
    return Response({'message': 'Account blocked. Contact support.'}, status=403)


def _signed_in(user, request, status=200, **extra):
    r = issue_tokens(user, request)
    return Response({
        'user':    UserSerializer(user).data,
        'access':  str(r.access_token),
        'refresh': str(r),
        **extra,
    }, status=status)


class GoogleLoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes   = [GoogleAuthRateThrottle]

    def post(self, request):
        if not settings.GOOGLE_OAUTH_CLIENT_IDS:
            return _not_configured()
        credential = str(request.data.get('credential', '')).strip()
        if not credential:
            return Response({'message': 'Google credential is required.'}, status=400)

        try:
            claims = verify_google_credential(credential)
        except GoogleTokenInvalid:
            return Response({'message': 'Google sign-in failed. Please try again.'}, status=401)

        sub   = claims['sub']
        email = claims.get('email', '') if claims.get('email_verified') else ''
        name  = (claims.get('name') or '').strip()[:150]

        identity = GoogleIdentity.objects.select_related('user').filter(sub=sub).first()
        if identity is None:
            link_token = signing.dumps({'sub': sub, 'email': email, 'name': name}, salt=LINK_SALT)
            return Response({
                'needs_mobile': True,
                'link_token':   link_token,
                'name':         name,
                'email':        email,
            })

        user = identity.user
        if getattr(user, 'status', 'active') != 'active':
            return _blocked()
        if user.role != 'patient':
            # Can't be created by this module today; refuse rather than mint a
            # hospital token without the hospital login's own checks.
            return Response({'message': 'Use the hospital login for this account.'}, status=403)

        GoogleIdentity.objects.filter(pk=identity.pk).update(last_used_at=timezone.now())
        return _signed_in(user, request)


class GoogleLinkView(APIView):
    permission_classes = [AllowAny]
    throttle_classes   = [GoogleAuthRateThrottle]

    def post(self, request):
        if not settings.GOOGLE_OAUTH_CLIENT_IDS:
            return _not_configured()

        try:
            google = signing.loads(
                str(request.data.get('link_token', '')),
                salt=LINK_SALT, max_age=LINK_TOKEN_MAX_AGE,
            )
        except signing.BadSignature:     # includes SignatureExpired
            return Response(
                {'message': 'Your Google sign-in expired. Please tap Continue with Google again.'},
                status=400,
            )

        mobile    = str(request.data.get('mobile', '')).strip()
        otp_token = str(request.data.get('otp_token', '')).strip()
        if not MOBILE_RE.match(mobile):
            return Response({'message': 'Enter a valid 10-digit mobile number.'}, status=400)
        # The token is required here, not optional as on the legacy consumers:
        # this endpoint is new, so no installed client predates it.
        if not otp_token or not check_otp_proof(mobile, otp_token):
            return Response({'message': 'Please verify your mobile with OTP first.'}, status=400)

        sub = google['sub']
        try:
            with transaction.atomic():
                existing = GoogleIdentity.objects.select_related('user').filter(sub=sub).first()
                if existing is not None:
                    # A double tap, or step 1 and 2 racing a second tab.
                    if existing.user.mobile != mobile:
                        return Response(
                            {'message': 'This Google account is already linked to a '
                                        'different TokenWalla account.'},
                            status=409,
                        )
                    user, created = existing.user, False
                    if getattr(user, 'status', 'active') != 'active':
                        return _blocked()
                    if user.role != 'patient':
                        return Response({'message': 'Use the hospital login for this account.'},
                                        status=403)
                else:
                    user = User.objects.select_for_update().filter(mobile=mobile).first()
                    created = user is None
                    if created:
                        user = User(username=mobile, mobile=mobile, first_name=google.get('name', ''))
                        # Signs in with Google or an OTP; Forgot Password sets
                        # one if they ever want it.
                        user.set_unusable_password()
                        user.save()
                    else:
                        if getattr(user, 'status', 'active') != 'active':
                            return _blocked()
                        if user.role != 'patient':
                            return Response(
                                {'message': 'This number belongs to a hospital account. '
                                            'Use Hospital Login instead.'},
                                status=403,
                            )
                    GoogleIdentity.objects.create(sub=sub, user=user, email=google.get('email', ''))
        except IntegrityError:
            # Lost a race: the same Google account or the same new number was
            # linked a moment ago by another request.
            return Response({'message': 'Please try again.'}, status=409)

        clear_otp_proof(mobile)
        logger.info('Google account %s user %s (mobile ...%s) from %s',
                    'created' if created else 'linked to', user.pk, mobile[-4:], requester(request))
        return _signed_in(user, request, status=201 if created else 200, created=created)
