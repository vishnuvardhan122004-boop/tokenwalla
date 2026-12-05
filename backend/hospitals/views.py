import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password, check_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import serializers as drf_serializers
from users.sessions import issue_tokens, requester, revoke_sessions

from tokenwalla.utils import check_password_strength, is_valid_landline
# One counter for both logins — a partner account and a patient account are the
# same brute-force target, and two copies of the cap would drift.
from users.auth_views import (
    login_password_allowed, clear_login_failures,
    check_otp_proof, clear_otp_proof,
)

from .models import (
    Hospital, HospitalPhoto, INSURANCE_CODES, in_segment, exclude_test_hospitals,
    show_test_hospitals_to,
)
from .serializers import HospitalSerializer


def _is_owner_or_admin(user, hospital):
    """True if `user` is the hospital's own account or an admin."""
    if not user or not user.is_authenticated:
        return False
    is_owner = getattr(user, 'role', None) == 'hospital' and str(getattr(user, 'last_name', '')) == str(hospital.id)
    is_admin = getattr(user, 'role', None) == 'admin' or user.is_staff
    return is_owner or is_admin


MAX_IMAGE_BYTES = 10 * 1024 * 1024


def _image_error(upload):
    """Why this hospital image upload is refused, or None (ROADMAP 65b).

    The gallery, banner and logo used to be saved straight from request.FILES:
    a model save runs no validation, so any file of any size was stored. This
    decodes it with Pillow — the same check doctor images get through
    DoctorSerializer's ImageField — and caps it at 10 MB (the website already
    stops at 5 MB in the browser). HEIC isn't decodable without a plugin; the
    website's accept="image/*" makes iPhones send JPEG, and a HEIC that did
    arrive could not be shown by a browser anyway.
    """
    if (getattr(upload, 'size', 0) or 0) > MAX_IMAGE_BYTES:
        return 'Image too large (maximum 10 MB).'
    try:
        drf_serializers.ImageField().run_validation(upload)
    except (drf_serializers.ValidationError, DjangoValidationError):
        # DRF's ImageField delegates the decode to Django's forms.ImageField,
        # which raises Django's ValidationError, not DRF's.
        return 'Upload a JPG, PNG or WEBP image.'
    finally:
        try:
            upload.seek(0)      # Pillow read it; the storage write starts from 0
        except Exception:
            pass
    return None


SOCIAL_LINK_FIELDS = ('instagram', 'youtube', 'facebook')
SOCIAL_LINK_ERROR = 'Enter a full web link, e.g. https://instagram.com/yourpage.'


def _clean_social_link(raw):
    """(cleaned, None) or (None, error) for one hospital social link (ROADMAP 66d).

    The public doctor and centre pages render these as <a href>, so a
    `javascript:` (or `data:`) value would be a stored XSS on tokenwalla.com,
    where the login tokens live. React 19 blocks javascript: hrefs today; the
    backend must not depend on that. Blank clears the link; a bare
    `instagram.com/x` gets https:// in front; anything that isn't an http(s)
    URL with a host, or is longer than the column, is refused.
    """
    from urllib.parse import urlsplit
    value = str(raw or '').strip()
    if not value:
        return '', None
    if any(c.isspace() or ord(c) < 32 for c in value):
        return None, SOCIAL_LINK_ERROR
    if not urlsplit(value).scheme:
        value = 'https://' + value
    parts = urlsplit(value)
    if parts.scheme.lower() not in ('http', 'https') or not parts.netloc:
        return None, SOCIAL_LINK_ERROR
    if len(value) > 300:          # the CharField's max_length
        return None, 'That link is too long (maximum 300 characters).'
    return value, None


def _clean_insurance(raw):
    """(codes, error) for the ticked insurance list. Unknown or repeated codes
    are refused in plain words rather than dropped, so a typo is seen."""
    if not isinstance(raw, list):
        return None, 'Pick the insurance from the list.'
    seen = []
    for c in raw:
        if c not in INSURANCE_CODES:
            return None, 'One of the insurance choices is not on our list. Please pick from the list.'
        if c in seen:
            return None, 'An insurance is ticked twice. Please tick each one once.'
        seen.append(c)
    return seen, None


def _hidden_from(user, hospital):
    """True when this caller must get a 404 for one facility's public routes.

    The LIST shows active, non-[TEST] facilities only; a per-facility route
    must not show more to anyone who guesses a sequential id. Owner and admin
    are exempt: a pending partner still loads its own profile (Hprofile.js,
    the app's hospital profile). ROADMAP 33 (was item 28, claim 2).
    """
    if _is_owner_or_admin(user, hospital):
        return False
    if hospital.status != 'active':
        return True
    return (not show_test_hospitals_to(user)
            and not exclude_test_hospitals(Hospital.objects.filter(pk=hospital.pk)).exists())
from tokenwalla.permissions import IsAdmin

logger = logging.getLogger('tokenwalla')
User = get_user_model()


# ── OTP helper ────────────────────────────────────────────────────────────────

def _verify_otp(mobile, otp_entered):
    """
    Verifies an OTP for the given mobile number.

    Delegates to users.auth_views.verify_otp so the brute-force protection
    (per-code attempt cap, constant-time compare) is enforced identically for
    hospital logins and password resets. Imported lazily to avoid any import
    cycle at module load.
    """
    from users.auth_views import verify_otp as _shared_verify_otp
    # A wrong code counts toward the attempt cap, as everywhere else. This used
    # to pass register_failure=False, which made the hospital login an unlimited
    # OTP oracle — see verify_otp's docstring (ROADMAP 63).
    return _shared_verify_otp(mobile, otp_entered)


# ── Views ─────────────────────────────────────────────────────────────────────

