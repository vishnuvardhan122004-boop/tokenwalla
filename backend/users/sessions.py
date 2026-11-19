"""
users/sessions.py — the signed-in devices on a hospital account.

A hospital is one shared login, so a hospital can't tell which tablets and
phones still hold it, and "log out" only ever revoked the refresh token: the
24h access token kept working. Every hospital login now opens a LoginSession
whose id rides in the tokens as the `sid` claim, and three places enforce it:

  - StatusAwareJWTAuthentication → check_session(): every request.
  - SessionTokenRefreshSerializer: every refresh. A hospital token with no
    `sid` predates this and is refused, so each device signs in once more and
    nothing minted before sessions existed can outlive a sign-out or a reset.
  - LogoutView / the password resets → revoke_sessions().

A revoked device's next request 401s, its refresh 401s, and both clients
already treat that as "go to login" — neither needed a change to be kicked.
"""
import ipaddress
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from notifications.models import DeviceToken
from tokenwalla.permissions import IsHospitalStaff
from .models import LoginSession, User

SID = 'sid'
# last_seen_at is for "active 2 hours ago", not an audit log — one write per
# device per window instead of one per request (the dashboard polls).
TOUCH_EVERY = timedelta(minutes=5)

# First match wins, so the more specific token goes first: an iPhone UA also
# says "Mac OS X", Android says "Linux", Edge says "Chrome" and Chrome "Safari".
_OS = (('iPad', 'iPad'), ('iPhone', 'iPhone'), ('Android', 'Android'),
       ('Windows', 'Windows'), ('CrOS', 'Chromebook'), ('Mac OS X', 'Mac'),
       ('Linux', 'Linux'))
_BROWSER = (('Edg', 'Edge'), ('OPR/', 'Opera'), ('SamsungBrowser', 'Samsung Internet'),
            ('Firefox/', 'Firefox'), ('CriOS', 'Chrome'), ('Chrome/', 'Chrome'),
            ('Safari/', 'Safari'))


def device_label(request):
    """What the device list calls this login.

    The app sends `device_name` (the phone's own name) because a native HTTP
    client's User-Agent is just okhttp / CFNetwork. Browsers don't, and their UA
    is enough. Display-only, and only to the account that sent it.
    """
    named = str(request.data.get('device_name') or '').strip()
    if named:
        return named[:120]
    ua = request.META.get('HTTP_USER_AGENT', '')
    if ua.startswith('okhttp'):
        return 'Android app'
    if 'CFNetwork' in ua:
        return 'iPhone app'
    os_name = next((name for key, name in _OS if key in ua), None)
    browser = next((name for key, name in _BROWSER if key in ua), None)
    if browser and os_name:
        return f'{browser} on {os_name}'
    return browser or os_name or ''


def booked_via(request):
    """'app' or 'web': which client made a booking. Same User-Agent rule as
    `device_label` — a native HTTP client is okhttp (Android) or CFNetwork (iOS)."""
    ua = request.META.get('HTTP_USER_AGENT', '')
    return 'app' if ua.startswith('okhttp') or 'CFNetwork' in ua else 'web'


def client_ip(request):
    # get_ident honours NUM_PROXIES, but its pick is still a header value, and
    # the column is `inet` on Postgres: a spoofed junk entry would 500 the login.
    # A scoped IPv6 ('fe80::1%zone') parses here but isn't valid `inet` either.
    try:
        addr = ipaddress.ip_address(BaseThrottle().get_ident(request) or '')
    except ValueError:
        return None
    return None if getattr(addr, 'scope_id', None) else str(addr)


def requester(request):
    """Who is calling, for a log line: the IP and a short User-Agent.

    %r escapes newlines, so a crafted header cannot forge a log line. The mobile
    number in these lines is only ever the last four digits, so without this a
    burst against one account could not be traced to a caller.
    """
    return '%s ua=%r' % (client_ip(request), request.META.get('HTTP_USER_AGENT', '')[:80])


def issue_tokens(user, request, google_identity=None):
    """The refresh token for a login. A hospital's also opens a LoginSession.

    `google_identity` records which Google link a hospital device signed in
    with, so removing that link can sign it out."""
    refresh = RefreshToken.for_user(user)
    if user.role == 'hospital':
        session = LoginSession.objects.create(
            user=user, device=device_label(request), ip=client_ip(request),
            expires_at=timezone.now() + api_settings.REFRESH_TOKEN_LIFETIME,
            google_identity=google_identity,
        )
        # Set on the refresh token before .access_token is read, so the pair
        # both carry it; rotation keeps custom claims, so every later pair does.
        refresh[SID] = str(session.id)
    return refresh


