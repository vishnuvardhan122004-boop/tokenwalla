import sys

import dj_database_url
from pathlib import Path
from decouple import config, Csv
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent

# ── Core ──────────────────────────────────────────────────────────────────────
SECRET_KEY = config('SECRET_KEY')
# Fail closed: production is secure-by-default. Debug must be explicitly opted
# into via the environment (local dev sets DEBUG=True in backend/.env). If the
# env var is missing in production, we stay in the hardened, non-debug mode.
DEBUG      = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='localhost,127.0.0.1,0.0.0.0',
    cast=Csv()
)

# ── Apps ──────────────────────────────────────────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'cloudinary_storage',
    'cloudinary',
    'users',
    'doctors',
    'hospitals',
    'scans',
    'bookings',
    'payments',
    'shops',
    'influencers',
    'notifications',
]

# ── Middleware ─────────────────────────────────────────────────────────────────
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'tokenwalla.error_alerts.AlertOn5xxMiddleware',   # every 5xx reaches Sentry
]

ROOT_URLCONF     = 'tokenwalla.urls'
AUTH_USER_MODEL  = 'users.User'
WSGI_APPLICATION = 'tokenwalla.wsgi.application'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.debug',
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]

# ── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL = config('DATABASE_URL', default=None)

if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.parse(DATABASE_URL, conn_max_age=600)
    }
else:
    DATABASES = {
        'default': {
            'ENGINE':   'django.db.backends.postgresql',
            'NAME':     config('DB_NAME',     default='tokenwalla_db'),
            'USER':     config('DB_USER',     default='postgres'),
            'PASSWORD': config('DB_PASSWORD', default=''),
            'HOST':     config('DB_HOST',     default='localhost'),
            'PORT':     config('DB_PORT',     default='5432'),
        }
    }

# ── Cache ─────────────────────────────────────────────────────────────────────
# Use Redis when REDIS_URL is actually configured, otherwise fall back to the
# database cache table.
#
# Why it matters: DRF's AnonRateThrottle and UserRateThrottle are global, so
# EVERY api request reads and writes the cache. On DatabaseCache that is extra
# SELECT + UPDATE round trips against tw_cache_table on a polling-heavy read
# path, and a lock hotspot under load (CAPACITY.md §2). The OTP attempt
# counters also rely on atomic incr, which Redis does properly.
#
# Switching on REDIS_URL alone is NOT safe here. It defaulted to
# 'redis://localhost:6379/0' and was read but never used, so that value is
# already sitting in local .env files pointing at a Redis nobody runs — and
# python-decouple would happily hand it over. Every throttled request (which is
# all of them) would then fail against a dead connection, and the site would
# look broken for a reason that isn't in the code. That is the same class of
# trap as the duplicate DEBUG=False documented in CLAUDE.md.
#
# So Redis is an explicit opt-in: set USE_REDIS_CACHE=True on the service that
# actually has a Redis addon attached. A stale REDIS_URL on its own does nothing.
USE_REDIS_CACHE = config('USE_REDIS_CACHE', default=False, cast=bool)
REDIS_URL = config('REDIS_URL', default='')

if USE_REDIS_CACHE and REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND':  'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'TIMEOUT':  300,
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND':  'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'tw_cache_table',
            'TIMEOUT':  300,
            # Django's default is 300. Past it, DatabaseCache culls by cache_key
            # ORDER, not age — and `otp_limit:` / `otp_session:` sort ahead of
            # every `throttle_` key, so ~300 live rows (a burst of distinct
            # clients is enough) delete the OTP cooldown (another SMS goes out)
            # and the issued code (the one just sent no longer verifies) first.
            'OPTIONS':  {'MAX_ENTRIES': 5000},
        }
    }