class HospitalListView(APIView):
    """Public — list only APPROVED (active) hospitals.

    `?kind=` selects WHAT THE PROVIDER SELLS, not what it calls itself:
    SCAN_CENTER means "sells scans", BLOOD_CENTER means "sells blood tests".
    A hybrid — one account offering consultations AND scans — therefore appears
    in both the default list and the scans list, which is the whole point.

    Without ?kind= the response is consultation providers only, byte-for-byte
    what it was before centres existed: the installed app builds calling this
    endpoint have never heard of a Scan and would render a pure centre as a
    bookable hospital. See in_segment().

    The parameter keeps its old NAME so no shipped client has to change how it
    asks; only what it resolves to has changed.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        # prefetch photos: HospitalSerializer.get_gallery reads obj.photos.all(),
        # which without this is one query PER HOSPITAL on the public browse
        # path — the list every patient loads before booking anything.
        hospitals = (Hospital.objects.filter(status='active')
                     .prefetch_related('photos').order_by('name'))

        # Unknown/absent value ⇒ hospitals. An old client sends nothing; a typo
        # must not silently widen the list, so only the exact opt-in counts.
        # Unknown/absent value ⇒ consultation providers, the old default. A
        # typo must not silently widen the list, so only an exact known value
        # counts; anything else falls through to the safe branch.
        kind    = request.query_params.get('kind')
        segment = Hospital.KIND_TO_SEGMENT.get(kind, Hospital.SEG_CONSULT)
        hospitals = in_segment(hospitals, segment)

        from doctors.models import Doctor
        from scans.models import Scan
        # Leave out a provider with nothing to book: a hospital with no doctor,
        # a centre with no test. An empty duplicate listing (Sri Venkateshwara,
        # 2026-11-24) looked like a broken hospital. Its own page still opens.
        if segment == Hospital.SEG_CONSULT:
            hospitals = hospitals.filter(Exists(Doctor.objects.filter(hospital=OuterRef('pk'))))
        else:
            hospitals = hospitals.filter(Exists(Scan.objects.filter(center=OuterRef('pk'))))

        if not show_test_hospitals_to(request.user):
            hospitals = exclude_test_hospitals(hospitals)
        return Response(HospitalSerializer(hospitals, many=True).data)


class HospitalRegisterView(APIView):
    """
    Public — register a new hospital.
    New hospitals start with status='pending' and must be approved by an admin
    before they can log in or appear publicly.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data
        mobile = data.get('mobile', '').strip()
        name = data.get('name', '').strip()
        password = data.get('password', '').strip()

        if not name or not mobile or not password:
            return Response(
                {'message': 'Name, mobile and password are required.'},
                status=400,
            )

        # Same OTP-ownership gate as HospitalResetPasswordView and the mobile
        # change above: this endpoint is public, and the mobile it takes becomes
        # the login identity for a partner account that will hold other people's
        # patient records. otp_token is optional, same as the patient consumers
        # — the app's own Huser.tsx calls this endpoint too, so it cannot be
        # required until an app release sends it.
        otp_token = str(data.get('otp_token', '')).strip() or None
        if not check_otp_proof(mobile, otp_token):
            return Response(
                {'message': 'Please verify your mobile with OTP first.'},
                status=400,
            )

        # Before any row is created, so a weak password cannot leave a
        # half-registered hospital behind. The stand-in user gives the
        # similarity check the mobile and name to compare against.
        complaint = check_password_strength(
            password, user=User(username=mobile, mobile=mobile, first_name=name),
        )
        if complaint:
            return Response({'message': complaint}, status=400)

        if Hospital.objects.filter(mobile=mobile).exists():
            return Response(
                {'message': 'Mobile already registered as a hospital.'},
                status=400,
            )
        if User.objects.filter(mobile=mobile).exists():
            return Response(
                {'message': 'Mobile already registered.'},
                status=400,
            )

        def _coord(v):
            try:
                return float(v) if v not in (None, '') else None
            except (TypeError, ValueError):
                return None

        # Provider kind. Whitelisted against the model's own choices rather than
        # trusted: this endpoint is public and unauthenticated, and `kind`
        # decides which patient-facing list a row appears in. Anything not
        # recognised — absent, blank, misspelt, or hostile — registers a
        # HOSPITAL, which is the safe default because it is the behaviour that
        # existed before centres did.
        kind = data.get('kind', Hospital.HOSPITAL)
        if kind not in dict(Hospital.KIND_CHOICES):
            kind = Hospital.HOSPITAL

        # Optional, and deliberately not required. Verification of a centre's
        # registration happens on a PHONE CALL before approval, so demanding the
        # number in the form only costs us partners who don't have it to hand.
        # Staff record what the call turns up in Django admin.
        license_number = str(data.get('license_number', '') or '').strip()[:60]

        # What they sell. The card they picked goes ACTIVE — it is the kind the
        # account IS, and status='pending' withholds the whole account anyway.
        # The "we also do…" tick-boxes (`also_offers`) go PENDING.
        #
        # They used to go ACTIVE too, justified by a comment claiming "the
        # reviewer sees the full registration, capabilities included". The
        # reviewer did not: `src/ADMIN/Hospitals.js` builds its capability queue
        # from `state === 'PENDING'` (`pendingCaps`), and the approval card
        # renders no capabilities at all, so an ACTIVE-at-birth tick went live
        # without ever appearing in front of a human. PENDING puts it in the
        # queue that already exists, which HospitalCapabilityView's
        # approve/reject path already drains. (ROADMAP 28, claim 1.)
        caps = {f: Hospital.CAP_OFF for f in Hospital.SEGMENT_FIELD.values()}
        primary = Hospital.KIND_TO_SEGMENT[kind]
        caps[Hospital.SEGMENT_FIELD[primary]] = Hospital.CAP_ACTIVE
        for seg in (data.get('also_offers') or []):
            if seg in Hospital.SEGMENT_FIELD and seg != primary:
                caps[Hospital.SEGMENT_FIELD[seg]] = Hospital.CAP_PENDING

        hospital = Hospital.objects.create(
            name=name,
            kind=kind,
            **caps,
            city=data.get('city', '').strip(),
            address=data.get('address', '').strip(),
            location=data.get('location', '').strip(),
            latitude=_coord(data.get('latitude')),
            longitude=_coord(data.get('longitude')),
            mobile=mobile,
            license_number=license_number,
            password=make_password(password),
            status='pending',
        )

        # Create a linked Django User (inactive until admin approves)
        user = User(
            username=mobile,
            mobile=mobile,
            first_name=name,
            last_name=str(hospital.id),
            role='hospital',
            is_active=False,
        )
        user.set_password(password)
        user.save()

        clear_otp_proof(mobile)

        logger.info(
            'Hospital "%s" registered (id=%s, user=%s) — awaiting admin approval',
            name, hospital.id, user.id,
        )
        return Response(
            {
                'message': (
                    'Registration submitted successfully! '
                    'Your account is under review and will be activated by an admin shortly.'
                ),
                'status': 'pending',
                'hospital': HospitalSerializer(hospital).data,
            },
            status=201,
        )


