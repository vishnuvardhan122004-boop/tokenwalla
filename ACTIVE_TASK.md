# ACTIVE TASK SPECIFICATION

**Status**: READY — not started
**Date**: 2026-11-07
**ROADMAP**: item 62
**Source**: security review of the auth layer, 2026-11-07 (session `claude/vibrant-keller-xiv73a`)
**Owner**: the next build session

Read `CLAUDE.md` first. This product is live, and every rule there applies: feature branch, no push to `main`/`develop`,
no Railway or Vercel action, no production database, `/ship` before the PR.

---

## 0. Scope, and what this is NOT

Three code fixes, all inside the login and admin layer (`backend/users/`, `backend/hospitals/views.py`). **One branch, one PR,
three commits** (one per fix), so any one can be reverted alone.

- **No migration.** No model changes.
- **No `/api/payment/*` or `/api/bookings/*` change.** Response shapes stay the same. Only *when* a code is refused changes.
- **No JS change.** The website already handles every status code used below.
- **No change to the mobile app repo.** The app logs in through the same endpoints and sends the same fields.

**The review was NOT finished.** It covered settings, URL routing, `tokenwalla/permissions.py`, `users/auth_views.py`,
`users/sessions.py` and `users/serializers.py`, plus hospital login in `hospitals/views.py`. Payments, refunds, bookings,
doctors, hospitals (beyond login), scans, notifications and the React frontend were **not reviewed**. Do not describe this PR
as "the security audit" or "all issues fixed". It fixes the five things found in the part that was read.

Branch: `fix/auth-otp-cap-admin-setup`, cut from `origin/main`. Then bring this file and ROADMAP item 62 across from
`origin/claude/vibrant-keller-xiv73a`, so the PR carries its own spec:
`git checkout origin/claude/vibrant-keller-xiv73a -- ACTIVE_TASK.md ROADMAP.md`. Do this before `main` moves on. If `main`
has changed `ROADMAP.md` since, copy item 62 and its Now line across by hand instead.

---

## Fix 1 🔴 HIGH — the login endpoints let anyone guess an OTP without limit

**Reproduced 2026-11-07 on `main` `41fd151`:** 30 wrong numeric codes posted to `/api/auth/login/` left the pending code live,
and the correct code then returned 200 with tokens.

### The bug

`LoginView` (`backend/users/auth_views.py`, around line 463) and `HospitalLoginView` (`backend/hospitals/views.py`, around
line 309) both check the submitted `password` field as an OTP too:

```python
unlocked    = login_password_allowed(mobile)
password_ok = unlocked and user.check_password(password)
otp_ok      = verify_otp(mobile, password, register_failure=False)   # hospital: _verify_otp(...)
```

`register_failure=False` means a wrong code there **never counts toward the 5-attempt cap (`OTP_MAX_ATTEMPTS`)**. The
password lockout (`login_password_allowed`) only applies to `password_ok`, so OTP guessing carries on after it.

The only brake left is DRF's anon throttle (300/min per IP). Attack:
1. `POST /api/auth/otp/request/` for the victim's number. Allowed 10 times a day per number, 60s apart.
2. Send `/api/auth/login/` with `password=000000, 000001, …`. That's about 1,500 guesses per IP during the code's 5-minute life.
3. That's about 15,000 guesses a day per IP against 900,000 codes. Many IPs make account takeover realistic, and a hospital
   login exposes other people's patient records.

The code's reason for passing `False` was "a wrong password must not let anyone burn a victim's OTP". That doesn't hold:
`POST /api/auth/otp/verify/` already burns a victim's code after 5 wrong guesses, by design. Counting login guesses adds no
new way to deny service. It only closes the oracle.

### The change

In **both** login views, check the OTP only when the password check failed, and count the failure:

```python
# users/auth_views.py  LoginView.post
unlocked    = login_password_allowed(mobile)
password_ok = unlocked and user.check_password(password)
# A wrong code here counts toward OTP_MAX_ATTEMPTS, exactly as on /otp/verify/.
# Skipped when the password matched, so a correct numeric password never spends
# an attempt on a code that happens to be pending.
otp_ok      = (not password_ok) and verify_otp(mobile, password)
```

```python
# hospitals/views.py  HospitalLoginView.post
otp_ok = (not password_ok) and _verify_otp(mobile, password)
```

…and in `hospitals/views.py` `_verify_otp`, drop `register_failure=False` (call `_shared_verify_otp(mobile, otp_entered)`).

Why this is enough, with no new counter: `verify_otp` already returns `False` *before* counting when the value isn't
`\d{4,8}` or no code is pending. So non-numeric passwords (nearly all real ones) never touch the OTP cap. Only a numeric
guess made while a code is live is counted. That's the attack, and it gets cut off at 5.

Leave the `register_failure` parameter on `verify_otp` (default `True`), so no other caller's signature changes.
**Rewrite the comments that state the old reasoning.** They become wrong otherwise, and they're exactly what would tempt a
later session to put `False` back:
- `verify_otp` docstring, the paragraph starting "`register_failure` controls…" (around lines 338-342): say login views
  now count too, and why (the verify endpoint already allows burning, and not counting made login an unlimited oracle).