# ── OTP abuse limits ──────────────────────────────────────────────────────────
# Two different jobs, and they must not be confused:
#
#   per NUMBER (users.auth_views, DB-backed) — the SMS spend control. 10/day.
#   per IP     (below)                       — stops one host enumerating many
#                                              numbers to burn credits.
#
# The per-IP burst was 5/minute, which 429'd real signups: carrier-grade NAT in
# India puts a whole neighbourhood behind one public address, and a promotion
# drives exactly that shape of traffic. The same lesson was already learned once
# for OTP *verify* (see OTPVerifyRateThrottle) — the send bucket was never
# revisited.
#
# Raising the burst on its own would make abuse cheaper (20/min is ~28,800 sends
# a day from one IP), so it comes with a daily ceiling that did not exist before.
# Both are env-overridable so a promotion can be widened without a deploy.
#
# The ceiling was 200/day and that was too low — CGNAT again, the same mistake
# in a slower form. One public IPv4 in India can front hundreds to low thousands
# of subscribers, and a signup costs 1-2 sends, so 200 serves only ~100-200 real
# people before the whole carrier starts getting 429s. Worse, RateCounter's
# window rolls from the FIRST event, so tripping it at 08:00 locks that carrier
# out until 08:00 tomorrow, not until midnight.
#
# What the ceiling actually buys, priced at ~Rs 0.25/SMS through 2Factor:
#
#     200/day    ~Rs 50/day from one abusive IP     serves ~100-200 users
#     2000/day   ~Rs 500/day                        serves ~1000-2000 users
#     burst only ~Rs 7,200/day                      (28,800 sends — the thing
#                                                    this ceiling exists to stop)
#
# 2000 keeps a runaway IP an order of magnitude away from the burst-only cost
# while leaving ~10x headroom over any plausible legitimate CGNAT population.
# The failure modes are not symmetric: an abusive IP costs a few hundred rupees
# and shows up in the 2Factor balance, whereas a false 429 during a paid
# promotion is silent, self-confirming and reads as "nobody wants to sign up".
#
# This is NOT the SMS spend control — the per-number cap above is, and it stays
# at 10/day no matter how high this goes (users.tests_otp_ip_cap pins that).
OTP_IP_RATE                  = config('OTP_IP_RATE', default='20/minute')
OTP_MAX_SENDS_PER_IP_PER_DAY = config('OTP_MAX_SENDS_PER_IP_PER_DAY', default=2000, cast=int)

# Numbers /auth/otp/request/ never texts: the test login given to Google Play's
# reviewers and pre-launch robots (Play Console → App content → App access).
# After every app upload those robots sign in from Google's own data centres and
# tap Get OTP over and over; they can never receive the SMS, so each tap texted a
# real phone for nothing (ROADMAP 75: ten SMS to one family member on 2026-11-16).
# A listed number gets the same "OTP sent." answer and NO code is created, so the
# OTP path can never succeed for it — this is not a back door. It signs in with
# its password. Comma-separated 10-digit numbers; empty (the default) changes nothing.
OTP_NO_SMS_NUMBERS = config('OTP_NO_SMS_NUMBERS', default='', cast=Csv())

# ── Google sign-in ────────────────────────────────────────────────────────────
# The OAuth client IDs a Google ID token may be issued to (its `aud`), comma
# separated: the Web client the website uses, and later the Android and iOS
# clients the app uses. These are public identifiers, not secrets — the browser
# sees the Web one — but a token minted for anyone else's client is refused, so
# this list IS the check. Empty (the default) turns Google sign-in off: the
# endpoints answer 503 and the website hides its button.
GOOGLE_OAUTH_CLIENT_IDS = config('GOOGLE_OAUTH_CLIENT_IDS', default='', cast=Csv())

# ── Anonymous browse rate ─────────────────────────────────────────────────────
# AnonRateThrottle keys on the client IP. Carrier-grade NAT in India puts a
# whole neighbourhood behind one public address, so this bucket is shared by
# strangers — the same lesson already learned twice here, for OTP verify and
# then OTP send.
#
# 60/minute was the last place it was still true. Browsing the doctor list is
# several requests per person, so roughly four or five simultaneous visitors on
# one carrier exhausted it and everyone behind that address got 429s. Under a
# promotion that reads as "nobody is booking" rather than "we are turning them
# away", which is the worst kind of failure: silent and self-confirming.
#
# There is a second edge to this. The counter only became accurate when Redis
# went live — DatabaseCache inherits BaseCache.incr, a read-modify-write, so
# concurrent requests under-counted and the limit leaked. Redis counts
# correctly, which means the cutover quietly *tightened* a limit that had never
# really bitten. Raising it is catching up with that, not loosening anything.
#
# These paths are cheap public reads. Env-overridable so a campaign can widen
# it without a deploy.
ANON_RATE = config('ANON_RATE', default='300/minute')
# UserRateThrottle ALSO counts anonymous requests (it keys them by IP when there
# is no user), so every public request is charged to BOTH buckets and the real
# anonymous ceiling is min(ANON_RATE, USER_RATE). Raising ANON_RATE alone, as
# the line above suggests, does nothing past 300: widen both together.
USER_RATE = config('USER_RATE', default='300/minute')

# ── The Appointment Pass (₹40, 2 visits, 30 days) ────────────────────────────
# A promotion that costs real revenue on every redeemed pass, so it needs an
# off switch that isn't a deploy. Set PASS_ENABLED=False on Railway to stop
# selling and stop redeeming immediately; passes already sold keep their data
# and simply can't be spent until it is switched back on.
#
# The default is False because this is a kill switch, and a kill switch must
# fail SAFE. It defaulted to True, which meant a cleared variable or a freshly
# created environment would start selling passes — ~₹11.84 of revenue per
# fully-redeemed pass — with nobody having chosen to. That is the same argument
# APP_MIN_VERSION already makes for itself further down this file: an action
# with a real cost has to be switched on deliberately.
#
# Production is unaffected: ROADMAP item 14 records Vishnu setting this in the
# Railway dashboard twice (2026-09-06 and again 2026-09-07), so the variable
# holds an explicit value and the default is never consulted. The warning below
# exists because that is an assumption about a thing a session cannot read —
# if it is ever wrong, the log says so on the next boot instead of the pass
# quietly going off sale.
PASS_ENABLED = config('PASS_ENABLED', default=False, cast=bool)
# Only worth saying where it would be a surprise: on Railway. Locally the
# variable is routinely absent, and under `manage.py test` every pass test sets
# the flag itself with override_settings — a warning in either place would just
# be noise in the one log the thread-leak check needs to stay readable.
if not DEBUG and 'test' not in sys.argv and config('PASS_ENABLED', default=None) is None:
    print('WARNING: PASS_ENABLED is not set — the Appointment Pass is OFF. '
          'Set it explicitly on Railway to sell or redeem passes.')

