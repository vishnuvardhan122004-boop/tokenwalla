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

Patients create accounts this way. A hospital or admin number is refused at
step 2: hospital staff are linked from INSIDE the dashboard instead (below), and
an admin never signs in with Google.

Hospital staff (ROADMAP 62 slice 2). A hospital is one shared login, so several
staff may each link their own Google account to it:

  GET    /api/auth/google/identities/        the hospital's links
  POST   /api/auth/google/identities/        { credential, otp_token }
  DELETE /api/auth/google/identities/<id>/   remove one

Adding needs the hospital to be signed in AND an OTP sent to the hospital's own
mobile (otp_token), so an unlocked tablet alone cannot add a permanent way in.
Removing a link signs out the devices that Google account opened (the session
remembers which link it used). A password reset removes every link
(hospitals.views / users.auth_views), because a reset is what you do when access
must be cut. /api/auth/google/ then signs a linked hospital account in through
issue_tokens (so the device shows in Signed-in devices) and applies the same
status gate as the password login.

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
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .auth_views import check_otp_proof, clear_otp_proof
from .models import GoogleIdentity, LoginSession
from .serializers import UserSerializer
from .sessions import issue_tokens, requester, revoke_sessions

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


def _hospital_signed_in(user, identity, request):
    """Sign a hospital in through a linked Google account.

    Same gate as HospitalLoginView (its status check, shared), and the same
    payload and session: the device appears in Signed-in devices, tagged with
    the Google link so removing the link can sign it out."""
    from hospitals.models import Hospital
    from hospitals.views import hospital_status_block, hospital_user_payload

    try:
        hospital = Hospital.objects.get(pk=int(user.last_name))
    except (Hospital.DoesNotExist, ValueError):
        return Response({'message': 'Hospital account not found. Contact support.'}, status=403)
    blocked = hospital_status_block(hospital)
    if blocked:
        return blocked

    GoogleIdentity.objects.filter(pk=identity.pk).update(last_used_at=timezone.now())
    refresh = issue_tokens(user, request, google_identity=identity)
    return Response({
        'user':    hospital_user_payload(user, hospital),
        'access':  str(refresh.access_token),
        'refresh': str(refresh),
    })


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
        if user.role == 'hospital':
            return _hospital_signed_in(user, identity, request)
        if user.role != 'patient':
            return Response({'message': 'Use the admin login for this account.'}, status=403)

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
                        if user.role == 'hospital':
                            return Response(
                                {'message': 'This number belongs to a hospital account. Sign in '
                                            'at Hospital Login, then add Google under '
                                            'Profile → Google sign-in.'},
                                status=403,
                            )
                        if user.role != 'patient':
                            # A shop or an admin: Google is for patients and hospitals.
                            which = 'a shop' if user.role == 'shop' else 'not a patient'
                            return Response(
                                {'message': f'This number is {which} account. Sign in with your '
                                            'mobile number and password.'},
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


# ── Hospital staff: manage the Google accounts linked to this hospital ────────

# A hospital is a small team. The cap stops a runaway loop or a hostile device
# from piling links on, and is far above any real clinic.
MAX_HOSPITAL_GOOGLE_LINKS = 10


class IsHospitalOwner(BasePermission):
    """role == 'hospital' only. IsHospitalStaff also lets admins in, and an admin
    must never link a Google account to a hospital's login."""
    message = 'Hospital access required.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and getattr(request.user, 'role', None) == 'hospital')


def _identity_row(i):
    return {'id': i.pk, 'email': i.email, 'created_at': i.created_at,
            'last_used_at': i.last_used_at}


class HospitalGoogleIdentitiesView(APIView):
    permission_classes = [IsAuthenticated, IsHospitalOwner]

    def get(self, request):
        rows = GoogleIdentity.objects.filter(user=request.user).order_by('created_at')
        return Response([_identity_row(i) for i in rows])

    def post(self, request):
        if not settings.GOOGLE_OAUTH_CLIENT_IDS:
            return _not_configured()
        credential = str(request.data.get('credential', '')).strip()
        otp_token  = str(request.data.get('otp_token', '')).strip()
        if not credential:
            return Response({'message': 'Google credential is required.'}, status=400)
        # The OTP goes to the hospital's registered mobile, never to a number the
        # caller names: this is what proves it is the owner, not just a signed-in
        # device. Required, not optional (a new endpoint has no legacy client).
        mobile = request.user.mobile
        if not otp_token or not check_otp_proof(mobile, otp_token):
            return Response(
                {'message': 'Please verify the OTP sent to the hospital mobile first.'},
                status=400,
            )
        try:
            claims = verify_google_credential(credential)
        except GoogleTokenInvalid:
            return Response({'message': 'Google sign-in failed. Please try again.'}, status=401)

        sub   = claims['sub']
        email = claims.get('email', '') if claims.get('email_verified') else ''
        try:
            with transaction.atomic():
                # Serialise this hospital's adds, so two at once can't both pass the cap.
                User.objects.select_for_update().get(pk=request.user.pk)
                existing = GoogleIdentity.objects.filter(sub=sub).first()
                if existing is not None:
                    if existing.user_id == request.user.pk:
                        return Response(_identity_row(existing))      # already added: idempotent
                    return Response(
                        {'message': 'This Google account is already linked to a '
                                    'different TokenWalla account.'},
                        status=409,
                    )
                if GoogleIdentity.objects.filter(user=request.user).count() >= MAX_HOSPITAL_GOOGLE_LINKS:
                    return Response(
                        {'message': f'You can link at most {MAX_HOSPITAL_GOOGLE_LINKS} Google accounts. '
                                    f'Remove one first.'},
                        status=400,
                    )
                identity = GoogleIdentity.objects.create(sub=sub, user=request.user, email=email)
        except IntegrityError:
            return Response({'message': 'Please try again.'}, status=409)

        clear_otp_proof(mobile)
        logger.info('Google account linked to hospital user %s from %s',
                    request.user.pk, requester(request))
        return Response(_identity_row(identity), status=201)


class HospitalGoogleIdentityView(APIView):
    permission_classes = [IsAuthenticated, IsHospitalOwner]

    def delete(self, request, pk):
        identity = GoogleIdentity.objects.filter(pk=pk, user=request.user).first()
        if identity is None:
            return Response({'message': 'Google account not found.'}, status=404)
        with transaction.atomic():
            # Sign out what this Google account opened first (and stop those
            # devices' pushes: revoke_sessions does both), then drop the link.
            sids = list(LoginSession.objects
                        .filter(google_identity=identity, revoked_at__isnull=True)
                        .values_list('pk', flat=True))
            for sid in sids:
                revoke_sessions(request.user, only=sid)
            identity.delete()
        logger.info('Google link %s removed from hospital user %s (%s device(s) signed out)',
                    pk, request.user.pk, len(sids))
        return Response({'removed': True, 'signed_out': len(sids)})