- The two comment lines above `otp_ok` in `LoginView` (around 465-466).
- The three comment lines inside `hospitals/views.py` `_verify_otp` (around 71-73).
- The `HospitalLoginView` comment "The OTP branch still runs when locked…" stays true. Leave it.

### Tests: new file `backend/users/tests_login_otp_cap.py`

Use `@override_settings(TWOFACTOR_API_KEY='')` (dev mode: the code is compared from cache, no network). Raise the throttles so
the cap is what gets tested, not the rate limit: reuse `REST_FRAMEWORK_TEST` and `LOCMEM_CACHE` from
`tokenwalla/tests_security.py` (import them) and `cache.clear()` in `setUp`. Seed a pending code with
`cache.set(f'otp_session:{mobile}', '654321', timeout=300)`, the way `tests_security.py` does. Mobiles `93440000xx`.

1. **Patient: 5 wrong numeric codes through `/api/auth/login/` burn the code.** After `OTP_MAX_ATTEMPTS` posts of
   `'000000'`, `cache.get('otp_session:…')` is `None`, and posting the correct `'654321'` returns 401.
   **This must fail on the old code.** Run it before the fix and confirm it's red.
2. **Hospital: the same through `/api/hospitals/login/`** (an active `Hospital` with a `make_password` password, like
   `test_hospital_login_shares_the_same_cap`). Also red on the old code.
3. **A correct password while a code is pending does not spend an attempt.** Patient whose password is all digits, e.g.
   `'82736451'`. That fails `NumericPasswordValidator`, so create the user with `set_password` directly, which skips the
   validators. Legacy accounts can hold such a password. Log in with it: 200, and `otp_session` is still `'654321'`, and `RateCounter` for `otp_attempts:<mobile>` is
   not bumped.