# ── Stationery-shop discount (ROADMAP 72) ───────────────────────────────────
# Off = approved shops still book, at the normal price. On = ₹5.00 off the
# total (from TokenWalla's platform fee only). Default False: it moves real
# money, so it is switched on deliberately (Vishnu's call).
SHOP_DISCOUNT_ENABLED = config('SHOP_DISCOUNT_ENABLED', default=False, cast=bool)

# ── Influencer promo codes (ROADMAP 81) ──────────────────────────────────────
# Off = a promo code is refused at checkout ("not available right now") and
# every price is unchanged. On = a patient's FIRST booking with an approved
# influencer's code is ₹5.00 cheaper (from TokenWalla's platform fee only) and
# the influencer earns ₹5 once that visit is COMPLETED. Default False: it moves
# real money, so it is switched on deliberately (Vishnu's call, on Railway).
INFLUENCER_CODES_ENABLED = config('INFLUENCER_CODES_ENABLED', default=False, cast=bool)
# How many bookings ONE patient may make with ONE influencer's code (Vishnu
# 2026-11-24: 5, any time, other approved codes 5 each). The influencer earns
# INFLUENCER_COMMISSION for each of those visits that is completed. 1 = the
# old rule: a patient's first booking only, one commission per patient.
INFLUENCER_CODE_USES = max(1, config('INFLUENCER_CODE_USES', default=5, cast=int))

# ── Staff incentive (ROADMAP 60) ─────────────────────────────────────────────
# Off means no new incentive is earned: bookings completed while it is off are
# recorded at ₹0 (run_daily_payouts), so turning it on later never back-pays
# them. Default False for the same reason PASS_ENABLED is: it moves real money,
# so it is switched on deliberately.
STAFF_INCENTIVE_ENABLED = config('STAFF_INCENTIVE_ENABLED', default=False, cast=bool)

# ── Staff incentive: named people only (ROADMAP 85b) ──────────────────────────
# On = the desk picker has no "main desk": a reward with no named staff member is
# HELD (no ledger row) until the hospital names who handled it, for up to
# STAFF_NAME_WINDOW_DAYS; after that it is dropped at ₹0. Off = as before: an
# unnamed booking pays the hospital's own incentive UPI. Default off because on
# stops the ₹7 to every hospital that has added no staff.
STAFF_NAMED_ONLY = config('STAFF_NAMED_ONLY', default=False, cast=bool)

# ── Self check-in at reception (ROADMAP 59) ──────────────────────────────────
# off      = nobody has it; Profile shows no switch (the default).
# optional = each hospital turns it on or off in Profile (Hospital.self_checkin_enabled).
# on       = every hospital has it, always; no switch.
# Anything else reads as off. No money moves: a self check-in is a ₹0 token.
SELF_CHECKIN = config('SELF_CHECKIN', default='off').strip().lower()
if SELF_CHECKIN not in ('off', 'optional', 'on'):
    SELF_CHECKIN = 'off'

# ── Front-desk walk-in button (ROADMAP 50) ────────────────────────────────────
# On = the website's hospital queue shows "Add walk-in" again (removed
# 2026-10-26). Off = hidden. It only hides the button: POST /api/bookings/walk-in/
# keeps working for installed apps that still show theirs. No money moves.
WALK_IN_ENABLED = config('WALK_IN_ENABLED', default=False, cast=bool)

# ── Paid live queue (ROADMAP 104, slice 2) ───────────────────────────────────
# Off (default) = no ₹11 is sold and every ₹0 token (self check-in, desk walk-in)
# keeps the free live view, as before. On = a new ₹0 token has no live view until
# the patient pays ₹11 (payments.fees.LIVE_QUEUE_PRICE), and "you're next" on
# WhatsApp skips a locked token. Online bookings and Pass visits stay free. Real
# money moves when this is on, so it is switched on deliberately.
LIVE_QUEUE_PAID = config('LIVE_QUEUE_PAID', default=False, cast=bool)