def hospital_status_block(hospital):
    """The refusal Response for a hospital that may not sign in yet, else None.

    Shared by the password login and Google sign-in so the two can never
    disagree about who is let in."""
    # Block non-active hospitals
    if hospital.status == 'pending':
        return Response(
            {
                'message': (
                    'Your hospital registration is under review. '
                    'You will be notified once an admin approves your account.'
                )
            },
            status=403,
        )
    if hospital.status == 'rejected':
        return Response(
            {
                'message': (
                    'Your hospital registration was not approved. '
                    'Please contact support at tokentraq@gmail.com.'
                )
            },
            status=403,
        )
    if hospital.status != 'active':
        return Response(
            {'message': 'Hospital account is not active. Contact admin.'},
            status=403,
        )
    return None


def hospital_user_payload(user, hospital):
    """The `user` object a hospital login returns (shared with Google sign-in)."""
    return {
        'id': user.id,
        'name': user.first_name or user.username,
        'mobile': user.mobile,
        'role': 'hospital',
        'status': getattr(user, 'status', 'active'),
        'hospital': {
            'id': hospital.id,
            'name': hospital.name,
            # `kind` is the identity (the badge, the labels). The
            # dashboard reads `segments` to decide which provider tabs
            # to show — a hybrid has more than one. Both are additive:
            # a client that ignores them behaves exactly as before.
            'kind': hospital.kind,
            'segments': hospital.active_segments,
            # Includes PENDING, so Profile can show "awaiting approval"
            # against a capability instead of silently showing it off.
            'capabilities': {
                seg: getattr(hospital, f)
                for seg, f in Hospital.SEGMENT_FIELD.items()
            },
            'city': hospital.city,
            'address': hospital.address,
            'mobile': hospital.mobile,
            'status': hospital.status,
        },
    }


class HospitalLoginView(APIView):
    """Public — authenticate a hospital account, return JWT tokens."""
    permission_classes = [AllowAny]

    def post(self, request):
        mobile = request.data.get('mobile', '').strip()
        password = request.data.get('password', '').strip()

        if not mobile or not password:
            return Response(
                {'message': 'Mobile and password/OTP required.'},
                status=400,
            )

        try:
            hospital = Hospital.objects.get(mobile=mobile)
        except Hospital.DoesNotExist:
            return Response({'message': 'Invalid credentials.'}, status=401)

        blocked = hospital_status_block(hospital)
        if blocked:
            return blocked

        # Same password brute-force cap as the patient login, and the same
        # shared counter — see users.auth_views.login_password_allowed. A
        # hospital account is the higher-value target of the two: it holds other
        # people's patient records. The OTP branch still runs when locked, so
        # reception is never shut out of its own dashboard.
        unlocked = login_password_allowed(mobile)
        password_ok = unlocked and check_password(password, hospital.password)
        # Only tried once the password failed, so a correct numeric password
        # never spends an OTP attempt.
        otp_ok = (not password_ok) and _verify_otp(mobile, password)

        if not password_ok and not otp_ok:
            logger.warning('Failed hospital login for mobile ending ...%s from %s',
                           mobile[-4:], requester(request))
            if not unlocked:
                return Response(
                    {'message': 'Too many failed password attempts. Log in with an '
                                'OTP instead, or try again later.'},
                    status=429,
                )
            return Response({'message': 'Invalid credentials.'}, status=401)

        clear_login_failures(mobile)

        user, created = User.objects.get_or_create(
            mobile=mobile,
            defaults={
                'username': mobile,
                'first_name': hospital.name,
                'last_name': str(hospital.id),
                'role': 'hospital',
                'is_active': True,
            },
        )

        needs_save = False
        if not user.is_active:
            user.is_active = True
            needs_save = True
        if user.role != 'hospital':
            user.role = 'hospital'
            needs_save = True
        if user.last_name != str(hospital.id):
            user.last_name = str(hospital.id)
            needs_save = True
        if user.first_name != hospital.name:
            user.first_name = hospital.name
            needs_save = True
        if created and password_ok:
            user.set_password(password)
            needs_save = True
        if needs_save:
            user.save()

        refresh = issue_tokens(user, request)
        return Response({
            'user': hospital_user_payload(user, hospital),
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        })