4. **Non-numeric wrong passwords never touch the OTP cap.** 10 posts of `'wrong-guess'` (enough to trip the password lock),
   then the correct `'654321'` → 200. (`test_a_locked_account_can_still_log_in_with_an_otp` already covers most of this.
   Keep it green. Add this one only if it says something that test doesn't.)
5. **The correct code still logs in on the 5th try.** 4 wrong numeric codes, then `'654321'` → 200 with `access`.

None of these reach a `threading.Thread` (login sends nothing), so no notification patch is needed. Confirm with
`manage.py test users.tests_login_otp_cap -v 2`: zero `graph.facebook.com` lines.

Existing tests that must stay green unchanged: `tokenwalla/tests_security.py` (`OTPHardeningTests`, the login-lockout class
around line 595), `users/tests_rate_counter.py`, `users/tests_otp_token.py`.

### Behaviour change to put in the PR description

A patient or front desk with an **all-digit** password who mistypes it 5 times **while an OTP is pending** will find that OTP
dead and must request a new one. That's the same thing that already happens on 5 wrong entries in the OTP box. Nothing else
changes for a real user.

---

## Fix 2 🔴 HIGH (while ROADMAP 57 is open) — `/api/auth/create-admin/` can take over any account

**Reproduced 2026-11-07 on `main` `41fd151`, all three:** with the key, an existing admin's password was replaced (200), a
second admin was created while one existed (201), and an existing patient was made superuser (200).

### The bug

`CreateAdminView` (`backend/users/auth_views.py`, line 888) does `User.objects.get_or_create(mobile=mobile)` and then,
**on an existing row too**, sets `role='admin'`, `is_staff`, `is_superuser` and a new password. So anyone holding
`ADMIN_SETUP_KEY` can:
- reset Vishnu's own admin password and sign in as him, or
- turn any patient or hospital number into a superuser, or
- create a fresh admin with their own number.

ROADMAP item 57 lists `ADMIN_SETUP_KEY` among the variables Railway's October incident may have exposed, and nothing is
logged as rotated. Until it is, assume an outsider may hold the key.

The admin account already exists, and `create_admin_user` (the Railway preDeploy management command, tested by
`users/tests_create_admin_user.py`) keeps it in place from env, so the web endpoint has nothing legitimate left to do once
there's an admin.

### The change

Inside `CreateAdminView.post`, **after** the key check and the field validation, and **before** `get_or_create`:

```python
if User.objects.filter(role='admin').exists():
    return Response(
        {'message': 'An admin account already exists. Add or change admins from the Django admin.'},
        status=409,
    )
if User.objects.filter(mobile=mobile).exists():
    return Response(
        {'message': 'This mobile already has an account. Admin setup only creates new accounts.'},
        status=409,
    )
```

Then replace `get_or_create` with a plain create (the row is known to be new). Return 201 only. Delete the "updated" branch
and the `action` variable. Keep the response key `action: 'created'` so the shape doesn't change. Update the class docstring
(it says "Returns 201 (created) or 200 (updated existing account)").

**Why 409 and not 403:** `src/ADMIN/Admin.js` (`handleCreate`) treats any 403 as "Invalid setup key" and shows that text. On
409 it shows `data.message`, which is the text above. So no JS change is needed.

**Order matters:** keep the key check *first*, so someone without the key learns nothing (not even whether an admin exists).
Keep `AdminSetupRateThrottle` as it is.

**Decision taken in the plan:** the endpoint refuses once *any* admin exists. More admins are added by the existing superuser
at `/secure-admin-tw/`. If Vishnu wants the web page kept for adding a second admin, drop only the first check. The
second (never modify an existing row) is not optional.

### Tests: add to `AdminSetupTests` in `backend/tokenwalla/tests_security.py` (line 306)

That class already sets `ADMIN_SETUP_KEY='super-secret-setup-key'` and has `test_wrong_setup_key_rejected` and
`test_correct_setup_key_creates_admin`. Both must stay green. Test 1 below is the second of those, so only add 2-5.

1. **No admin yet + new mobile + right key → 201**, the row is `role='admin'`, `is_superuser`, and the password works.
2. **An admin already exists → 409**, and no new user row is created.
3. **Existing patient mobile (no admin anywhere) → 409**, and that patient's `role`, `is_superuser` and password are
   unchanged. Red on the old code (it returned 200 and promoted them).
4. **Existing admin mobile → 409**, and the admin's password is unchanged (`check_password(old)` still True). Red on the old
   code.
5. **Wrong key with an admin present → still 403** (the key check runs first).

### Separate, and Vishnu's (a session can't do it)

Rotate `ADMIN_SETUP_KEY` on Railway, or better, **delete the variable**. With it unset the endpoint returns 503 and the page
says setup is not enabled. That's already step 4 of ROADMAP 57. This PR makes the key worthless against existing accounts
either way, but a deleted key is worth nothing at all.

---

## Fix 3 🟡 LOW — `GET /api/auth/users/?page_size=` crashes on bad input and has no ceiling

### The bug

`AllUsersView.get` (`backend/users/auth_views.py`, line 772):
`paginator.page_size = int(request.query_params.get('page_size', 100))`.
`?page_size=abc` raises `ValueError` → 500. `?page_size=10000000` serialises every user in one response. Admin-only, so low.

### The change

```python
try:
    size = int(request.query_params.get('page_size', 100))
except (TypeError, ValueError):
    size = 100
paginator.page_size = max(1, min(size, 500))
```

**The ceiling is 500, not 200** (`tokenwalla/pagination.py`'s `max_page_size`). `src/ADMIN/Adashboard.js` and
`src/ADMIN/UserManagement.js` both ask for `?page_size=500`, so a lower ceiling would quietly cut the admin's user list
short. Say this in a comment.

### Tests: in the new `users/tests_login_otp_cap.py`, or a small `users/tests_all_users_page_size.py`

Admin user, `force_authenticate`.
1. `?page_size=abc` → 200 (red on the old code: 500).
2. Create 3 users. `?page_size=0` → 200 and 1 result per page. `?page_size=100000` → 200 (just checks the ceiling doesn't
   error; asserting 500 rows isn't worth creating 501 users).

---

## Found, and deliberately NOT changed (write these into the PR description)

- **The legacy OTP flag fallback** (`check_otp_proof` with no `otp_token`). A 3-minute bearer flag that a racing caller
  could use on register, reset-password or change-mobile. Already ROADMAP **17**, gated on a measured zero of the
  `otp_token_missing` counter, because older app installs still need it. Don't touch it here.
- **Account enumeration.** `/api/auth/check-mobile/`, and login's "No account found" / "Account blocked" messages, say
  whether a number is registered. Both login pages (`src/componets/Login.js`, `src/hospital/Hlogin.js`) and the app depend on
  this on purpose to give a clear error before an OTP is spent. It's throttled at 30/min per IP. It's a product trade-off,
  not a bug to fix silently. Note it, nothing more.

---

## Verification and the gate

1. Run each new test on the **old** code first and record which are red (Fix 1 tests 1-2, Fix 2 tests 3-4, Fix 3 test 1
   at minimum). A test that was never red proves nothing.
2. `cd backend && python manage.py test`: everything green. Expect **944 + the new tests** (2 skipped).
3. `python manage.py makemigrations --check`: no changes.
4. `python manage.py test users tokenwalla -v 2 2>&1 | grep -c graph.facebook.com` → `0`.
5. Web suite unchanged (no JS touched). There's no need to run it beyond what CI does.
6. Bump the test-count line in `CLAUDE.md` § Testing to what the suite prints, in the same PR (`/ship` checks this).
7. `/ship`, then open the PR. The description says: the three fixes, the behaviour change under Fix 1, the 409s under Fix 2,
   "no migration, no `/api/payment/*` or `/api/bookings/*` change, no app change", the two NOT-changed items, and **that the
   rest of the codebase has not been reviewed**.
8. `/wrap`: mark item 62 done in ROADMAP, a WORKLOG line, and set this file's Status to COMPLETED with the merge SHA.