# ── How many proxies sit in front of us ───────────────────────────────────────
# This one line decides whether EVERY per-IP limit in the product actually
# works. It was never set, and DRF's default is None — which sends
# BaseThrottle.get_ident down its last branch:
#
#     return ''.join(xff.split()) if xff else remote_addr
#
# i.e. the throttle key becomes the whole X-Forwarded-For header, which the
# CLIENT controls. Railway's proxy appends the real address, but an
# attacker-chosen prefix survives in the value, so `X-Forwarded-For: 10.0.0.1`
# then `10.0.0.2` … yields a brand-new bucket on every request. That silently
# defeated:
#
#   * AnonRateThrottle (300/min) on every public endpoint
#   * OTPRateThrottle (the 20/min SMS-send burst)
#   * AdminSetupRateThrottle — the 10/hour anti-brute-force on ADMIN_SETUP_KEY
#   * users.auth_views._reserve_otp_send_for_ip, the 2000/day paid-SMS spend
#     ceiling, which deliberately reuses get_ident to "count the same client
#     the throttle does". Moving that counter into the database fixed its
#     ATOMICITY; the key itself was still forgeable.
#
# The per-NUMBER caps were never affected — they key on the mobile, so flooding
# one number is still capped at 10/day, and the login and OTP attempt caps
# still hold. The exposure was breadth: one host walking many numbers, unmetered.
#
# get_ident takes `addrs[-min(NUM_PROXIES, len(addrs))]`, i.e. it counts hops
# from the RIGHT. Railway's chain is 2 long and Railway REPLACES a
# client-supplied X-Forwarded-For rather than appending to it, so `addrs[-2]`
# is the caller's real address and is not forgeable.
#
# Env-overridable, and the value MATTERS in both directions:
#   too HIGH  → reads further left into attacker-supplied entries, re-opening this.
#   0         → returns REMOTE_ADDR, which behind a proxy is the PROXY's own
#               address, so every user on the platform shares one bucket and
#               everyone gets 429s. Never set this to 0 on Railway.
# 2 is correct for the current Railway deployment, and is what is set in prod.
# This line said 1 until 2026-10-02. It was written before the topology was ever
# measured, and 1 is the value ROADMAP item 16 recorded as BROKEN on 2026-09-09:
# three reloads from one caller returned three different idents in Railway's
# rotating edge ASN, keying every per-IP control to the wrong value. A later
# session read this stale comment, saw prod serving 2, and filed a live
# vulnerability that did not exist — so the comment itself was the bug.
#
# Do not change this from a code comment or from the echoed number. Settle it
# with the probe (`_proxy_probe`, tokenwalla/urls.py:41), which is public:
#   GET /health/ three times  → `resolved_ident` identical, and your own address
#   GET /health/ with `X-Forwarded-For: 1.2.3.4` → `resolved_ident` unchanged
# Both hold as of 2026-10-02. Re-run them if Railway changes its edge topology,
# or if a CDN or WAF is ever put in front.
#
# The DEFAULT is 2, matching prod — raised from 1 on 2026-10-10 at Vishnu's
# instruction (first asked for in web #111). It only applies when the env var is
# absent, and the point is the one case where that happens by accident: if the
# Railway variable is ever deleted, the service keeps resolving the real caller
# instead of silently falling back to the value item 16 recorded as broken.
#
# It changes nothing locally. With no proxy there is no X-Forwarded-For, and
# get_ident returns REMOTE_ADDR when xff is None whatever this is set to.
# tests_security.ThrottleIdentSpoofTests pins 2; if that test fails, re-run the
# probe above, never just edit the number.
NUM_PROXIES = config('NUM_PROXIES', default=2, cast=int)

# ── REST Framework ────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    # See the NUM_PROXIES block above — without this every per-IP limit here is
    # bypassable with a header.
    'NUM_PROXIES': NUM_PROXIES,
    'DEFAULT_AUTHENTICATION_CLASSES': [
        # JWTAuthentication + a check on User.status, so blocking someone takes
        # effect on the tokens they already hold. See tokenwalla/permissions.py.
        'tokenwalla.permissions.StatusAwareJWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_PAGINATION_CLASS':  'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 50,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': ANON_RATE,
        'user': USER_RATE,
        'otp':  OTP_IP_RATE,   # per-IP burst on OTP sends; see the block above
        'otp_verify': '30/minute',  # verifying / checking (cheap, several per flow)
        'admin_setup': '10/hour',   # /auth/create-admin/ — anti brute-force on the setup key
        'google_auth': '30/minute', # /auth/google/ and /auth/google/link/ (verify a Google ID token)
        'tv_screen': '30/minute',   # /hospitals/tv/<key>/ — a TV polls every 15 s; one hospital's wifi shares an IP
        'queue_live': '60/minute',  # /bookings/live/<key>/ — Share my queue's public page polls every 15 s
    },
}

# ── JWT ───────────────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME':    timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME':   timedelta(days=14),
    'ROTATE_REFRESH_TOKENS':    True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN':        True,
    'ALGORITHM':                'HS256',
    'SIGNING_KEY':              SECRET_KEY,
    'AUTH_HEADER_TYPES':        ('Bearer',),
}