class HospitalDetailView(APIView):
    """
    GET  — public: fetch a single hospital by PK.
    PATCH — the owning hospital (or an admin) updates its own details:
            name, city, address, location (maps), and mobile (OTP-verified).
    """
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)

        # Pending, rejected and [TEST] facilities 404 for everyone but their
        # owner and admins (_hidden_from). Pending/rejected leaked a business's
        # name, address, mobile and landline on a guessable id; [TEST] is the
        # 2026-08-11 incident, a demo provider in FULL mode chargeable by real
        # patients. Both clients render a 404 here as "not available"
        # (ScanCenterDetails.js; the app's scan-center/[id].tsx since app #51);
        # the doctor screens swallow it and only lose the contact block.
        if _hidden_from(request.user, hospital):
            return Response({'message': 'Not found.'}, status=404)

        return Response(HospitalSerializer(hospital).data)

    def patch(self, request, pk):
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)

        user = request.user
        if not user or not user.is_authenticated:
            return Response({'message': 'Authentication required.'}, status=401)

        # The linked hospital user stores the hospital id in last_name.
        is_owner = getattr(user, 'role', None) == 'hospital' and str(getattr(user, 'last_name', '')) == str(hospital.id)
        is_admin = getattr(user, 'role', None) == 'admin' or user.is_staff
        if not (is_owner or is_admin):
            return Response({'message': 'You can only edit your own hospital.'}, status=403)

        # Social links: validate all of them before anything in this request is
        # applied (ROADMAP 66d); the cleaned values are set after the loop below.
        links = {}
        for key in SOCIAL_LINK_FIELDS:
            if key in request.data:
                cleaned, err = _clean_social_link(request.data.get(key))
                if err:
                    return Response({'message': err}, status=400)
                links[key] = cleaned

        # Check any new banner/logo FIRST: the replacement below deletes the
        # old file from storage, so a refused upload must stop before that
        # (and before any other field in this request is applied).
        for key in ('image', 'logo'):
            if key in request.FILES:
                err = _image_error(request.FILES[key])
                if err:
                    return Response({'message': err}, status=400)

        for field in ('name', 'city', 'address', 'location', 'description', 'announcement',
                      'open_time', 'close_time'):
            if field in request.data:
                setattr(hospital, field, str(request.data[field]).strip())
        for field, value in links.items():
            setattr(hospital, field, value)
        # Self check-in on/off (ROADMAP 59). JSON sends a boolean, a form
        # sends 'true'/'false'; anything else is ignored.
        sc = request.data.get('self_checkin_enabled')
        if sc in (True, False, 'true', 'false'):
            hospital.self_checkin_enabled = sc in (True, 'true')

        # Landline: display-only, so blank is always allowed — it just has to be
        # a real landline when present. NOT a substitute for `mobile`, which is
        # the login identity and OTP-gated above.
        if 'landline' in request.data:
            landline = str(request.data['landline'] or '').strip()
            if landline and not is_valid_landline(landline):
                return Response(
                    {'message': 'Enter a valid landline with the STD code, e.g. 08812-234567.'},
                    status=400,
                )
            hospital.landline = landline

        # Announcement expiry: blank/null clears it (show until manually removed).
        if 'announcement_until' in request.data:
            raw_until = str(request.data['announcement_until'] or '').strip()
            if not raw_until:
                hospital.announcement_until = None
            else:
                parsed = parse_date(raw_until)
                if parsed is None:
                    return Response({'message': 'Invalid announcement date.'}, status=400)
                hospital.announcement_until = parsed

        # Geocoded coordinates from the location autocomplete (numeric / nullable).
        for coord in ('latitude', 'longitude'):
            if coord in request.data:
                raw = request.data.get(coord)
                if raw in (None, ''):
                    setattr(hospital, coord, None)
                else:
                    try:
                        setattr(hospital, coord, float(raw))
                    except (TypeError, ValueError):
                        return Response({'message': f'Invalid {coord}.'}, status=400)

        # Insurance accepted (ROADMAP 109): validated before anything is saved.
        if 'insurance_schemes' in request.data:
            codes, err = _clean_insurance(request.data.get('insurance_schemes'))
            if err:
                return Response({'message': err}, status=400)
            hospital.insurance_schemes = codes
        if 'insurance_other' in request.data:
            other = str(request.data.get('insurance_other') or '').strip()
            if len(other) > 200:
                return Response({'message': 'Other insurance is too long. Keep it under 200 letters.'}, status=400)
            hospital.insurance_other = other

        if 'services' in request.data:
            svc = request.data.get('services')
            if isinstance(svc, list):
                hospital.services = [str(s).strip() for s in svc if str(s).strip()]

        # Banner / logo image uploads (multipart). Drop the old blob before
        # pointing the field at the new one, or it just leaks in storage
        # forever — same fix as HospitalPhotoDeleteView above.
        if 'image' in request.FILES:
            if hospital.image:
                hospital.image.delete(save=False)
            hospital.image = request.FILES['image']
        if 'logo' in request.FILES:
            if hospital.logo:
                hospital.logo.delete(save=False)
            hospital.logo = request.FILES['logo']

        raw_mobile = request.data.get('mobile')
        new_mobile = str(raw_mobile).strip() if raw_mobile else None
        if new_mobile and new_mobile != hospital.mobile:
            def _valid(m):
                return len(m) == 10 and m.isdigit() and m[0] in '6789'
            if not _valid(new_mobile):
                return Response({'message': 'Invalid mobile number.'}, status=400)
            # Optional — the app's (hospital)/profile.tsx PATCHes this endpoint
            # too and doesn't send a token yet; falls back to the legacy flag.
            otp_token = str(request.data.get('otp_token', '')).strip() or None
            if not check_otp_proof(new_mobile, otp_token):
                return Response({'message': 'Please verify the new mobile with OTP first.'}, status=400)
            if Hospital.objects.filter(mobile=new_mobile).exclude(pk=hospital.pk).exists():
                return Response({'message': 'This mobile is already in use.'}, status=400)
            # And the User table, which the Hospital check cannot see.
            # Registration checks both (see above); this path checked only
            # Hospital, so moving to a number a PATIENT already held passed the
            # guard and then 500'd below, when the linked user's mobile and
            # username — both unique — collided on save. username is checked
            # too because a row can hold one without the other and either
            # column raises. The hospital's own user still has old_mobile at
            # this point, so it cannot match itself. (ROADMAP 28, claim 3.)
            if User.objects.filter(
                    Q(mobile=new_mobile) | Q(username=new_mobile)).exists():
                return Response({'message': 'This mobile is already in use.'}, status=400)
            old_mobile = hospital.mobile
            hospital.mobile = new_mobile
            clear_otp_proof(new_mobile)
            # keep the linked hospital user's mobile in sync
            try:
                u = User.objects.get(mobile=old_mobile)
                u.mobile = new_mobile
                u.username = new_mobile
                u.save(update_fields=['mobile', 'username'])
            except User.DoesNotExist:
                pass

        hospital.save()
        logger.info('Hospital %s updated details', hospital.id)
        return Response(HospitalSerializer(hospital).data)