def revoke_sessions(user, *, only=None, keep=None):
    """End sessions for `user` (a User or its pk), and stop their pushes.

    Returns how many sessions ended. Push rows go too: one device → `only` its
    rows; everything else also clears rows registered before sessions existed
    (session NULL), which no device list can show.
    """
    qs = LoginSession.objects.filter(user=user, revoked_at__isnull=True)
    pushes = DeviceToken.objects.filter(user=user, role='hospital')
    if only:
        qs, pushes = qs.filter(pk=only), pushes.filter(session_id=only)
    if keep:
        qs, pushes = qs.exclude(pk=keep), pushes.exclude(session_id=keep)
    pushes.delete()
    return qs.update(revoked_at=timezone.now())


def sign_out_everywhere(user):
    """What blocking or deleting a user has to do beyond setting the flag — every
    path that blocks or deletes calls it.

    StatusAwareJWTAuthentication refuses the access token they already hold, but
    an un-blacklisted refresh token would keep minting new ones — and with
    ROTATE_REFRESH_TOKENS it renews its own 14-day life each time, so the
    block/deletion would never actually land. And push_to_hospital doesn't look
    at status, so a hospital's tablets would keep getting pushes with patient names.
    revoke_sessions only touches role='hospital' rows, so a patient keeps the
    pushes about their own bookings.
    """
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)
    revoke_sessions(user)


def check_session(user, token):
    """Called on every authenticated request. Raises if the device was signed out."""
    sid = token.get(SID)
    if not sid:
        return
    last_seen = (LoginSession.objects
                 .filter(pk=sid, user=user, revoked_at__isnull=True)
                 .values_list('last_seen_at', flat=True).first())
    if last_seen is None:
        raise AuthenticationFailed('This device was signed out.', code='session_revoked')
    now = timezone.now()
    if now - last_seen > TOUCH_EVERY:
        LoginSession.objects.filter(pk=sid).update(last_seen_at=now)


class SessionTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = self.token_class(attrs['refresh'])   # signature, expiry, blacklist
        sid = token.get(SID)
        user_id = token.get(api_settings.USER_ID_CLAIM)
        live = LoginSession.objects.filter(pk=sid, user_id=user_id, revoked_at__isnull=True)
        if sid and not live.exists():
            raise InvalidToken('This device was signed out.')
        if not sid and User.objects.filter(pk=user_id, role='hospital').exists():
            raise InvalidToken('Please sign in again.')

        data = super().validate(attrs)
        if sid:
            now = timezone.now()
            live.update(last_seen_at=now,
                        expires_at=now + api_settings.REFRESH_TOKEN_LIFETIME)
        return data


def _current_sid(request):
    return request.auth.get(SID) if request.auth else None


class SessionListView(APIView):
    """GET /api/auth/sessions/ — this hospital's signed-in devices, this one first."""
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def get(self, request):
        current = _current_sid(request)
        rows = (LoginSession.objects
                .filter(user=request.user, revoked_at__isnull=True,
                        expires_at__gt=timezone.now())
                .order_by('-last_seen_at'))
        sessions = [{
            'id':           str(s.id),
            'device':       s.device,
            'ip':           s.ip,
            'created_at':   s.created_at,
            'last_seen_at': s.last_seen_at,
            'current':      str(s.id) == current,
        } for s in rows]
        sessions.sort(key=lambda s: not s['current'])
        return Response(sessions)


class SessionRevokeView(APIView):
    """POST /api/auth/sessions/<id>/revoke/ — sign one device out."""
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def post(self, request, sid):
        if not revoke_sessions(request.user, only=sid):
            return Response({'message': 'Device not found or already signed out.'}, status=404)
        return Response({'revoked': 1})


class SessionRevokeOthersView(APIView):
    """POST /api/auth/sessions/revoke-others/ — keep this device, sign out the rest."""
    permission_classes = [IsAuthenticated, IsHospitalStaff]

    def post(self, request):
        return Response({'revoked': revoke_sessions(request.user, keep=_current_sid(request))})