# ── CORS ──────────────────────────────────────────────────────────────────────
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS   = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:3000,http://127.0.0.1:3000',
    cast=Csv()
)
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization', 'content-type',
    'dnt', 'origin', 'user-agent', 'x-csrftoken', 'x-requested-with',
]

# ── Static files ──────────────────────────────────────────────────────────────
STATIC_URL  = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# ── Cloudinary / Storage ──────────────────────────────────────────────────────
# Reads from .env — empty string means Cloudinary is NOT configured.
CLOUDINARY_CLOUD_NAME = config('CLOUDINARY_CLOUD_NAME', default='')
CLOUDINARY_API_KEY    = config('CLOUDINARY_API_KEY',    default='')
CLOUDINARY_API_SECRET = config('CLOUDINARY_API_SECRET', default='')

_cloudinary_configured = bool(
    CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET
)

if _cloudinary_configured:
    import cloudinary
    cloudinary.config(
        cloud_name = CLOUDINARY_CLOUD_NAME,
        api_key    = CLOUDINARY_API_KEY,
        api_secret = CLOUDINARY_API_SECRET,
        secure     = True,
    )
    CLOUDINARY_STORAGE = {
        'CLOUD_NAME': CLOUDINARY_CLOUD_NAME,
        'API_KEY':    CLOUDINARY_API_KEY,
        'API_SECRET': CLOUDINARY_API_SECRET,
    }

# Only production (DEBUG=False, i.e. Railway) ever writes to the real
# Cloudinary account. A developer's `.env` commonly carries the same
# production credentials (there's no separate sandbox account), so
# `manage.py runserver` with DEBUG=True would otherwise make every local
# file upload — hospital gallery photo, doctor photo, scan report — a live
# write into the production media store. The test suite already has this
# exact same protection further below (`'test' in sys.argv`); this extends
# it to the dev server too, the same way `not DEBUG` already gates
# SECURE_SSL_REDIRECT and friends just above.
_use_cloudinary = _cloudinary_configured and not DEBUG

if _use_cloudinary:
    STORAGES = {
        'default': {
            'BACKEND': 'cloudinary_storage.storage.MediaCloudinaryStorage',
        },
        'staticfiles': {
            'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
        },
    }
else:
    # Dev fallback — images stored locally in backend/media/.
    #
    # `base_url` is set to an ABSOLUTE address on purpose, while MEDIA_URL
    # below stays the plain '/media/' — the two are read by different code
    # for different reasons and must not be collapsed into one.
    # `urls.py`'s `static(settings.MEDIA_URL, ...)` is what actually serves
    # these files in dev, and Django's `static()` helper is a deliberate
    # no-op whenever its prefix is a full URL (it assumes something else,
    # like a CDN, serves it then) — so MEDIA_URL has to stay relative for
    # this server to serve /media/* at all. But FieldFile.url (what every
    # serializer hands the frontend) resolves against THIS storage's
    # base_url, defaulting to MEDIA_URL if unset — and a relative
    # "/media/…" is only correct when the API and the website share an
    # origin. Locally they don't (API on :8000, website on :3000), so a
    # relative URL becomes "http://localhost:3000/media/…" the moment a
    # browser resolves it against the WEBSITE's origin, which 404s. Override
    # with BACKEND_URL if the API ever runs somewhere other than
    # localhost:8000 locally.
    STORAGES = {
        'default': {
            'BACKEND': 'django.core.files.storage.FileSystemStorage',
            'OPTIONS': {
                'base_url': config('BACKEND_URL', default='http://localhost:8000') + '/media/',
            },
        },
        'staticfiles': {
            'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
        },
    }

MEDIA_URL  = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ── Razorpay Payment Gateway (patient checkout) ───────────────────────────────
# The accept-payment flow. Doctor payouts are MANUAL (see payments.payout_utils
# / payments.views.MarkPayoutPaidView) — no payout API keys needed here.
RAZORPAY_KEY_ID     = config('RAZORPAY_KEY_ID',     default='')
RAZORPAY_KEY_SECRET = config('RAZORPAY_KEY_SECRET', default='')
# Signs Razorpay's webhook calls (ROADMAP 76e). Blank = the webhook answers 503 and does nothing.
RAZORPAY_WEBHOOK_SECRET = config('RAZORPAY_WEBHOOK_SECRET', default='')