class HospitalPhotoView(APIView):
    """
    Gallery photos for a hospital.
      GET  /api/hospitals/<pk>/photos/  — public: list photos
      POST /api/hospitals/<pk>/photos/  — owner/admin: add a photo (multipart 'image')
    """
    permission_classes = [AllowAny]

    def get(self, request, pk):
        # Same visibility as the detail route: a pending, rejected or [TEST]
        # facility's gallery is not public either.
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)
        if _hidden_from(request.user, hospital):
            return Response({'message': 'Not found.'}, status=404)
        photos = HospitalPhoto.objects.filter(hospital_id=pk)
        return Response([
            {'id': p.id, 'url': (p.image.url if p.image else '')}
            for p in photos
        ])

    def post(self, request, pk):
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)
        if not _is_owner_or_admin(request.user, hospital):
            return Response({'message': 'Not allowed.'}, status=403)
        img = request.FILES.get('image')
        if not img:
            return Response({'message': 'No image provided.'}, status=400)
        if hospital.photos.count() >= 12:
            return Response({'message': 'Gallery limit reached (12 photos).'}, status=400)
        err = _image_error(img)
        if err:
            return Response({'message': err}, status=400)
        photo = HospitalPhoto.objects.create(hospital=hospital, image=img)
        return Response({'id': photo.id, 'url': (photo.image.url if photo.image else '')}, status=201)


class HospitalPhotoDeleteView(APIView):
    """DELETE /api/hospitals/<pk>/photos/<photo_id>/ — owner/admin: remove a photo."""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk, photo_id):
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)
        if not _is_owner_or_admin(request.user, hospital):
            return Response({'message': 'Not allowed.'}, status=403)
        photo = HospitalPhoto.objects.filter(pk=photo_id, hospital=hospital).first()
        if photo:
            if photo.image:
                photo.image.delete(save=False)   # drop the blob too, not just the row
            photo.delete()
        return Response({'message': 'Deleted.'})