# ── TokenWalla GST identity (for patient receipts) ────────────────────────────
TOKENWALLA_GSTIN = config('TOKENWALLA_GSTIN', default='')
TWOFACTOR_API_KEY   = config('TWOFACTOR_API_KEY',   default='')
WHATSAPP_ACCESS_TOKEN            = config('WHATSAPP_ACCESS_TOKEN', default='')
WHATSAPP_PHONE_NUMBER_ID         = config('WHATSAPP_PHONE_NUMBER_ID', default='')
WHATSAPP_BUSINESS_ACCOUNT_ID     = config('WHATSAPP_BUSINESS_ACCOUNT_ID', default='')
WHATSAPP_API_VERSION             = config('WHATSAPP_API_VERSION', default='v21.0')
WHATSAPP_TEMPLATE_BOOKING_CONFIRM = config('WHATSAPP_TEMPLATE_BOOKING_CONFIRM', default='booking_confirmation')
WHATSAPP_TEMPLATE_REMINDER       = config('WHATSAPP_TEMPLATE_REMINDER', default='appointment_reminder')
WHATSAPP_TEMPLATE_DOCTOR_UNAVAILABLE = config('WHATSAPP_TEMPLATE_DOCTOR_UNAVAILABLE', default='doctor_unavailable')
WHATSAPP_TEMPLATE_HOSPITAL_NEW_BOOKING = config('WHATSAPP_TEMPLATE_HOSPITAL_NEW_BOOKING', default='hospital_new_booking')
WHATSAPP_TEMPLATE_DOCTOR_PAYOUT  = config('WHATSAPP_TEMPLATE_DOCTOR_PAYOUT', default='doctor_payout')
WHATSAPP_TEMPLATE_BOOKING_CANCELLED = config('WHATSAPP_TEMPLATE_BOOKING_CANCELLED', default='booking_cancelled')
WHATSAPP_TEMPLATE_NO_SHOW        = config('WHATSAPP_TEMPLATE_NO_SHOW', default='booking_no_show')
# Added 2026-08-16 to pair WhatsApp with the three push-only events; all three
# were APPROVED in Meta on 2026-08-18, so these are live senders now. An unknown
# name would still only log a warning and return — inert, never broken. See
# notifications/WHATSAPP_TEMPLATES.md sections 8-10.
WHATSAPP_TEMPLATE_QUEUE_ADVANCE  = config('WHATSAPP_TEMPLATE_QUEUE_ADVANCE', default='queue_advance')
WHATSAPP_TEMPLATE_ON_HOLD        = config('WHATSAPP_TEMPLATE_ON_HOLD', default='booking_on_hold')
WHATSAPP_TEMPLATE_HOSPITAL_CANCELLED = config('WHATSAPP_TEMPLATE_HOSPITAL_CANCELLED', default='hospital_cancellation')
# Scan report ready (item 8 slice 10). APPROVED 2026-08-29 (Active in WhatsApp
# Manager, ROADMAP 9a) — a live sender, so a `failed` WhatsAppLog row for it is
# a real failure, not the expected unapproved state.
WHATSAPP_TEMPLATE_SCAN_REPORT    = config('WHATSAPP_TEMPLATE_SCAN_REPORT', default='scan_report_ready')

# Centre-shaped templates. A scanning or blood centre sells a Scan, not a
# consultation, so three of the doctor-shaped bodies read wrong for one — see
# notifications/WHATSAPP_TEMPLATES.md sections 12-14. Params are deliberately
# identical to their doctor counterparts where one exists, so the sender picks
# a NAME and nothing else changes.
# Status (ROADMAP items 9 and 37 are the source of truth, not this comment):
# all four are Active in WhatsApp Manager. centre_payout, centre_new_booking
# and appointment_prep were seen Active 2026-10-10, centre_cancellation (§18)
# 2026-10-16. So these are live senders: a `failed` WhatsAppLog row for one is
# a real failure, not the expected unapproved state.
WHATSAPP_TEMPLATE_CENTRE_NEW_BOOKING = config('WHATSAPP_TEMPLATE_CENTRE_NEW_BOOKING', default='centre_new_booking')
WHATSAPP_TEMPLATE_CENTRE_PAYOUT  = config('WHATSAPP_TEMPLATE_CENTRE_PAYOUT', default='centre_payout')
# "You've been paid" to a hospital's staff-incentive payee (WHATSAPP_TEMPLATES.md §18).
# NOT approved by Meta until Vishnu submits it: until then a send logs a `failed`
# WhatsAppLog row and the payment itself is unaffected.
WHATSAPP_TEMPLATE_STAFF_INCENTIVE = config('WHATSAPP_TEMPLATE_STAFF_INCENTIVE', default='staff_incentive_paid')
# Monday summary of last week's staff incentive (ROADMAP 71b). BLANK = send
# nothing: the template is not approved by Meta until Vishnu submits it
# (notifications/WHATSAPP_TEMPLATES.md §22) and sets this to its name.
WHATSAPP_TEMPLATE_STAFF_WEEKLY = config('WHATSAPP_TEMPLATE_STAFF_WEEKLY', default='')
# "You've been paid" to an influencer when admin marks their commission paid
# (WHATSAPP_TEMPLATES.md §24). Sends from day one: until Meta approves it a send
# logs a `failed` WhatsAppLog row and the payment itself is unaffected.
WHATSAPP_TEMPLATE_INFLUENCER_PAYOUT = config('WHATSAPP_TEMPLATE_INFLUENCER_PAYOUT', default='influencer_payout_paid')
# Tells a patient their payment was refunded when no screen will (webhook or
# admin Book refunded it). BLANK = push only: the template is not approved by
# Meta until Vishnu submits it (notifications/WHATSAPP_TEMPLATES.md §23).
WHATSAPP_TEMPLATE_PAYMENT_REFUND = config('WHATSAPP_TEMPLATE_PAYMENT_REFUND', default='')
# "You're live" to a hospital when admin approves its sign-up (ROADMAP 94).
# BLANK = send nothing: the template is not approved by Meta until Vishnu
# submits it (notifications/WHATSAPP_TEMPLATES.md §25) and sets this to its name.
WHATSAPP_TEMPLATE_HOSPITAL_APPROVED = config('WHATSAPP_TEMPLATE_HOSPITAL_APPROVED', default='')
WHATSAPP_TEMPLATE_APPOINTMENT_PREP = config('WHATSAPP_TEMPLATE_APPOINTMENT_PREP', default='appointment_prep')
WHATSAPP_TEMPLATE_CENTRE_CANCELLED = config('WHATSAPP_TEMPLATE_CENTRE_CANCELLED', default='centre_cancellation')
# The 3-days-before Appointment Pass nudge — WHATSAPP_TEMPLATES.md section 15.
# APPROVED 2026-09-09, so it is live: a `failed` row is a real failure, and
# ROADMAP 14c stays red until the first `sent` one.
WHATSAPP_TEMPLATE_PASS_EXPIRING  = config('WHATSAPP_TEMPLATE_PASS_EXPIRING', default='pass_expiring')
# Doctor Running Late broadcast — WHATSAPP_TEMPLATES.md section 16. APPROVED
# and delivering (confirmed on a real phone 2026-09-09).
WHATSAPP_TEMPLATE_DOCTOR_DELAY   = config('WHATSAPP_TEMPLATE_DOCTOR_DELAY', default='doctor_running_late')
# Doctor's own WhatsApp ping when a patient books them (Doctor.whatsapp_number).
# Defaults to the APPROVED `hospital_new_booking` body on purpose — the seven
# params mean the same thing to a doctor as to the hospital team, so this ships
# delivering instead of waiting in Meta's review queue. Point it at a
# doctor-worded template (WHATSAPP_TEMPLATES.md §17) once one is approved; the
# params are identical, so that is this one line and nothing else.
WHATSAPP_TEMPLATE_DOCTOR_NEW_BOOKING = config(
    'WHATSAPP_TEMPLATE_DOCTOR_NEW_BOOKING', default='hospital_new_booking')
# Booking confirmation with a "Book again" URL button (WHATSAPP_TEMPLATES.md
# §19) and its priority-booking twin (§20). BLANK until Meta approves each:
# blank keeps sending the approved, button-less booking_confirmation, and a
# name set before approval fails every confirmation. Set once Active.
WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK = config('WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK', default='')
WHATSAPP_TEMPLATE_PRIORITY_CONFIRM = config('WHATSAPP_TEMPLATE_PRIORITY_CONFIRM', default='')
# The same confirmation with the token's QR as an image header (§26). BLANK
# until Meta approves it, like the two above; while it is set, a failed send
# (upload or template) falls back to the message the two above would send.
WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR = config('WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR', default='')
WHATSAPP_TEMPLATE_LANG           = config('WHATSAPP_TEMPLATE_LANG', default='en')
ADMIN_SETUP_KEY = config('ADMIN_SETUP_KEY', default='')

# ── Mobile app version gate ───────────────────────────────────────────────────
# Read by GET /api/app-version/ and used by the app to decide whether to nag or
# block on launch. Set on Railway; changing a variable there redeploys the
# service, and every installed app picks the new values up on its next launch —
# no store release needed to start or stop prompting.
#
#   APP_MIN_VERSION    below this, the app blocks (its API calls no longer match
#                      this backend). Leave EMPTY to never block — that is the
#                      default on purpose, so a typo can't brick every install.
#   APP_LATEST_VERSION below this, the app shows a dismissible "update available".
#
# Both are dotted numeric strings ('1.2.0'). An empty value disables that tier.
APP_MIN_VERSION    = config('APP_MIN_VERSION',    default='')
APP_LATEST_VERSION = config('APP_LATEST_VERSION', default='')
APP_STORE_URL      = config(
    'APP_STORE_URL',
    default='https://play.google.com/store/apps/details?id=com.vishnu2004.Tokenwalla',
)
APP_UPDATE_MESSAGE = config('APP_UPDATE_MESSAGE', default='')