class HospitalPaymentDetailsView(APIView):
    """
    GET  /api/hospitals/<pk>/payment-details/ — read the hospital's payout account.
    PUT  /api/hospitals/<pk>/payment-details/ — the owning hospital (or admin)
         updates its UPI / bank / IFSC settlement details.

    Sensitive bank/UPI details are served ONLY here (never on the public
    hospital list/detail), gated to the owning hospital or an admin.
    """
    permission_classes = [IsAuthenticated]

    def _get(self, pk):
        try:
            return Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return None

    def get(self, request, pk):
        from .serializers import HospitalPaymentDetailsSerializer
        hospital = self._get(pk)
        if hospital is None:
            return Response({'message': 'Not found.'}, status=404)
        if not _is_owner_or_admin(request.user, hospital):
            return Response({'message': 'You can only view your own hospital.'}, status=403)
        return Response(HospitalPaymentDetailsSerializer(hospital).data)

    def put(self, request, pk):
        from .serializers import HospitalPaymentDetailsSerializer
        hospital = self._get(pk)
        if hospital is None:
            return Response({'message': 'Not found.'}, status=404)
        if not _is_owner_or_admin(request.user, hospital):
            return Response({'message': 'You can only edit your own hospital.'}, status=403)

        serializer = HospitalPaymentDetailsSerializer(hospital, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(
                {'message': 'Validation failed', 'errors': serializer.errors},
                status=400,
            )
        # A changed incentive UPI is stamped so the admin sees a recent redirect
        # before paying, and logged with who made it. The VPA itself stays out
        # of the log.
        old_upi = hospital.incentive_upi
        stamp = {}
        if serializer.validated_data.get('incentive_upi', old_upi) != old_upi:
            stamp['incentive_upi_changed_at'] = timezone.now()
            logger.info('Incentive UPI changed for hospital %s by %s',
                        hospital.id, requester(request))
        # The same for the payout account itself (ROADMAP 65b): the Payouts
        # screen flags a recent change before money is wired to it.
        if any(serializer.validated_data.get(f, getattr(hospital, f)) != getattr(hospital, f)
               for f in ('payment_method', 'upi_vpa', 'bank_account_number', 'ifsc',
                         'account_holder_name')):
            stamp['payout_details_changed_at'] = timezone.now()
            logger.info('Payout details changed for hospital %s by %s',
                        hospital.id, requester(request))
        serializer.save(**stamp)
        logger.info('Payout details updated for hospital %s', hospital.id)
        return Response(serializer.data)

    # Allow PATCH as an alias for PUT (both partial here).
    patch = put


class HospitalResetPasswordView(APIView):
    """Public — reset hospital password after OTP verification."""
    permission_classes = [AllowAny]

    def post(self, request):
        mobile = request.data.get('mobile', '').strip()
        otp = request.data.get('otp', '').strip()
        password = request.data.get('password', '').strip()

        if not mobile or not otp or not password:
            return Response(
                {'message': 'Mobile, OTP and password are required.'},
                status=400,
            )
        if len(password) < 6:
            return Response(
                {'message': 'Password must be at least 6 characters.'},
                status=400,
            )
        # Optional — the app's Hforgotpassword.tsx calls this endpoint too and
        # doesn't send a token yet; falls back to the legacy flag.
        otp_token = str(request.data.get('otp_token', '')).strip() or None
        if not check_otp_proof(mobile, otp_token):
            return Response(
                {'message': 'OTP not verified. Please verify OTP first.'},
                status=400,
            )

        try:
            hospital = Hospital.objects.get(mobile=mobile)
        except Hospital.DoesNotExist:
            return Response(
                {'message': 'No hospital found with this mobile.'},
                status=404,
            )

        complaint = _set_hospital_password(hospital, password)
        if complaint:
            return Response({'message': complaint}, status=400)

        clear_otp_proof(mobile)
        logger.info('Hospital password reset for mobile ending ...%s', mobile[-4:])
        return Response({'message': 'Password reset successfully.'})


def _set_hospital_password(hospital, password):
    """Give a hospital a new password, or return why it is refused.

    Shared by the OTP reset and the admin's Change password, so both cut
    access the same way."""
    mobile = hospital.mobile
    complaint = check_password_strength(
        password,
        user=User(username=mobile, mobile=mobile, first_name=hospital.name),
    )
    if complaint:
        return complaint

    hospital.password = make_password(password)
    hospital.save(update_fields=['password'])

    try:
        user = User.objects.get(mobile=mobile)
        user.set_password(password)
        user.save(update_fields=['password'])
        # Every signed-in device signs in again with the new password.
        revoke_sessions(user)
        # And every linked Google account is unlinked: a reset is what you do
        # when access must be cut, and a link would let a former staff member
        # straight back in. The owner re-adds the people who should keep it.
        user.google_identities.all().delete()
    except User.DoesNotExist:
        pass

    # A new password must not leave the account still locked out by the
    # password cap.
    clear_login_failures(mobile)
    return None


class HospitalAdminPasswordView(APIView):
    """Admin only — set a hospital's password when its OTP never arrives.

    POST /api/hospitals/<pk>/set-password/   Body: { "password": "..." }
    Same rules and same effect as the OTP reset: strength-checked, every
    signed-in device signed out, linked Google accounts removed. Nothing is
    sent to the hospital; admin tells them on the call."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Hospital not found.'}, status=404)

        password = request.data.get('password')
        if not isinstance(password, str) or not password.strip():
            return Response({'message': 'Enter the new password.'}, status=400)

        complaint = _set_hospital_password(hospital, password.strip())
        if complaint:
            return Response({'message': complaint}, status=400)

        logger.info('Admin %s changed the password of hospital %s', request.user.id, hospital.id)
        return Response({'message': f'Password changed for "{hospital.name}". Their devices are signed out.'})


class HospitalAdminListView(APIView):
    """Admin only — list ALL hospitals including pending and rejected."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        # Same gallery N+1, and this one is unpaginated and includes pending
        # and rejected rows, so N is strictly larger than the public list's.
        hospitals = Hospital.objects.all().prefetch_related('photos').order_by('name')
        return Response(HospitalSerializer(hospitals, many=True).data)


class HospitalApproveView(APIView):
    """
    Admin only — approve or reject a hospital registration.
    PATCH /api/hospitals/<pk>/approve/
    Body: { "action": "approve" | "reject" }
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, pk):
        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Hospital not found.'}, status=404)

        action = request.data.get('action', '').strip().lower()
        if action not in ('approve', 'reject'):
            return Response(
                {'message': 'action must be "approve" or "reject".'},
                status=400,
            )

        if action == 'approve':
            was_active = hospital.status == 'active'
            hospital.status = 'active'
            hospital.save(update_fields=['status'])

            try:
                user = User.objects.get(mobile=hospital.mobile)
                if not user.is_active:
                    user.is_active = True
                    user.save(update_fields=['is_active'])
            except User.DoesNotExist:
                pass

            logger.info(
                'Admin %s approved hospital %s ("%s")',
                request.user.id, hospital.id, hospital.name,
            )
            # Inline and wrapped, like the influencer paid WhatsApp: a failed
            # send must never undo an approval. Only on the first approval, so
            # pressing Approve again doesn't text the hospital twice.
            if not was_active:
                try:
                    from notifications.whatsapp import send_hospital_approved
                    send_hospital_approved(hospital)
                except Exception as exc:
                    logger.warning('Hospital approved WhatsApp failed for %s: %s', hospital.id, exc)
            return Response({
                'message': f'Hospital "{hospital.name}" has been approved and is now active.',
                'hospital': HospitalSerializer(hospital).data,
            })

        # action == 'reject'
        hospital.status = 'rejected'
        hospital.save(update_fields=['status'])

        try:
            user = User.objects.get(mobile=hospital.mobile)
            if user.is_active:
                user.is_active = False
                user.save(update_fields=['is_active'])
            # End its signed-in devices too (ROADMAP 66d). Its tokens already
            # 401 once inactive, but its DeviceToken rows stayed, so a rejected
            # or suspended hospital's tablets kept getting pushes that name
            # patients. revoke_sessions deletes those rows as well.
            revoke_sessions(user)
        except User.DoesNotExist:
            pass

        logger.info(
            'Admin %s rejected hospital %s ("%s")',
            request.user.id, hospital.id, hospital.name,
        )
        return Response({
            'message': f'Hospital "{hospital.name}" has been rejected.',
            'hospital': HospitalSerializer(hospital).data,
        })


class HospitalBookingSummaryView(APIView):
    """
    Admin only — returns booking counts for a hospital.
    GET /api/hospitals/<pk>/booking-summary/
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, pk):
        from bookings.models import Booking

        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)

        qs = Booking.objects.filter(hospital=hospital)
        return Response({
            'total': qs.count(),
            'active': qs.filter(status__in=['CONFIRMED', 'IN_PROGRESS']).count(),
            'waiting': qs.filter(status='CONFIRMED').count(),
            'in_progress': qs.filter(status='IN_PROGRESS').count(),
            'completed': qs.filter(status='COMPLETED').count(),
            'cancelled': qs.filter(status='CANCELLED').count(),
            'doctors': hospital.doctors.count(),
        })


class HospitalForceDeleteView(APIView):
    """
    Admin only — safely deletes a hospital by:
      1. Cancelling all active bookings
      2. Deleting all booking records
      3. Deleting all doctors
      4. Deleting the linked Django User
      5. Deleting the hospital
    DELETE /api/hospitals/<pk>/force-delete/
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, pk):
        from bookings.models import Booking
        from payments.models import financial_rows_for

        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Hospital not found.'}, status=404)

        name = hospital.name

        blocking = financial_rows_for(hospital=hospital)
        if blocking:
            detail = ', '.join(f'{n} {label}' for label, n in blocking.items())
            return Response({
                'message': (
                    f'Refusing to delete: this would destroy {detail}. '
                    'Those rows are the record that money was collected, that '
                    'GST was charged on it, and that payouts were wired — they '
                    'must outlive the provider. Deactivate instead.'
                ),
                'blocking': blocking,
            }, status=409)

        try:
            with transaction.atomic():
                cancelled = Booking.objects.filter(
                    hospital=hospital,
                    status__in=['CONFIRMED', 'IN_PROGRESS'],
                ).update(status='CANCELLED')

                bookings_deleted = Booking.objects.filter(hospital=hospital).delete()[0]

                doctors_deleted = hospital.doctors.count()
                hospital.doctors.all().delete()

                User.objects.filter(mobile=hospital.mobile).delete()

                hospital.delete()

        except Exception as exc:
            logger.exception('Force-delete failed for hospital %s: %s', pk, exc)
            return Response({'message': f'Delete failed: {exc}'}, status=500)

        logger.info(
            'Admin %s force-deleted hospital "%s" (id=%s): '
            '%s bookings cancelled, %s records deleted, %s doctors removed.',
            request.user.id, name, pk, cancelled, bookings_deleted, doctors_deleted,
        )
        return Response({
            'message': (
                f'Hospital "{name}" deleted successfully. '
                f'{cancelled} active booking(s) cancelled. '
                f'{bookings_deleted} booking records removed. '
                f'{doctors_deleted} doctor(s) removed.'
            ),
            'cancelled_bookings': cancelled,
            'deleted_bookings': bookings_deleted,
            'deleted_doctors': doctors_deleted,
        })

class HospitalCapabilityView(APIView):
    """A provider asks to sell one more thing; an admin says yes.

    POST  /api/hospitals/<pk>/capabilities/   { "segment": "SCAN" }
      Provider (or admin) requests a capability. Goes to PENDING, which is NOT
      offering — the provider appears in no new list until it is approved. An
      admin doing this gets ACTIVE immediately, since their approval is the
      thing being waited on.

    PATCH /api/hospitals/<pk>/capabilities/   { "segment": "SCAN",
                                                "action": "approve"|"reject" }
      Admin only. approve -> ACTIVE, reject -> OFF.

    Turning a capability OFF is a POST with action="disable" and is allowed to
    the provider: nobody needs permission to stop offering something. What it
    does NOT do is delete the Scan rows behind it — they stop being listed and
    come back intact if the capability is turned on again, because a provider
    pausing for a month should not lose their price list.
    """
    permission_classes = [IsAuthenticated]

    def _hospital_or_404(self, pk):
        try:
            return Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return None

    def _may_manage(self, request, hospital) -> bool:
        """Admins, or the staff account belonging to THIS hospital."""
        role = getattr(request.user, 'role', None)
        if role == 'admin' or request.user.is_staff:
            return True
        # Hospital staff carry their hospital id in last_name — the same link
        # HospitalLoginView writes. Compared as strings; last_name is CharField.
        return role == 'hospital' and str(request.user.last_name) == str(hospital.id)

    @staticmethod
    def _segment(request):
        seg = str(request.data.get('segment', '') or '').strip().upper()
        return seg if seg in Hospital.SEGMENT_FIELD else None

    def post(self, request, pk):
        hospital = self._hospital_or_404(pk)
        if hospital is None:
            return Response({'message': 'Hospital not found.'}, status=404)
        if not self._may_manage(request, hospital):
            return Response({'message': 'Not allowed.'}, status=403)

        segment = self._segment(request)
        if not segment:
            return Response(
                {'message': f'segment must be one of {list(Hospital.SEGMENT_FIELD)}.'},
                status=400)

        field  = Hospital.SEGMENT_FIELD[segment]
        action = str(request.data.get('action', '') or '').strip().lower()
        is_admin = getattr(request.user, 'role', None) == 'admin' or request.user.is_staff

        if action == 'disable':
            new_state = Hospital.CAP_OFF
        elif is_admin:
            new_state = Hospital.CAP_ACTIVE
        else:
            new_state = Hospital.CAP_PENDING

        setattr(hospital, field, new_state)
        hospital.save(update_fields=[field])
        return Response({
            'segment': segment,
            'state': new_state,
            'segments': hospital.active_segments,
        })

    def patch(self, request, pk):
        if not (getattr(request.user, 'role', None) == 'admin' or request.user.is_staff):
            return Response({'message': 'Not allowed.'}, status=403)

        hospital = self._hospital_or_404(pk)
        if hospital is None:
            return Response({'message': 'Hospital not found.'}, status=404)

        segment = self._segment(request)
        if not segment:
            return Response(
                {'message': f'segment must be one of {list(Hospital.SEGMENT_FIELD)}.'},
                status=400)

        action = str(request.data.get('action', '') or '').strip().lower()
        if action not in ('approve', 'reject'):
            return Response({'message': 'action must be "approve" or "reject".'},
                            status=400)

        field = Hospital.SEGMENT_FIELD[segment]
        setattr(hospital, field,
                Hospital.CAP_ACTIVE if action == 'approve' else Hospital.CAP_OFF)
        hospital.save(update_fields=[field])
        return Response({
            'segment': segment,
            'state': getattr(hospital, field),
            'segments': hospital.active_segments,
        })


class HospitalIncentiveView(APIView):
    """GET /api/hospitals/<pk>/incentive/ — the staff-incentive card (ROADMAP 60).

    Owner hospital or admin. Totals only: it lists no individual booking, and the
    amount shown is the server constant, never anything the caller sent.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from datetime import timedelta
        from decimal import Decimal
        from django.conf import settings
        from django.db.models import Count, Min, Sum
        from payments.fees import STAFF_INCENTIVE
        from payments.incentive_utils import (
            cycle_days, earned_incentives, merge_daily, next_payout, payout_day, unpaid_incentives,
            waiting_rewards)
        from payments.models import StaffIncentive

        try:
            hospital = Hospital.objects.get(pk=pk)
        except Hospital.DoesNotExist:
            return Response({'message': 'Not found.'}, status=404)
        if not _is_owner_or_admin(request.user, hospital):
            return Response({'message': 'You can only view your own hospital.'}, status=403)

        first = timezone.localdate().replace(day=1)
        next_first = (first + timedelta(days=32)).replace(day=1)
        month = earned_incentives().filter(
            hospital=hospital, booking__date__gte=first, booking__date__lt=next_first,
        ).aggregate(n=Count('id'), total=Sum('amount'))
        unpaid = unpaid_incentives().filter(hospital=hospital).aggregate(total=Sum('amount'))
        paid = StaffIncentive.objects.filter(
            hospital=hospital, paid_at__isnull=False).aggregate(total=Sum('amount'))

        def money(v):
            return str((v or Decimal('0')).quantize(Decimal('0.01')))

        # Completed since the last nightly run (ROADMAP 85d): counted in this
        # month and in waiting-to-be-paid at once, not after 20:30. Display
        # only; mark-paid still settles StaffIncentive rows alone.
        waiting = waiting_rewards(hospital.pk)
        w_month = waiting.filter(date__gte=first, date__lt=next_first)
        zero = Decimal('0')

        def w_tally(qs):
            return {r['completed_by_staff_id']: r for r in qs.order_by()
                    .values('completed_by_staff_id').annotate(n=Count('id'), total=Sum('rate'))}
        w_month_by, w_all_by = w_tally(w_month), w_tally(waiting)
        w_m = w_month.aggregate(n=Count('id'), total=Sum('rate'))
        w_all = waiting.aggregate(total=Sum('rate'))['total'] or zero

        # Day by day (last 30 days, by visit date) and payment by payment. Counts
        # and totals only: no booking, patient or token ever leaves this view.
        daily = (earned_incentives()
                 .filter(hospital=hospital, booking__date__gt=timezone.localdate() - timedelta(days=30))
                 .order_by().values('booking__date')
                 .annotate(n=Count('id'), total=Sum('amount')).order_by('-booking__date'))
        payments = (StaffIncentive.objects
                    .filter(hospital=hospital, paid_at__isnull=False)
                    .order_by().values('paid_at', 'utr')
                    .annotate(n=Count('id'), total=Sum('amount')).order_by('-paid_at')[:12])
        next_date, due = next_payout(hospital)
        # A waiting reward is in "Waiting to be paid" above, so it gets its
        # payout date here too (the card only; Payouts' `due` stays ledger-only,
        # because mark-paid can only settle ledgered rows).
        w_oldest = waiting.aggregate(m=Min('date'))['m']
        if w_oldest:
            w_next = payout_day(hospital.incentive_frequency, w_oldest)
            if next_date is None or w_next < next_date:
                next_date = w_next

        # Per person (ROADMAP 69): the main payee (staff_id null) first, then each
        # extra desk staff member. Counts and totals only, like everything here.
        def tally(qs):
            return {r['staff_id']: r for r in qs.order_by().values('staff_id')
                    .annotate(n=Count('id'), total=Sum('amount'))}
        month_by = tally(earned_incentives().filter(
            hospital=hospital, booking__date__gte=first, booking__date__lt=next_first))
        unpaid_by = tally(unpaid_incentives().filter(hospital=hospital))
        people = [{'staff_id': None, 'name': hospital.incentive_name or 'Main desk', 'active': True}]
        # A deleted person (ROADMAP 71) still shows while money is owed to them.
        people += [{'staff_id': s.id, 'name': s.name, 'active': s.active}
                   for s in hospital.desk_staff.all()
                   if not s.deleted_at or s.id in unpaid_by or s.id in month_by or s.id in w_all_by]
        for p in people:
            m, u = month_by.get(p['staff_id']), unpaid_by.get(p['staff_id'])
            wm, wa = w_month_by.get(p['staff_id'], {}), w_all_by.get(p['staff_id'], {})
            p['month_count'] = (m['n'] if m else 0) + wm.get('n', 0)
            p['month_amount'] = money((m['total'] if m else zero) + (wm.get('total') or zero))
            p['unpaid_amount'] = money((u['total'] if u else zero) + (wa.get('total') or zero))

        return Response({
            'people':        people,
            'enabled':       bool(settings.STAFF_INCENTIVE_ENABLED),
            'per_booking':   str(STAFF_INCENTIVE),
            'month_count':   month['n'] + w_m['n'],
            'month_amount':  money((month['total'] or zero) + (w_m['total'] or zero)),
            'unpaid_amount': money((unpaid['total'] or zero) + w_all),
            'paid_total':    money(paid['total']),
            'payee_set':     bool((hospital.incentive_upi or '').strip()),
            # STAFF_NAMED_ONLY (ROADMAP 85b): rewards go to named staff, never the
            # hospital UPI, so the screens ask for staff, not for that UPI.
            'named_only':    bool(settings.STAFF_NAMED_ONLY),
            'payee_name':    hospital.incentive_name,
            'frequency':        hospital.incentive_frequency,
            'frequency_days':   cycle_days(hospital),
            'next_payout_date': str(next_date) if next_date else None,
            'daily': [{'date': str(d), 'count': n, 'amount': money(t)} for d, n, t in merge_daily(
                daily, waiting.filter(date__gt=timezone.localdate() - timedelta(days=30)))],
            'payments': [{'paid_at': p['paid_at'], 'utr': p['utr'], 'count': p['n'],
                          'amount': money(p['total'])} for p in payments],
        })