# ── Deployed commit ───────────────────────────────────────────────────────────
# Railway injects RAILWAY_GIT_COMMIT_SHA into the container it builds. Surfaced
# on /health/ so "did the deploy land?" is a fact rather than an inference.
#
# Both previous deploys could only be confirmed because they happened to add an
# endpoint to probe (`/api/app-version/` was the tripwire for the 2026-08-16
# one). The 2026-08-16 session-2 deploy added no HTTP surface at all — a
# management command, docs and a frontend tweak — so there was nothing to check
# and "the service is up" had to stand in for "the new code is live". Those are
# different claims, and the gap cost a session once already (item 0, where a
# paid bill did not re-trigger a deploy and nobody could tell).
#
# Short SHA only. The repo is public, so this discloses nothing that a `git log`
# does not, and /health/ is public.
GIT_COMMIT = config('RAILWAY_GIT_COMMIT_SHA', default='')[:8]

# ── Logging ───────────────────────────────────────────────────────────────────
LOGGING = {
    'version':                  1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style':  '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style':  '{',
        },
    },
    'handlers': {
        'console': {
            'class':     'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level':    'WARNING',
    },
    'loggers': {
        'django': {
            'handlers':  ['console'],
            'level':     config('DJANGO_LOG_LEVEL', default='WARNING'),
            'propagate': False,
        },
        'tokenwalla': {
            'handlers':  ['console'],
            'level':     'DEBUG',
            'propagate': False,
        },
    },
}

# ── Localisation ──────────────────────────────────────────────────────────────
LANGUAGE_CODE      = 'en-us'
TIME_ZONE          = 'Asia/Kolkata'
USE_I18N           = True
USE_TZ             = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── Password Validation ────────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME':    'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 6},
    },
    # These bind only where validate_password() is called — DRF serializers do
    # not run them for you — so every endpoint that takes a NEW password from a
    # client goes through tokenwalla.utils.check_password_strength.
    # Existing passwords keep working; this applies from the next change on.
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
        # Patients sign up with their phone number as the username, so without
        # this the phone itself passes as a password. `last_name` is left out on
        # purpose — in this schema it holds a hospital id, not a name.
        'OPTIONS': {'user_attributes': ('username', 'first_name', 'email')},
    },
]

# ── Security headers ──────────────────────────────────────────────────────────
SECURE_BROWSER_XSS_FILTER  = True
X_FRAME_OPTIONS             = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True

if not DEBUG:
    SECURE_SSL_REDIRECT            = True
    SESSION_COOKIE_SECURE          = True
    CSRF_COOKIE_SECURE             = True
    SECURE_HSTS_SECONDS            = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD            = True
    SECURE_PROXY_SSL_HEADER        = ('HTTP_X_FORWARDED_PROTO', 'https')

# The test client speaks plain HTTP, so SECURE_SSL_REDIRECT turns every request
# into a 301 and the whole suite fails on status codes. Whether the suite runs
# is then decided by whatever DEBUG happens to be in the local .env, which is
# not something a test result should depend on.
if 'test' in sys.argv:
    SECURE_SSL_REDIRECT = False
    # Never let the suite talk to a real Redis (or a real cache table): the
    # throttle and OTP tests assume an isolated cache they can clear between
    # cases, and a developer with REDIS_URL set locally would otherwise get
    # cross-test bleed that looks like flakiness.
    CACHES = {
        'default': {
            'BACKEND':  'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'tokenwalla-tests',
        }
    }
    # Never let the suite upload to the real Cloudinary account. With the
    # Cloudinary backend configured, ANY test that saves a FileField/ImageField
    # makes a live outbound upload — it writes real files into the production
    # media store, it fails without network, and it fails again on Cloudinary's
    # own content validation (a fake PDF fixture is rejected as "Invalid PDF").
    # Found on 2026-08-18 building scan reports, the first feature to upload a
    # file from a test. Same reasoning as the cache override directly above:
    # a test result must not depend on an external service.
    STORAGES = {
        'default':     {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }
    import tempfile
    MEDIA_ROOT = tempfile.mkdtemp(prefix='tokenwalla-test-media-')

# ── Error tracking (Sentry) ───────────────────────────────────────────────────
# Off unless SENTRY_DSN is set (Railway only), and never under the test suite —
# same rule as the cache and storage overrides above: a test run must not talk
# to an external service.
#
# The options below are a privacy decision, not tuning. This API carries patient
# names, mobile numbers, OTPs and payment ids, and none of that may leave for a
# third party. So: no request bodies (OTPs, mobiles), no cookies / IPs / user
# info, and no local variables in stack frames (a frame inside /verify/ holds
# the booking and payment objects). An event still carries the exception type,
# message and traceback, which is what it takes to find the bug. Errors only —
# performance tracing is off. tests_sentry.py pins these values.
SENTRY_DSN = config('SENTRY_DSN', default='')
SENTRY_OPTIONS = {
    'send_default_pii':        False,
    'max_request_body_size':   'never',
    'include_local_variables': False,
    'traces_sample_rate':      0.0,
}
if SENTRY_DSN and 'test' not in sys.argv:
    import sentry_sdk
    sentry_sdk.init(dsn=SENTRY_DSN, **SENTRY_OPTIONS)
