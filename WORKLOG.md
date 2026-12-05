# TokenWalla — Work Log

A running record of changes so we can cross-check what's done and what's pending.
Newest entry on top. Update the **Status** columns as things land.

## 2026-12-05 (late) — `LIVE_QUEUE_PAID` recorded, and the ₹11 flow tested locally

- **`LIVE_QUEUE_PAID` on the Railway API service = `True` (on).** Value told by Vishnu in the session (he read it in Railway); the session could not read it
  itself (the Railway connector returns names only, the CLI read was denied). Nothing was changed. **The ₹11 is being sold**, and ₹0 tokens have no free live view.
- **Still open for Vishnu (item 104 risk):** whether the CA has answered the GST question on the hospital's ₹5. If not, his call: `/flag LIVE_QUEUE_PAID` off, or keep selling.
- **Local test, no code changed (SQLite, `rzp_test_` key, WhatsApp patched, nothing touched in prod):** 15 walk-ins at Demo Hospital, each unlocked through
  create-order then `/verify/` (Razorpay's captured reply stubbed: the test checkout only offers a UPI QR). All unlocked, a retry paid nothing twice, no refund called.
  `run_daily_payouts`'s live-queue step wrote one ₹5 row per unlock (11 = ₹55, then 5 = ₹25), re-run wrote 0, no `Payment` row or staff incentive on them.
  Mark Paid settled ₹55 by API and ₹25 on the admin Payouts page (a second click: "no pending payout"). **Not done:** a real ₹11 payment (needs a phone scan in test
  mode), the no-payout-account hold-then-drop path, phone-width screenshots.

## 2026-12-05 (walk-in sign-in hint) — #434 (`252a44a`)

- **Asked:** how a walk-in patient with no account pays the ₹11 live queue and signs in, and whether walk-ins count as staff incentive. Vishnu chose phone-OTP login.
- **Found, no code needed:** the desk makes a password-less account by mobile; web sign-in is OTP-only; My Bookings shows the ₹11 card; walk-ins never earn the incentive (`EARNS_Q` needs `platform_fee > 0`). Read in code, not run (no OTP pressed locally).
- **Changed:** one line in `src/hospital/WalkInForm.js`'s success box telling the desk the patient signs in at tokenwalla.com with this mobile (OTP). One new test.
- **Tests:** red-check: new test fails on the old source (1 of 9), passes on the branch. Backend 1931 (3 skipped), web 1040. CLAUDE.md web count 1039 → 1040. CI green, merged by Vishnu.
- **Left out:** the WhatsApp confirmation text (needs a new Meta template); it still goes only when the desk ticks consent.

## 2026-12-05 (night wrap) — docs only: Monday / tomorrow checklist for Vishnu

- **No code changed.** #431 (`ff88d2f`) merged 16:49 UTC; `/health/` reads `ff88d2f7` (16:52 UTC); 0 open PRs in the web and app repos; #417 closed earlier as contained in #429.
- **ROADMAP:** a new "Monday 7 Dec (or tomorrow, Sun 6 Dec)" block above the evening order block lists what is Vishnu's, in order: Postgres backups (still `backups: []`,
  `schedules: []` at 16:44 UTC), read Daily Ops and say which of the three new warnings show, `LIVE_QUEUE_PAID`, try items 113 and 107 live, the app release decision.
- **Tests:** unchanged by this wrap. Last full runs on this code: backend 1931 (3 skipped, zero `graph.facebook.com` lines), web 1039.
- **Housekeeping, not done:** about 25 old worktrees under `.claude/worktrees/` remain (some belong to other sessions); cleaning them needs Vishnu's go-ahead.

## 2026-12-05 (night) — silent failures nobody was told about, LIVE in #430 (ROADMAP 114)

Vishnu asked (in session) whether any gaps still hurt "without knowing" and to plan and fix them with Sonnet. Hunting what fails with no alert found one
risk outside the code and three inside it. Built by two Sonnet agents (one worktree each), reviewed and combined here.

- **Not code, still open: the production Postgres has no backups.** Railway connector, read-only, 16:44 UTC: `backups: []`, `schedules: []`. Vishnu switches it
  on (Railway, Postgres, Backups). A session may not. Answers item 70.1, which said "a session can't look".
- **Web #430 (`54b691c`, merged by Vishnu 16:43 UTC, live on `/health/` `54b691c9` at 16:44), ROADMAP 114:**
  - **Refunds we owe:** a failed Razorpay refund on a "paid but can't book" path left a `PaymentClaim` with no refund id and only a log line; the "Paid, no token" page counted it
    handled. Daily Ops now warns `refunds_owed`; the "Paid, no token" page lists them with **Mark refunded** (Razorpay's id if it holds one, else a UTR or note saved as
    `manual:<note>`; never calls a refund, so a later retry says "already refunded" and nothing is paid twice). New admin-only `GET /api/payment/refunds-owed/` and
    `POST /api/payment/refunds-owed/done/`.
  - **Reminders cron stopped:** Daily Ops warns `reminders_not_running` from the no-show sweep's leftovers (`bookings.utils.unswept_no_show_bookings`, shared with the command).
  - **WhatsApp failing:** Daily Ops warns `whatsapp_failing` (3+ failed and at least half of the last 24 hours' sends, with the latest error).
  - **Admin Hospital Staff search** (asked for in session): hospital, staff name, UPI or phone.
- **Tests:** backend 1931 (3 skipped), web 1039, no migration, 0 `graph.facebook.com` lines. Red-check: new backend tests fail on `main`'s source (4 failures, 6 errors), web 4 of 5, search 4 of 4;
  all pass on the branch. Seen at 1280 and 375 px against a stub API (the three warnings, Refunds we owe, the note box, search by name and by +91 phone).
- **Reviewed and fixed here:** five refund reasons had no plain words (`on_leave`, `closed_day`, `invalid_slot`, `priority_full`, `patient_account`), and the list showed the username instead of the full name.
- **Not checked:** the new warnings on the live admin page (Vishnu reads Daily Ops after the deploy); whether Razorpay still refuses refunds.
- **Left out on purpose:** a Retry refund button, an alert to Vishnu by WhatsApp or push (needs a Meta template), per-template WhatsApp counts.
- **Housekeeping:** #417 (another session's wrap) closed with a pointer: its commit `141e195` is inside #429's tip and main matches that tip.

## 2026-12-05 (evening) — three more practical gaps from a panel-by-panel survey, LIVE in #428

Vishnu asked (in session) for gaps "which need a practical need" across every page: hospital, patient and admin. After the two earlier hunts
(items 111 and 112) a survey of every panel found three more; Vishnu said "fix everything" and "plan it and fix it using sonnet agent".

- **Web #428 (`036f6be`, merged by Vishnu, live on `/health/` `036f6be4`, read 14:55 UTC), ROADMAP 113,** built by three Sonnet agents (one
  worktree each), reviewed and combined here. It also carried **#424 (item 111, walk-ins queue at the time they arrived) and #426 (item 112,
  a closed weekday can't be booked or paid for)**; both were conflicting on the ROADMAP and count lines, so #428 held them and they were
  **closed as superseded** (their changes are in `main`).
  - **Walk-in Remove:** `PATCH /api/bookings/remove/<id>/` (hospital desk only; a CONFIRMED, IN_PROGRESS or ON_HOLD desk/self token with no
    payment, pass, ₹11 purchase or paid move; becomes CANCELLED, nobody messaged; 409 on a lost race). The queue sends `can_remove`; the token
    popup has **Remove** beside No-show; appointment reminders skip walk-ins. Tests: `bookings/tests_desk_remove.py` 19,
    `notifications/tests_reminder_walk_in.py` 2, `Hdashboard.remove.test.js` 5.
  - **Timing change tells the patients:** removing a slot or a working day (hospital form or admin) flags every future CONFIRMED or ON_HOLD
    booking on it `free_reschedule` and sends the existing doctor-unavailable push and WhatsApp (reason "Timings changed"); the doctor PATCH
    answers `patients_told` and the website toast says how many. My review fix: garbled slots or days JSON is a plain 400 instead of saving
    `[]`, which used to wipe the timings. Tests: `doctors/tests_timing_change.py` 28, `Hdashboard.timingChange.test.js` 4.
  - **Admin cancel:** `/api/bookings/cancel/<id>/` accepts the admin role (same refund tiers, pass credit and race guard); Reports has
    **Cancel booking** on CONFIRMED rows (confirm; warns when the booking bought the patient's pass, my addition; one line at a narrow width).
    Shared `src/services/cancelResult.js`. Tests: `bookings/tests_admin_cancel.py` 20, `Reports.cancel.test.js` 14.
  - **Contract:** additive only (`can_remove`, `patients_told`, `/bookings/remove/`, admin on `/bookings/cancel/`); no migration; nothing on
    `/api/payment/*`.
  - **Proof:** full suites on the combined branch: backend **1910** OK (3 skipped), 0 `graph.facebook.com` lines, `makemigrations --check`
    clean; web **1030**. Red-checks against the old source: walk-in 18 of 21 backend and 5 of 5 web fail, timing 23 of 27 and 2 of 4, admin
    cancel 15 of 20 and 13 of 13. Screenshots at 375 px and desktop against a stub API: the Remove button, the "3 patients ... were told"
    toast, Cancel booking on Reports. #424's merge with `main` first checked at backend 1834 / web 1004 before it was closed.
- **App #171 (`feat/desk-remove-token`, `90c83bd`, merged by Vishnu 16:45 UTC as `f6fc74e`, in no build):** the same Remove button in the hospital app's Waiting, In Progress and
  On Hold lists (confirm, `PATCH /bookings/remove/<id>/`, server's refusal words shown); only where the server sends `can_remove`.
  `services/hospitalDashboard.removeToken.test.tsx` 6 (5 fail on the old code); full jest 1011. In no build: December's 2 releases are used,
  it waits for January.
- **Left out on purpose:** scan centres' timing changes; a stored `cancelled_by` (the admin cancel is a log line only); the hospital push on an
  admin cancel still reads as if the patient cancelled; the app's doctor form doesn't show `patients_told`.
- **Not checked:** none of the three on the live site with real hospital and admin accounts (ROADMAP Now (2)); Codex's review of #428 did not
  run (its usage limit was reached), so the only review was this session's. Auto-fix is on for #428 (Vishnu's yes).

## 2026-12-05 — walk-ins: out of admin Reports into their own view; the desk form asks no time, optional token number

- **Web #416 (`017a7cf`, merged by Vishnu, live on `/health/` `017a7cf4`), carrying #415 (closed):**
  - **ROADMAP 106:** admin Reports leaves front-desk walk-ins and self check-ins (`booked_via` `desk`/`self`) out of the list and every card;
    an Online bookings / Walk-ins switch shows only them (`/api/payment/reports/?kind=walkin`): count, completed, waiting, a count per
    hospital (`by_hospital`), and who (name, age, day number, Walk-in or Self check-in); the day buttons narrow the counts too. Admin-only, no app
    change. Tests: `payments/tests_admin_reports.py` `AdminReportsWalkInTests` +3, `Reports.walkin.test.js` +2.
  - **ROADMAP 107** (built by a Sonnet agent, reviewed and re-run here): `/api/bookings/walk-in/` with no `slot` puts the walk-in in the
    `Walk-in` line, never refused as full; optional `day_number` 1–500 (taken today for that doctor, any status → 400 `number_taken`; blank →
    highest + 1); `queue_sort_key` breaks ties on `day_number`, and its two `.values()` callers in `bookings/serializers.py` now carry it.
    An app that sends `slot` behaves exactly as before. Website form: no slot picker, "Token number (optional)" box.
    Tests: `bookings/tests_walk_in_number.py` +13, `WalkInForm.test.js` rewritten (count unchanged).
  - Red-check against the old source: 3/3 (106) and 10/13 (107; the other 3 pin unchanged behaviour) backend, 2/2 and 4 web fail before.
    Full suites re-run here on the branch: backend 1804 OK (3 skipped), 0 `graph.facebook.com`; web 950. Screenshots at 1280 and 375 px
    against a stub API (Reports Walk-ins; the walk-in form with token 15 refused and a blank one getting 16).
- **App #168 (`12ff3db`, merged by Vishnu):** `components/WalkInForm.tsx` the same way (no slot picker, optional `day_number`); jest 957,
  `expo lint .` clean, `tsc` clean. **In no build.** Safe against the live server (`017a7cf` accepts no slot). December: 2 of 2 releases used.
- **Not checked:** neither change on the live site with a real hospital account (ROADMAP Now (2)).

## 2026-12-04/05 — app 1.16.0 (vc67): the live queue's app half and the hospital desk tools, live on Play

- **App #165 (`f03d167`, merged by Vishnu):** the website's hospital-side 104 pieces the app lacked: **TV screen** card and **Send booking
  link** on the Queue tab (`components/TvLinkCard.tsx`, `SendBookingLink.tsx`), and Profile's self check-in **map-pin warning**
  (`SelfCheckinSwitch.tsx`, clears when the pin is saved). Existing endpoints only, no money. `services/liveQueueDeskTools.test.tsx` +14,
  red-checked against `HEAD~1` (4 pin tests fail on the old switch; TV/Send tests can't load without their files). Seen on Expo web at 375px
  against a stub API.
- **App release 1.16.0 (#166 `dc96700`), vc67, EAS build `85f91d32`:** audit on `main` first: jest 957, `tsc`, `expo lint .`, export,
  expo-doctor 20/20, no localhost of ours, live payment key, Sentry, live API `f699d85c` = website `main`, every endpoint exists; npm audit 21,
  one shipped (the same URL-parsing slowdown as vc66, per the bundle's source map). The `.aab`: 85,180,218 bytes, cert `25:84:35:…:9A:6C`,
  permissions identical to vc66. **Uploaded to Play and live (Vishnu, 2026-12-05); `APP_LATEST_VERSION=1.16.0` read back from
  `/api/app-version/`, `min_version` empty.** Tally: app #167 (merged). **December: 2 of 2.**
- **Not done before the build, against the 2 Dec order:** no phone run of the app, no native reader for the #163 hi/te/kn lines.
  Also never tried: a real ₹11 payment, WhatsApp from Send booking link on Android.

## 2026-12-04 — hospital live queue (ROADMAP 104) slices 1–3; self check-in switched to optional

- **Production config, 2026-12-04 09:10 UTC (14:40 IST): `SELF_CHECKIN=optional`** on the Railway `tokenwalla` service, set by the
  session through the Railway connector on Vishnu's words in the session ("optional", answering which value `SELF_CHECKIN` should get;
  then "Yes, set it"). Old value: not set (the connector listed no such name), so it read as `off` (`settings.py:297`). Direction:
  **ON**: every hospital's Profile now shows a Self check-in switch, off for each hospital until it turns it on; the QR (poster
  `/poster/checkin/<id>`, the TV) shows only once a hospital has switched it on and saved a map pin. A self check-in is a ₹0 token,
  so no money by itself, but while `LIVE_QUEUE_PAID` is `True` those tokens are offered the ₹11 live view. Neither cron reads it, so
  only the API was set. Live: deploy `f69eb516` SUCCESS 09:11 UTC, `/health/` → `baa7e7df` (same commit as before), and the public `/api/hospitals/` list reads `self_checkin_mode: "optional"` from 09:11 UTC.
- **`LIVE_QUEUE_PAID` is on the API service** (name seen through the connector; value not readable there). It was not set by a
  session. The API redeployed the same commit at 08:32 and 08:55 UTC, which is when a variable changed. Vishnu to read its value in
  the Railway dashboard and record it here. The CA's answer on GST for the hospital's ₹5 share (ROADMAP 104 open risks) is still open.
- **ROADMAP 104** built by three Sonnet sessions: slice 1 (TV, Send booking link, age, location check, day number) #409 and the Profile
  map-pin hint #410, slice 2 (the ₹11 live queue behind `LIVE_QUEUE_PAID`) #411, all merged and live (`baa7e7df`). Slice 3, the app
  (₹11 button, walk-in age box, day number), is app #164, open, for December's 2nd release.

## 2026-12-02 (after the late wrap) — two WhatsApp templates switched on, Fast2SMS key changed (Vishnu)

- **Railway, `tokenwalla` API (Vishnu):** `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED=hospital_approved` (ROADMAP 94) and
  `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR=booking_confirmation_qr` (96), redeployed. First set as variables *named* `hospital_approved`
  and `booking_confirmation_qr` with True/False values; the session read the names back, pointed at `settings.py:571` / `:598`, and he
  corrected them. Names re-read: both right, the wrong two gone. `/health/` ok on `cb5df35a`.
- **Fast2SMS key changed (Vishnu)**, so the key committed in `src/.env` on 2026-03-21 is dead. No code uses Fast2SMS.
- **Not seen:** a sent `hospital_approved` WhatsApp or a QR confirmation; both wait on the next approval / booking.
- **Checked later (read-only, Chrome + Railway connector):** both templates Active in WhatsApp Manager; the Railway values match the
  template names. `SENTRY_DSN` is on both crons and `WHATSAPP_TEMPLATE_STAFF_WEEKLY` on `payouts.cron`, so those two carried-over
  items are done. "Wait for CI" is still off on the API (`checkSuites: false`).

## 2026-12-02 (later) — where patients get stuck: no-show message, paying twice, family ticket, real typing (ROADMAP 100–102)

- **100, no-show message (backend):** the nightly sweep still marks a never-called token NO_SHOW (payouts, pass, reports unchanged) but
  sends the push and WhatsApp only if that hospital called, completed or held someone that day. `QuietDeskTests` (+2).
- **101 #4, paying twice (backend):** create-order answers `409 already_booked` when the same person (or the same family name) already
  holds that doctor/test, date and slot. Verify too: a late-approved second payment is left uncaptured (`confirm_order_paid(hold=…)`,
  `PaymentHeld`; Razorpay returns it), a captured one is refunded under the provider lock (`reason='duplicate'`).
  `tests_already_booked.py` (+3), `tests_second_payment.py` (+3).
- **101 #5 / #2 (web):** a family booking's token page and My Bookings say "Send ticket to <name>" (a computer opens WhatsApp on their
  number) with a line that we message only the payer; a patient's NO_SHOW badge reads "Not checked in".
- **102, real typing (web):** `src/services/doctorSearch.js`: filler words dropped, everyday / Telugu / Hindi words (script and English
  letters: kanti, pillala, pallu, daant…) reach specialty groups, matched only against specialization + keywords at a word start (no
  more `ent` → "Dental", `sugar` → "General Hospital"). Sign-up names accept initials and any script (`personName.js`). A leading 0 is
  dropped from a typed mobile (`tenDigitMobile`).
- **Proof:** each red-checked against the code before it; combined branch backend **1654** OK (3 skipped, zero `graph.facebook.com`),
  web **881**, `CI=true react-scripts build` OK. Seen locally: the family token page at desktop and 360px, `bone doctor` and
  `గుండె డాక్టర్` finding their doctors.
- **Shipping:** squash-merging #397–#400 one by one conflicted after the first, so #400 carried all four; Vishnu merged it from his
  terminal (`6e23702`, 06:04 UTC), #397–#399 closed. `/health/` → `6e237027`; the live bundle's lazy chunks carry kanti, pillala,
  "Not checked in", "Send ticket to". CI green on `main`. Every code file of the closed branches is identical on `main`.
- **App #163 (`3231b32`, merged by the session on Vishnu's "push it"; no build):** the same search (`utils/doctorSearch.ts`, same
  cases), the leading 0, "Send Ticket to <name>" + hint, "Not checked in" instead of "Cancelled" (en/hi/te/kn). jest 913, `tsc`,
  `expo lint .`, `expo export --platform android` OK. Not run on a device.
- **Not done:** Kannada search words, misspellings beyond the list; the ₹7 / ₹5 for unrecorded visits and the no-show template wording
  (Vishnu's); Razorpay refunds still unconfirmed.

## 2026-12-02 — hunting more "paid, then refused" bugs (ROADMAP 99)

- **`/vishnu` "what's pending, find bugs like the slot bug":** walked every refusal after capture in `verify`. New bookings all refund;
  "Payment amount mismatch" doesn't, but lands on the admin Paid, no token card (left). Two real gaps on the paid reschedule (₹12):
- **A:** a booking completed / called / held / cancelled while the patient paid → 400 and the ₹12 kept. Now checked under the booking
  lock and refunded once (`_refund_unfulfillable_booking`, still a 400, body gains `refunded`).
- **B:** the 98 rule (cutoff judged at Pay time, order `created_at`) now covers the reschedule slot too, doctor and scan.
- **Proof:** `payments/tests_reschedule_refund_gaps.py` (+4), 3 red on `HEAD~1`; backend **1646** OK (3 skipped, zero
  `graph.facebook.com`, `makemigrations --check` clean), web **838**.
- **Status:** #396 merged → `87bafc6`, live on `/health/` (`87bafc69`). No app change, no migration.

## 2026-12-01 — UPI-only checkout (97), slot open at Pay (98), QR on WhatsApp (96), vc66

- **96:** #391 → `35994ff`: the token's QR in the booking WhatsApp (inert until `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR`, template In review) and
  Send ticket on WhatsApp; app #158.
- **97:** #393 / #394 → `eafc966`: checkout shows only Google Pay / PhonePe / PayTM / CRED, none pre-picked (~48% of payments were timing out);
  Daily Ops `checkout_dropoffs`; app #159 / #160.
- **98:** #395 → `ced4ca7`: a slot that closed while the patient paid is booked (order `created_at`, until the slot starts); slot pickers
  refresh each minute; app #161 (merged, next release). Backend 1642, web 838.
- **App vc66 (1.15.0):** built from `94fda05`, uploaded and live on Play, December's 1st of 2 (app #162).

## 2026-11-30 (evening) — six slash commands, a log check, a new hospital hears back (ROADMAP 94)

- **Commands (#384 → `7abeaf9`, #385 → `9b0c65c`):** `/flag` (the Railway carve-out's four steps), `/see-it` (local UI check at desktop and
  360×780, never the live API, never Call/Hold/OTP), `/red-check` (commit first, old source + new tests must fail, then both suites and the
  zero-`graph.facebook.com` check), `/app-release` (count the month first, build from the main checkout, log every build), `/fix` (root
  cause → red-checked PR, a three-line report), `/vishnu` (an idea judged by his rules, bookings, small-town fit and India scale). CLAUDE.md lists them.
- **Log check, 7 days (read-only):** Vercel no runtime errors; Railway API two 502s on admin Paid-no-token (24 Nov 06:14 UTC, Razorpay
  returned a non-JSON body; the page said "Try again" and has answered 200 dozens of times since); doctor 33's priority form refused
  twice on 27 Nov (no payout details, the check working); both crons quiet. Nothing fixed: not worth code.
- **`/vishnu` tests:** video teleconsultation → NO (no bookings, copies the big platforms, FULL collection on every visit). Self-serve
  hospital sign-up → SMALLER: sign-up already works; the leak was that nobody hears anything → item 94.
- **Item 94 (#386 → `1005225`):** approve WhatsApps the hospital once (`notifications.whatsapp.send_hospital_approved`, inline and
  wrapped; nothing while `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED` is blank); Daily Ops lists `hospitals_waiting` (pending, non-test, oldest
  date). Admins have no push devices, so not a push. Migration `notifications/0019` is choices-only. Red-checked against `HEAD~1` (both
  new behaviours fail on the old code); backend **1617** (3 skipped, +7, zero `graph.facebook.com`), web **813**.
- **Meta, 30 Nov (a session, on Vishnu's word):** `hospital_approved` submitted on the Tokenwalla account (Utility, English, body exactly
  §25, footer TokenWalla); the Manage Templates row reads **In review**. Seen the same day: `influencer_payout_paid` **Active**.
- **Not done:** `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED` not set (waits on Meta, then Vishnu). `/flag`, `/see-it`, `/app-release` not yet run
  for real.
- **Status:** #384, #385, #386 merged; #388 (template note + this wrap) open. #387 is another session's, open.

## 2026-11-30 — staff incentive pays staff only (ROADMAP 92), a phone check (93), UI slices 3–5 (89), vc66 audited

- **1.15.0 preview APK on Vishnu's phone** (Oppo CPH2213, Android 13, driven over USB with adb): installs once the Play copy is
  uninstalled (different signing key). Patient: home, doctors and photos, doctor page, slots, Pay screen (₹26, not paid), My Bookings,
  ticket, receipt, profile. Hospital ([TEST] Demo): queue, services, doctor form (priority ₹200 → patient ₹248), payments, scanner to
  Android's camera prompt. No crash in the phone's crash log.
- **UI slices (ROADMAP 89):** #374 slice 3 (queue, scanner) merged → `cc16a3b`, #375 slice 4a merged → `c0bbbe7` (public pages: hairline borders, no grids, Terms and
  Refund on Privacy's layout), #376 slice 5 (admin: Support's contacts were always empty, now fixed; tables as cards on a phone), #377
  slice 4b (doctor banner, one-line Razorpay note, pass price in words, QR icon). Each red-checked; #377 merged → `8296241`, #376 → `b3ca697`.
- **Item 92, LIVE:** #378 (`6f7a0b8`) and app #156: the front-desk person's boxes (name, UPI, WhatsApp) are gone from Payments; "How often
  staff are paid" stays, with its own Save that sends `incentive_frequency` alone (a partial save). #379 (`2eb983f`): migration
  `hospitals/0023` copies each saved front-desk person into Staff (same name, UPI, phone, a hashed random PIN; additive, safe twice,
  reverse a no-op), and the staff form stops refusing the old payee's number. `STAFF_NAMED_ONLY` was already ON (since 24 Nov), so an
  unnamed reward is held, then dropped, which is what Vishnu chose. Backend 1610 (+11, `hospitals/tests_payee_to_staff.py`), web 791, app 875.
- **Item 93 (phone check fixes):** app #157 (merged, `2779390`): the tab icons' outlines used SVG `opacity` (12–15%, the ticket nearly
  invisible), now `fillOpacity`; unselected tabs gray500. Web #380 (merged → `eb4b0b1`): home doctor cards capped at two lines of specialization
  (a three-line one left gaps in the row), the footer Play badge on its own line (seen on the phone over `adb reverse`). Web 793, app 877.
- **vc66 (1.15.0) audited, not built:** a build today would be November's 6th; Vishnu chose 1 December (December's 1st) with #157 in.
  App `main` `2779390`: jest 877, tsc, `expo lint .`, export, expo-doctor 20/20, no localhost URLs, prod `app.json`, remote versionCode 65,
  the reschedule endpoint 401 on the live API.
- **Not done:** the app tab icons and the #156 Payments change not yet seen on a phone (no preview build, Vishnu's call). The copied staff
  rows not seen in prod (a session can't read it).
- **Status:** #378, #379, app #156, #157 merged; web #380, #374–#377, #370 and this wrap open.

## 2026-11-29 — staff and admin reschedule (ROADMAP 91, `feat/staff-reschedule`, web #372, app #154)

- **Asked:** Vishnu: a Reschedule button for admin and next to the waiting patients in the hospital dashboard, web and app.
- **Built:** `PATCH /api/bookings/staff-reschedule/<id>/` (subclass of the patient's free reschedule: same slot/leave/cutoff/
  window/capacity/priority rules, plus working days). Free, the patient's waiver untouched. `moved_by`/`moved_at` (migration
  `0022`, additive). The patient gets a push and the confirmation WhatsApp with the new date after commit. Buttons: web hospital
  queue, web admin Reports (from today on, "Moved by …"), app hospital queue. Doctors and scans.
- **Checked:** backend 1599 (3 skipped), web 795, app 877; tsc and `expo lint .` clean. End to end locally (throwaway logins,
  restored after): the hospital moved a token to tomorrow, admin moved another, a past date was refused in plain words,
  `WhatsAppLog` unchanged (45 → 45; that run was before the notice was added). Screenshots at 1024px and 375px.
- **End to end again after the fixes** (local, API started with `WHATSAPP_ACCESS_TOKEN=` and `TWOFACTOR_API_KEY=` blank so
  nothing could send, a fresh patient with no devices): web hospital queue refused a closed Monday ("Closed on that day") and
  moved a token to Tue; admin moved a **scan** booking ("Open: Mon, Wed, Fri", "Moved by admin"); admin Reports showed Reschedule
  only from today on (3 rows, was 14); **app on Expo web** against the local API: closed Monday greyed out, a move to Wed 05:00 PM
  saved with `moved_by='hospital'`. Each move wrote one `booking_confirmation` WhatsAppLog (`failed`, dev mode) and looked up the
  patient's devices for the push: the notice fires. Found and fixed: a refusal stayed on screen after a new pick.
- **Not done:** the app button not seen on a real phone. The refund-tier side effect is Vishnu's call (ROADMAP 91).
- **Status:** open, waiting on Vishnu's merge (web first).

## 2026-11-28 (later) — app on Expo SDK 55, phone-tested, release 1.15.0 prepared (ROADMAP 90; app #152, #153)

- **Asked:** Vishnu: what the two consoles want updated; then "SDK 55 only", a preview APK, merge advice, "prep release".
- **App #152** SDK 54 → 55 (RN 0.83.10, React 19.2; package files only, native folders are generated); merged with #150 (Dr. prefix) and
  #151 (cleanup, conflict with #152 fixed). `main` `76194d8`. jest 873, tsc, lint, android export, expo-doctor 20/20.
- **Phone run over USB** (debugging on, `adb`): the `main` preview APK (EAS `131735b3`) ran with no crash; layout, photos, location,
  ticket share sheet and My Documents fine. Not tried: camera/QR, photo/file pick, push.
- **App #153** (merged, `4b3f9de`): version 1.15.0. Count: November 5 (vc55, 59, 60, 64, 65), December 0, so **no build before 1 Dec**;
  remote versionCode 65, next is vc66. Nothing built, no versionCode spent.
- **Web:** #367 (home tiles open `/hospital/<id>`) and #368 (ROADMAP 90) merged; Search Console's 35 pages traced (74c).
- **Not done:** the vc66 build (1 Dec or later); Vishnu's re-request indexing on 10 pages; trader status by 1 Feb 2027.

## 2026-11-28 — a cleaner website, slices 1 and 2 (ROADMAP 89; #366, #369)

- **Asked:** Vishnu: "is there anything to update or check, can we update a complete UI with a cleaner look". Then "Yes, slice 1",
  then "start slice 2".
- **Audit (read-only, 4 readers, one per surface):** 154 hex colours, 16 radii, 52 gradients, 59 per-page style blocks, two token
  systems. /idea: a full repaint gains no booking; the patient phone path does. Five slices written into ROADMAP 89.
- **Slice 1, #366 → `f4d6fbe`, LIVE:** `--blue-300/500` defined (16 uses were invalid); DM Sans 600/700 loaded; phone menu About icon;
  number pad on login / sign-up / forgot-password mobile and OTP; Find Doctors initials instead of empty photo boxes, shorter phone
  header, real fee (₹0 was shown as ₹15); My Bookings green Confirmed and a wrapping toast; `/partner` no first-booking promise.
- **Slice 2, #369 → `46085b9`, LIVE (merged 14:05 UTC, in the live bundle at 14:07):** doctor page without slot legend, fill bars or stats row, nothing under 11px (nine
  i18n keys removed in all four languages); checkout fee parts as sub-rows, clinic fee under the total, a real Apply button; token
  page "Pay at the hospital" main line, QR card without repeats (My Bookings keeps the full `TW-` code), no developer text.
- **Tests:** web 764 → 777 → 789; backend 1585 (3 skipped, zero `graph.facebook.com`), both run before every commit; every new
  test red-checked against the commit before. Seen locally at 375px and desktop, as a local test patient (password set and restored,
  no OTP, nothing paid or cancelled).
- **Reviews caught 3 regressions before merge, all fixed:** centres lost their no-photo placeholder; "Blood Tests" was cut at 360px;
  My Bookings lost the typeable token.
- **Also:** #365 closed (its two wrap commits had landed inside #366, which was stacked on it). Worked in
  `.claude/worktrees/ui-slice2`, because the main checkout held another session's uncommitted ROADMAP edit.
- **Not done:** slices 3–5 (ROADMAP 89).

## 2026-11-27 (later) — ponytail audit of both repos; app cleanup #151 (ROADMAP 88)

- **Asked:** Vishnu: a security review of the wrap branch (docs only, nothing found), then "check any code can replace" in both repos,
  then fix the app repo, then merge the two forgot-password screens.
- **Web:** audited only. ~300 lines and 3 packages could go (create-admin endpoint, `create_admin.py`, Cashfree's `customer` argument,
  copied date and rupee helpers, `web-vitals`, `typescript`, `python-dateutil`, …). Written as ROADMAP 88's list; nothing changed.
- **App #151** (`chore/unused-code-cleanup`, 4 commits, −1,170 lines, CI green, open): `Hforgotpassword.tsx` renders the patient screen
  with `hospital` (−1,085); 4 date-formatter copies use `toLocalISODate`; `filterScanCenters` / `CENTER_KINDS` / `reset-project`
  gone; `expo-haptics`, `expo-symbols`, `@types/react-native-razorpay`, `@react-navigation/elements` removed (lock written with npm
  10.9.2, `npm ci --dry-run` on 10.8.2 and 10.9.2). reanimated / worklets / gesture-handler kept: expo-router's optional peers stay
  installed anyway. No API contract change.
- **Tests:** app 872 (97 suites; −3 cooldown cases for the file that no longer sends an OTP, +2 `utils/forgotPassword.test.ts`);
  red-check against `HEAD~1`: 3 fail, 28/28 after. `tsc`, `expo lint .` 0 errors, `expo export` android + ios. Seen on Expo web
  against a dead API port (no OTP sent), phone and desktop: both routes render with their own wording, patient Back → `/login`.
- **Not done:** merge (Vishnu); a `preview` EAS build before the next production release (two native modules removed); the web half.

## 2026-11-27 — influencer "you've been paid" WhatsApp (#364, `feat/influencer-paid-whatsapp`)

- **Asked:** Vishnu: influencers get no WhatsApp when they are paid; ask questions, then build it; then submit the template to Meta.
  **His answers:** the Paid message only (no approved / rejected / ready-to-be-paid); show amount, visits, code, where it was sent
  and the UTR; ignore the patient opt-in (it's their own money); send from day one (a `failed` log row until Meta approves).
- **Code:** `notifications.whatsapp.send_influencer_paid` (a copy of the staff-incentive sender), called inline after the Mark-paid
  transaction in `influencers.views.AdminMarkPaidView`, wrapped so a failed send never undoes a payment. "Where it was sent" is
  `UPI <id>` when one is on file (the admin row lists UPI first), else the last 4 of a 9–18 digit account number in the free-text bank
  details (an IFSC never matches), else "your bank account". `WHATSAPP_TEMPLATE_INFLUENCER_PAYOUT` (default `influencer_payout_paid`).
  Migration `notifications.0018`: only the log's new event choice, no SQL. No API contract change; app untouched.
- **Tests:** backend 1585 (3 skipped; +4 `influencers/tests_admin.py` `PaidWhatsAppTests`), zero `graph.facebook.com` in `-v 2`; web
  764 (no JS). The existing Mark-paid tests now patch `send_template`. Red-check against `HEAD~1`: 3 of the 4 fail (the 4th, a refused
  payment sends nothing, was already true).
- **Merged by Vishnu** as `33824b7` (04:53 UTC); the branch tip matched `main` (nothing lost to the squash). **LIVE:** `/health/` →
  `33824b71`, deployed while `main`'s CI was still running (Wait for CI still off).
- **Meta:** `influencer_payout_paid` submitted by the session in his Chrome, on the **Tokenwalla** account, exactly as
  `WHATSAPP_TEMPLATES.md` §24, every field read back before submitting; the list row reads `influencer_payout_paid | Utility |
  English | In review`. The same list shows `staff_incentive_paid`, `staff_incentive_weekly` and `doctor_arrived` **Active**
  (headers §18, §21, §22 updated in this wrap). `payment_refunded` (§23) is still not submitted.
- **Not done:** nobody has been paid yet, so no real send; the weekly staff summary still needs the `payouts.cron` variable (Vishnu).

## 2026-11-26 (night) — Search Console, doctor title typos (`fix/dr-prefix-no-space`, app `fix/dr-prefix-no-space`)

- **Asked:** Vishnu: go to Search Console and scale up for better performance; then request the unindexed pages; then fix the
  typos in the doctor titles. **His answers:** "Nuro" means Neurologist; fix the "Dr. Dr." rule in code; make every data
  correction listed; the session edits in his Chrome.
- **Search Console (90 days):** 134 clicks, 2.89k impressions, CTR 4.6%, avg position 7.8; impressions ~20/day in Sept,
  200–300/day late Nov. Hospital-name searches rank 5–10 with ~0 clicks. Sitemap fine (65 URLs), no structured-data errors,
  no Core Web Vitals data yet. Indexing **requested** for 8 pages not on Google (Bharath Kanth, Baskar Reddy, Bharathi Bai,
  Sai Kumar Naik, Shankar Naik, Sri Nischala, Sandya Rani, `/doctors/hindupur/orthopedic-doctors`); 4 the Pages report
  listed were already indexed (it lags).
- **Production data (admin Hospitals & Doctors, each read back from `/api/doctors/`, fee and availability unchanged):**
  #12 specialisation Nuro → Neurologist; #39 Dermatologist & Cosmehologist → Cosmetologist; #16 "Dr k Bharathi Bai BDS" →
  "Dr K Bharathi Bai BDS", "Cosmetic &implant surgeon" → "Cosmetic & Implant Surgeon"; #20 "C ASHOK REDDY" → "C Ashok Reddy",
  "General Physician," → "General Physician", city hindupur → Hindupur; #21 "A SWATHI" → "A Swathi", city → Hindupur;
  #32 "Dr SHANKAR NAIK" → "Dr Shankar Naik"; #4 "Dr. Hari krishna" → "Dr. Hari Krishna"; #36 "Naga sindhu" → "Naga Sindhu";
  #37 "sri Nischala" → "Sri Nischala"; #28 "D .R Bhargavi puridi" → "D.R. Bhargavi Puridi"; #24 "G.sri kranthi" →
  "G. Sri Kranthi". No page address changed. **Not changed:** Aravinda's hospital record still says city "hindupur" (admin
  has no hospital edit; the hospital's own Profile does). The pre-built titles Google reads refresh on the next website deploy.
- **Code:** `providerLabel` (and the sitemap copy, and the home page's and app's initials) treat "Dr.Name" with no space as
  already titled, so 4 doctors stop reading "Dr. Dr.Keerthi S"; their addresses lose the extra `dr-` (old links resolve by id).
  App PR mirrors it for the next release.
- **Tests:** web 764 (+2), backend unchanged; app 874. Red-checked against `HEAD~1` in both repos. Seen on a local build fed by
  the live doctor list at desktop and phone width.

## 2026-11-26 (later) — User Management: signups by day, who booked, promo use (ROADMAP 87b, `feat/admin-user-signups`)

- **Asked:** Vishnu: in User Management, how many registered today / yesterday and so on, how many of them booked, how many used
  a promo code and their count; find more gaps, ask, fix. **His answers:** quick buttons; booked = any booking; promo as a count;
  fix all four gaps (Shop filter, admins blockable, silent 500 cut, Overview's capped counts).
- **Built:** `/api/auth/users/` takes `joined` and `role` and returns `summary` (additive) plus `date_joined` / `promo_count` per row;
  BlockUserView refuses an admin. Page: period buttons, four cards, Joined and Promo columns, Shop, the 500 note. Overview's user
  cards read the server's totals.
- **Where:** in its own worktree, first stacked on #357 (both change Overview), then `main` merged in once #357 landed; the shared checkout had other sessions' branches checked out.
- **Tests:** backend 1581 (3 skipped), web 762, after merging `main` (#357 squashed, #359). Seen locally against a canned API at desktop and phone width, no sideways scroll.
- **Production:** nothing changed by the session.

## 2026-11-26 (wrap) — Priority 5% live, WALK_IN_ENABLED typo fixed, fallback removed

- **#356 (`deac158`) LIVE:** priority seat = fee + TokenWalla's 5% + GST, rounded to the rupee; pass visits skip the 5%; hospital form shows "You get ₹50. The patient pays ₹62." Backend +6, web +3, red-checked.
- **App #149 (`92dd394`) merged by Vishnu:** the same line on the app's doctor form; app 873, `tsc`/lint/export clean; in no build yet.
- **`WALK_IN_ENABLED`: `flase` → `false`** (13:49 UTC, Vishnu's words in session): the typo had failed every API build since 25 Nov 08:38. Walk-ins now OFF.
- **#358 (`db8de00`) docs** of the above. **#359 (`9e8c654`) LIVE:** verify's old-price fallback and the `priority_service` switch removed (0 of 26 doctors sell priority); backend 1570, red-checked.
- **Seen, not ours:** #357 (admin panel, another session in this same folder) live at `3b9a0d3`. GitHub billing fixed; both repos PUBLIC; Railway deployed `9e8c654` before `main`'s CI finished.
- **Production:** one change, `WALK_IN_ENABLED` above. Nothing else.
- **Repos stay PUBLIC (Vishnu, after the wrap):** #355 ("both repos private again") closed unmerged.

## 2026-11-26 (evening) — Priority old-price fallback removed (ROADMAP 86 follow-up)

- **Asked:** Vishnu: remove the old-price fallback. Checked first: the live doctor list still has 0 of 26 doctors selling priority, so
  no priority order at the old fee + GST price can be in flight or waiting in Paid no token.
- **Built (`chore/drop-priority-old-price-fallback` off `main` `3b9a0d3`):** verify no longer re-prices a priority order the old way;
  `compute_fee_breakdown`'s `priority_service` switch is gone (it only served the fallback); a pass visit still prices a seat as
  fee + GST. Backend 1570 (−2, 3 skipped, zero `graph.facebook.com`), web 754. Red-checked: ₹85 refused fails on `HEAD~1`.
- **Production:** nothing changed by the session.

## 2026-11-26 — Admin panel gaps (ROADMAP 87, `feat/admin-gaps`)

- **Asked:** Vishnu: mobile number on admin Reports, a missing admin button, find and fix admin panel gaps; asked questions first.
- **His answers:** patient's mobile plus the payer's when someone else paid; the missing button is a way back to Overview; fix all
  four gaps found (fake Settings, no On Hold filter, money card counting refunds, Reports silently cut at 500).
- **Built:** Reports Mobile column + search by number; Overview link first in the sidebar and phone strip; `/api/payment/reports/`
  returns `collected` (additive: booking payments PAID minus refunds, whole table) for a "Paid online, after refunds" card on
  Reports and Overview; On Hold filter; "showing the latest 500 of N"; Settings keeps only true, read-only details.
- **Tests:** backend 1572 (3 skipped), web 754, after merging `main` with #356. Seen locally against a canned API (no database), desktop and phone width,
  no sideways scroll on a phone. Reused: `daily_ops._money`, the server's existing `patient_mobile` / `user_mobile`.
- **Production:** nothing changed by the session.

## 2026-11-26 (later) — #356 LIVE after a Railway variable typo was fixed (`WALK_IN_ENABLED=false`)

- **#356 merged by Vishnu (`deac158`, 13:44:41 UTC).** Website (Vercel) live at once: the hospital form's "rounded to the rupee"
  line is in the live lazy chunk `82.4044edd9`. `main`'s CI green at 13:47:09.
- **The API did not deploy:** Railway's `tokenwalla` build FAILED at `collectstatic` with `ValueError: Invalid truth value: flase`.
  `WALK_IN_ENABLED` had been set to `flase` by hand on 2026-11-25 between 08:25 and 08:38 UTC (not recorded here then); the 08:38
  deploy of `ee11189` had already failed the same way, so every API deploy since was failing while the 08:25 one kept serving (with
  `WALK_IN_ENABLED=True` from 20 Nov). The two cron services built fine.
- **Production config, 2026-11-26 13:49 UTC (19:19 IST): `WALK_IN_ENABLED=false`** on the Railway `tokenwalla` service, set by the
  session through the Railway connector on Vishnu's words in the session ("WALK_IN_ENABLED=false"). Old value `flase` (read from
  Railway's failure diagnosis; the connector shows names only). Direction: **OFF**, the safe one: the website's hospital queue hides
  *Add walk-in*; `POST /api/bookings/walk-in/` still answers installed apps; a walk-in is ₹0, so no money either way.
- **Live:** Railway rebuilt `deac158`; `/health/` → `deac158c` at 13:50:13 UTC. No live doctor has priority on (0 of 26 in the public
  doctor list), so nobody has paid the new price yet and no old-price priority order could be in flight.
- **Repos:** both `tokenwalla` and `tokenwalla.app` are PUBLIC (checked 13:5x), whatever #355 says. App #149's CI still refused
  over billing after three re-runs while the web runs went through.

## 2026-11-26 — Priority seat: TokenWalla's 5%, paid by the patient, rounded to the rupee (ROADMAP 86)

- **Asked:** Vishnu: TokenWalla should keep about 5% of the priority fee. **His calls:** the patient pays it on top (the hospital still
  gets all of its fee), and the seat's add-on is rounded to a whole rupee.
- **Built (`feat/priority-service-fee`):** `fees.py` `PRIORITY_SERVICE_RATE` 5%; add-on = fee × 1.05 × 1.18 rounded to ₹1, our part in
  `platform_fee`, payout unchanged. ₹50 seat: patient ₹85 → ₹88 total (add-on ₹59 → ₹62). Verify falls back to the old price for a
  priority order opened before the deploy. Web and app read the price from the server: no change there, no contract change.
- **Gaps, Vishnu's answers:** nearest rupee; the 5% refunds like the platform fee; checkout keeps one number; the website's Edit Doctor
  form now says "You get ₹50. The patient pays ₹62." (screenshotted locally at desktop and phone width against local SQLite).
- **Gap check, Vishnu's answers:** pass visits skip the 5% (otherwise `platform_fee > 0` would make a pass visit with priority earn
  the staff ₹7); the app's doctor form gets the patient price too (app PR); the receipt keeps the 5% inside Platform Fee.
- **Checked:** backend 1570 (3 skipped, `-v 2`, zero `graph.facebook.com`), web 744. Red-checked against `HEAD~1`: 9 backend tests fail on
  the old pricing, the old-price verify test fails without the fallback, the form test fails on the old form.
- **Production:** nothing changed by the session.

## 2026-11-25 (wrap) — #353 live, vc65 uploaded

- **#353 merged by Vishnu (`293a4fe`, 07:17 UTC), LIVE:** `/health/` → `293a4fe4`; `main`'s CI green; none of the website's 47 JS files
  contain "Available Today" any more, and the live doctor page (Dr M. Amarnath Reddy) says "Available". Branch tip = what landed (0-file diff).
- **App #147 (vc65 tally row) merged by Vishnu (`6148701`). vc65 (1.14.0) uploaded to Play by Vishnu** (reported in session); `/api/app-version/`
  still says `1.13.0` until he sets `APP_LATEST_VERSION` after Play shows it live. App #148 marks the tally row uploaded (open, docs only).
- **Release notes given** for Play (English, 414 of 500 characters; self check-in left out because it is off).
- **Both repos still PUBLIC** at wrap; safe to make private now (all merged, CI green).
- **Production:** nothing changed by the session.

## 2026-11-25 (later) — Audit of the week before promotions; vc65 (1.14.0) built

- **Asked:** Vishnu: check every feature built this week, UI and how it works, before the final app build for promotions.
- **Checked:** backend 1564 (3 skipped, `-v 2` with zero `graph.facebook.com`, on #352's branch), web 740, app 870 (`tsc`, `expo lint .`,
  `expo export`, expo-doctor 18/18); every field and endpoint vc65 reads exists on the live API; tokenwalla.com read-only. Nothing broken.
- **Fixed:** app #146 (`b567ff1`, merged on Vishnu's "fix those gaps and then build"): no microphone permission, version 1.14.0. Web
  `fix/doctor-available-label`: "Available", not "Available Today" over a day of Closed slots. Both red-checked against `HEAD~1`.
- **Found, Vishnu's:** the Monday staff WhatsApp has never sent (`WHATSAPP_TEMPLATE_STAFF_WEEKLY` is on the API only, the send runs in
  `payouts.cron`); neither cron has `SENTRY_DSN`; the Fast2SMS key in public history is still unrevoked; refunds still unconfirmed.
- **vc65 (1.14.0) built** from app `main` `b567ff1` (EAS `945f4525`), November's 5th, on Vishnu's "Build now (Nov's 5th)". `.aab` 74,815,610 bytes,
  SHA-256 `ab03977b…81d0d9`, same signing cert as vc55–vc64; `RECORD_AUDIO` absent from the merged manifest (present in vc64). Tally app #147.
  **Vishnu:** upload to Play, then `APP_LATEST_VERSION=1.14.0`.
- **Production:** nothing changed by the session. Read-only: Railway variable NAMES of the three services (connector, values redacted),
  public API GETs, live site pages.

## 2026-11-25 — Influencers can change their own promo code; CI unblocked by a public window

- **CI:** GitHub billing still unpaid. Vishnu made the web repo public so Actions ran: #350 and #349 went green. **#350 merged
  (`299d85f`), live**: API `/health/` → `614d5b61`. #349 closed: its lines were already on `main` via #351. Repo was still
  public at wrap (and so was `tokenwalla.app`): switch both back to private once this PR's CI and its `main` run are green.
- **Influencer code change (`feat/influencer-edit-code`, ROADMAP 81).** Vishnu's calls: any time, live at once, pending and approved
  (not rejected), no admin approval; the old code keeps working for the same person and is never anyone else's.
  `InfluencerOldCode` (migration `0002`, additive); `POST /api/influencers/me/code/` (row locked, IntegrityError → "taken");
  `find_active` checks old codes for an ACTIVE owner; `make_code` skips old codes; `me/` and admin list gain `old_codes`.
  Partner page: Change code (pending sees the code, "works once you are approved"); admin card: "Changed from X (still works)".
  Uses, commissions and order tags key on the influencer id, so a change resets nothing. No app change.
  Tests: `influencers/tests_change_code.py` (+11), web +4 (`Partner.test.js`, `Influencers.test.js`). Backend **1564** (3 skipped), web **740**.
  Seen locally at 375 px and desktop: a blocked code refused in plain words, CREATORTEST → CREATOR26 with the old code listed.
- **Production:** nothing changed by the session.

## 2026-11-24 (night) — App screen check: 3 fixes open; CI blocked by GitHub billing

- **Checked** on Expo web against a local API (all flags on, WhatsApp/SMS blanked, seeded tokens removed after): patient home,
  My Bookings, Share my queue (family message names the person), checkout (promo refused / ₹21 / uses left, pass hides promo),
  hospital queue, Payments, Analytics, Profile (self check-in switch on and off), signed-in devices. All working apart from the three below.
- **App #144 (open):** doctor page and Reschedule follow each doctor's own cutoff via the server's `too_soon` (`utils/booking.ts:
  isSlotClosed`); live had 6 doctors at 1h and 2 at 24h. Closed slots say "Closed" (4 languages). Plus the selected day pill's count,
  invisible white-on-pale since July. 4 new tests fail on `HEAD~1`; jest 865.
- **Web #350 + app #145 (open):** with `STAFF_NAMED_ONLY` on, stop asking for the hospital UPI; card shows figures with staff, "add your
  staff" with nobody. `/hospitals/<pk>/incentive/` gains `named_only` (additive). App Payments also says each person is paid at their own
  UPI once staff are added (the website already did). Red-checked; backend **1553** (3 skipped), web **736**, app **861**.
- **CI blocked:** every job in both repos since ~10:40 UTC 24 Nov is refused by GitHub for billing ("recent account payments have
  failed"). Not a test failure. Vishnu's fix; then re-run.
- **Production:** nothing changed. Read-only: the public doctor list (cutoff counts).

## 2026-11-24 (late) — Staff rewards show the moment a token is completed (ROADMAP 85d)

- **Asked:** Vishnu: after a token is completed with a staff name picked, staff saw no earnings and admin showed nothing for them.
  Cause: every screen read only `StaffIncentive`, written by `run_daily_payouts` at 20:30 IST (and not at all while Railway was unpaid).
- **#343 (`7f12338`):** `waiting_rewards()`; admin Hospital Staff shows "+₹X just completed"; My earnings' period chips count them.
  A no-UPI payee reads "add a UPI to move it to Owed" (Codex).
- **#345 (`6aa7318`):** the hospital card (web Payments tab + the app's card) and My earnings' Waiting to be paid, day lists and next
  payout date; admin sees rewards held for a name (with the last day) and can name them, and can Move to a just-completed one;
  ranking counts them; Today and the desk toast use the saved rate; "tonight", not "8:30 pm"; a missed-run warning on Hospital
  Staff and Daily Ops (`staff_rewards_not_recorded`, shared `missed_run()`).
- **#348 (`28a3f2c`):** My earnings says "Updates as soon as a patient is done…" and re-reads every 30 s while open. These two commits
  were pushed after #345 was squashed, so they missed it; found by grepping the live chunks.
- **App #143 (`e879fec`):** the same wording on three screens, text only, rides vc65.
- **Display only:** payouts, mark-paid and the nightly run untouched; no migration; additive fields only. Not yet seen on real data.
- **Proof:** backend **1552** (3 skipped, `-v 2` with zero `graph.facebook.com`), web **733**, app **857**; every change red-checked against
  `HEAD~1`; checked at desktop and 375 px against a stub API. **Live:** `/health/` → `28a3f2cd`; new text in chunk `82.8585afb9`.
- **Guard false positive (twice):** the production guard read a GitHub review-reply flag in the same shell line as an ordinary
  push as a force-push. No force-push happened; the steps ran as separate commands.

## 2026-11-24 — Wrap (evening): three gaps closed, Google closed, all live

- **Merged and live:** web #346 (`9d63911`, API deployed within a minute): a token booked for family gets Share my queue (message names who it's for; the page shows no names), the promo check says how many bookings are left (`uses_left`, additive; installed apps show it), each self check-in pushes the hospital. App #142 (`bb44934`): the family wording, for vc65. #346 needed `main` (#345) merged in: only the CLAUDE.md count line clashed.
- **Proof:** 9 new checks fail on `HEAD~1` (7 backend, 1 web, 1 app). Full suites: backend **1552** (3 skipped), web **732**, app **854**, `tsc` clean, `expo lint .` 0 errors.
- **Google "asked again": closed.** Vishnu's link row was made today, and the same Gmail then signed straight in.
- **Found:** the app's main checkout sat on an old branch, so the app looked like it still had a 60s Resend (app #136 had already merged). Now a memory: read app code from `origin/main`.
- **Not done:** vc65 not built (November's 5th upload, approved, waiting for Vishnu's "build").

## 2026-11-24 — Wrap: self check-in, Share my queue, promo ×5 live; Google link confirmed

- **Merged (website):** #341 (`b1172aa`): self check-in behind `SELF_CHECKIN` (off), Share my queue, web reward card, empty hospitals hidden, cron docs. #341 was merged at `773463e`, before the promo ×5 commits were pushed, so they went in #342 (`886a112`), with Google sign-in's shop wording. API live on `886a112` (read back from `/health/`).
- **Merged (app):** #141 (self check-in tag and switch, Share my queue, pass lines on Cancel). With #136–#140 it waits for **vc65**, not built yet (November's 5th upload, approved by Vishnu in session).
- **Checked live, read-only:** 19 hospitals listed, all with doctors; self check-in answers `enabled: false`; a bad Share link answers `done` with nothing else; Google sign-in configured on the API and in the website's chunks.
- **Google "asked again":** Vishnu found a link row made today at 13:05 IST, so linking works. To close: sign in again with the same Gmail.
- **From Vishnu:** Sri Sarwodhaya field day dropped (self check-in is off); Meta `staff_incentive_weekly` is live.
- **Counts:** backend **1519** (3 skipped), web **722**. Docs-only commit; suites not re-run.

## 2026-11-22 — Wrap: Railway move done, vc64 live, refund block unclear

- **Merged 2026-11-21:** #328 (stale ROADMAP headings), #329 (Railway config files deleted), #330–#333 (docs), app #135 (vc64 tally). Every one was docs or file deletion: no code, no migration, no API contract change.
- **Production (all by Vishnu, read back by the session):** all three Railway services on dashboard settings (14b); `STAFF_INCENTIVE_ENABLED` on both crons; vc64 live on Play; `APP_LATEST_VERSION=1.13.0`.
- **Refund block:** booking 47 was completed on the 22nd, so no refund is owed on it. Whether Razorpay lifted the block is unproven: no refund ran through our server between 14:12 IST on the 21st and 07:30 IST on the 22nd. Sentry's 5xx email will catch the next failure.
- **Counts unchanged:** backend 1457 (3 skipped), web 679 (both suites run on 2026-11-21 before #329's commit).

## 2026-11-24 — `STAFF_NAMED_ONLY` turned ON (API); promo codes kept on

- **Production config, 2026-11-24 ~05:09 UTC, by Vishnu:** `STAFF_NAMED_ONLY` = `True`, a new variable on the API service `tokenwalla` (it did not exist before, so it read as off). Set in the Railway dashboard by Vishnu; the session read back the name (not the value) through the Railway connector, and the API redeploy `d7a404de` finished at 05:10 UTC.
- **What ON means:** no "main desk" in the desk picker. A completed visit that earns ₹7 with nobody named is held until someone is named, up to 30 days, then dropped at ₹0. Hospitals with no staff added stop getting that ₹7 to their own UPI. Installed apps older than app #140 still offer "main desk": that pick is held and can be named on the website's "rewards need a name" card.
- **`payouts.cron` too, 2026-11-24 ~05:12 UTC, by Vishnu:** `STAFF_NAMED_ONLY` = `${{tokenwalla.STAFF_NAMED_ONLY}}` (it was missing, so the nightly `run_daily_payouts` would have read off and paid unnamed visits to the hospital). Session read the name back through the Railway connector. The reminders cron doesn't read it.
- **`INFLUENCER_CODES_ENABLED` stays on** (Vishnu, 2026-11-24). Live `/api/payment/pass/` says `promo_codes_enabled: true`, so checkout shows the promo box.

## 2026-11-24 — Merged 23–24 Nov: OTP wait, promo box, no main desk; Railway stopped deploying

- **Merged (website):** #335 OTP Resend 10s/15s/30s/60s (`c95ac9c`), #336 promo box hidden while codes are off (`a3ffcb0`), #334 22 Nov wrap (`399f24a`), #338 no main desk behind `STAFF_NAMED_ONLY`, default OFF (`e86829c`), #337 ROADMAP 85 (`29fb4d1`). #336 and #338 hit ROADMAP/CLAUDE.md conflicts only; fixed by merging `main` in, suites re-run (backend 1476, 3 skipped; web 690).
- **Merged (app):** #136 OTP wait, #137 promo box, #138 reward card, #140 no main desk (#139 had landed on `feat/reward-card`, not `main`, so it was re-opened as #140). All JS only; they ship with the next production build.
- **Website LIVE:** every change found in tokenwalla.com's chunks.
- **API NOT live until this PR deploys:** Railway made no deployment after `570ec0d` (2026-11-21 17:02 UTC); none built, queued or failed for any merge since. Service source was correct (`main`, root `backend`, no CI wait). Vishnu paid Railway on 2026-11-24, and this docs PR is the push that checks deploys run again. Until the API deploys the website behaves as before: 60s Resend, no promo box, main desk unchanged.
- **`STAFF_NAMED_ONLY` not set** on Railway (off). Before turning it on: tell hospitals with no staff added, and wait for the app half to be in a store build.
- **Counts:** backend **1476** (3 skipped), web **690**. Docs-only commit; suites not re-run.

## 2026-11-21 — App vc64 (1.13.0) uploaded; `APP_LATEST_VERSION=1.13.0`

- **By Vishnu (reported in session):** vc64 / 1.13.0 uploaded to Google Play and **live** (past review), and `APP_LATEST_VERSION=1.13.0` set on Railway. Read back from `/api/app-version/`: `latest_version 1.13.0`, `min_version` empty, so the update prompt is a nudge and nobody is forced.
- vc64 carries offer prices, the promo-code box, and the Play portrait-screen fix (app #129–#132). App #133 (Add walk-in) and #134 (near-slot text, refund wording) are in no build yet; they ship in the first December build. November's releases are used up (4 of 2, the extra ones on Vishnu's go-ahead).
- Tally: app PR #135.

## 2026-11-21 — `STAFF_INCENTIVE_ENABLED` added to both cron services

- **Found:** the two cron services never had `STAFF_INCENTIVE_ENABLED`, so they read it as off. `close_stale_bookings` (reminders cron) stamps `incentive_rate=current_rate()` on each booking it auto-completes, so **every auto-closed paid booking was stamped ₹0 for staff while the flag was ON on the API.** `run_daily_payouts` also falls back to the flag for unstamped (pre-2026-11-18) bookings. Probably since the stamp shipped (2026-11-18). How many bookings were affected is unknown: a session can't query production.
- **Production config, 2026-11-21 ~16:30 UTC, by Vishnu:** `STAFF_INCENTIVE_ENABLED` = `${{tokenwalla.STAFF_INCENTIVE_ENABLED}}` (a reference to the API's value, which Vishnu reports is `True`) on `send_appointment_reminders` (redeploy `aa175fbd` SUCCESS 16:31 UTC) and `payouts.cron` (redeploy `c5eb056d` SUCCESS 16:32 UTC). Because it's a reference, flipping the API's flag now switches the crons too. The session confirmed the variable name on both services; it didn't read the values.
- **Not needed on the crons (checked in code):** `PASS_ENABLED` (only checkout reads it; it just prints a log warning) and `INFLUENCER_CODES_ENABLED` (the nightly commission step runs whatever it says).
- **Closed the same evening:** Vishnu found no COMPLETED bookings dated on or after 2026-11-08, so nobody is owed. User `9999999999` doesn't exist (Django admin: 0 users).

## 2026-11-21 — Railway config files deleted; all three services on dashboard settings (ROADMAP 14b done)

- **#329 → `4facda6`:** deleted `backend/railway.json`, `railway.cron.json` and `railway.payouts.cron.json`. #328 (`e7692ca`) fixed three stale ROADMAP headings first.
- **Order learned the hard way:** Railway locks dashboard fields while a Config File path is set, and a `railway.json` in the service folder is still read with the path cleared. So Start and Pre-deploy could only be set after the deletion. ROADMAP 14b records the corrected order.
- **Production config, 2026-11-21, all typed by Vishnu in the Railway dashboard** (the session read each back read-only through the Railway connector and changed nothing):
  - API `tokenwalla`: Config File cleared; Root `backend`; Build `python manage.py collectstatic --no-input` (was `bash build.sh`); Start the gunicorn line; Pre-deploy `migrate && createcachetable tw_cache_table && create_admin_user` (replaced an old line that reset user `9999999999`'s password). Deployed 14:29 UTC.
  - `payouts.cron`: Config File cleared; Build empty; Start `python manage.py run_daily_payouts`; schedule `0 15 * * *`; restart Never. Deployed 14:43 UTC.
  - `send_appointment_reminders`: Config File cleared; Start the four commands; schedule `*/10 * * * *`; restart Never. Deployed 14:47 UTC.
- **Verified in the logs:** API pre-deploy `No migrations to apply`, `/health/` → `4facda69`; reminders ran 15:40–16:11 UTC every 10 minutes; payouts ran 15:00 UTC (`Ledgered 0`).
- **Slips, none harmful:** two API builds failed on `bash build.sh` and on a cron path in Root Directory; the reminders service ran `run_daily_payouts` once at 14:40 UTC (0 rows written), so no reminders ran 14:40–14:47.
- **Vishnu to do:** check user `9999999999` in the Django admin (change its password or deactivate it).
- **Counts unchanged:** backend 1457 (3 skipped), web 679. Docs-only commit; suites not re-run.

## 2026-11-21 — Website Sentry live (#326)

- **Built (#326 → `da60523`, LIVE):** `src/services/errorReport.js` loads `src/services/sentry.js` (`@sentry/react` 11.11.0) as its own chunk only when `REACT_APP_SENTRY_DSN` is built in. It reports a screen that crashes, any uncaught error, and a request or token refresh that never reached the server (one grouped issue). A 5xx stays the backend's to report. No IP, user, query strings, console lines, tracing or replay. `main.js` +0.2 KB; the SDK is a 33 KB chunk loaded after start. Web +10, red-checked; Codex's one finding (the token refresh bypassed the interceptor) fixed in the PR.
- **CI snag, fixed in the PR:** local npm 11 dropped tailwind's optional `yaml` lock entry and CI's npm 10.8.2 refused `npm ci`. Restored from main (memory: npm11-lockfile-breaks-ci-npm10).
- **Production config, 2026-11-21 (before the 13:20 UTC merge, as Vishnu reported it): `REACT_APP_SENTRY_DSN` set on Vercel → `tokenwalla`, Production only, by Vishnu.** The session checked the name and target only (Production, has a value), not the value. Sentry project `tokenwalla-web` (React, errors only) and its email alert were made by the session in Chrome.
- **Verified live:** tokenwalla.com's `main.js` carries the DSN and no SDK; the Sentry chunk loads; the running client reports to project `tokenwalla-web` (id `4512469888204800`), `sendDefaultPii` false, tracing 0. No test event sent, so the email itself is unproven until the first real one.
- **Counts:** backend **1457** (3 skipped), web **679**.

## 2026-11-21 — Shop Cancel failing: Razorpay refused refunds; every failed button now reaches Sentry

- **Diagnosis (live logs, read-only):** a shop's Cancel on booking 47 failed twice at 14:12 IST. Razorpay answered **"Access is forbidden"** to both listing and creating the refund on `pay_U2lKLdJQL7axr4`, while orders, payment fetches and the webhook still worked. Refunds on 17 and 19 Nov had worked. This is an account-side refund block, not our code. **Vishnu takes it to Razorpay.** Booking 47 is still CONFIRMED, nothing refunded. Every cancel that owes a refund fails until it's lifted; ₹0 ones still work.
- **Fixed (#323 → `c6e3894`, LIVE):** a failed refund's message said "Please try again", which can't help while refunds are blocked. Now: "We couldn't refund this right now, so the booking is still active. Please try later or contact TokenWalla support." Shop, web and app all show the server's text. Red-checked.
- **Built (#324 → `74f94b6`, merged 09:27 UTC):** `tokenwalla/error_alerts.py` logs every 5xx the API answers on `tokenwalla.errors`, because Sentry ignores Django's own "Bad Gateway" line and 17 handled 5xx paths were silent. Method, path and status only. Backend +5, red-checked.
- **Production config, 2026-11-21 (~09:24 UTC, as Vishnu reported it): `SENTRY_DSN` set on Railway → `tokenwalla` by Vishnu** (a secret, his step). The session made the Sentry project `tokenwalla-backend` in the `tokenwalla` org and added *A new issue is created* and *A resolved issue regresses* to its email alert. Not verified: an event actually arriving (none forced in production).
- **Counts:** backend **1457** (3 skipped), web **669**.

## 2026-11-21 — Web + app cross-check: refund wording, "Head to the clinic" in the app, dead code (wrap)

- **App (#134 → `0d17fec`, merged, in no build):** My Bookings said "You're next! Head to the clinic" hours before the slot; web fixed it in #320, the app was missed. Now `nearSlot()` (`utils/booking.ts`, web's tests copied) shows the slot time until the last 30 minutes. +5 helper tests, +2 screen tests with only `Date` faked; the screen tests fail on `HEAD~1`.
- **Both:** Cancel said "Refund in 5–7 days" (and the app's confirm "Refunds are processed within 5–7 business days") even under 2 hours, where nothing is refunded. Now "Part refund if 2+ hrs before slot" (app: 70/60/50%, none after). #314 had fixed only the toast.
- **Web (#321 → `0b8780a`, LIVE):** doctor page "Refundable if cancelled 2hrs before slot" → "Part refund if cancelled 2+ hrs before slot" (4 languages; the app already said "Part refund"); admin Support page's made-up numbers (+91-9000000001…) → the real +91-7286995933, real admins only (`Support.test.js`). 3 tests fail on `HEAD~1`.
- **Dead code removed:** web `tokenwalla.permissions.IsOwnerOrAdmin`; app `getStoredNotifications`, `_resetUpdatePromptForTests`, the `CenterKind` type. Scans found no unused files in either repo and no other unused exports.
- **Checked, no bug:** payment create-order / verify / retry, book-for-someone-else, fee constants (₹26 / ₹40) match across backend, web and app.
- **Live check:** `/health/` → `0b8780a3`; the live bundle plus all 42 lazy chunks carry the new strings, and the old ones and fake numbers are gone. Pages not opened in a browser.
- **Counts:** backend **1452** (3 skipped), web **669**, app jest **824**; app `tsc`, `expo lint .` and `expo export --platform android` clean.

## 2026-11-20 — Money-path walk, the cancel toast, and walk-ins back behind a flag (wrap)

- **Money path walked as a patient** (local, Razorpay test keys, WhatsApp/SMS blanked): promo booking ₹21.00, FULL ₹500 + pass ₹540, paid pass visit ₹500, two cancels (₹8.15, ₹309.72). Every row matched `fees.py` / `refunds.py`. ROADMAP 83.
- **Fixed (#314 → `a6286ee`, LIVE):** My Bookings' cancel toast always said a refund was coming; it now shows the server's amount or "No refund was due", plus the pass line. `MyBookings.cancelRefund.test.js` +5, red-checked against the old code.
- **Specced, parked (ROADMAP 84):** Share my queue. Three code readers + three adversarial reviewers; parked because no desk runs its whole queue through TokenWalla (Vishnu: "No, paper tokens").
- **Built (#315 → `7e774bd`, LIVE):** *Add walk-in* restored on the website's hospital queue, shown only while `WALK_IN_ENABLED` is on; the queue response gains `walk_in_enabled` (additive). Backend +2, web +8, red-checked. `WALK_IN_ENABLED` added to the CLAUDE.md flag table at Vishnu's request.
- **Counts on `main` `a6286ee`:** backend **1451** (3 skipped), web **649**.

## 2026-11-20 — Front-desk Add walk-in switched ON (`WALK_IN_ENABLED=True`)

- **Production config, 2026-11-20 (~09:40 UTC / ~15:10 IST, as Vishnu reported it in the session): `WALK_IN_ENABLED=True`** on the Railway `tokenwalla` service, **set by Vishnu in the dashboard** right after merging #315 (`7e774bd`, 09:37 UTC). The session asked first ("After you merge #315, should I turn WALK_IN_ENABLED on?" → "Yes, after merge"), but its read of the current value was blocked by permissions, so it handed the change over instead of setting it, as on 2026-11-15. Direction: **ON**. Every hospital's website queue now shows *Add walk-in* (it is one switch for all hospitals, not per hospital); a walk-in token is ₹0 with no payment, so no money moves. Off again = set it to `False` or delete it.
- **Why:** to move a pilot desk (Sri Sarwodhaya first) off paper tokens, so a whole day's queue can run through TokenWalla. That is also the condition that unparks ROADMAP 84 (Share my queue).
- **Not verified by the session:** the old value (almost certainly unset = off), the exact time, and the button on the live site. `/health/` moved from `32253b0` to `7e774bd7` minutes later, so the deploy of #315 is live; the button itself was not seen on the live site (it needs a hospital login).

## 2026-11-20 — An influencer can no longer use their own code

- **Found** while checking the influencer features locally: the code check accepted the influencer's own code, so on their own first booking they got ₹5 off and then earned the ₹5 commission (about ₹10 out on one visit).
- **Fixed** in `influencers/utils.py: promo_problem`, the one place create-order and the code check both use: refused as `promo_own` ("You can't use your own code.") for the influencer's account, and for a token booked for their number. +3 tests, red then green; full backend 1449 pass.
- **Not covered:** one person with a second account and number can still use a code once. Stopping that needs more than a rule.

## 2026-11-20 — Unused code removed from the website

- **Removed:** `src/reportWebVitals.js` (CRA default, never imported), `src/componets/LegalPages.js` (the Terms/Privacy/Refund pages live in their own files; nothing imports it), `src/services/bookingService.js` (four helpers nothing calls) and the `html5-qrcode` dependency (the QR scanner uses `jsqr`).
- **Cross-checked:** a script for files nothing imports, a repo-wide search by name (only WORKLOG/ROADMAP notes mention them), a search of every export, and a before/after production build: the output is byte-identical (`main.26c2254c.js`, same total JS size), so patients download exactly what they did before. Web 636 tests pass.
- **Left alone on purpose:** the app's unused-looking packages (`expo-haptics`, `expo-symbols`, `expo-system-ui`) and the ones expo-router needs as peers. Removing a native module changes the store build, for almost no gain.
- **Honest note:** Google's "unused JavaScript" is about what the bundle ships, not source files. Removing orphan files can't change that; it is about the size and splitting of the main bundle (~665 KB, 183 KB gzipped).

## 2026-11-20 — Stray `node_modules` link and `test.db` taken out of git

- **Found:** #304 committed a `node_modules` symlink that points at itself and an empty `backend/test.db`. Merging `main` into any checkout swapped its real `node_modules` for the broken link (web tests then printed nothing until `npm ci`). Cause: `.gitignore` had `node_modules/`, which matches directories only, so a symlink slipped past it.
- **Done:** both files removed from git; `.gitignore` now has `node_modules` and `backend/test.db`. CI writes its own `test.db` (`DATABASE_URL=sqlite:///test.db`), nothing reads the committed one. No code touched.
- **After merging:** anyone whose `node_modules` was replaced runs `rm node_modules && npm ci`.

## 2026-11-20 — Influencer promo codes, slices 2 and 3 (ROADMAP 81)

- **Built:** slice 2 (`feat/influencer-onboarding`): `register/`, `apply/`, `me/` endpoints and the private `/partner` page. Slice 3 (`feat/influencer-admin`): `list/`, `<id>/review/`, `payouts/`, `payouts/mark-paid/` and `src/ADMIN/Influencers.js` (sidebar entry with a pending badge). No migration beyond slice 1's.
- **Proof:** backend **1446** OK (3 skipped, +22), zero `graph.facebook.com` lines in `-v 2`, `makemigrations --check` clean; web **635** (+14). Red-check: the 10 admin tests fail against the previous views and urls. Looked at locally (throwaway sqlite) at desktop and 390px: `/partner` signed out and as a dashboard, the admin Pending and Payouts tabs (the first table version hid Approve and Owed on a phone, so both lists are cards).
- **Not done:** link-click counts; a payout request button (admin pays when owed is ₹100 or more); a real Razorpay payment. Still dark: `INFLUENCER_CODES_ENABLED` is not set on Railway.

## 2026-11-20 — Influencer promo codes, slice 1 (ROADMAP 81)

- **Asked by Vishnu (in session):** influencers share a code; a patient's first booking with it is ₹5 off and the influencer earns ₹5.
- **Built (branch `feat/influencer-codes`, not merged):** `influencers` app (`Influencer`, `InfluencerCommission`), `fees.py` `influencer` flag (₹4.24 off the platform fee, like the shop discount), create-order `promoCode` judged server-side and tagged, verify rebuilds the price from the tags, `Payment.influencer` + `influencer_discount` (`payments.0022`, additive), nightly commission at COMPLETED (one per booking and per patient), `POST /api/influencers/check-code/`, the promo box on checkout.
- **Proof:** backend **1424** OK (3 skipped, +25), zero `graph.facebook.com` lines in `-v 2`, `makemigrations --check` clean; web **621** (+4). Red-check against the previous payment code: every new test class fails there except the "price unchanged" guards. Checked locally against a throwaway sqlite database: ₹25.37 → ₹20.37 on desktop and a 390px phone, a bad code shows "This promo code is not valid."
- **Not done:** registration page, influencer dashboard, admin page, Mark paid (slices 2 and 3). The Razorpay popup and a real payment were never run (no test keys here). `INFLUENCER_CODES_ENABLED` is not set anywhere.
- **Found:** `node_modules` is committed as a symlink to a path on Vishnu's Mac (since #304); `npm ci` turns it into a real directory and shows it as deleted. Not touched.

## 2026-11-17 — Unrequested OTPs to Vishnu's brother: Google Play's test robots (ROADMAP 75)

- **Merged and live:** #284 → `258dbfa` (Railway deploy SUCCESS 06:02 UTC).
- **Vishnu did (said in session, 2026-11-17):** `OTP_NO_SMS_NUMBERS` set on Railway `tokenwalla`. Play Console → App access was **not** changed (he couldn't open it, and left it). **This is a production variable change, recorded here as the rule asks:** set by Vishnu himself (not by a session, it is not in the flag table), value = the brother's number (`...8622`), so his OTP login and Forgot password are off until it's removed, before the 06:16 UTC deploy `870447e`, which is SUCCESS with nothing staged. Not read back by the session.
- **Reported by Vishnu:** his brother got about 9 OTPs without touching his account (same number as item 27, `...8622`).
- **Found (production logs, read-only `get-logs`; no database, no Railway change):** 8 requests on 10 Nov (`74.125.209.x`), 8 on 12 Nov and 12 on 16 Nov (`74.125.215.x`): 10 SMS on the 16th, then the 10/day cap refused 2. All with the Android app's `okhttp/4.12.0` user agent from Google's address space, each burst following a Play upload (vc56, vc59), and a wrong code typed on the 16th. That is Google Play's review and pre-launch robots signing in with his number. It is not in the app's code (searched `tokenwalla.app`), so it is almost certainly the **Play Console → App access** login. Every server cap held.
- **Built:** `OTP_NO_SMS_NUMBERS` (backend `a5e38ba`). A listed number gets "OTP sent." but is never texted, spends no send cap and gets no code, so OTP can never pass for it. It signs in with its password. Default empty = no change.
- **Proof:** backend **1308** OK (3 skipped, +8 in `users/tests_otp_no_sms_numbers.py`), zero `graph.facebook.com` lines in `-v 2`, `makemigrations --check` clean; web **577** (no JS touched). Red-check against `HEAD~1`: 4 of the 8 fail without the change (the other 4 pin behaviour that must not change).
- **Not done / Vishnu's (before uploading vc60):** Play Console → App access: replace his brother's number with a test account he controls, with a password, and the note "Sign in with the password. Do not tap Get OTP"; register that account; then set `OTP_NO_SMS_NUMBERS=<that number>` on Railway (not in the flag table, so not a session's to set). No app change, no `/api/payment/*` or `/api/bookings/*` change.

## 2026-11-16 (evening) — App vc60 / 1.11.0 built (November's 3rd release)

- **Decided by Vishnu (in session):** vc59 (1.10.0) was uploaded to Play, so November was 2 of 2; he gave the explicit go-ahead for a 3rd ("Yes, build 3rd") instead of waiting for December 1.
- **Merged (app):** #114 (`a382b13`, the password eye stays inside the field beside Get OTP: `minWidth: 0` on the input in patient login, hospital login, register and Huser; red-check 4 failing on the old source), release #115 (`32e80df`, 1.11.0, and vc59 tallied as uploaded).
- **Built: vc60 / 1.11.0** from app `main` `32e80df` (EAS build `7ebf2999`). File `~/Desktop/app/releases/tokenwalla-1.11.0-vc60.aab`, 74,000,333 bytes, SHA-256 `e2631d9d…84bbf0`; baked version 1.11.0, Railway API, publishable live key, Sentry; signing cert the same as vc55–vc59. Ships app #110–#114. Tally PR app #116 (open).
- **Proof:** app jest **761**, `tsc`, `expo lint .`, `expo export --platform android`, expo-doctor 18/18, no dev URLs; login, home and doctors list on Expo web at 360px (en + te) and desktop. Live `/health/` = web `main` `faf0c0e`, and `/api/doctors/` already returns `booking_count` and `view_count`.
- **Not done / Vishnu's:** upload vc60 to Play (release notes given in session); then `APP_LATEST_VERSION=1.11.0` on Railway; merge app #116. **Not seen:** any device run; a native reader for the hi/te/kn shop-link lines. November is now 3 of 2, so the next production build waits for December.

## 2026-11-16 — Medical stores join the shop login (web #274, app #113)

- **Decided by Vishnu (in session):** a medical store gets the stationery deal unchanged (₹5 off, `SHOP_DISCOUNT_ENABLED`, doctor tokens only); one sign-up page with a type choice; the app gets a link to the website, not a shop login.
- **Merged and live: web #274** (ROADMAP 72d, merge `6650f03`, 2026-11-16 13:41 UTC). `ShopProfile.shop_type` (`stationery` | `medical`, migration `shops.0003`, `db_default='stationery'`); register takes it (missing = stationery, bad = 400); `me/` and the admin list return it. Web: "Register your shop" with a Stationery / Medical store choice, the login link, the dashboard ("Medical store · Hindupur"), the Pay step's "Medical store discount", the admin Type column. No money path, order tag or `/api/payment/*` / `/api/bookings/*` change.
- **Merged: app #113** (`af50759`): "Stationery or medical shop? Register here →" on the login screen opens `www.tokenwalla.com/shop/register`. In no build; waits for December (November is 2 of 2). The hi/te/kn lines were written by the session and need a native reader.
- **Proof:** backend **1292** OK (3 skipped), zero `graph.facebook.com` lines in `-v 2`; web **510**; app jest **757**, `tsc` and `expo lint .` clean; `makemigrations --check` clean. Red-check against the pre-change source: backend 2 failing, web 6, app 1. Seen on localhost at desktop and 375px: the sign-up, the login link, a local test medical store's dashboard; the app login on Expo web. The admin Shops table was checked by tests only.
- **Live check (read-only):** `/health/` → `6650f037`; "Type of shop" is in the live bundle's lazy chunk.
- **No production change by a session.** Local only: migrated the local SQLite, added a test shop "Sai Medicals (test)" (mobile 9000072004, throwaway password) to see the dashboard; it is still in the local database.
- **Also merged today, another session:** #275 (ROADMAP 73, admin Hospital Staff page, `d166b0c`).

## 2026-11-15 — Stationery shop live, shop discount switched ON (web #271)

- **Merged and live: web #271** (ROADMAP 72, merge `394cbc1`, merged 2026-11-14 14:33 UTC). Live API `/health/` → `394cbc1d`. Approved stationery shops book doctor tokens for walk-in customers from `/shop`; the booking lands on the customer's own account; only the shop can cancel; the admin approves shops at `/Adashboard/shops`. Website only, the app repo untouched (Vishnu: "no need to build the app").
- **Production config, 2026-11-15: `SHOP_DISCOUNT_ENABLED=True`** on the Railway `tokenwalla` service, **set by Vishnu in the dashboard** (the session's read of the current value was blocked by permissions, so it handed the change over instead of setting it). Direction: **ON**. Every booking by an approved shop now gives up ₹5.00 of TokenWalla's fee (₹4.24 platform + its GST): ₹20.37 instead of ₹25.37. The doctor's fee and payout are unchanged. Off again = set it to `False` or delete it. **Not verified by the session:** the old value (almost certainly unset = off) and the exact time; the live effect is only visible from an approved shop's Pay step.
- **Decided by Vishnu (2026-11-14):** a shop cancel refunds the tiers on the platform fee the shop paid (₹15.76), not ₹20.

## 2026-11-14 — UI audit + security check (web #269, app #111, app #112)

- **Audited:** every public page of the live site in Chrome (read-only: no booking, no OTP; Vishnu's patient session), the hospital dashboard (queue, doctors, payments, profile) and the admin pages on a local copy at desktop and 375px, and the backend code added since the 2026-11-08 review (desk-staff PINs, handled-by, earnings, taps).
- **Merged and live: web #269 (`5dec7e7`, one commit per fix):** slots in clock order (serializer output, so installed apps too); the Django admin login under the five-try password cap; one counted doctor/scan tap per IP per hour (the ranking could be scripted); My Bookings status badges readable; contrast pass (`--gray-500`, `--gray-400`, outline warning/info buttons, the WhatsApp button); payments example copy, "Closed" for passed slots, `h1` on doctor/terms/refund, "1 doctor"; "Andhra Pradesh" instead of "AP & Telangana" (Vishnu's call).
- **App #111 (open):** axios 1.15.2 → 1.21.0; ships with December's build.
- **App #112 (open), after Vishnu saw text running out of buttons:** every patient and hospital screen walked on Expo web at 360pt in te/hi/kn/en at font scale 1.0 and 1.3. The page was made to lay text out like a phone: a root `<Text>` in a row gets `flexShrink: 0` there, as Yoga does on a device, where Expo web shrinks it. A script then flagged any text escaping its button, card or the screen. Found: the Telugu Pay button label 13pt past the button at normal size; the doctor card's walk-in footer pushing "Book now" 44pt off the card; My Bookings' "Call hospital · number" past the card; the Contact email in a half-width card; and, at 1.3, the total amount, experience chip, Kannada "Blood tests" tab, Cancel refund line, token-screen tip, home fee rows and the hospital card's Poster label. Each fixed with one style (`flexShrink: 1`, or `adjustsFontSizeToFit` where a label must stay on one line). Rescan: clean in all four languages at both sizes. Also "Andhra Pradesh" in the app's four languages and About.
- **App hospital dashboard (later, partial):** queue Today and Tomorrow views re-checked with seeded bookings, clean at 1.0 and 1.3. Vishnu stopped it there ("no need"): the All filter, Services → Scans and the dashboard pop-ups were not checked (ROADMAP Now). Local data restored again (hospital password, 7 seeded bookings, 1 login session; `WhatsAppLog` 34 → 34).
- **Live check after #269 merged (read-only):** API `/health/` on `5dec7e79`; all 22 doctors with 2+ slots in clock order; live HTML/JS have no "Telangana" and do have "Live in Andhra Pradesh"; live CSS has `#5E6D82` (not `#7C8CA2`) and `.badge.badge-green`.
- **Proof:** backend **1245** OK (3 skipped), zero `graph.facebook.com` lines; web **491**; app jest **748**, `tsc`, `expo lint .` and `expo export` clean. New backend tests red-checked on the old code; 4 web assertions red on the old copy and markup. Checked in a local browser (computed colours, slot order, headings). App #112: jest **756** (+9: `services/textOverflow.test.ts` pins each fix as a source scan, since jest and web cannot see it; `policyPages.test.ts` +1 for the region), all 8 new tests red on the old source; `tsc`, `expo lint .`, `expo export --platform android` clean.
- **Security, no change needed:** live headers strong (HSTS preload, CSP, frame DENY, nosniff); CORS refuses a foreign origin; production `requirements.txt` has zero OSV advisories; the web `npm audit` findings are all `react-scripts` build tooling; desk-staff PINs are hashed with a DB-counted lockout; the app has `allowBackup: false`.
- **Not done / not verified:** the admin login cap and the tap limit on live (not exercised on purpose: it would lock the real admin out / inflate real taps); app #112 on a real phone (no Android emulator installed; checked on Expo web with phone text layout emulated); the Telugu scan name "క్స్-రయ్" for X-ray (a transliteration, not overflow); the scan page still titles a passed slot "fully booked"; borderline contrast left (date strip 4.4:1, home "Booking Fee" 4.2:1, step numbers 3.6:1); app tokens sit in AsyncStorage (SecureStore needs a native build); the local `backend/venv` is stale against `requirements.txt`.
- **No production change by a session.** Local test data (throwaway passwords, seeded bookings, a test login session) restored. The app run did the same on the local database: two throwaway passwords restored, 6 ORM bookings + 2 payments deleted, its 2 hospital login sessions deleted, `WhatsAppLog` 34 before and after (nothing sent).
- **Vishnu did (2026-11-14, after the PR opened):** deleted the admin setup key (`ADMIN_SETUP_KEY`) on Railway so nobody can create an admin account. Read back live: `POST /api/auth/create-admin/` with an empty body → **503** "Admin setup is not enabled". ROADMAP had it deleted on 2026-11-08 but unverified; this is the first live check. It does not stop an existing admin logging in (password + five-try cap; the Django admin login gets the cap with #269).

## 2026-11-14 — Config-as-Code deadline sheet (docs only)

- **Done:** ROADMAP 14b gets one runbook sheet for all THREE services (API `railway.json`, reminders cron, payouts cron) with every value read from the files in `backend/`, what breaks if each field is left empty, and the order (fill and read back the dashboard, then one PR deleting the three files, then check logs). Top-of-Now banner with the 2026-12-01 deadline (17 days). Item 14b's old open question is settled: the API can use the dashboard's Pre-deploy Command field, no `.railway/railway.ts` needed.
- **Checked in Railway's docs 2026-11-14 (read in the browser, the docs fetch tool kept failing):** the IaC reference has `preDeploy` and no cron-schedule field; the Cron Jobs page says the schedule is the service's **Cron Schedule** setting (UTC, runs at least 5 min apart); the pre-deploy page describes a service-settings field with a timeout.
- **Found:** the 2026-10-10 note that the runbook never covered the API's `railway.json` was still unresolved; the latest Now blocks did not mention the deadline at all.
- **Not verified:** the dashboard's current fields (no session access). Nothing changed in Railway; no config file touched.
- **Vishnu:** do the sheet before 2026-12-01, not on the day.

## 2026-11-13 — wrap

- **Merged (web #266, `1ea6415`):** doctor ranking rebuilt: taps + completed bookings (log-scaled, capped), experience and slots capped; shared `src/services/doctorRank.js` for `/alldoctor`, home and `/doctors/:city`; admin doctors table Taps and Done columns; additive read-only `booking_count` on the doctor list (one aggregate, no N+1). **Merged (app #110):** same weights in `(patient)/doctors.tsx`, in no build yet.
- **Proof:** backend **1233** OK (3 skipped), web **483**, app jest **748** with `tsc` and `expo lint .` clean; `doctors/tests_popularity.py` +1 (`booking_count` counts COMPLETED only), `AllDoctor.ranking.test.js` +4 (a 200-tap doctor lost to a new 30-year/10-slot one before the caps; reproduced red, then green).
- **Not verified:** live site after deploy, app on a device. Main CI on the merge commit was green.
- **No production change by a session.**

## 2026-11-11 — wrap

- **Merged and live (web):** #254 (CAPACITY.md: 3 workers × 8 threads, measured hospital-queue numbers), #255 (`USER_RATE` env var; anonymous limit is `min(ANON_RATE, USER_RATE)`; default still 300/minute), #256 (doctor list prefetches leave days; one query instead of one per doctor). `main` now `6fe4c35`. No migration, nothing on `/api/payment/*` or `/api/bookings/*`.
- **Proof:** backend **1228** OK (3 skipped), zero `graph.facebook.com` lines; `doctors/tests_list_queries.py` (+2) red-checked against the pre-fix source (3 != 9 queries). Local load test on a throwaway local database (3×8 gunicorn, test key): doctors 67 to 217 req/s after the fix.
- **Vishnu did:** vc56 on Play, `APP_LATEST_VERSION=1.9.0` (verified live), `ANON_RATE` and `USER_RATE` on Railway.
- **Meta:** `staff_incentive_paid` Active; `staff_incentive_weekly` submitted via Chrome and confirmed **In review** in the list (11 Nov). Then set `WHATSAPP_TEMPLATE_STAFF_WEEKLY` once Active (his).
- **Live read-only check:** site and API 200, no console errors, 40-request burst no 429s. `/health/` ~0.6 s server-side vs 10 ms locally: Railway API/database region to compare (his).
- **Addendum (later 2026-11-11):** Vishnu set `WHATSAPP_TEMPLATE_STAFF_WEEKLY` before Meta approved the template; re-read in WhatsApp Manager afterwards: still **In review**. Harmless (a Monday send would log `failed` / 132001 and is retried on re-run). Wrap PR #257 merged (`5f85a80`).
- **Guard hook fired twice, both correct or false-positive, neither bypassed:** once on starting a scratch local database server from a session (Vishnu ran those commands himself), once on this wrap's own prose quoting those commands (reworded).

## 2026-11-10 — wrap

- **Merged and live (web):** #246 (reschedule ₹12, cap of 3 with verify-side refund, 90-day My Bookings, old-photo cleanup), #247 (staff incentive ₹7), #248 inside it (several front-desk staff, PIN sign-in), #249 (admin Payouts wording). Live API reported `/health/` commit `ae77e6d8` with the new endpoints answering 401, not 404.
- **Merged (app):** #86, #87, release #88 (1.9.0). **vc56 built** from `04e5ebe` (EAS build `5aac9bae`), file checked (version, production API, signing cert); **not uploaded**. Tally PR #89. November: vc55 + vc56 = 2 of 2.
- **Proof:** merged `main`: backend **1180** OK (3 skipped), web **445**, `makemigrations --check` clean, zero `graph.facebook.com`; app jest 696, `tsc`, lint 0 errors, `expo-doctor` 18/18.
- **Screens clicked locally** (throwaway DB, no live credentials): add staff, PIN right/wrong, Complete as main vs as a person (credited correctly after the nightly job), per-person dashboard and admin Payouts, Mark paid for one person only, My Bookings (91-day hidden, limit message, ₹12), photo replace deleting the old file. One wording bug found and fixed (#249).
- **Not tested on real services:** a paid ₹12 checkout, the 4th-reschedule refund against Razorpay, Cloudinary deletion, the app screens on a device.
- **No production change by a session.** Guard hook fired once on an `rm -rf` of a /tmp path (false positive; reworded, not bypassed).

## 2026-11-10 (evening) — Several front-desk staff per hospital built (ROADMAP 69)

- Branch `feat/staff-incentive-multi`, stacked on #247, PR open, nothing deployed. Staff PIN on the shared hospital login; the booking is credited to
  whoever pressed Complete; admin pays each person separately. Main payee stays the default. Three additive migrations (one new table, two
  nullable FKs). Details and the open app half are in ROADMAP 69.
- Proof: see the PR (backend and web counts, `makemigrations --check`).

## 2026-11-10 (later) — Staff incentive ₹4.75 → ₹7 (ROADMAP 60), several staff designed (ROADMAP 69)

- `claude/…` branch `feat/staff-incentive-7`, PR open, nothing deployed. `STAFF_INCENTIVE` = ₹7.00; copy on the hospital Payments tab and admin Payouts
  updated. Rows already ledgered at ₹4.75 keep it (the amount is stored per row); ₹7 applies from the next nightly run. Proof: backend **1132** OK
  (3 skipped, zero `graph.facebook.com`), web **428**, `makemigrations --check` clean. No API or migration change; app unchanged (its dashboard reads the amount from the API).
- Several staff per hospital: decided with Vishnu (staff PIN on the shared login, ₹7 once to the person who completed the booking), written up as item 69, not built.
## 2026-11-10 — Reschedule ₹12 and a cap of 3, tokens hidden after 90 days, old photos deleted (ROADMAP 68)

- **Decided by Vishnu in chat 2026-11-10; built on `claude/reschedule-cap-12-image-cleanup-e3d96f`, PR open (web + app #86).** Nothing deployed.
- Paid reschedule fee ₹12; `VALID_PLAN_AMOUNTS` still accepts ₹5 for installed app builds (removal is an open ROADMAP 68 line).
- At most 3 PAID reschedules per booking (`MAX_PAID_RESCHEDULES`, counted from `ReschedulePayment`): refused at create-order before any
  money; re-checked at verify under the booking row lock, where a captured fee is refunded in full once through the existing
  `_refund_unfulfillable_booking` / `PaymentClaim` path (a retried verify does not refund twice). The free reschedule is not counted.
  `BookingSerializer.paid_reschedules_left` is additive and null for anyone but the booking's owner.
- `MyBookingsView` omits bookings dated more than 90 days ago (hidden, not deleted; hospital and admin views unchanged).
- Replacing or deleting a doctor photo, doctor banner or scan photo deletes the old file on commit (`tokenwalla/file_cleanup.py`); a file
  any other row still points at is kept; storage errors are logged, never raised.
- Proof: backend **1152** OK (3 skipped, zero `graph.facebook.com` lines under `-v 2`), web **432**, `makemigrations --check` clean, app jest 692 + tsc + lint + export.
- Vishnu: the app's ₹12 only reaches patients with a production build (count the month in `RELEASING.md`); until then the website charges ₹12 and the app ₹5.

## 2026-11-08 — wrap (end of day)

- Merged after the security review: web #226, #220, #236, #237, #238, #239, #240; app #83. Closed unmerged: #218, #223 (content carried).
- Fixed: staff incentive could pay for the flag-off window (#236); inactive accounts got tokens (#237); app #80's API was stranded (#238);
  staff-incentive copy said no-UPI meant not earning (#239, app #83).
- Proof: backend **1131** OK (3 skipped), web **428**, app jest **662**; every PR green in CI and through `/ship`.
- Production: Vishnu deleted `ADMIN_SETUP_KEY` (~06:20 UTC). No session production change.
- Open, all Vishnu's: item 57 rotations; doctor fees below 0; Meta approval of `staff_incentive_paid`; the app production build.

- **2026-11-08 (afternoon) — Staff-incentive copy merged on both sides.** Web #239 (live with the next deploy) and app #83 (`6cc1be6`,
  app `main`, in no build): "Add a UPI … to start earning" → "bookings still count" / "Add a UPI … so we can pay it", and the web Payments
  tab's ₹4.75 line made conditional on the flag. App: jest 662, `tsc` and `expo lint` clean. App #80 + #83 now wait only on the next
  production build (count November's releases in the app's `RELEASING.md` first; the cap is two a month).

- **2026-11-08 (afternoon) — Staff-incentive copy made true (web).** The queue card and the staff dashboard said "Add a UPI … to start
  earning", but with the flag on a no-UPI hospital's bookings are held and paid once a UPI is saved (the 2026-11-08 decision). Now: "bookings
  still count" / "Add a UPI … so we can pay it". The Payments tab's flat "₹4.75 to this person for every paid booking" now reads "While the
  staff incentive is switched on, …" (it shows even with the flag off; the dashboard above it says which). No API or backend change. Proof:
  web **428** (+1), 4 of the touched assertions fail on the old copy, `npm run build` compiles. The app's two matching lines are not changed here.

- **2026-11-08 (afternoon) — Item 60's stranded follow-up landed on a branch for review.** The four commits left on `feat/staff-incentive`
  after #216's squash (payout cycle, staff phone, fuller dashboard, "you've been paid" WhatsApp) cherry-picked onto `main` `0542a38` with
  their authorship. Conflicts: only CLAUDE.md's test-count line. Migration renumbered `hospitals/0018_staff_incentive_contact` →
  `0019`, with `db_default` added to both columns (Railway migrates before deploy; the old registration INSERT doesn't name them).
  Reviewed: the WhatsApp runs after mark-paid's transaction commits; the new fields stay off the public hospital endpoints (tested);
  the API keys match app #80's `components/StaffIncentive.tsx` exactly (app `main` `f752bb7`, read-only clone). Proof: backend
  **1131** OK (3 skipped; +23), web **427** (+11), `npm run build` compiles, money-path + incentive suites 227 OK, zero
  `graph.facebook.com` lines, `makemigrations --check` clean. No `/api/payment/*` shape broken (additive keys only).

- **2026-11-08 (midday) — ROADMAP 67's small PR: inactive accounts can't sign in through `/api/auth/login/`; CI's test key lengthened.**
  `LoginView` now answers 403 for an inactive user (a pending or rejected hospital) after the credentials check and before any token or
  `LoginSession` is made; a wrong password on such an account still reads 401, so the 403 leaks nothing to a guesser. Every path that
  deactivates a User is a hospital (pending, rejected, deleted), so no patient flow is affected. `.github/workflows/deploy.yml`'s
  test-only `SECRET_KEY` is now 58 characters (was 18): `InsecureKeyLengthWarning` lines in the suite went from one per token test to zero.
  No migration, no API shape change (a new 403 on a path that already returns 403 for blocked accounts). Proof: +3 tests
  (`InactiveLoginTests`; the rejected-hospital one fails on the old code), backend **1108** OK (3 skipped), zero `graph.facebook.com` lines.

- **2026-11-08 (late morning) — Staff incentive: the flag-off window can no longer be paid (ROADMAP 60).** On `claude/vibrant-keller-xiv73a`
  (PR #236, with the docs). Decided with Vishnu: 7 Nov bookings never earn; with the flag on, a hospital with no UPI still has its money held.
  `run_daily_payouts._ledger_staff_incentives` now writes the ₹0 row for no-UPI hospitals while the flag is off, and `STAFF_INCENTIVE_FROM`
  is 8 Nov (was 7 Nov; the flag went on ~02:50 IST 8 Nov). No migration, no API change, nothing on `/api/payment/*` shapes. Proof: +3 tests in
  `payments/tests_staff_incentive.py` (2 fail on the old code); backend **1105** OK (3 skipped), money-path suites 163 OK, zero
  `graph.facebook.com` lines, `makemigrations --check` clean. ₹0 rows are invisible to the dashboard and Payouts (`amount > 0`). **Timing:** the
  next ledger run is 20:30 IST today; if this merges after it, check the admin for unpaid ₹4.75 rows on 7 Nov bookings (ROADMAP 60).

## 2026-11-08 — `ADMIN_SETUP_KEY` removed from production

Vishnu deleted `ADMIN_SETUP_KEY` from the Railway API service himself (reported in-session at ~06:20 UTC / ~11:50 IST;
the session did not read, set or delete it). Effect: `settings.ADMIN_SETUP_KEY` falls back to `''`, so
`POST /api/auth/create-admin/` returns 503 "Admin setup is not enabled" for every caller. Item 63 had already made the
endpoint refuse once an admin exists; this closes it outright. Not verified from the session (no call made to the live
endpoint). Direction: safe (an off switch). Item 57's other rotations (Razorpay, the database password, `SECRET_KEY`)
are still open.

- **2026-11-08 (morning) — Open PRs cleared: #226 merged, #220 refreshed, #218 and #223 closed.** #226 (doctor photo viewer, mobile UI fixes,
  admin booking counts, hospital number on the token) had `main` merged in, +6 backend / +5 web tests, `/ship`, CI green, merged by Vishnu as
  `1616250` (backend **1102**, 3 skipped; web **416**). #220 (30s timeout for the 301-card bulk-select tests; that file takes ~20s locally) had
  `main` merged in, web 416 green, waiting on CI and Vishnu. #218 and #223 (docs-only wraps from 2026-11-07) were closed unmerged; what they said
  that `main` lacked is now in ROADMAP items 60, 61 and 62. **Found:** item 60's four follow-up commits are still stranded on
  `feat/staff-incentive`, their `hospitals/0018` migration now clashes with 65b's, app #80 depends on them; and with the flag on, the no-UPI
  back-fill gap pays bookings completed while the flag was off. No production change from the session.

- **2026-11-08 (evening) — Hospital's number on the booking token.** Branch `feat/doctor-photo-viewer`, commit `18bf814`, **PR #226.**
  `DoctorSerializer` gains read-only `hospital_mobile` (additive; no `/api/payment/*` or `/api/bookings/*` change, no migration). `DoctorsDetails` -> `Payment` -> `BookingToken`
  carry it as router state and the token shows a tap-to-call "Hospital Contact" row above "Doctor Contact" (hidden when blank). Proof: web suites for BookingToken/Payment/DoctorsDetails
  pass (37). **Not checked:** a browser; the `doctors` backend run's result (output was cut off); **no new test** for the row. Gap: a token reopened from My Bookings (no router state)
  has no hospital number. Privacy call open: `Hospital.mobile` is also the staff login identity and is now shown to every booking patient; the landline is the alternative.
  Branch also carries `6bb9043` (admin booking counts / slot / phone cards) from earlier today, not logged here.

- **2026-11-08 (admin pass) — bookings per user, slot on Overview, phone cards; hospital phone on the booking token.** Branch `feat/doctor-photo-viewer`, commits
  `6bb9043` and `18bf814`, **PR #226.** `AllUsersView` annotates `booking_count` (all statuses, additive); User Management shows a Bookings column.
  Overview's recent bookings gains Slot and the Reports-style stacked cards under 768px (Reports already had Slot). `DoctorSerializer` adds read-only `hospital_mobile`,
  carried DoctorsDetails → Payment → BookingToken as a `tel:` link. No migration, `/api/payment/*` untouched. Proof: backend `users` 138 passing (2 skipped), web `src/ADMIN` 25 passing.
  **Not checked:** a browser or phone width; no new test for `booking_count` or the contact line; the second commit's change was not written by this session and its tests were not run;
  CLAUDE.md test counts not bumped.

- **2026-11-08 (later) — Mobile UI audit; hospital dashboard button/logo fixes.** Branch `feat/doctor-photo-viewer`, commit `8971038`, **PR #226.**
  Public pages (15 routes) at 375px: no sideways scroll, nothing to fix. Hospital dashboard (Queue, Doctors, Payments, Scanner tabs, empty state): no overflow, three fixes.
  (1) `theme.css` had `.btn > .bi:only-child { margin-right:0 !important }`; a text node is not a sibling, so it stripped the icon/label gap from **every** icon+text
  button site-wide. Rule removed (no icon-only button carries `me-*`). (2) Dashboard header logo was a 1408x768 image squashed into 32px wide; now a 32x32 `object-fit: cover` box.
  (3) The doctor card's "On leave…" button is full width instead of orphaned. No API, backend or migration change. Proof: web **407** passing (one `Hdashboard.bulkSelect` test failed once
  in the first full run, passed alone and on rerun: possibly flaky, cause not found). **Not checked:** populated screens (patient cards, Call/Hold/No-show, Add Doctor form, Payments with data),
  admin pages, patient pages behind login, widths other than 375. Local-only side effects: ran `migrate` on `backend/db.sqlite3`, installed `google-auth` in the local venv, seeded a throwaway
  test hospital (mobile 9000000777, id 10) in the local sqlite DB. No production touch.

- **2026-11-08 — Doctor photos open full-screen (web + app), and the staff-incentive flag went ON.** Branch `feat/doctor-photo-viewer` in both repos,
  **Web: PR #226. App: committed locally, not pushed.** Web: `PhotoViewer` is now exported from `ProviderAboutPanel.js` (new optional `alt`) and used on the
  doctor's photo in `AllDoctor.js` (click stops the card `<Link>`, viewer rendered outside it) and `DoctorsDetails.js`. App: the existing
  `components/PhotoViewer` on the photo in `doctors.tsx` and `doctor/[id].tsx`. No API or backend change. Checked: web's 5 suites touching those
  pages pass (26 tests); app `tsc` clean, jest 662 passing (before slice 3's tests). **Not checked:** a browser or device; **no new test** for the click.
  The `STAFF_INCENTIVE_ENABLED=True` change on Railway is Vishnu's own (see the 2026-11-08 section below); the session did not read the live value.

- **2026-11-07 → 11-08 — Security review shipped: ROADMAP 63–66 (web #224–#231, #234).** Reviewed the whole backend, website and both
  dependency trees; specced four items; built and merged all of them. No production change from the session, no new variable. Every PR ran
  `/ship`; each fix's tests were run against the old code first and failed there.

  | Change | Proof |
  |---|---|
  | 63 (#224): wrong codes in either login count toward the OTP cap; create-admin only creates the first admin; user-list `page_size` clamped | `users/tests_login_otp_cap.py`, `AdminSetupTests` (+12) |
  | 64a (#225): `PaymentClaim` — a captured payment gets a booking or a refund, never both; failed refunds retry once, gateway-checked | `payments/tests_verify_claim.py` (+6) |
  | 64b (#228): no no-show/complete before the booking; cancel flips status before refunding, in one transaction | `bookings/tests_status_date_guards.py` (+11) |
  | 64c (#229): no booking an away-today doctor / inactive facility; mark-paid `expected_amount`; reschedule locks the provider; malformed verify → 4xx; absence refund → 410 | `payments/tests_checkout_guards.py`, `bookings/tests_reschedule_absence_guards.py`, `Payouts.markPaid.test.js` (+18 / +3) |
  | 65a (#230): no negative fee/slot size/experience; checkout refuses a saved negative fee; FULL collection needs a payout account (3 paths) | `doctors/tests_fee_validation.py`, `scans/tests_full_needs_payout.py` (+18) |
  | 65b (#231): `payout_details_changed_at` + "⚠ changed" badge on Payouts; hospital uploads decoded by Pillow, 10 MB cap | `payments/tests_payout_change_flag.py`, `hospitals/tests_image_uploads.py`, `Payouts.changedBadge.test.js` (+14 / +1) |
  | 66a (#227): Django 5.2.19, requests, urllib3, idna, certifi, sqlparse, pyasn1 | `pip-audit` 211 → 98; suite unchanged |
  | 66b+66c+66d (#234): DRF 3.18.3, simplejwt 5.5.1, PyJWT 2.15.1, Pillow 13; axios 1.21.0, react-router 7.18.5; rejected hospitals lose their push devices, register-device needs an Expo token, social links must be http(s) | `pip-audit` → 0; `notifications/tests_device_and_push_guards.py`, `hospitals/tests_social_links.py` (+13) |

  Counts on `main` `7551b97`: backend **1096** (3 skipped; was 1004), web **411** (was 407). Migrations, all additive: `payments.0018`
  (new table), `doctors.0022`, `hospitals.0018` (nullable columns), and simplejwt's `token_blacklist.0013` (`sqlmigrate`: no-op).
  #232/#233 closed unmerged: #234 was stacked on them, so its squash-merge already carried them. **Open for Vishnu:** delete
  `ADMIN_SETUP_KEY`; item 57 rotations (new `SECRET_KEY` 50+ chars); fix any doctor fee below 0. Follow-ups: ROADMAP 67.

- **2026-11-07 (late) — Continue with Google, slice 3 (ROADMAP 62): the app.** App PR **#82** (`feat/google-signin`), **not merged, in no build**.
  Nothing changed on the website or the API. Android only. A **native change** (`@react-native-google-signin/google-signin` 16.2.0), so it
  ships only in the next production build; merging it ships nothing. App count, measured: jest **687** in 70 suites, `tsc` and `npx expo lint .`
  clean, `expo export --platform android` bundles; `expo-doctor` 16 of 18 (the two misses are `exp.host` lookups the sandbox can't make).
  **Not run:** a native build or a real Google sign-in on a device. Needs an Android OAuth client with the SHA-1s (`docs/GOOGLE_SIGNIN_SETUP.md` §6).
  Slices 1 and 2 are live (#219, #221). November production releases: none yet counted (vc54 / 1.8.0 was built 2026-10-29 and is **pending upload**).

- **2026-11-07 (later) — Continue with Google, slice 2 (ROADMAP 62): hospital staff.** Branch `claude/festive-gates-vsq7s5`, restarted from `main` `05bd8cb`
  (slice 1, #219, was merged). **Built and tested, not merged.** No production change from the session and no new variable. Decided with Vishnu:
  adding a link needs sign-in plus an OTP to the hospital mobile; removing one signs out the devices it opened; a password reset removes every link.
  Migration `users.0006` adds one **nullable** column (`LoginSession.google_identity`), safe to run before the code. API: additive (new
  `/api/auth/google/identities/…`; `/api/auth/google/` now also signs a linked hospital in). Nothing on `/api/payment/*` or `/api/bookings/*`.

  | Change | Proof |
  |---|---|
  | `HospitalGoogleIdentitiesView` / `HospitalGoogleIdentityView` (hospital role only), hospital branch of `/auth/google/`, `hospital_status_block` and `hospital_user_payload` extracted from `HospitalLoginView`, resets unlink | `users/tests_google_hospital.py` 34; backend **1004** OK, 2 skipped (970 before); `-v 2` 0 `graph.facebook.com` lines; `makemigrations --check` clean; the 208 existing hospitals + users tests unchanged by the extraction |
  | Web: `GoogleButton` extracted, Google on `/Hlogin`, the profile's Google sign-in card, role-aware landing | `GoogleStaffSignIn.test.js`, `Hlogin.google.test.js`, +1 in `GoogleSignIn.test.js`; web **407** in 66 suites (389 before); `npm run build` compiles |
  | open | a hospital **mobile change** does not unlink Google; the installed app has no Google button until slice 3 | ROADMAP 62 |

- **2026-11-07 — Continue with Google, slice 1 (ROADMAP 62): patients, backend + website.** Branch `claude/festive-gates-vsq7s5`
  off `main` `41fd151`. **Built and tested, not merged, and switched off.** Nothing happens until Vishnu creates the Google OAuth
  Web client (`docs/GOOGLE_SIGNIN_SETUP.md`) and sets `GOOGLE_OAUTH_CLIENT_IDS` (Railway) and `REACT_APP_GOOGLE_CLIENT_ID`
  (Vercel). No production change was made from the session. The new endpoints are `/api/auth/google/` and
  `/api/auth/google/link/`. They are additive: nothing on `/api/payment/*` or `/api/bookings/*` changed. Migration `users.0005` adds
  one table and nothing else. New dependency: `google-auth==2.40.3` (+ `cachetools`, `pyasn1`, `pyasn1-modules`, `rsa`, pinned).

  | Change | Proof |
  |---|---|
  | `users.GoogleIdentity` + `users/google_auth.py`: Google ID token → signed in if linked; else mobile + OTP links it to that number's account (or creates a patient). Never matched on email; refuses hospital/admin/blocked numbers; `otp_token` required | `users/tests_google_auth.py` 26; backend **970** OK, 2 skipped (944 before); `-v 2` 0 `graph.facebook.com` lines; `makemigrations --check` clean |
  | Website: `GoogleSignIn` + `GoogleMobilePrompt` on `/login` and `/profilecreate`, hidden without `REACT_APP_GOOGLE_CLIENT_ID`; `vercel.json` CSP allows `accounts.google.com/gsi/` | `GoogleSignIn.test.js` 10; web **389** in 64 suites (379 before); `npm run build` compiles |
  | Admin delete also removes Google links; read-only admin list of links | test in `tests_google_auth.py` |
  | found | the production guard fired on ROADMAP prose containing the words for a website deploy (a known false positive: it matches command text); the edit was made with the file editor, and no deploy happened |

- **Branch (2026-10-29):** website `main` tip **`d02822e`** (web #211, the first wrap, after #210 `6f90f65`, #209 `655c96d`, #208 `66979e2`, #207 `a6508e1` and
  #206 `ac232b5`). **Live on Railway** (`/health/` → `d02822ea` on 2026-10-29; #210 was `6f90f65d`) and on the website (`https://www.tokenwalla.com/poster/doctor/12`
  renders the poster). App `main` **`0f30760`** (app #77, book-ahead, on top of #76 `45288c1` and #71 `3acb786`): six code merges past **vc53 / 1.7.0** (#72
  to #77), all in the next build. **Do NOT delete** `develop`, which deploys to staging.
- **Branch (2026-10-27, before this):** website `main` tip **`3fce885`** (web #205, after #204 `4a09270`, #203 `14baacc`, #202 `8a0e04f`, #201 `f5aace8`, #200 `eb11985` and #199
  `586b75c`). **Live on Railway** (`/health/` → `3fce885a` on 2026-10-27, about two minutes after the 14:00 UTC merge). Vercel: the bundle was last read
  at `main.8296ce4e.js` (the city question in, "Add walk-in" out; 2026-10-27) and not re-read after #205, which changed no JavaScript; its own preview
  deployment passed. The popup's lazy chunk `100.6b6296d3` was checked 2026-10-26. `/sitemap.xml` listed 35 URLs and `/doctors/hindupur` → 200 on
  2026-10-25. App `main` **`3acb786`** (app #71, the vc53 row, on top of #75 `76ad63e`, #74 `3d3b20f`, #73 `7346e05` and #72 `bf45d49`) is four code
  merges past **vc53 / 1.7.0** (`8dc364e`, built 2026-10-24 and updated to by Vishnu); all four ship with the next build. `/api/app-version/` now says
  `latest_version: 1.7.0`, `min_version` empty (read 2026-10-27). **Do NOT delete** `develop`, which deploys to staging.
- **Latest commit at last update (2026-12-05 walk-in hint):** website `main` **`252a44a`** (#434, one line in the walk-in success box, web 1040). App unchanged (`f6fc74e`). **Open: only this wrap.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-12-05 night wrap, before this):** website `main` **`ff88d2f`** (#431, docs: item 114 live; code unchanged since `54b691c`), live on `/health/` (`ff88d2f7`, read 16:52 UTC). App `main` **`f6fc74e`** (#171; all four app merges in no build; vc67 / 1.16.0 live on Play). **Open: only this wrap.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-12-05 night, before this):** website `main` **`54b691c`** (#430, item 114, after #429 `ae03250`, #428 `036f6be` items 111 + 112 + 113, #427 `88a7fd6` and #425 `a537b73`), live on `/health/` (`54b691c9`, read 16:44 UTC). App `main` **`f6fc74e`** (#171, merged 16:45 UTC, after #170, #169 and #168; all four in no build; vc67 / 1.16.0 live on Play). **Open: nothing in either repo but this docs PR. Web #417 closed (contained in #429), #424 and #426 closed as superseded.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-12-05 late wrap, before this):** website `main` **`017a7cf`** (#416, items 106 + 107), live on `/health/` (`017a7cf4`). App `main` **`12ff3db`** (#168, in no build; vc67 / 1.16.0 live on Play). **Open: only this wrap.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-12-05 wrap, before this):** website `main` **`f699d85`** (#412, after #413 `6b25b22`), live on `/health/` (`f699d85c`). App `main` **`9b73a94`** (#167 tally), on #166 `dc96700` = **vc67 / 1.16.0, live on Play**. **Open: this wrap; item 105 is another session's.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-12-02 late wrap, before this):** website `main` **`6e23702`** (#400, carrying #397–#399), live on `/health/` (`6e237027`), CI green. App `main` **`3231b32`** (#163, no build). **Open: only this wrap.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-12-02 wrap, before this):** website `main` **`87bafc6`** (#396, after #395 `ced4ca7`), live on `/health/` (`87bafc69`). App `main` **`2a08751`** (#162; vc66 live on Play). **Open: only this wrap.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-30 evening wrap, before this):** website `main` **`9b0c65c`** (#385, after #386 `1005225`, #384 `7abeaf9`). App `main` **`2779390`** (#157). **Open: web #388 (this wrap) and #387 (another session, ROADMAP 95). App: nothing.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-30 wrap, before this):** website `main` **`2eb983f`** (#379), live on `/health/` (`2eb983ff`). App `main` **`2779390`** (#157). **Open: web #380, #374, #375, #376, #377 and this wrap (which also carries the 28 Nov wrap, #370). App: nothing.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-28 wrap, before this):** website `main` **`46085b9`** (#369, after #368 `d257529`, #367 `538cf42`, #366 `f4d6fbe`). Slices 1 and 2 both seen in the live bundle (14:07 UTC). App `main` **`4b3f9de`** (#153 release 1.15.0, on #151 `76194d8`, with #150 and #152 merged 28 Nov; none in a build yet, vc66 is for 1 Dec or later). **Open: this docs PR.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-27 later wrap, before this):** website `main` **`33824b7`** (#364), live on `/health/` (`33824b71`). App `main` **`92dd394`**. **Open: app #150** (Dr. prefix, app half), **app #151** (unused-code cleanup, CI green) and this wrap's docs PR **#365**. Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-26 wrap, before this):** website `main` **`9e8c654`** (#359, after #358 `db8de00`, #357 `3b9a0d3`, #356 `deac158`), live on `/health/` (`9e8c6541`). App `main` **`92dd394`** (#149). **Nothing open: #360 merged (`6c0ac28`); #355 closed, both repos stay PUBLIC (Vishnu).**
- **Latest commit (2026-11-25 audit wrap, before this):** website `main` **`293a4fe`** (#353, after #352 `7782971`), live on `/health/`. App `main` **`6148701`** (#147, after #146 `b567ff1` = vc65). **Nothing open in either repo.** Both repos PUBLIC at wrap. Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-25 day wrap, before this):** website `main` **`614d5b6`** (#351, with #350), live on `/health/`. App `main` has #144 and #145 merged. **Open: web `feat/influencer-edit-code`.** Both repos were PUBLIC at wrap (billing workaround). Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-25 early wrap, before this):** website `main` **`28a3f2c`** (#348), live. App `main` **`e879fec`** (#143). **Open: web #349, #350 and this wrap; app #144, #145. CI blocked by GitHub billing in both repos.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-24 late wrap, before this):** website `main` **`28a3f2c`** (#348; this wrap's docs PR lands on top), live on `/health/`. App `main` **`e879fec`** (#143). **Nothing else open in either repo.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-24 wrap, before this):** website `main` **`9d63911`** (#346; this wrap's docs PR lands on top), live on `/health/`. App `main` **`bb44934`** (#142). **Nothing else open in either repo.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-22 wrap, before this):** website `main` **`570ec0d`** (#333; this wrap's docs PR lands on top), live on Railway. App `main` **`6a73931`** (#135). **Nothing else open in either repo.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-21 wrap, before this):** website `main` **`0b8780a`** (#321; this wrap's docs PR lands on top), live on `/health/`. App `main` **`0d17fec`** (#134). **Nothing else open in either repo.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-20 wrap, before this):** website `main` **`a6286ee`** (#314; #316 `af42765`, #315 `7e774bd` before it; this wrap's docs PR lands on top), live on `/health/`. App `main` **`f7ae768`** (#132). **Open:** web #311 (unused code), app #131 (RELEASING tally). Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-16 wrap, before this):** website `main` **`d166b0c`** (#275; #274 `6650f03` before it; this wrap's docs PR lands on top); app `main` **`af50759`** (#113). **Nothing else open in either repo.** Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-14 wrap, before this):** website `main` **`5dec7e7`** (#269); app `main` **`eaf36e5`** (#110). **Open:** web #270 (this wrap's docs), app #111, app #112. Run `gh pr list` in both repos before assuming anything.
- **Latest commit (2026-11-13, before this):** website `main` **`1ea6415`** (#266, 2026-11-13; older: `3a7f3c9`) (#240; this wrap's docs PR lands on top); app `main` **`6cc1be6`** (#83). **Nothing is open in
  either repo** apart from that docs PR. Before this: website `main` `7551b97` (#234). Merged since the 2026-10-27 wrap: web #206 (docs), #207, #208, #209, #210, #211 and app #76, #77. Run
  `gh pr list` before assuming anything.
- **Latest commit (2026-10-27, before this):** website `main` **`3fce885`**; app `main` **`3acb786`**. **Nothing was open in either repo.** Merged since the last
  wrap: web #205 (2026-10-27 14:00 UTC) and app #71 (13:38 UTC). Before that: web #200 to #204 and app #74, #75 (2026-10-26 and 27), web #196 to #199 and
  app #72, #73, web #193 and #194, and #189, #191 and app #64, #65, #67, #68, #69, #70. Run `gh pr list` before assuming anything.
- **Last updated:** 2026-12-05 (night wrap, docs only) — a Monday / tomorrow checklist for Vishnu added to ROADMAP (backups first); no code. Before that: 2026-12-05 (night) — silent failures live in #430 (refunds we owe, a stopped reminders cron, WhatsApp failing, Hospital Staff search); app #171 merged (no build); Postgres backups still off, Vishnu's. Before that: 2026-12-05 (evening wrap) — three practical gaps live in #428 (desk Remove, patients told when timings change, admin cancel), carrying 111 and 112; app #171 open. Before that: 2026-12-05 (late wrap) — walk-ins out of admin Reports into a Walk-ins view, and the desk's walk-in form asks no time with an optional token number (web #416 live, app #168 merged, no build). Before that: 2026-11-30 (evening wrap) — six slash commands (#384, #385), a new hospital hears back (item 94, #386), `hospital_approved` In review at Meta. Before that: 2026-11-26 (wrap) — priority 5% live (#356, #359), app form #149 merged, `WALK_IN_ENABLED=flase` → `false` unblocked API deploys. Before that: 2026-11-25 (audit wrap) — audit before promotions: nothing broken; app #146 (no microphone permission, 1.14.0), web #353 (Available label) live; vc65 built and uploaded; Vishnu's Railway steps in ROADMAP Now. Before that: 2026-11-25 (day wrap) — influencers can change their own promo code (old code keeps working), `feat/influencer-edit-code` open; #350 live at `614d5b6` after a public-repo CI window. Before that: 2026-11-24 (late wrap) — staff rewards show the moment a token is completed (85d): web #343, #345, #348 live at `28a3f2c`, app #143 merged for vc65. Before that: 2026-11-24 (wrap) — self check-in, Share my queue (own and family), promo ×5 with uses left, a push per self check-in, web reward card: all live at `9d63911`; app #136–#142 wait for vc65. Before that: 2026-11-21 (wrap) — web + app cross-check: refund wording fixed on both, the app's early "Head to the clinic" fixed, fake admin support numbers removed, dead code removed (web #321 live, app #134 merged in no build). Before that: 2026-11-20 (wrap) — money-path walk (cancel toast fixed, #314), Share my queue specced and parked (ROADMAP 84), *Add walk-in* back behind `WALK_IN_ENABLED` and switched ON (#315, #316); all live at `a6286ee`. Before that: 2026-11-16 (evening) — app vc60 / 1.11.0 built as November's 3rd release (carries the shop link, app #113, and #110–#114), pending Vishnu's Play upload; see the top entry. Before that: 2026-11-16 (end of day) — medical stores live (web #274). Before that: 2026-11-14 (end of day) — UI audit + security check: web #269 merged and live; app text overflow fixed in app #112 (open); see the top entry. Before that: 2026-11-08 (end of day) — open PRs cleared, item 60 finished, ROADMAP 67's small PR shipped; see the top entry. Earlier the same day: the security review (ROADMAP 63–66) fully merged. Before that: 2026-10-29 (end of day). **The clinic QR poster is live (web #210, app #76), the book-ahead app mirror is built and merged (app #77), and
  Railway's 2026-10-22 notice was found.** No backend change, no migration, nothing on `/api/payment/*`. Nothing was rotated (item 57 is Vishnu's).
  This is the second wrap of the day: Vishnu merged #211 (the first wrap, 10:34 UTC) and app #77 after it, and the app count below was **measured on the merged `main`**.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #210 → `6f90f65` (merged 09:58 UTC, **live**) | ROADMAP 58: `/poster/doctor/:id` and `/poster/scan/:id` (`src/componets/Poster.js`): a print-friendly A4 page with the provider's name, a QR to the production booking page (`?src=poster`, unread) and "Scan to book. Skip the queue.", plus Print, Copy link and Share on WhatsApp; a Poster button on each doctor card and on a centre's tests list; strings in en/hi/te/kn; `[TEST]` hospitals get none; `noindex` | `Poster.test.js` +8 and `Hdashboard.poster.test.js` +3, written first (red); web **353** in 57 suites (342 before); backend **880** OK, 2 skipped, `-v 2` 0 `graph.facebook.com` lines; `makemigrations --check` clean; live `/health/` → `6f90f65d`; live `/poster/doctor/12` rendered in Chrome |
  | web #209 → `655c96d` (09:43 UTC) | item 57: Railway emailed us 2026-10-22 (found in Gmail); misuse reads of GitHub, Meta and Razorpay; specs for items 58 and 59; item 40 (booking chat) dropped | docs only; sources below |
  | app #76 → `45288c1` (10:06 UTC; in no build) | the Poster screen (`components/PosterModal.tsx`): QR, **Share poster** (PNG via the share sheet) and **Share link**; entered from a doctor card and the tests list; JS only | jest **613** in 61 suites (598 before, +15); `tsc` clean; `expo lint .` 0 errors; `expo export --platform android` bundles; seen on Expo web at desktop and 375 px against a stub API |
  | web #211 → `d02822e` (merged 10:34 UTC; docs only) | the first wrap of the day: ROADMAP, WORKLOG | docs only; live `/health/` → `d02822ea` |
  | app #77 → `0f30760` (merged after #211; in no build) | ROADMAP 53 slice 8: a *Book ahead* choice (No limit, 1 to 6 days) on the doctor form and the test editor (blank sent: `''` / `null`), and the doctor page's and centre page's date strips stop at the window | jest **619** in 62 suites on its branch (+21: `bookingWindow` 5, picker 6, forms 6, strips 4), two clean full runs; `tsc`, lint and export clean; Expo web: saved window shown on both forms, a 2-day doctor shows exactly 3 days; **on the merged app `main` (`0f30760`): jest 634 in 65 suites, `tsc` clean** |
  | found | the patient doctor page already had a share menu on the web (`DoctorsDetails.js`) and in the app (`doctor/[id].tsx`), so item 58's "Share button on the doctor page" was a wrong spec; the poster page carries its own buttons | grep, 2026-10-29 |
  | found | **Razorpay**: the dashboard opened in Test mode; in Live mode there are 18 payments since 31 Jul (none 16 to 27 Oct), no refunds, no disputes, no webhooks, one live key generated 12 May; mode restored to Test | read in Vishnu's Chrome after he entered the OTP; nothing changed |
  | found | **GitHub** security log 15 to 28 Oct: token events only; a no-permission token "sony laptop" created 20 Oct 13:37 UTC to confirm; the Render GitHub App is still installed | read-only |
  | found | **Meta** Insights: 5 sent and 0 delivered on 20 to 22 Oct; 16 sent and 4 delivered (₹0.46) on 23 to 29 Oct | read-only |
  | found | the Gmail connector's login has expired (read via Chrome instead); 2factor and Cloudinary were not signed in and are left unread by Vishnu's choice | tool error; login pages |
  | found | app `services/logout.cleanup.test.ts` failed once ("logout's unregister joins a refresh already in flight", 2 calls where 1 expected) while Metro and an export ran; 3 of 3 alone and two clean full runs pass | load-sensitive, not from these changes |
  | found + fix | my note that `RELEASING.md` was "inconsistent" was wrong: its heading line reads "3 of 2 used" but the paragraphs below count to six | read 2026-10-29; ROADMAP Now says so |
  | found | the app repo carries a stale `.claude/worktrees/city-intent/` copy that `expo lint .` scans | `expo lint .` output |
  | decided | Vishnu: build 58 then 59, web first with the app in the next build; `?src=poster` stays unread; drop item 40; leave 2factor and Cloudinary | in chat, 2026-10-29 |

- **Previously:** 2026-10-27 (end of day). **The free reschedule obeys the cutoff and the booking window: web #205, merged and live.** No migration, no
  `/api/payment/*` change; one new refusal (a 400 `{message}`) on `PATCH /api/bookings/reschedule/<id>/`, which the app already shows. Read-only checks of the Meta templates and of Google followed (the last six rows).

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #205 → `3fce885` (merged 14:00:06 UTC, **live**) | the free reschedule (a booking flagged `free_reschedule` when a doctor went unavailable) checked neither the start-time cutoff nor `max_days_ahead`: a patient could be moved into the past, into a slot starting in minutes or past a doctor's window, and a malformed `date` raised an unhandled `ValidationError` (a 500). The `too_soon` / `too_far` rules moved verbatim into `check_slot_timing` (`bookings/capacity.py`); `check_slot_available` calls it in the same place, and `RescheduleBookingView` calls it before the transaction, so a refusal leaves the one-time waiver unspent. The view's row-locked capacity and priority checks are untouched | `bookings/tests_free_reschedule.py` +7, written first: 5 fail on the old source (4 assertions, 1 unhandled `ValidationError`); backend **880** OK, 2 skipped, `-v 2` with 0 `graph.facebook.com` lines; `payments.tests_payments`, `tests_pass`, `tests_integration` 162 OK; web 342 in 55 suites; `makemigrations --check` clean; PR checks 4/4 green; live `/health/` → `3fce885a` |
  | Vishnu | `APP_LATEST_VERSION=1.7.0` set on Railway; app #71 → `3acb786` merged (13:38 UTC) | `/api/app-version/` → `latest_version: 1.7.0`, `min_version: ""` (2026-10-27) |
  | found | `gh api …/tokenwalla.app/branches/main/protection` → 403 "Upgrade to GitHub Pro or make this repository public": "mark the app's CI check required" may not be possible on this plan | `gh api`, 2026-10-27; Vishnu's call (ROADMAP Now item 3) |
  | found | the app mentions `max_days_ahead` nowhere (`grep` over `*.ts` and `*.tsx`), so item 53 slice 8 is a whole feature there: two forms (`app/(hospital)/(tabs)/dashboard.tsx`, `components/ScanEditorModal.tsx`, both already threading `booking_cutoff_hours`) and the patient date strips | `grep`, 2026-10-27; ROADMAP Now item 1 |
  | found | the app's free-reschedule screen (`components/RescheduleModal.tsx`) shows `e.response.data.message` and returns to slot choice, so the new 400 needs no app change | read, 2026-10-27 |
  | found | `git switch -c X origin/main` makes `X` track `origin/main`, so a bare `git push` would aim at `main`; the push used `X:X`, which reset the upstream | `git rev-parse --abbrev-ref @{u}` → `origin/fix/free-reschedule-window` |
  | found | the Codex review bot answered "usage limits reached" on #204 and #205 and reviewed neither; Vercel's preview comment was the only other bot output | the Auto-fix events; no findings to act on |
  | checked | WhatsApp Manager, Tokenwalla account (`973395062366160`): `booking_confirmation_link` and `priority_booking_confirmation` are both **Active – Quality pending** and both **Utility** (last edited 16 Oct), so ROADMAP item 49 is unblocked. The list has 20 rows; I read the status of the first 14 (all Active – Quality pending, `doctor_arrived` among them) and the last 6 were cut off in the read. Nothing submitted or edited | one `javascript_tool` read over the table rows in Vishnu's Chrome, 2026-10-27; the test-send and the two Railway variables are Vishnu's (ROADMAP Now item 2) |
  | found | the WhatsApp Manager URL with `waba_id=` opened the **Test** account; `business_id=1035728055459576&asset_id=973395062366160` opens Tokenwalla | the first load listed the Test account's templates, seen from the account picker, then reloaded |
  | checked | Search Console (domain property): `/doctors/hindupur` and `/doctor/12` indexed (the city page crawled 2026-10-25 22:58, found through the sitemap); Sitemaps 35 pages, Success, last read 25 Oct; 7-day Performance 15 clicks, 83 impressions, position 6.4; the Pages report says "last update 23 Oct" (13 indexed, 6 not: 4 redirect, 2 alternate canonical). Nothing submitted or requested | report pages and URL inspection, read-only, 2026-10-27; ROADMAP Now item 3 |
  | checked | Google search, signed in on Vishnu's Chrome: TokenWalla is **#9** for "doctor appointment hindupur" and **#6** for "hindupur doctor appointments" (on 10-25: not on page 1); Business Profile: the new description is live, 5.0 from 4 reviews, 214 views (203 on 10-25) | results read off the page, 2026-10-27; one signed-in reader, so encouraging, not proof |
  | found | still open: the apex `tokenwalla.com` answers 307; the Business Profile phone and the SMS chat link are still "taking longer than expected" (Contact support is Vishnu's) | `curl -I https://tokenwalla.com/` → `HTTP/2 307`, `location: https://www.tokenwalla.com/`; the editor's Contact tab |
  | found | Search Console shows "Review snippets: 1 valid item" on `/doctor/12`, yet the live HTML has no `aggregateRating` and `src/` has none | `curl` and `grep`, 2026-10-27; probably an old crawl, the crawl date was not read |

- **Previously:** 2026-10-27 (earlier). **Slice 4 (book-ahead), the "Add walk-in" removal and the city question: all merged and live on the website, the
  app halves merged.** Six PRs between 09:28 and 13:42 UTC on 2026-10-26 that no wrap recorded; this entry is that wrap. No payment or booking contract changed.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #200 → `eb11985` (merged 09:28 UTC, **live**) | ROADMAP 53 slice 4: a doctor or test can limit how far ahead patients may book. Nullable `max_days_ahead` on `Doctor` and `Scan` (migrations doctors `0020`, scans `0005`), a `too_far` reason in `bookings/capacity.py`, a picker on both forms and on the date strips; the cap is 6 days (Vishnu kept it, #201) | built and `/ship`-ed in an earlier session: backend 873, web 341, CI green; live 2026-10-27: `/api/doctors/` returns `max_days_ahead` (null), so doctors `0020` has run; scans `0005` and the picker not checked |
  | web #201 → `f5aace8` (docs, 09:28) | records that slice 4 passed `/ship` and that the cap stays at 6 | docs only |
  | web #202 → `8a0e04f` (13:10 UTC, **live**) | removes the front-desk *Add walk-in* button and `WalkInForm.js` (and its test) from the hospital queue; `POST /api/bookings/walk-in/` stays for installed apps | web 341 → **336** (−5, the deleted `WalkInForm.test.js`); no Python touched; the live bundle `main.8296ce4e.js` has no "Add walk-in" (2026-10-27) |
  | web #203 → `14baacc` (13:42 UTC, **live**) | a plain tap on a city card on the home page opens one question, *What are you looking for in {city}?* (Doctor / Scan or test / Hospital), then the matching list; new `CityIntent.js`, `Hero.js` opens it, `AllDoctor.js` starts on the Scans tab for `?kind=SCAN_CENTER`; strings in en/hi/te/kn | web 336 → **342** (+6, `Hero.cityIntent.test.js`); backend 873 unchanged; seen in a browser at desktop and phone width against a stub API (per the PR); the live bundle has "looking for in" (2026-10-27); the hi/te/kn wording not seen |
  | app #74 → `3d3b20f` (13:13) | the same removal in the app: `WalkInForm.tsx` and its test | jest 587; `tsc` clean, `expo lint .` 0 errors (8 warnings); ships with the next build |
  | app #75 → `76ad63e` (13:42) | `CityIntentModal.tsx`, a bottom sheet with the same question; `doctors.tsx` takes `kind` (plus a `ts` param so a repeat pick lands on the right tab); `hospitals.tsx` takes an optional `city`; strings ×4 | jest **598** in 58 suites; `tsc`, `expo lint .` and `expo export --platform android` clean; checked on Expo web at phone width against a stub API (per the PR); not on a device; ships with the next build |
  | found | #202 and #203 (and app #74, #75) each bumped only the test-count line in `CLAUDE.md`; neither ROADMAP nor WORKLOG got an entry, so both stopped at #201 until this PR | `gh pr list --state merged` and `git log`, 2026-10-27 |
  | found + fix | `/ship`'s frontend baseline said 341 while `main` prints 342 | fixed to 342 in `.claude/commands/ship.md` in this PR |
  | found | `/api/app-version/` still says `latest_version: 1.6.1` (read 2026-10-27) | `curl`; Vishnu's step (`APP_LATEST_VERSION`), ROADMAP Now item 2 |
  | found | installed apps (1.7.0 / vc53 and earlier) still show *Add walk-in*, and it still works | by design: the endpoint is kept; the button goes with the November build |
  | carried | the free reschedule (`PATCH /api/bookings/reschedule/<id>/`) checks neither `too_far` nor `too_soon`; the book-ahead picker and date strip have never been seen in a browser | ROADMAP Now item 3 (a) and item 1. **The free-reschedule half was fixed later the same day: web #205** (entry above) |

- **Previously:** 2026-10-26 (before slice 4 and the evening PRs). **The home page, a visible city button and a sign-up popup (ROADMAP item 56): all merged, the website half live.**
  Four PRs and a docs PR, no API change and no migration: #196 and app #72 merged at 08:46 UTC the same morning; #197 at 08:55, #198 at 08:56 and app #73 at 08:57. Vishnu asked for the cities link the website already had (the footer
  link to `/doctors/hindupur`) to be made visible on the home page of the website and the app, a redesigned home page with the
  unwanted text gone and more access to doctors and hospitals, and a sign-up popup for a number with no account.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #196 → `928edb6` (merged 08:46 UTC, **live**) | the home page opens on search, a **Choose your city** button per city with doctors (→ `/doctors/<city>`), specialties, hospitals and doctors; **removed** the typed-in stats ("2,400+ tokens", "94% on-time", "4.8 rating", "18 hospitals"), the demo token card and its invented queue, "thousands of patients", the feature cards and the pricing bullets; a closing band with Hospital Login beside the three registrations; the fee reads `PLATFORM_FEE`; dead `hero.*` strings out of en/hi/te/kn, three labels and plural counts in | web 304 → **312** (`Hero.home.test.js`; 7 of 8 red on the old page); `Hero.pass.test.js` untouched and green; CI green incl. the Vercel preview; seen at desktop, 375 px and in Telugu against a stub API (12 doctors, 7 hospitals; a 3-city variant) |
  | web #197 → `712cf15` (merged 08:55 UTC, **live**; `main` had been merged in as `4aeed65`) | Get OTP / Sign In with a number that has no account opens a sign-up popup (name → OTP → password) instead of "not registered"; Sign In with only a number asks `/auth/check-mobile/`; a real account with a wrong password never gets it; no SMS until *Send OTP*; the password rule moves to `services/password.js` | web 304 → **319**, **327** with #196 merged in, 52 suites (`Login.registerPrompt.test.js`; 11 of 15 red on the old `Login.js`, the 4 "must not open" guards pass either way); `profilecreate.test.js` untouched and green; CI green; the whole journey walked in a browser against the stub (weak password refused, then signed in, avatar in the nav); CI green on the merge (`712cf15`) |
  | app #72 → `bf45d49` (merged 08:46 UTC; ships with the next build) | the same home in the app (`HomeScreen.tsx`): search, city buttons (→ Doctors tab on that city), hospitals (→ hospital page), doctors; stats row, CTA banner, feature cards and how-it-works paragraphs removed; 28 dead strings out and 6 in, ×4 languages; `utils/homeSummary.ts`; the role-gating scan extended to every new section | jest 543 → **570** (+27); `tsc` and `expo lint .` clean (0 errors); `expo export --platform android` bundles; mutation-checked (removing the hospital gate from the search box fails 2 tests); CI green; seen on Expo web at 390 px against the stub, and in Telugu |
  | app #73 → `7346e05` (merged 08:57 UTC; ships with the next build) | the same sign-up as a bottom sheet on the login screen (`RegisterPrompt.tsx`), 29 `rp_*` strings ×4, `passwordProblem()` in `utils/password.ts`, the unused `lg_not_registered` removed | jest 543 → **565** (+22; 12 of 21 red on the old `login.tsx`); `tsc` and lint clean; the sheet seen on Expo web at 390 px (the Get OTP path); the whole journey is covered by tests that mount the real screen; CI green on the PR |
  | web #200 (open; tip `43a73ee`, `main` merged in through #198; built by the "Push slice 4" session) | ROADMAP 53 slice 4: a doctor or test can limit how far ahead patients may book. Nullable `max_days_ahead` on `Doctor` and `Scan` (migrations doctors `0020`, scans `0005`: `AddField`, no default, so old rows mean no limit); one `too_far` reason in `check_slot_available`, shared by create-order (409 `{message}`), the `/verify/` backstop (refunds a new booking in full, retryable 409 on a paid reschedule) and the slot list (a `too_far` flag; those slots are also `full: true`); the date strips and both forms (`BookingWindowPicker.js`, capped at 6) | backend 852 → **873** (+21, `bookings/tests_max_days_ahead.py`), web 327 → **341** (+14); CI green on the PR; the session's own `/ship` run: backend 873 OK four times with zero `graph.facebook.com` lines, `makemigrations --check` clean, the three payments modules plus the new tests 183 OK, secrets scan clean; **no UI looked at in a browser** |
  | found | `src/App.css` has a stray global `aside { text-align: center }` and a red `aside button` rule | the first city card used `<aside>` and rendered centred; the new code avoids `<aside>`, the rule is untouched |
  | found | the home said "4.8 patient rating" with no rating system (the open bullet in ROADMAP 55) and "Join thousands of patients" with a handful of real bookings | removed in #196 and #72 |
  | found + fix | web #196 and #197 conflicted on exactly one line, the test count in `CLAUDE.md`, as predicted once #196 merged; resolved in #197 from a real run of the merged result (327 in 52 suites); app #72 and #73 merge cleanly | `git merge-tree` before; merge commit `4aeed65` after |
  | live check | `www.tokenwalla.com` serves bundle `main.bd4b24f9.js`: it contains "Choose your city", "Browse by Hospital" and "Run a hospital, clinic or lab" and no "2,400+" or "thousands of patients"; the API's `/health/` still said `f075eabf` | `curl` of the public page and bundle, 2026-10-26; #196 changed no backend |
  | live check (after #197) | `www.tokenwalla.com` now serves `main.1d769da6.js`: "Choose your city" and "Run a hospital, clinic or lab" are in it, "2,400+" and "thousands of patients" are not; the popup's "Wrong number? Change it" is in lazy chunk `100.6b6296d3`; `/health/` → `d8df8573` | `curl` of the public page, the bundle and each of its 32 lazy chunks, 2026-10-26; web CI green on `928edb6`, `712cf15` and `d8df857` |
  | found + fix | `.claude/commands/ship.md` said the frontend baseline was 291; #193, #194 and #196 each moved the count without touching it (I missed it in #196 too) | fixed to 327 in #197 (`be43c6e`) |
  | found | the Vercel previews are behind Vercel's login; whether they use the real API was **not checked** (the read of the project's env vars was refused), so assume they do | opened one in the browser pane: login wall; not signed in |
  | found | Metro keeps the old `API_BASE_URL` in its cache; a synthetic mouse click does not fire a React Native Web `TouchableOpacity` in a scaled emulation | `expo start --clear` fixed the first; `.click()` from the page fired the second |
  | found | app #72 and #73 had only ever been tested apart | on app `main` `7346e05` (fast-forwarded from `8dc364e`): `tsc` clean, `expo lint .` 0 errors (8 warnings), jest **592** in 58 suites (543 + 27 + 22) |
  | found | web #198 merged after #197 and still said #197 and app #73 were open; the three merged within three minutes of each other (08:55 to 08:58 UTC) | this follow-up docs PR; a wrap written while its PRs are open is stale as soon as they merge |
  | found | `/api/app-version/` still says `latest_version: 1.6.1` although 1.7.0 / vc53 has been out since 2026-10-24 | `curl`, 2026-10-26; Vishnu's step (`APP_LATEST_VERSION`), ROADMAP Now item 2 |
  | found | the free reschedule (`PATCH /api/bookings/reschedule/<id>/`, `RescheduleBookingView`) checks the slot, its capacity and priority seats but not `too_far` or `too_soon`; a paid reschedule through `/verify/` is checked | read in `bookings/views.py` on the PR branch; left as it was; ROADMAP Now item 6 |
  | found | the "over 300" batch tests in `src/hospital/Hdashboard.bulkSelect.test.js` take about 2 s against jest's 5 s limit and timed out in 3 of the slice-4 session's 9 full web runs under load, on clean `main` too | the session's runs (not re-run here); re-run a red job, a longer timeout is its own change |
  | found | `backend/test.db` is not gitignored (`.gitignore` has `*.sqlite3` only), so `makemigrations --check` leaves an untracked empty file; it was in this checkout's status at the start of the wrap | `.gitignore` read; ROADMAP Now item 6 |
  | found | the slice-4 window is capped at 6 days, not the 30 in ROADMAP 53's defaults, because every date strip is today + 6 | the session's report; **Vishnu kept 6 on 2026-10-26** (ROADMAP Now item 3) |
  | open | the live site on a phone; `APP_LATEST_VERSION`; app #71; slice 4 (book-ahead: web #200, through `/ship`; Vishnu keeps the 6-day cap, will look at the form once and merge it); a hi/te/kn reader (the website's are already live) | ROADMAP Now |

- **Previously:** 2026-10-25 (latest, evening). **Showing up in Google (ROADMAP item 55).** Two web PRs, a Search
  Console clean-up and a Business Profile clean-up. The Search Console work was done from Vishnu's vishnu.vy143 Google
  account's domain property (vishnuvardhan122004 was added as Owner); the Business Profile is under vishnuvardhan122004.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #193 → `c8a05f6` | `/og-image.png` never existed (the SPA rewrite answered it 200 with `index.html`); the favicon was a 1408×768 banner; the JSON-LD claimed a 4.8 rating from 240 reviews and a placeholder phone; `/doctor/:id`, `/privacy`, `/terms`, `/refund` all declared the home page as canonical; the sitemap was dated April; a stray `public/robots` named `tokenwalla.in` | `src/publicSeo.test.js` (4 tests); live check: `og-image.png` → `image/png`, no `aggregateRating`, `/privacy` and `/doctor/4` carry their own title and canonical |
  | web #194 → `9fb3c5e` | `/doctors/:city` (`CityDoctors.js`): a city's doctors grouped by hospital, linked to `/doctor/:id`, `noindex` for an unknown city or a failed load; `scripts/sitemap.js` (after `react-scripts build`) appends every city and doctor URL, and ships the static sitemap on any failure; the footer links `/doctors/hindupur` | web 295 → **304**; red-checked (slug and noindex); `CI=true npm run build` clean; page seen in a browser at desktop and 375 px against a local stub; live sitemap **35** URLs |
  | Search Console | sitemap resubmitted (35 pages, Success); the mistaken `/about` entry and the old apex sitemap removed; indexing requested for `/`, `/alldoctor`, `/privacy`, `/doctors/hindupur` | seen in the UI; "Discovered pages" read 10 until the resubmit, then 35 |
  | Business Profile | removed the disabled duplicate (shop code `11664404564304262766`); applied a new description, four services, a booking link to `/doctors/hindupur`, a logo and cover, one post and replies to all four reviews | **all pending Google's review, not yet seen public** |
  | found | audit: 13 pages indexed, 146 clicks / 954 impressions in 16 months, no manual actions, no security issues; **all 24 doctors and 18 hospitals are in Hindupur** | Search Console; public `GET /api/doctors/` |
  | found | baseline: TokenWalla is not on page 1 for "doctor appointment hindupur" or "hindupur doctor appointments" (Justdial, Practo, Apollo 24\|7, MFine, MediBuddy are) | Google, 2026-10-25 |
  | found | Business Profile: no category exists for appointments or booking ("appointment", "booking", "mobile app" return none); the editor has no social-links section; the phone and "Offers online appointments" edits are stuck "taking longer than expected" | Business Profile editor |
  | open | apex `tokenwalla.com` → `www` is a 307; the two stuck profile edits; the hospitals' own appointment links; Search Console Pages about 2026-11-01 | ROADMAP item 55 |

- **Earlier today:** 2026-10-25. App 1.7.0 / vc53 built (2026-10-24 23:54 IST) and updated to by Vishnu; the app
  is level with the website. October is at 6 production builds. No website code changed in that part of the day.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | app #67 | Services → Tests and the patient centre page painted every test (~30,000 views at 800) | 800-test list paints 30 cards (1,340 nodes, measured); red on the old sources |
  | app #68 | the website parity set: test search, tests-first browse results, token instructions + doctor form field, select mode with bulk edit/delete (batches of 300), CSV import, name/type suggestions, GST receipt | jest 414 → 543; every new test red on the old sources; 13 checks of the app's real requests against the real Django code (throwaway DB), all pass; two reviews, 23 findings, all fixed; screens seen on Expo web at 375 px against a mock API; **not on a phone** |
  | app #69 | CI: `npm ci`, `tsc`, `expo lint .`, `jest --ci` on every PR | clean-checkout run in UTC; each step fails when it should; first GitHub run passed. Needs "required" in branch protection |
  | app #70, #64, #65 | version 1.7.0 (+ RELEASING note); running-late draft fix; delay reason on the patient banner | merged 2026-10-24 |
  | build | **vc53 / 1.7.0**, EAS `386604c3`, `main` `8dc364e` | finished; `.aab` 73.7 MB, SHA-256 `3410d10f…d594`; baked config: prod API, live Razorpay key, Sentry, v1.7.0; same keystore as vc44 to vc52 |
  | audit | before the build | `expo-doctor` 17/18 (patch drift); `npm audit` 29 (tooling, plus axios and nanoid whose flagged paths do not run on RN); live API on current `main`, every endpoint present (401, not 404) |
  | found | `RECORD_AUDIO` is in the manifest, unused (`expo-camera` plugin default) | not new in 1.7.0; ROADMAP Now item 6 |
  | found | a bare `expo lint` skips `utils/`, `services/`, `hooks/`, `constants/` | `expo lint .` covers them; CI uses it |
  | found | pushing a workflow file needs the `gh` `workflow` scope | `gh auth refresh -h github.com -s workflow` |
  | found | the production guard fires on prose that quotes the live-key prefix | a false positive; reword, do not edit the guard |
  | open | `APP_LATEST_VERSION` still `1.6.1`; app #71; CI "required"; which on-device paths were checked | ROADMAP Now |

- **Previously:** 2026-10-24 (web, before the app release). ROADMAP item 54: Select mode on a
  centre's tests list is live (web #188 → `1b506c5`, merged 12:22 UTC). No
  production app build then (October was at 5).

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #188 (item 54) | a **Select** button on *Your tests*; Select all; bulk **Edit** (price set or raise/lower, listed/hidden, days, time slots, prep note) and bulk **Delete** (a test with bookings is set to Hidden); `POST /api/scans/bulk-update/` and `/bulk-delete/`, additive, all-or-nothing, per-row `IsScanOwnerCenterOrAdmin` + `ScanSerializer`, `payment_collection_mode` and `center` not editable | +16 backend (847), +15 web (286); 10 of the first 12 web tests red on the old `Hdashboard.js`; 0 `graph.facebook.com`; `makemigrations --check` clean; strict build clean; PR CI 4/4 green; seen at desktop + 375 px against a throwaway mock, **never the real backend** |
  | review | 3 lenses + a skeptic over the diff | 6 findings confirmed (4 distinct), all fixed: copy said "hidden from patients", the delete prompt read live ticks, the edit panel opened under the sticky navbar, a whitespace slip, a stray `test.db`; 11 refuted |
  | live | #188 → `1b506c5` | merged 12:22:52 UTC; `/health/` → `1b506c58`; an unauthenticated POST to `/api/scans/bulk-delete/` → 401. **Vercel production not checked** |
  | docs | baselines in CLAUDE.md and `/ship`: 847 / 286 | measured |
  | found | `available=False` does not hide a test from patients | `ScanViewSet.get_queryset` has no `available` filter; the centre page shows the price and a disabled "Unavailable" button; ROADMAP 54 and Now |
  | found | **a payment captured on a deleted test is not refunded** | `/verify/` returns "Scan not found." after capture; same through the single Remove button; **web #189 open** |
  | found | Codex review: "usage limit reached" on #188 too | no automated review ran |
  | found | the CI `DATABASE_URL=sqlite:///test.db` leaves an untracked 0-byte `backend/test.db` | not in `.gitignore`; stage by file name |
  | found + fix | Select all over 300 tests: "Too many tests at once (maximum 300)." | the page sent every id in one request, the server caps a request at 300. **Web #191 open:** `postInBatches` sends 300 at a time; a failing later batch closes the panel and says how far it got. Web 286 → 291 (+5, all red on the old sources), backend unchanged (847), strict build clean, act() warnings 42 before and after. **Not seen in a browser** |
  | open | web #189 (refund fix), web #191 (over 300); the app mirror of Select mode (not started) | `gh pr view`, 2026-10-24 |

- **Previously:** 2026-10-24 (latest, before #188). ROADMAP item 53 slice 3 is live (web
  #186 → `69e868e`, merged 09:38 UTC). No production app build (October is at 5).

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #186 (item 53 slice 3) | `Doctor.instructions` (migration `0019`, `db_default=''`); one `Booking.instructions` rule (doctor's note, or the test's `prep_instructions`); additive `instructions` key at all 4 `/verify/` booking dicts and on `BookingSerializer`; "Before you come" box on the token page; "Instructions for patients" field on the doctor form | +8 backend (831), +7 web (271); **5 of 16 web and 5 of 29 backend new tests red** on the old sources; 0 `graph.facebook.com`; `makemigrations --check` clean; build clean; PR CI green before merge; token page seen at 375 px, **doctor form field tests only** |
  | live | #186 → `69e868e` | main CI success 09:38:36 → 09:40:20 UTC; `/health/` → `69e868e0`; all 24 live doctors carry `instructions`; bundle strings found |
  | docs | baselines in CLAUDE.md and `/ship`: 831 / 271 | measured |
  | found | Codex review: "usage limit reached" on #186 too | no automated review ran |
  | closed | app #66 and web #176 | both MERGED (`gh pr view`, 2026-10-24) |

- **Previously:** 2026-10-24 (later). ROADMAP item 53 slices 2a and 2b were
  live (web #183 → `82307cd` at 07:11 UTC, #184 → `0d65012` at 07:21 UTC);
  no app PR for them yet. No production app build (October is at 5).

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #183 (item 53 slice 2a) | a search box on a centre's menu past 5 tests (patient page and the dashboard's "Your tests"); a **Search words** field on the test form (`Scan.keywords`, which the form never sent); shared `src/services/matchTest.js` | +10 web (255); **5 of 7 source-dependent tests red** against the old `ScanCenterDetails.js` / `Hdashboard.js` (the other two assert "no box on a short menu"); backend 822 OK / 2 skipped, 0 `graph.facebook.com`; `makemigrations --check` clean; `CI=true react-scripts build` clean; CI 4/4 green; centre page seen at desktop + 375 px against a throwaway mock, **dashboard half tests only** |
  | web #184 (item 53 slice 2b) | the Scan Centres / Blood Tests tabs list matching tests first (test, centre · city, price; cheapest first; ten rows), each opening on the centre page with `?scan=ID`; `ScanCenterDetails` opens that test, counts the view, scrolls to it | +9 web (264); **6 of the new tests red** against the old `AllDoctor.js` / `ScanCenterDetails.js`; backend 822 OK / 2 skipped, 0 `graph.facebook.com`; build clean; CI 4/4 green; seen at desktop + 375 px, a row opened its test |
  | live | #183 → `82307cd`, #184 → `0d65012` | `/health/` → `82307cde`, then `0d650129`; main CI success for both (07:12:53 and 07:23:16 UTC); bundle strings found: "Search words (optional)", `sc-search`, `test-hits`, `?scan=` handling |
  | docs | web baselines in CLAUDE.md and `/ship`: 245 → 255 → 264 | measured, +10 then +9 |
  | found | Railway deployed #183 before its CI run finished | `/health/` said `82307cde` while the run for `82307cd` (07:11:25 → 07:12:53 UTC) was in_progress; #184 not measured the same way. ROADMAP "Wait for CI" item stays open |
  | found | the browse page's centre tabs show the doctor placeholder, and its city dropdown is built from the doctors' cities | `AllDoctor.js`; both predate this work, neither changed |
  | found | Codex review: "usage limit reached" on #183 and #184 | no automated review ran on either; the gate and red-checks were the only review |
  | found | a mock API that ignores `?center=` on `/scans/` makes a small centre look like it has every centre's tests | seen while checking #184 in the browser; not a bug in the code |
  | open | tokenwalla.app #66 (slice 1 app half) and web #176 | `gh pr view`, 2026-10-24 |

- **Previously:** 2026-10-24 (earlier). Item 53 slice 1 live (web #181 →
  `3f867cc`, merged 06:35 UTC); its app mirror open as #66.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | ROADMAP 53 | Vishnu's eight asks (informal English) scoped by questions after a 4-agent read-only code map, recorded as eight slices in order "quick wins first" | the map found ask 8 (QR auto-accept) already live as item 51, and that there is no doctor login: "all dashboards" = the hospital dashboard |
  | web #181 (item 53 slice 1) | **All days** + four quick-hours presets (9–9, 9–1, 9–6, 6–9 PM; replace the slots) on the doctor and test forms; queue: Waiting wide, side stack, empty section = header only, Completed closed by default, count tiles above the tabs removed | +10 web (245); **9 of 10 red against the old `Hdashboard.js`**, the 10th a regression guard; backend 822 OK / 2 skipped, 0 `graph.facebook.com`; `CI=true react-scripts build` clean; CI 4/4 green; queue seen at desktop + 375 px, doctor form clicked |
  | tokenwalla.app #66 (item 53 slice 1, app half) | `components/QuickHours.tsx` on the doctor form and the test editor, All days on the test editor, queue: tiles gone, empty section = heading, Completed closed; presets identical to the website's; no API, native or `app.json` change | +9 jest (408); **6 of the 11 tests in the two touched files red** against the old `dashboard.tsx` / `ScanEditorModal.tsx`; `tsc`, `expo lint`, `expo export` android clean; seen on Expo web at 375 px; no build made |
  | live | web #181 → `3f867cc` | `/health/` → `3f867cc9`; the squash carried all 3 commits, wrap docs included |
  | docs | CLAUDE.md and `/ship` baselines were stale (756 / 206) | measured on `main`: 822 backend / 235 web (#179, #180 never bumped them); now 822 / 245 |
  | review | 3 lenses + a skeptic on the diff | 4 raised, 3 kept (docs / test nits), all fixed (incl. a test that a preset drops an on-grid slot); 1 dropped |
  | found | `.tw-stat*` CSS lives in `Hdashboard.js` and `HPayments.js` uses it; a lint error already at `Hdashboard.scanForm.test.js:36` | ROADMAP item 53 |

- **Previously:** 2026-10-20. Doctor-late follow-ups built and open; merged
  branches and stale worktrees cleared. Website `main` was `da2ef30`, live;
  web #176 / #177 and app #64 / #65 open then.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #176 (ROADMAP 52) | each delay push gets its own panel id (`delay-{id}-{minutes}-{reason}`); the 2nd+ delay no longer vanishes from the panel | +1 backend (752); red against the old `push.py` (`1 != 3`); 0 `graph.facebook.com` lines |
  | app #64 | a stale timer draft follows the server after an external clear | +2 jest (401); the stale-draft test red against old; `tsc` / eslint / `expo export` clean |
  | web #177 + app #65 | running-late reason stored (migration 0018, additive, `db_default`) and shown on both patient banners | +5 backend (756), +1 web (206), +4 jest rendering the real my-bookings screen (403); 5 backend mutations each caught; web + app red against the old screens |
  | housekeeping | removed 5 merged, clean stale worktrees (kept `clever-chebyshev`: its PR was closed unmerged); deleted 109 web + 21 app remote branches whose tip equals a merged PR's head and that had no open PR | any is restorable from its PR page ("Restore branch"); kept every branch with no PR, a closed-unmerged PR or a moved tip, incl. `feat/booking-chat` |
  | found | the app repo's `TASKS.md` is local, untracked and stale since August (still says `latest_version` 1.4.0); ROADMAP is the plan | left alone |

- **Previously:** 2026-10-16 (**seventeenth session**). A correct QR scan
  marks the patient In Consultation with no tap, live on the website.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #167 → `c1039b6` (item 51) | a scanned, today's `CONFIRMED` / `ON_HOLD` booking is POSTed with no tap; other dates keep the button + "not today" hint | +2 web (198); both red against the old `QRScanner.js` |
  | web #168 → `785101e` | per-device "Auto-mark" switch (localStorage, default ON) + card clears after 3 s; carries `e8a391b`, pushed to #167's branch 4 min after it merged | +1 web (199); live chunk `655` has `tw_scan_auto_confirm`; switch seen at 1280 + 375 px |
  | app #61 → `71da461` | same on the app scanner (AsyncStorage switch; the camera reopens after the clear) | +3 jest rendering the real screen (380); 2 red against old; `tsc` / lint clean, `expo export` android; switch seen on Expo web |
  | live | — | `/health/` → `785101e4`; CI green 14:48:43 UTC; Railway went live 10 s before #168's Backend tests passed (ROADMAP Now #4) |
  | found | from 14:33:52 to 14:47:34 UTC the website auto-confirmed with no off switch (merged mid-push) | memory `merging-web-vs-app-repo` updated |

- **Previously:** 2026-10-16 (**sixteenth session**). Walk-in token live
  on the website; Book-again / priority WhatsApp live but inert until Meta
  approves.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #164 → `d8e4505` (item 49) | confirmation picks `booking_confirmation_link` (Book-again URL button → `/doctor/<id>` or `/scan-center/<id>`) or, for priority, `priority_booking_confirmation`; both settings blank by default, so nothing changed live | +8 tests (727); red-check: two mutations of the template choice each fail 2 |
  | Meta, from Vishnu's Chrome | §19 + §20 submitted on the **Tokenwalla** WABA: Utility, **In review**; all 18 older templates Active (§18 too → item 37 closed) | each body/footer/button read back via JS; rows confirmed in the list |
  | web #165 → `fae1f18` (item 50) | `POST /api/bookings/walk-in/` + **Add walk-in** form: password-less patient by mobile, 409 `slot_full` + override, slot-less = `Walk-in`, ₹0 / no Payment, consent-gated WhatsApp | +11 backend (738), +5 web (196); payout cron settles ₹0 on a FULL doctor; red-check: hospital filter + capacity |
  | app #60 | same form on the app queue; `maxLength` scan widened to `components/` | 377 jest, `tsc`/eslint clean, `expo export` android; scan red-checked |
  | e2e, both clients | token issued, row in Waiting on web and Expo web | throwaway-key API; `WhatsAppLog` 21 → 21; test rows + session deleted |
  | live | — | CI green 10:52 UTC; walk-in route 401 vs unknown 404; form in `655.bd8d1d45.chunk.js` |

- **Previously:** 2026-10-16 (**release session**). vc52 cut on Vishnu's
  go-ahead: October's 5th production release.

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | app #59 → `6a932e6` | 1.6.0 → 1.6.1; `RELEASING.md` gains the missing vc51 row, the vc52 row, and the reason for a 5th October release (#58) | 372 jest; `expo export --platform android` bundled before spending a versionCode |
  | EAS production build `78433737` | **vc52 / 1.6.1**, Android `.aab`, carries #58 (hospital list from Home) | `build:view` → FINISHED, versionCode 52 |
  | app #57: `main` merged in | conflicted with #59 on the vc51 row; kept #59's ("uploaded 2026-10-15"), filled vc52's commit + EAS id, upload pending | diff vs `main` is `.easignore` + one tally row |
  | found | without #57, `.easignore` (which replaces `.gitignore` for EAS) let vc52's archive include local `CLAUDE.md` / `TASKS.md` / `memory/` / `dashboard.html` | secret-pattern scan: no credentials, notes only |
  | Play R8 nag, again | left parked on the next Expo SDK upgrade (Vishnu's call) | ROADMAP item 26 "Parked" note |
  | vc52 live (Vishnu) + `APP_LATEST_VERSION=1.6.1` | update prompt now points 1.6.0 and older at 1.6.1 | `GET /api/app-version/` → `latest_version: "1.6.1"` |
  | app #57 → `e24bd63` | `.easignore` keeps `CLAUDE.md` / `TASKS.md` / `memory/` / `dashboard.html` out of EAS archives; vc52 row → uploaded 2026-10-16 | merged MERGEABLE/CLEAN |

- **Previously:** 2026-10-15 (**fourteenth session**). The website on a
  phone (ROADMAP item 47) and the app's hospital list (item 48), all three
  PRs merged by Vishnu.

  | Change | What it fixed | Proof |
  |---|---|---|
  | app #58 `a775261` + `a279f36` → `1ece14f` | Home's "Hospitals" stat opens a hospital list → hospital page with its doctors; long doctor names wrapped, not clipped | 372 jest (+2 role-guard checks), `tsc` + eslint clean, `expo export` android; clicked through on Expo web against a local API |
  | web #158 → `eb4cd94` | hospital dashboard on a phone: one-row header, compact stats/tabs, Call \| Hold \| Scan in one row, On Hold above Completed; `.d-flex !important` had disabled the mobile grids; sticky Save bar 32px short (`.row>*` max-width); Payments table → cards | 191 web; measured at 320 / 375 / 1280 on local data; 3-lens review, one finding (logo/name gap) fixed |
  | web #159 `485e710` | admin panel scrolled 143–573px sideways (`.adb-main` no `min-width:0`); doctor page cut off its booking section on the left (`1fr` + `direction:rtl`) | before/after `getBoundingClientRect` audit |
  | web #159 → `c9751da` | **invisible phone menu on every page** (`--gray-700` undefined); admin had no phone nav; admin tables → cards; My Bookings card; tap targets 40–44px | audit: 27 routes × 320/768 × 4 roles = 54 loads, 0 overflow; 191 web; eslint clean on 18 files |
  | merged + live | — | site `main.0a84b22a.js`; `/health/` unchanged `7ab67b61`; CI green on `eb4cd94` / `c9751da` (14:24 UTC) |
  | web #153 → `c585666` (item 44) | a block from the Django admin form now signs the user out too | CI green; merged after this session's wrap |
  | web #150 → `fc33fbd` | `create_admin_user` crashed in Railway's pre-deploy when the admin row was missing | `/health/` → `fc33fbd0` **while its CI was still running: sixth time**. Backend job passed 15:07:27, live 15:07:30, website job green 15:08:44 UTC: "Wait for CI" likely requires the backend job only (ROADMAP Now #1) |

- **Previously:** 2026-10-14 (**thirteenth session**). PR #153 (ROADMAP
  item 44) brought up to date and through `/ship`. Nothing merged.

  | Change | What it fixed | Proof |
  |---|---|---|
  | #153: `main` merged in (`5c8718e`) | conflicted with #105 in `BlockUserView`; resolved onto one helper, `sessions.sign_out_everywhere`, which replaces `_revoke_all_tokens` in block, delete and the Django admin | 717 backend (2 skipped) / 191 web, 0 `graph.facebook.com`; `makemigrations --check` clean |
  | #153 review fix | the admin hook fired only on `status == 'blocked'`; the field is free text and auth refuses every non-`active` value, so a typed `Blocked` skipped the sign-out | the admin test now posts `Blocked`; red on `== 'blocked'` |
  | found | the admin form can type `status = deleted`: signs out now, but skips the anonymisation | ROADMAP item 44, low, not fixed |

- **Previously:** 2026-10-13 (**twelfth session**). Priority booking,
  scoped → built → reviewed → shipped → live (ROADMAP item 46).

  | Change | What it fixed / added | Proof |
  |---|---|---|
  | web #156 `4dbb597` (API) | priority seats: `Doctor.priority_fee` / `priority_per_slot`, `Booking.is_priority`, `Payment.priority_fee`; fee folded into `doctor_fee`, +18% GST; create-order / verify / receipt / slot-availability | `payments/tests_priority.py` (fee math, checkout, refund-on-race, ledger, queue, form) |
  | web #156 (queue) | the queue ordered by booking time across the whole day; now slot time → priority → booking time everywhere (`bookings.utils.queue_sort_key`) | `test_queue_is_slot_time_then_priority_then_booking_time` |
  | web #156 `029cce6` (website) | checkout option, Edit Doctor fields, ⭐ queue badge, My Bookings badge | `Payment.priority.test.js`; local preview ₹525.37 → ₹584.37 |
  | web #156 `12eac25` (review fixes) | a paid priority booking couldn't move once priority was switched off; removing payout details locked every doctor edit; labels omitted the seat | 5 regression checks, red on the pre-fix code |
  | web #156 `f3b6c98` | CLAUDE.md money rules said GST applies only to platform + gateway | — |
  | app #55 `fa6e6ae` + `923fa8e` | the same in the app, en / hi / te / kn | 370 jest, `tsc` clean, `expo export` all platforms, Expo web check incl. Telugu |
  | merged + live | — | 716 backend (2 skipped) / 191 web, measured; `/health/` → `7ab67b61`; `/api/doctors/` serves `priority_fee`; Railway live before `main`'s CI finished (fifth time) |

- **Previously:** 2026-10-12 (**eleventh session**). #105 and #102
  brought up to date, reviewed, fixed, and through `/ship` (ROADMAP Now
  step 6, item 45).

  | Change | What it fixed | Proof |
  |---|---|---|
  | #105: `main` merged in twice (`5f71fc0`, then `b125815` by the tenth session for #151) | 43 commits behind; the `BlockUserView` conflict keeps `_revoke_all_tokens` + `revoke_sessions` | 693 backend (2 skipped) / 184 web, 0 `graph.facebook.com`; `get_user` still runs `check_session`; `sessions/` routes intact |
  | #105 fix `16ae679` | a deleted patient's phone kept getting pushes (pass expiry, scan reports) | `test_deleted_patients_device_stops_getting_pushes`, red on the old view |
  | #102: `main` merged in (`8c8be3e`, `2af6c00`) | 24 days behind; only the count lines conflicted | 686 backend (2 skipped) / 188 web, 0 `graph.facebook.com`; payments modules 160 OK |
  | #102 fix `c825417` | Print / Save PDF printed a blank page then a 0px-wide sliver; the receipt is now portalled to `<body>` | before/after PDF from headless Chrome (blank + sliver → one full page); jest pins the modal under `<body>`, red without the portal |
  | #102 fix `3284971` | pre-split payments rendered ₹0 GST on a taxable ₹15 under our GSTIN (now 404); `issued_at` was UTC (now IST) | 2 tests in `ReceiptEndpointTests`, both red on the old view |
  | reviews (3 + 2 lenses, adversarial verify) | the rest is recorded, decided, in ROADMAP item 45; refusing to delete a blocked patient was declined by Vishnu | — |
  | filed from #105's review | `create_admin_user` crash → **#150**; hospital block not signing out → **#151** (live) | — |

  | **#105** merged → `1a5278c`, live | — | `/health/` → `e7e46252` (#154 on top); anonymous `DELETE /api/auth/users/1/` → 401, not 404 |
  | #102: `main` merged in again (`a2e8f8e`) after #105 | the count-line conflict, as predicted | 695 backend (2 skipped) / 188 web, measured; count lines set to match |
  | **#102** merged → `f81d5ee`, live | — | `/health/` → `f81d5ee8` at 10:45:33 UTC **with `main`'s CI still running** (fourth time); receipt route 401 unauth; bundle `main.81eb692b.js`, receipt code in chunk `631.213fbf62`; pass on; `num_proxies: 2` |

  **Not done:** one pre-split booking's Receipt checked as its patient
  (Vishnu, ROADMAP Now step 6). Everything in the tenth session's "Not done".

- **Previously:** 2026-10-12 (**tenth session**). Blocking a hospital
  signs its devices out (item 43); the Django-admin block path handed to a
  separate session (item 44).

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#151** merged (item 43) | `BlockUserView` now calls `revoke_sessions()`: a blocked hospital's sessions end and its push rows go, so its tablets stop getting pushes with patient names. A blocked patient keeps their own pushes (deliberate) | 2 tests in `users/tests_sessions.py`, the hospital one red on the old view. 684 backend (2 skipped) / 184 web, 0 `graph.facebook.com`, no migration. Baselines bumped in CLAUDE.md and `/ship` |
  | #151 review | Codex: "make the block atomic". Declined on the thread, since a transaction doesn't narrow the window (`push_to_hospital` ignores `status`; the delete is invisible until commit either way) | thread resolved |
  | found: item 44 | Django admin's User form can set `status=blocked` and skip the blacklist + `revoke_sessions()` | handed to a separate session with a test spec |
  | live check | — | `/health/` → `51c75280` by 09:58 UTC, **while `main`'s CI was still running** (third time); bundle `main.b6ef3195.js` → `main.10043d2b.js` (#148 live); pass on; `num_proxies: 2` |

  **Not done:** Railway's "Wait for CI" (Vishnu); item 42's migration
  proof (Vishnu); `/Adashboard/payouts` (item 35).

- **Previously:** 2026-10-12 (**ninth session**). Hospital signed-in
  devices (item 42) live on web; app half merged.

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#146** → **LIVE** | item 42: a hospital sees every device signed in to its shared login and can sign one or all others out. It takes effect on the device's next request (`sid` checked per request + on refresh); logout and both resets end sessions | `users/tests_sessions.py` (18), red-checked: per-request check off → 6 red, no-`sid` refusal off → 1 red. 7 web tests. 682 backend / 177 web, 0 `graph.facebook.com`. E2E against a local API with a throwaway key: revoked device `/me` 401 + refresh 401 "This device was signed out.", the others 200; the kicked browser cleared storage and landed on `/Hlogin` |
  | #146 review | adversarial agent. **Push leak (medium):** a signed-out tablet kept getting booking pushes, now `DeviceToken.session` + delete on revoke. Logout with an already-rotated refresh left its session live (low), now ended. A scoped IPv6 from XFF would 500 `inet` (low), now dropped | probe tests; each fix's test red on the pre-fix code |
  | web `getLoginPath()` | a device kicked from `/Hprofile` went to the patient `/login` | e2e above |
  | app **#54** merged | hospital Profile devices card; `device_name` on hospital login | 367 jest, `tsc`, `expo export`; rides vc51 |
  | live check | — | `/health/` → `f3dd3330`; `/api/auth/sessions/` 401 unauth; bundle `main.b6ef3195.js`; pass on; `num_proxies: 2`. Railway went live **before** `main`'s CI finished (second time) |

  **Not done:** one real hospital login to prove migrations `users/0004` and
  `notifications/0015` ran (Vishnu); the Play Data safety question.

- **Previously:** 2026-10-10 (**eighth session, second half**). #143 and
  #144 merged and live.

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#143** merged → **LIVE** | item 39 | `/health/` → `b8d72432`, `num_proxies: 2`, pass on. Railway went live ~90s after merge, **before `main`'s CI run finished** (backend job green, website job still running); Vishnu to check what "Wait for CI" waits on |
  | web **#144** (item 38) → **LIVE** | the scan-centre page and its `ProviderAboutPanel` in hi / te / kn: every string, tooltip, aria/alt and the tab title; days and dates via `Intl`; the call link via `<Trans>`. The duplicated "\| TokenWalla" tab-title suffix (pre-existing) fixed | `ScanCenterDetails.i18n.test.js` (6): red 6/6 on the old components, and 3/6 with only the old panel. 170 web, 664 backend; CI build compiles. Browser: te scan + blood, kn blood, against the local API. Live bundle `main.24992fc9.js` carries the te/kn/hi review-fixed strings |
  | #144 review | 4 agents (te, hi, kn, completeness): no high findings; money lines confirmed. Fixed: walk-in, slot-full and askFor wording; hi सेवा शुल्क to match the pass copy; kn "ಮತ್ತು"; case-safe `dayName`; base-language locale (`en-US-IN` would throw); hasOwnProperty, not `Object.hasOwn` (older phones) | the test now scans attributes too |

  **Not done:** a native-speaker skim of the Telugu. The doctor page is now
  mixed (its About panel is translated, the rest isn't); it's the next i18n
  slice.

- **Earlier the same session** (eighth, first half). One fix to a PR (#143)
  and a full pending-work inventory.

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#143** (item 39) | `NUM_PROXIES` defaults to 2 like prod, so losing the Railway variable can't silently move every per-IP limit (OTP burst, SMS ceiling, anon, `ADMIN_SETUP_KEY`) onto Railway's edge; spoof tests now model the real `[client, hop]` chain | at 1: 5 of 7 red; at 3: the pin red; at 2: 7/7. 664 backend (2 skipped), 164 web, 0 `graph.facebook.com`, no migration. Live `/health/`: `num_proxies: 2`, stable ident, forged XFF ignored |
  | ROADMAP **14b** | the runbook table listed 2 of the 4 reminder-cron commands (copying it would drop `close_stale_bookings` + `mark_daily_no_shows`); the API service's `railway.json` (`migrate` pre-deploy) was never in the runbook | table matches `backend/railway.cron.json`; `railway.json` read |
  | ROADMAP **36** | October's release count: **2 of 2** (vc45's bump `3001b8f` is dated 2026-10-02, on Play by 10-03; vc50 uploaded 10-09); the "otherwise" sentence read backwards | `git log` in the app repo |
  | ROADMAP **40, 41** (new) | `feat/booking-chat` orphaned (9 commits, no PR, no trace on `main`); ~45 stale status lines, the `/start`-facing ones fixed | `gh pr list --head`; `merge-base --is-ancestor` against `14d888a` |
  | ROADMAP structure | items 31–41 moved back under **Now**; the banner rewritten | — |

  **Not done:** item 41's remaining drift, and the vc45/vc44 rows in the app's
  `RELEASING.md` (app repo; Play Console confirms).

- **Previously:** 2026-10-10 (**seventh session**). Everything left in Now,
  fixed or decided: **8 web PRs + 4 app PRs**, and the first audit of the two
  never-audited dimensions. **All of web #130–#139 since merged and live**
  (`/health/` `ef570ae5`).

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#130** merged → **LIVE** | item 29: a hospital can't place an order | `/health/` `4d34d8b6`; pass `enabled: true` |
  | web **#131** updated | `main` merged in (guard blocked the force-push, correctly) | 629 backend |
  | web **#132** (claims 4–7) | report notice to the account holder (was an unverified number); centre-worded cancellation (§18, not yet submitted); stale "inert" template comments; §17 trailing variable | 627 backend; 2 tests red on `main`; migration 0014 `sqlmigrate` no-op |
  | web **#133** + app **#50** (claims 15–16) | AllDoctor.js's whole centre mode in 4 languages; singular counts on web and app | web 158 (3 of 4 red on `main`); app 355, `translate()` tests red on `main` |
  | app **#51** + web **#134** (item 33) | 404 a pending/rejected/[TEST] facility on detail **and `/photos/`** (which had no check); both clients show "not available" | 630 backend (7 red), web 156; app render test of the real screen |
  | web **#135** (HD-1, **high**) | hospital *Delete doctor* wiped Payment/Refund/PayoutBatch/DoctorLedger **and shared prescriptions**; missed ON_HOLD/PENDING | 629 backend; 4 new tests red on `main`; money suites OK |
  | web **#136** (SCAN-1/3/4) | a paused centre can be marked paid; unparseable scan slots refused; no dead reschedule on scans | 629 backend (6 red), web 156 |
  | web **#137** (HD-2..6) | edit-form Unavailable alerts patients; Hold/Resume `action` (additive); held patients scan in / can no-show; the patient's own name on the queue; Completed by visit date | 635 backend (8 of 10 red), web 156 (2 red), build OK |
  | app **#52** (HD-1/3/4) | the patient's name on app queue cards; Hold guard + `action`; delete shows the server's reason | render test of the real dashboard, red on `main`; 352 jest |
  | web **#138** (item 34) | `/ship` grepped the EMPTY staged diff and was guard-blocked; now the branch diff, guard-safe | runs unblocked; catches a planted test string |
  | web **#139** (item 35, SCAN-2) | **Vishnu: the provider keeps it.** A late FULL cancellation's unrefunded fee is ledgered (`CANCELLATION_RETAINED`); mark-paid settles on any earning | 633 backend; 8 tests (4 red, 4 controls); money suites 192 OK; migration 0015 no-op |
  | ROADMAP **35–38** added | 35 decided + fixed; vc51; Vishnu submits `centre_cancellation`; follow-ups | — |

  **Caught before shipping:** the app's `nameOf()` called itself after a
  bulk replace, a stack overflow on first render that jest and lint passed;
  `tsc` caught it. And the website's scan-save toast hid every PATCH
  validation error, found only because SCAN-4's fix needed one shown.

- **Previously:** 2026-10-09 (**sixth session**). Three security fixes, one
  PR each, all open and CI-green. **Nothing merged, so nothing live.**

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#130** (item 29) | `create-order` + `pass/redeem` **403 a non-patient/non-admin** (`code: role_cannot_book`) before any DB lookup or gateway call; `/verify/` deliberately left open so a captured legacy order still reconciles | `payments/tests_role_gate.py`, 5 tests; the 3 gate tests are red on `main`; 625 backend, 154 web, money suites 145 OK, 0 `graph.facebook.com` |
  | web **#131** (item 31) | `LogoutView` → `AllowAny` + no auth classes: **app logout now actually blacklists**; a stale header can't 401 it; a non-string `refresh` is 400, not 500 | `users/tests_logout.py`, 4 tests, all red on `main` (the old view 401s with no header, which **confirms item 31**); 624 backend |
  | app **#49** (item 32) | **one refresh per refresh token**; concurrent 401s no longer log out; logout's DELETE joins an in-flight refresh (no leaked DeviceToken row); a retry keeps its own header instead of re-reading storage | 4 new tests in `logout.cleanup.test.ts`, 3 red on `main`; 354 jest, `tsc` 0, `expo export` OK, lint unchanged |
  | claim 2 **decided** | Vishnu: **404 the pending-facility detail, client-first** | now ROADMAP item 33 |

  **The test caught a gap in my design.** The app's request interceptor
  re-reads `access` from storage on every send, *including the 401 retry*. So
  "a joiner retries with the token its refresh returned" was false until the
  interceptor was told to skip `_retry` requests. Without that fix, the
  logout-DELETE case would still have leaked. It only showed up because the
  test asserted *which* token each retry carried, not just that it returned 200.

  **The guard blocks `/ship`'s own secrets grep.** Step 4 greps for the
  literal live-key prefix and `guard-production.py` matches command text, so
  that command can never run. I ran it on the broader `rzp_` pattern and read
  every hit. Logged as a small Next item; the guard was not touched.

- **Previously:** 2026-10-09 (wrap of the 2026-10-05 **fifth session**) —
  **vc50 shipped; a hospital's nav is now Dashboard | Scanner on web and app;
  the logout loop (item 30) is fixed.** Next: item 29's **server gate**.

  | Change | What it fixed | Proof |
  |---|---|---|
  | web **#129** merged + live | hospital `/Hdashboard` header: "← Back to home" → **Dashboard \| Scanner** (tab in `?tab=`); site navbar gives a hospital the same two links | 154 web tests (3 of 4 new red on `main`); `CI=true` build; measured at 375–1025px, 0 overflow |
  | app **#46** (via **#44**) | hospital gets its own **Dashboard \| Scanner** bottom bar; redirected off patient Home | 331 tests incl. `hospitalTabs.nav.test.tsx` (real layout via ExpoRoot); Expo web, dead-port API |
  | app #46 review fixes | Android back ping-pong; previous patient's live "Mark as In Consultation"; second tab bar from Profile; dashboard ↔ login loop | each pinned by a test red on the code before it |
  | web #129 review fixes | Logout pushed off-screen 481–690px; pill lost its accessible name | browser measurements; a11y assertion |
  | app **#47 + #48** | **item 30: logout looped forever on a dead session** — epoch-stamped requests, single-flight logout, 8s task deadline | 13 tests in `logout.cleanup.test.ts`, each red on its predecessor; file no longer calls production |
  | app **#44, #45** merged | the working hospital gate; Alert on web | verified 2026-10-05 (previous session) |
  | **vc50 built** | everything above in one artifact | EAS `79b72faa` `FINISHED`, vc 49→50, from `14d888a` after the full checklist |
  | ROADMAP **31, 32** added | app logout never revokes a refresh token; no single-flight refresh | code reading; not fixed |

  **Testing a hospital role cost a production incident's worth of traffic:**
  the iOS simulator's Debug build ignores `API_BASE_URL` (no dev-client), so a
  seeded token-less hospital hit PRODUCTION for ~90s — 401s only, nothing
  written — and reproduced item 30's loop. Saved to memory; Expo web with a
  dead-port API is the safe way.

- **Previously:** 2026-10-05 (**fourth session, continued past midnight**)
  — **🔴 vc49 is built but must NOT be uploaded: #38's logout can loop forever
  on a phone (ROADMAP 30).** Also: #42 merged a broken hospital gate (working
  fix is app #44), and every Alert — so every logout button — was dead on web
  (app #45). Both PRs open and verified; the logout loop is not fixed.

  | Change | What it fixed | Proof |
  |---|---|---|
  | app #41 **merged** | **app `main` did not bundle** — a test file I put under `app/` in #39 was bundled as a route and died on `import fs` | `expo export` succeeds; new guard test **verified red** with a decoy under `app/` |
  | **vc49 built** | the five fixes, #36–#40, in one artifact | EAS `FINISHED`, commit `6c33e887`; vc48 `ERRORED` and spent the code |
  | app #42 `af72f6e` | hid Doctors/My Bookings from a hospital — **DID NOT WORK** | **Vishnu's device showed four tabs.** Role read on mount, before login |
  | app #42 `3dd414c` | role re-read on focus; booking routes unregistered via `Tabs.Protected`; dead Home/About buttons hidden | iOS simulator: hospital → **2 tabs, no booking UI**; patient unchanged. New test **18/26 red** against `af72f6e` |

  **Three green suites hid three real defects today**, which is the pattern
  worth carrying forward. #39's test file broke the production bundle with
  jest, `tsc` and lint all green. #42's first commit hid tabs with a
  source-scan test green while the device showed all four. And the build's
  own exit codes said 0 twice — once from a `tail` pipe, once while EAS was
  still compiling. **The checks that actually caught them: `expo export`, a
  simulator run, and `eas build:list` status.**

  **Corrected mid-session:** I first told Vishnu the fix "isn't on your phone
  yet" — plausible, since #42 was unmerged and in no build — and then that he
  had "very likely" tested the broken branch through Metro. The evidence
  supports neither firmly: Metro was serving the branch, but the only emulator
  was headless. **Both explanations end in the same place** — `af72f6e` was
  broken in the normal flow, which the code and the red test establish
  independently of what he ran.

  **Second half of the session — logout, and a bad merge:**

  | Change | What it fixed | Proof |
  |---|---|---|
  | app #45 **open** (#43 closed) | **Every Alert was a no-op on web** — react-native-web 0.21.2 ships `static alert() {}` — so all three logout buttons did nothing there, and all 100 alerts were silent | 10 logic tests vs a fake browser; **not yet run in a browser** |
  | app #44 **open** | **#42 merged BROKEN** — squashed at 00:54 with only `af72f6e`; the working `3dd414c` was pushed 18 min later and never reached `main`. Cherry-picked unchanged | 319 tests, 26/26 gate checks; `expo export` OK |
  | — **not fixed** | **Logout loops forever on a phone with a dead session** — #38's authenticated push-token DELETE → 401 → interceptor → `logoutUser()` again. In vc49 | 3 independent code reads + mine; **not reproduced on a device** |

  **The user was testing on WEB** (`expo start` → `w`), not a phone. That
  explains both reports today: on web Alert is a no-op, and web is not a
  faithful test for push, payments or the native tab bar. Ask which platform
  before diagnosing.

  **Two traps hit, both already in memory.** Vishnu merged #42 silently and
  I pushed to its branch without re-checking — the exact case
  [[merging-web-vs-app-repo]] warns about. And fixing #43 in place needed a
  force-push, which the production guard **blocked**; it was surfaced and done
  instead as a new branch plus PR (#45), with #43 closed, not worked around.

  **Open:** **item 30's `logoutUser` fix (blocks vc50)**; merge #44 and #45;
  build vc50; item 29's **server gate**, the only control that covers installed
  builds and direct API calls.

- **Previously:** 2026-10-04 (**fourth session**) — **nine more audit
  findings fixed across three PRs, all merged; item 28's queue is down to six.**

  | PR | Defect | Proof |
  |---|---|---|
  | web #126 **merged, LIVE** | **`also_offers` ticked at registration went ACTIVE and unreviewed** — the comment justifying it claimed the approving admin saw the full registration; the approval card rendered no capabilities at all, and the queue beside it filters on `PENDING`, so it appeared in neither (claim 1) | 620/2 skipped; 4 capability tests **verified red** on the old ACTIVE result, 4 web tests red without the card line |
  | web #126 | **A hospital moving to a patient-held mobile returned 500** — dup-check read `Hospital` only while registration checks both, then `IntegrityError` on the linked User's unique `mobile`/`username` (claim 3) | 4 tests; **2 verified to raise `IntegrityError`** without the guard |
  | web #126 | **Claim 2 verified, deliberately NOT fixed** — the comment holding the pending-facility detail endpoint open argued from ROADMAP 21, fixed 2026-09-06. Comment rewritten; behaviour unchanged, because the revert reason (breaks the centre screens, incl. the app's) did not expire with it | n/a — handed back as a decision |
  | app #39 **merged** | **Analytics called a 38-day queue window "Today"**; `onHold` never read at all; **`completionRate` could exceed 100%** (claim 8) | 258/24; 5 `rowsForDay` logic tests + scans, all **verified red** |
  | app #39 | **ScanEditorModal uploaded the previous scan's photo** — open-reset cleared `form`/`error` but not `picked`, which also forced multipart on image-less saves (claim 9) | source scan on the reset effect, **verified red** |
  | app #39 | **Resuming a held patient announced "New Appointment Booked"** — the seen-id baseline omitted `onHold` (claim 10) | source scan on all four buckets, **verified red** |
  | app #40 **merged** | **Hard-coded English on login (all 7 errors) and the pay-commit screen (CTA + 6 labels + both notes)**, plus **"you will not be charged again"** on the money path (claims 11–14) | 278/24; 27 of 33 assertions in the new `i18n.hardcoded` scan **verified red**; 21 keys × 4 languages, 484 → 505, all dicts identical |

  **The pattern of the day: three guards that existed and did not fire.**
  The admin approval card was *assumed by a code comment* to show capabilities
  and never did. `i18n.keys.test.ts` checks that every key exists in four
  languages, but **a hard-coded literal is not a missing key** — invisible to
  it, to `tsc` and to review, which is how English shipped on a screen whose
  26 chrome strings were all translated. And two code comments argued from
  premises that died on 2026-09-06 (ROADMAP 21) and 2026-09-07 (the pass rule).

  **Two faults introduced BY the i18n fix and caught the same session**, which
  is why a mechanical-looking pass is not mechanical: the booking-summary rows
  keyed their React list on `label`, now a translated string that could collide
  across languages; and `payment.tsx` held the fee error as a translated string
  set inside a fetch effect, which needed `t` in the deps and froze the message
  in whichever language was active when the request failed.

  **One of my own scans initially passed against its own revert** — it asserted
  `rowsForDay` appeared *somewhere* in the file rather than that `allToday` was
  filtered through it. Tightened to match the assignment. A scan that cannot go
  red is the same class of non-guard as the three above.

  **Claim verification rate: 10 for 10 on what was read today**, against ~4-in-5
  on day one. That does NOT retire "verify before fixing": claim 2's real defect
  was the comment, not the endpoint, and claim 12's "translated keys already
  exist" was only two-thirds true — four of six labels had keys, the CTA a
  patient taps to pay did not. Taking either at its word would have shipped a
  fix that missed the bug.

  **Live verification after the merges:** `/health/` → `399c74ab` =
  `origin/main`, cache `redis` ok, `num_proxies: 2`; `/api/payment/pass/` →
  `enabled: true`; `/api/doctors/` 22 and `/api/hospitals/` 18, both still bare
  lists; `www.tokenwalla.com` 200.

  **⚠️ One behaviour change is now live:** a hospital ticking "we also do
  scans" at registration is no longer in the Scans tab until an admin approves
  it. Agreed in-session; the admin screen already had the queue to drain it.

- **Previously:** 2026-10-04 (**third-and-a-half session**) — **the coverage-gap audit ran; five more
  defects fixed and merged, 16 left unverified.**

  | PR | Defect | Proof |
  |---|---|---|
  | web #121 **merged** | Hospital/doctor **admin delete destroyed every money row** — 4 unguarded paths using a guard (`financial_rows_for`) that already protected the API and the User admin | 5 tests on the existing guard class; **verified 4 fail** with the guards neutered |
  | web #122 **merged** | **A mobile starting with 91 never got a WhatsApp** — `startswith('91')` read the subscriber's own digits as a country code; silent and permanent | 6 tests; **verified red** with the old logic restored |
  | web #123 | **Telugu missing 20 of 137 keys** (search bar + all 16 specialty chips) and **no parity guard** on the website | 13 tests; **verified red** on a deleted key and a blank value |
  | app #37 | **Editing a doctor wiped their WhatsApp alert number** — unauthenticated list GET → serializer fails closed → form prefills `''` → save erases it | 241/22; the routing test had been **pinning the bug** |
  | app #38 | **Logout left the push token registered** — the previous account's patient-name pushes kept arriving; the backend's DELETE had existed all along, uncalled | 244/23, incl. one asserting the real modules self-register |

  **Three of my own mistakes, each caught by a check rather than by review:**
  the first app #38 fix used a dynamic `import()`, which throws under jest where
  the try/catch swallowed it — **the cleanup was silently dead in the exact
  shape being fixed**, and only the "do the real modules register?" assertion
  caught it; I wrote a baseline of 608 by arithmetic and 603 from a stale tree
  before measuring 614; and an app branch cut from a stale `origin/main` read
  236 tests instead of 241, noticed because the arithmetic did not add up.
  `ship.md` now says measure, don't reason.

  **One finder claim was half wrong** — the WhatsApp finding also alleged the
  OTP SMS path was broken; 2Factor takes the native 10-digit format, so those
  digits deliver. Fixing it on the agent's word would have changed a working
  OTP path. That is the argument for the verifier stage, which **died entirely**
  in both runs: 14 of 14 verifiers lost to the subagent limit.

  **Baselines: 614 backend (2 skipped) and 133 web on `main` today; 146 web
  once #123 lands**, and app 244 once #37/#38 do. Stated both ways on
  purpose — conflating the two is the mistake logged above. `makemigrations
  --check` clean; no migration in any of the five. Zero `graph.facebook.com`
  lines. The production guard hook fired once on a read-only `gh api
  .../deployments` call — a false positive of the kind CLAUDE.md predicts;
  surfaced, not worked around.

- **Previously:** 2026-10-03 (**third session**) — **a full audit of all
  three codebases; ten findings, all ten fixed and merged.**

  The planned 13-agent fan-out (one finder per risk dimension, each finding
  adversarially verified) **died on the subagent session limit** after ~1.1M
  tokens and returned nothing. The audit was redone inline by hand instead, so
  it is one pass by one reader, not thirteen — see the coverage gap at the
  bottom.

  **Baselines were measured, not trusted:** backend **600** (2 skipped) ✓
  matched; web was **132**, not the 74 in CLAUDE.md and `/ship`; app **235**,
  not ROADMAP's 196. Zero `graph.facebook.com` lines under `-v 2`, so no
  notification thread escaped.

  | # | Finding | Where | Proof |
  |---|---|---|---|
  | 1 | **App never offered the pass at a FULL doctor** — still on the v1 SERVICE_ONLY rule the backend and web left behind on 2026-09-07. A credit-holder booking a FULL doctor in the app paid the ₹25.37 service fee again and kept a credit that could expire | app #36 | 240/22 green, 5 new; `tsc` clean; i18n parity test proves all 4 languages |
  | 1b | **Found while fixing #1:** the app's pass-PURCHASE total was the ₹35 price with no consultation-fee term. Invisible while the pass was SERVICE_ONLY-only (`doctor_fee` is 0 there); the moment #1 made it universal it would have shown ₹35 and charged ₹235 | app #36 | `checkoutPayable` extracted to `utils/payment.ts` and pinned, incl. the ₹235 case |
  | 1c | `pay_pass_covered` says "no payment needed" — false at a FULL doctor, next to a Pay ₹200 button | app #36 | new `pay_pass_covered_fee_due` in en/hi/te/kn |
  | 2 | **Local dev DB was 2 migrations behind** → `/api/doctors/` 500'd locally with `no such column: doctors_doctor.whatsapp_number` | fixed in place | `manage.py migrate`; production was always fine |
  | 3 | **Doctor and scan lists silently capped at 50 rows** — global `PAGE_SIZE=50`, no viewset overrode it, and **neither client reads `next`**. Doctor 51 did not exist to a patient, on web or app, with no error | web #120 | 3 new tests, **verified to fail without the fix** (they catch `count: 51, next: ?page=2, results: 50`) |
  | 4 | **`PASS_ENABLED` defaulted to True** — a kill switch failing OPEN. A cleared variable or a new environment would start selling passes (~₹11.84 each) with nobody choosing it | web #120 | **verified live after merge: `/api/payment/pass/` → `enabled: true`**, so Railway holds an explicit value and the new default is never read |
  | 4b | Flipping that default exposed `PassRedeemDoubleTapTests` as the only class in `tests_pass.py` without `@override_settings(PASS_ENABLED=True)` — it passed by inheriting the old default | web #120 | states its own requirement now |
  | 5 | Test baselines stale by 59 tests; #114, #116 and #118 each added web tests and left the line alone, which `ship.md` explicitly forbids | web #119 | now 600 / 133 |
  | 6 | 4 tracked `.DS_Store` files, and `.gitignore` never ignored them | web #119 | untracked + ignored |
  | 7 | No synchronous double-submit guard on the website's pay/redeem (only `setLoading`, which lands a render later). The app has always used a ref | web #120 | one `endPay()` for every exit; not a double charge — the server already refuses a repeat |
  | 8 | Two tests carried hard-coded past dates — inert today, but the pattern CLAUDE.md bans and the one that already cost a session | web #119 | computed from `timezone.localdate()` |
  | 9 | CI ran Python 3.11; production runs 3.12.8 | web #119 | #119's green backend job is the first run on 3.12 |
  | 10 | Fee constants mirrored in 3 repos with **nothing enforcing the sync** — `fees.test.js` pinned the mirror to itself | web #119 | new test reads `backend/payments/fees.py`; **verified red** when `PLATFORM_FEE` is perturbed to 22.00 |

  **Verified against the live deployment, not assumed.** `/health/` →
  `commit: 56f66fb0` = `origin/main`, cache `redis`/`ok`. `/api/doctors/` is a
  **bare list of 22**, `/api/scans/` a bare list (0 rows — product state, not a
  regression), `/api/hospitals/` a bare list of 18, and `?page=1` still returns
  an envelope, so opt-in paging survived. `www.tokenwalla.com` 200.

  **One report correction:** `/api/hospitals/` was never affected by the
  pagination cap — it is an APIView returning a bare list already. The first
  draft implied otherwise; calling all three endpoints is what settled it.

  **Checks:** web #119 600/133, web #120 603/132, both with CI green on
  **Backend tests** and **Website tests & build**; `makemigrations --check`
  clean; no migration in any of the three PRs. The two response-shape changes
  were checked against **all twelve** list call sites in both repos before
  shipping — every one already unwraps both shapes (web inline, app via
  `utils/scanCenters.asList`), so installed builds keep working.

  **Coverage gap, because the fan-out died:** not audited deeply —
  `src/hospital/Hdashboard.js` (1713 LOC), `app/(hospital)/dashboard.tsx`
  (2158 LOC), `backend/hospitals/views.py`, the scans app,
  `notifications/whatsapp.py` template parameter counts against
  `WHATSAPP_TEMPLATES.md`, and i18n key coverage. Re-running the workflow on
  those is ROADMAP item 27.

- **Previously:** 2026-10-03 (**second session**) — **a live OTP-flood
  complaint, diagnosed from production logs and fixed in both repos. The
  website is live; the app is in build 47.**

  **The report:** a family member getting continuous OTPs, "around five to
  seven", every minute, unprompted.

  **What the logs actually showed** for `...8622`: 5 SMS in 4 minutes, one per
  minute, **13 requests 429'd in between**, taps every 6-8 seconds. **Every
  backend cap held** — the 60s per-number cooldown refused all but one per
  minute, and the 10/day ceiling never fired. Nothing server-side changed.

  **The defect:** every OTP button in both repos was `disabled={otpLoading}`
  only — true for ~200ms. The button returned to life instantly, the 429 read
  as a transient error, and each tap landing after a lapsed window sent a real
  SMS. The wait was real but invisible.

  | Change | Repo | What it does | Proof |
  |---|---|---|---|
  | `useOtpCooldown` + 6 buttons | web #118 `22e9736` | 60s countdown, button disabled; starts on success **and on a 429** | 3 behavioural tests; 132/25 green; 6 of 31 live JS chunks on `www.tokenwalla.com` carry the label |
  | `useOtpCooldown` + `isCooldown429` + 9 buttons | app #35 `2e2a2e9` | same, across 3 more send sites | 27 tests in a source scan; 235/22 green; reverting one screen fails 3 of them |
  | `resend_in` in en/hi/te/kn | app #35 | countdown label for the two i18n screens | `i18n.keys.test.ts` passes — key set and `{seconds}` var align |
  | "Calling…" → "Sending…" | app #35 | `Hforgotpassword` copy left from the voice-OTP era on an SMS sender | same lines as the fix; flagged in the PR |

  **Checks:** web 132/25 and `CI=true react-scripts build` clean; app 235/22,
  `tsc --noEmit` clean, eslint clean, localhost sweep clean, `apiBaseUrl` is
  the Railway production URL. **Backend untouched** — no migration, no env var,
  no new rate limit. The `users` suite was run (34 tests, 2 skipped) to confirm
  the 10/day cap still bites; the full 600-test backend suite was **not** run,
  because nothing in `backend/` changed.

  **Build 47 supersedes 46.** `ec33883d`, v1.5.2 / vc47, from app `2e2a2e9`.
  vc46 predates the cooldown fix and Play refuses a duplicate versionCode.

  **`eas submit` is blocked and now better understood:** the Play
  service-account key is **nowhere on this Mac** (filename sweep of `~` found
  no `api-*.json`/`pc-api-*.json`; only three Firebase `google-services.json`,
  which the checklist says will not work). Manual upload stands.

  **A correction worth keeping:** the first diagnosis this session gave was
  wrong — "5-7 per minute" was read as sustained, the 10/day cap makes that
  impossible, so the answer was "not this codebase". The real shape was 5-7
  *total* at ~1/minute, which the code does by design. Get the rate and the
  sender IDs before reasoning from the caps.

- **Previously:** 2026-10-03 (**app-config session**) — **answered Play
  Console's four recommendations on 1.5.1; one of the fixes turned out to break
  every image in the app and was backed out before it could ship.** App repo
  only. Production AAB **1.5.2 / versionCode 46** is built and verified on a
  handset; **the upload is Vishnu's** (ROADMAP item 26).

  **The find:** "Optimisation isn't enabled" is genuine — the Expo template
  passes `proguard-android.txt`, which carries `-dontoptimize`, so R8 shrinks
  and obfuscates and never optimises. Enabling it breaks expo-image, because
  expo-modules-core resolves view props by Kotlin type reflection: `Cannot cast
  'DynamicFromMap' to 'Either<List<SourceMap>, …>'`. Every remote image becomes
  an empty box, with **no crash and no stack trace** — invisible to review and
  to 198 passing tests. Only installing the APK on a device showed it.

  | Change | Repo | What it does | Proof |
  |---|---|---|---|
  | `plugins/withPlayFixes.js` | app #32 | strips `android:screenOrientation` from MainActivity; Android only, iOS stays portrait | emulator reported a 2400x1080 app window after rotation, layouts reflowed, process survived; merged manifest's only remaining lock is GMS's scanner activity |
  | `StatusBar backgroundColor` removed | app #32 | drops the two `setStatusBarColor` callers Play flagged | home renders with the bar above the header, dark icons; edge-to-edge already ignored the prop |
  | `proguard-android-optimize.txt` | app #32 → **reverted in #34** | would have enabled R8 optimisation | broke expo-image on-device; optimised APK = one 8.41 MB dex, reverted = two dex totalling 12.35 MB |
  | version 1.5.2 | app #32 | `app.json` + `package.json` (the latter had lagged at 1.5.0) | production build `2e9b6e5e` = v1.5.2 / vc46 |

  **Checks:** jest 198/198, `tsc --noEmit` clean, eslint clean, `expo export
  --platform android` clean, localhost sweep clean, and `expo prebuild` output
  inspected directly (no `screenOrientation` in the manifest,
  `proguard-android.txt` restored). **Website and backend untouched — no
  deploy, no migration, no env var.**

  **Verified on Vishnu's handset:** images load, hospital dashboard's doctor
  WhatsApp field works, rotation clean. **Not tested by anyone yet:** Razorpay
  checkout, QR scan, scan upload, push — that build carries the live Razorpay
  key, so a session cannot exercise them.

- **Last updated:** 2026-10-02 (**feature session**) — **doctors now get a
  WhatsApp when a patient books them, and the running-late control goes to 1
  hour.** **Both halves merged** — #112 (`40635f8`) is live on Railway + Vercel,
  app #30 (`f72c474`) is on `main` and rides the next EAS build. No config was
  needed — the template setting has a default and Railway ran
  `doctors/0016` + `notifications/0013` itself.

  **Post-deploy probe, not assumed:** `GET /api/doctors/` → 200 with 22 rows
  (so the migration applied — a missing column would 500), `whatsapp_number`
  absent for an anonymous caller, `mobile` still present. The owner-gate holds
  in production and the strip is targeted.

  | Change | Repo | What it does | Proof |
  |---|---|---|---|
  | `Doctor.whatsapp_number` + `send_doctor_new_booking` | backend | doctor is WhatsApped on every new booking; blank field = off | 17 new tests |
  | `to_representation` strip | backend | the number never reaches the public doctor list/detail; fails closed with no request | 6 tests (anon, patient, other hospital, owner, admin, list) |
  | `escalated=True` on a growing delay | backend | 30 → 60 reaches patients instead of being eaten by the 15-min guard | 6 tests |
  | `DELAY_PRESETS` → `[…,45,60]`, `delayLabel` | web + app | 1h button; endpoint already accepted it, so no API change | 1 web test, browser |
  | `tenDigitMobile` on both phone inputs | web + app | a pasted `"+91 98765 43210"` saves as `9876543210`, not `"91 98765 4"` | 1 web test, 6 app tests, browser |
  | `WHATSAPP_TEMPLATES.md` §16 fix + §17 | backend | §16 claimed unsubmitted; §17 documents the template reuse and its exit | — |

  **No new Meta template, deliberately.** The doctor alert reuses the approved
  `hospital_new_booking` body — legitimate only because all seven params mean
  the same thing to a doctor. §17 records the two costs (the body's closing line
  points at an app a doctor has no login for; `{{3}}` is the patient's mobile)
  and carries a doctor-worded replacement that is **one env var** away, since
  the params are identical.

  **The two bugs nobody reported.** The 1-hour button would have shipped silent
  — the delay sender suppresses a second text inside 15 minutes, so 30 → 60
  would have left every patient believing 30. And `replace(/\D/, "")` with no
  `g` flag kept only the FIRST non-digit. **Adding the `g` alone would have been
  worse**: `"+91 98765 43210"` then lands as `"9198765432"`, ten digits starting
  with 9, which `MOBILE_RE` accepts — a wrong number saving clean, in the one
  phone field that never logs in and so never errors.

  **Process lesson: jsdom cannot show you a paste.** 74 passing web tests did
  not find it. Opening the form in a browser found it in two minutes. A test
  that simulates an interaction is not the interaction.

  **Two things moved under this session while it was wrapping**, and both are
  the same lesson: `git fetch` before writing anything down. The spun-out
  template-headers session merged as #113 (§11–§15, leaving §16 to #112) — so
  `origin/main` was merged in and both suites re-run (600 / 74) rather than
  assuming adjacent edits were safe. And **#112 itself was merged by Vishnu
  mid-wrap**, which is why the wrap commit pushed after it is orphaned on the
  feature branch and arrives as its own docs PR. The tell was `gh pr view`
  reporting `mergeable: UNKNOWN` with a stale `headRefOid` — which reads like
  API lag and is not; `state: MERGED` is the field that settles it.
  Baselines in `/ship` (574/61) and `CLAUDE.md` (495/47) were stale *before*
  this branch; now 600 / 74.
- **Previously:** 2026-10-02 — **app 1.5.0 is live on the Play Store and
  `APP_LATEST_VERSION=1.5.0` is set and verified against
  `GET /api/app-version/`**, which closes the 2026-09-17 release sequence.
  Item 17 is now unblocked but **not closeable**: the `otp_token_missing:<date>`
  window starts today, and the fallback can only be retired once it reads zero
  across a real stretch of days. The photo viewer shipped on both repos. Two
  process errors are written up below — a squash-merged PR looks unmerged to
  `origin/main..HEAD` forever, which is how a redundant PR got opened.
- **Previously:** 2026-10-02 — **two user-reported bugs fixed across both
  repos; the app one was never a backend fault.**

  | Change | Repo | What it fixes | Proof |
  |---|---|---|---|
  | `ScrollManager` in `src/Router/Routing.js` | web | Tapping a doctor opened their page already scrolled down (1800 → 1514 of 2545px); back now restores the saved offset | 63 tests, clean build, browser-verified at 375x812 both directions |
  | doctors header → `ListHeaderComponent` | app | ~340pt of a 812pt screen was fixed chrome; 2 cards visible → 3–4 | simulator, iPhone 17 Pro |
  | suggestion box 6 → 4 rows, tighter | app | dropdown covered the filters (~240pt → ~120pt) | simulator |
  | typeahead reopens on press/change | app | scroll cleared the flag and `onFocus` never refires, so tapping did nothing | simulator |
  | `apiMessage()` in `services/api.ts` | app | reads message → detail → **first field key**; `/auth/register/` answers field-keyed with no `message` | 7 unit tests |
  | `passwordComplaint()` in `utils/password.ts` | app | app accepted `123456`, server refused it; mirrors `profilecreate.js` | 4 unit tests, simulator |

  **Root cause of "registration failed", stated plainly:** the app validated
  `length >= 6` only, while the server also refuses all-numeric, common and
  mobile-similar passwords — and it refuses through a *serializer*, so the
  body is `{"password":[...]}` with no `message` key the app knew to read.
  The website filters client-side, so **"the website works fine" was the
  clue, not a counter-example.**
  **Two traps worth remembering.** Bootstrap's reboot sets
  `:root { scroll-behavior: smooth }`, under which `window.scrollTo(0, 0)`
  and `documentElement.scrollTop = 0` are *silently ignored* — only
  `behavior: 'instant'` works. And a programmatic `scrollTo` fires **no
  scroll events** in the browser-automation harness, which made a working
  back-restore look broken; a real wheel scroll proved it fine.
  **Build queued, not submitted:** `ae69a04b-7b7e-43ba-9d10-77f93f0e650b`,
  v1.5.0 / **versionCode 44**, commit `9d733bf`. Two artifacts now share the
  name 1.5.0 (vc 43 from 09-18, vc 44 today) — **submit vc 44**.
  `play-service-account.json` is still missing, so `eas submit` still can't run.
  **Found, not fixed:** prod reports `num_proxies: 2`; `settings.py:239` says
  1. Every per-IP throttle currently keys on a client-supplied header.
  Railway variable, outside the carve-out → Vishnu's.
- **Previously:** this second half of 2026-09-18's session worked in the
  **other** repo, `~/Desktop/app/Tokenwalla` (`main`, clean, no commits made
  there that day).
- **Previously:** 2026-09-18 (second session) — **built v1.5.0 for
  Android (versionCode 43); did not submit it.** `eas build --profile
  production --platform android --non-interactive` from the app repo, on
  Vishnu's explicit go-ahead. Clean build, no errors. Artifact:
  `expo.dev/artifacts/eas/iElj3wPkNKDto3_5sjYpnIHkY2BvdO5Cpl35JlkH9w0.aab`;
  build record: `expo.dev/.../builds/6b0510bb-71ac-479e-93eb-1df42f4e0e06`.
  **`eas submit` was NOT run** — `play-service-account.json` isn't present
  in the app repo (checked directly) or in `~/Desktop`/`~/Downloads`
  (bounded search). Confirmed live that the Play Store is still on 1.4.0
  (`/api/app-version/` on the real backend). **Caught and corrected a stale
  fact while doing this:** versionCode went 42→43, not the 40→41 ROADMAP's
  last build note assumed — unlogged builds happened in between. **Also
  worth keeping straight for whoever does the submit:** `APP_LATEST_VERSION`
  is not in CLAUDE.md's flag carve-out table (only `PASS_ENABLED` is), so
  bumping it to `1.5.0` once this is live on Play is Vishnu's action
  directly, not a session's, unless that table gets a deliberate row added
  first. Full detail in ROADMAP's top entry for today.
- **Previously:** 2026-09-18 — **`main` had no branch protection at all;
  fixed.** Picked up the "CI does not always run on a PR" note from the top
  of ROADMAP's Next and root-caused it properly instead of re-guessing. PR
  #96's first commit has **zero** workflow runs against it, ever — confirmed
  via `gh api .../actions/runs?head_sha=...` returning empty, not inferred.
  Ruled out the two obvious causes before calling it a platform gap: not a
  draft PR (no `ready_for_review` event in its timeline), not Actions being
  disabled (`allowed_actions: all`). `deploy.yml`'s trigger is plain `on:
  pull_request:` with no `types:`/path filter, so there's no config bug in
  this repo to fix — reads as a GitHub-side delivery miss on the `opened`
  event. **What actually mattered, and is fixable: `GET
  .../branches/main/protection` returned `404 Branch not protected`.**
  Nothing on GitHub's side was ever gating a merge — a PR with zero runs and
  a PR with two green runs were equally mergeable, which is the real bug
  regardless of why any one run does or doesn't fire. Closed with `gh api PUT
  .../branches/main/protection`: required status checks `Backend tests` +
  `Website tests & build` (the exact job names in `deploy.yml`), `strict:
  false` (doesn't force branches up to date — narrower than the bug being
  closed), **`enforce_admins: true`**, Vishnu's explicit call since he's the
  one who merges everything and a rule that exempts the admin doesn't gate
  anything in practice. Verified two ways: read the protection back to
  confirm it stuck, and checked PR #102's `mergeable_state` — reports
  `clean` under the new rule, so existing green work isn't disrupted.
  **Confirmed end to end, not just via the API response:** opened PR #103
  for this doc update and watched it directly — `mergeStateStatus` read
  `BLOCKED` immediately after opening, then flipped to `CLEAN` the moment
  `Backend tests` and `Website tests & build` both reported `SUCCESS`. The
  gate holds and unblocks correctly, including for the admin. Docs +
  repo-settings only, zero app code touched. **Not done this session:**
  merging #100, #102 or #103 — that's Vishnu's, as always.
- **Previously:** 2026-09-17 (**second session**) — **item 17's real next
  step is written, not just described: `check_otp_proof()` now measures its
  own fallback instead of leaving retirement to a guess.** All 6 consumers
  (patient + hospital register/reset/mobile-change) already route through
  this one function, so instrumenting it once covers every caller — no
  six-call-site edit needed. On every call that arrives without `otp_token`,
  it bumps a per-day `RateCounter` row (`otp_token_missing:<date>`); a 90-day
  window keeps that row alive past `run_daily_payouts`' own
  `RateCounter.purge_expired()` sweep, long enough to read a trend instead of
  losing it to the next cron run. Paired with a **read-only** `RateCounter`
  admin (list + search only, add/change/delete all blocked — this table also
  backs the OTP-attempt cap and the `ADMIN_SETUP_KEY` brute-force guard, so an
  editable admin here would let anyone with admin access quietly zero out a
  live rate limit) so the tally — and those pre-existing caps, which had zero
  visibility before today — can be read without a shell. 577 backend tests (2
  skipped, was 574), all 3 new ones exercising this change directly
  (missing-token bumps it, repeated same-day misses accumulate, a valid token
  does not bump it); 63 frontend untouched; `makemigrations --check` clean, no
  migration; no `/api/*` request/response/status change, so nothing for the
  mobile app to do. **Applied this morning's own lesson instead of just
  reading it:** before calling PR #100 gated, ran `gh pr checks 100` and
  confirmed two real GitHub Actions runs (`Backend tests`, `Website tests &
  build`), not the Vercel-preview-only false-gate the top of **Next** now
  warns about. `/ship`'s secret-scan step hit the documented
  `guard-production.py` false positive (matches the live-key prefix in
  command *text*) for the third time (see **Next**) — worked around by
  writing the staged diff to a scratch file and reading it directly rather
  than retyping the trigger string, so the check still actually ran instead
  of being skipped. **Item 17 stays 🟢, not closed:** PR #100 is unmerged, and
  even once it deploys, the fallback can't be retired until the *next* app
  build ships and the new counter reads zero across a real window — a
  release date alone still proves nothing, per this morning's Codex-P1
  correction. **Tomorrow's first move is unchanged and still the EAS build**
  (separate app repo, Vishnu's) — this session deliberately did not touch it.
- **Previously:** 2026-09-17 (**session wrap**, first session today) — **five PRs merged, the session's only 🔴 closed, and almost no code written.** `main` `be52c21` → `2451b5b`; zero open PRs; working tree clean. Started from "what work is pending?" and the answer turned out to be that **the docs described a repo that no longer existed**: item 17 called shipped work unstarted, item 23 called merged PRs pending, PR #94 was recorded as unmerged while sitting on `main`, a branch had been pushed for days with no PR, and PR #96 showed a green check that was a day-old **Vercel preview** rather than the test suite. Closed **16** (`NUM_PROXIES=2`, verified by a stable `resolved_ident` across three reloads — the security item that had every per-IP throttle keyed to a rotating Railway edge address), **13** (`APP_LATEST_VERSION=1.4.0` live), **17 → 🟢** (the OTP nonce was already on backend + web + app source), **23** (close-out), and merged **#86** (Pending Payout caption, plus a second inaccuracy the fix itself introduced). **A Codex P1 on #98 caught the one genuinely dangerous thing:** the build sequence treated a *dismissible* update nag as proof that legacy installs were gone, which would have justified retiring the OTP fallback and locking real patients out of registration and password reset — corrected in four places, with the actual gate (instrument calls arriving without an `otp_token`) written down as item 17's next step. **Total logic changed all day: one JSX string.** 574 backend (2 skipped) / 63 frontend green throughout; `makemigrations --check` clean. Tomorrow: the EAS build (see ROADMAP's top block for the full sequence and the `play-service-account.json` precondition). Detail of the last slice follows.
- **Previously:** 2026-09-17 — **prepped tomorrow's EAS build and found ROADMAP wrong about it in four places.** `eas submit` is **configured**, not unconfigured: `eas.json` has a real production submit block (`track: production`, `releaseStatus: completed`, `serviceAccountKeyPath: ./play-service-account.json`), so the next release needs no manual Play Console upload — ROADMAP said otherwise in item 5b (three times, in its historical runbook) and in a live "Next" bullet. Corrected the live bullet and added an inline callout in 5b where someone actually reads it before building; left the historical lines intact per this file's convention of annotating rather than rewriting history. **The precondition that will bite if missed:** `play-service-account.json` is gitignored (`.gitignore:61`) and lives only on the build machine, so `eas submit` works only if that file is present — check before starting a build, not after. Also confirmed the app is **already at 1.5.0** in `app.json` and `package.json` (store is on 1.4.0) and `appVersionSource: remote` + `autoIncrement` handles versionCode 40 → 41, so nothing needs bumping first. **Flagged the easily-missed follow-on:** `APP_LATEST_VERSION` was set to `1.4.0` today, which is right for what is live now and goes stale the moment 1.5.0 ships — without updating it the update prompt points every install at the version it already has. Recorded the full order in ROADMAP's top block: build → submit → confirm live → `APP_LATEST_VERSION=1.5.0` → **then stop**. **A Codex P1 review on this PR caught a real hazard in the first draft of that sequence, and it was right:** the draft said "let it roll out → only then retire the OTP bearer-flag fallback," treating the update prompt as a migration guarantee. It isn't one. `APP_LATEST_VERSION` drives a **dismissible** nag — `settings.py` says so verbatim ("below this, the app shows a *dismissible* update available"), the app's `UpdateAction` type is `'block' | 'nag' | 'none'` and this path only ever yields `nag`, and ROADMAP item 13 already recorded that "Not now" survives a background/reopen. `APP_MIN_VERSION` is the only hard block and is deliberately empty, so a 1.4.0 user can dismiss forever and keep using the app; retiring the fallback on "it rolled out" would lock those still-active installs out of register, password reset and the mobile change. Corrected in four places (top block, item 17's sequence, item 13's cross-reference, and the item-17 entry below). **The gate that actually works, now written down as item 17's real next step:** instrument the six consumers to count calls arriving *without* an `otp_token` — that measures who is still on the legacy path, which a store version histogram cannot, since it reports what is installed rather than what is calling. Docs-only; 574 backend tests unchanged.
- **Production config, 2026-09-17 (verified ~08:45 UTC / ~14:15 IST): `NUM_PROXIES=2` and `APP_LATEST_VERSION=1.4.0`** on the Railway `tokenwalla` service, both set by Vishnu in the dashboard (neither is in the CLAUDE.md carve-out, which holds only `PASS_ENABLED` — these were his to set, and a session could not have). Recorded here per this repo's own rule that a production change existing only in a chat log didn't happen. **Both verified against the live deployment, not assumed.** `NUM_PROXIES=2` closes **ROADMAP item 16**, the session's one 🔴 security item: `GET /health/` now returns `num_proxies: 2` and a `resolved_ident` equal to the caller's own Jio mobile IP, **identical across three consecutive reloads** — the exact success condition in `_proxy_probe`'s docstring (`backend/tokenwalla/urls.py:41`), and the direct inverse of the 2026-09-09 failure where three reloads from one stable caller returned three *different* idents in an unrelated Singapore hosting ASN. Every per-IP control is now keyed to the real caller again rather than a rotating internal Railway edge address: `AnonRateThrottle`, the OTP send burst guard, the 10/hour `ADMIN_SETUP_KEY` brute-force guard and the 2000/day paid-SMS ceiling — all security controls that spent the whole time this item was open bucketing unrelated users together and splitting one user across buckets. `APP_LATEST_VERSION=1.4.0` closes **item 13**: `GET /api/app-version/` serves `latest_version: "1.4.0"` where it served `""` since 2026-08-17, so 1.3.x installs will now see the update prompt; `min_version` was checked and stays blank deliberately (a hard gate that would lock out every install below it, not a nag). **The distinction worth keeping for next time:** `num_proxies: 2` echoed back proves only that the variable took — it does *not* prove 2 is the correct number, because the correct number depends on the real proxy topology in front of the service and cannot be derived from code. `resolved_ident` is the only field that settles it, so re-run the same three-reload check if Railway ever changes its edge.
- **Previously:** 2026-09-17 — **PR #86 merged: the hospital dashboard's "Pending Payout" caption, plus a second inaccuracy the fix itself introduced.** A previous session correctly found the card's hint ("Earned on completed visits, not yet transferred") described something the number has never been — verified against `doctors/views.py`, where `pending_payout` is `max(doctor_fee_online + adjustments − refunded − paid, 0)`, derived from fees captured online and explicitly not gated on completion (the code comment notes a ledger-gated version "read ₹0 while real money sat with us"). But its replacement read "Collected online, not yet transferred **to the doctor**", and that is not always the recipient: a doctor with `payout_to_hospital` is paid through their hospital (`payments.payout_utils.payout_target`), which is exactly why the sibling "Paid Out" card says "doctor / hospital accounts". Dropped the recipient instead of listing both, so the final caption is **"Collected online, not yet transferred"**. Also refreshed the branch — its CI green was from 2026-09-10 against a base 7 commits stale — by merging current `main` in (a merge commit, not a rebase, since the base commit is another session's). 63/63 frontend green. **Process find worth keeping: this repo's CI does not always run on a PR.** PR #96 was opened and showed a single green check that was **Vercel's preview deploy from the previous day**, with no `Backend tests` run ever created; the workflow triggers on `pull_request` with no path filters, so this was not a config exclusion. A later push fired `synchronize` and finally produced a real run. Treat a lone green check as unverified until you confirm it says "Backend tests".
- **Previously:** 2026-09-17 — **ROADMAP item 17 was stale: the OTP nonce is already live on backend + website + the app's source, and only an app release is left.** A `/start` pass walked `## Now` top to bottom. Everything above 17 is closed or explicitly Vishnu-only (4c, 6, 7, 9, 13, 14/14b/14c, 16 — each says so in its own text), so 17 was the pick. Its text still read "the real fix is breaking … not a quiet server-side edit," describing as unstarted something that shipped a week earlier. **What was actually true:** PR #84 (`58b2847`, 2026-09-10) implemented the nonce as an **optional** parameter, which is why it needed no versioned endpoint and no coordinated flag day — `/auth/otp/verify/` returns a single-use `otp_token`, `check_otp_proof(mobile, token)` enforces it when the caller sends one and falls back to the legacy phone-keyed flag when they don't, so a sender gets the race closed and a non-sender is no worse off than before. Verified by reading both repos rather than trusting the docs: the website sends it on all four consumers, and the mobile app's `main` **already sends it on all six** (`app/(auth)/register.tsx`, `app/(auth)/forgot-password.tsx`, `app/(patient)/edit-profile.tsx`, `app/(hospital)/Huser.tsx`, `Hforgotpassword.tsx`, `(hospital)/profile.tsx`) — the app repo was attached to this session to check, and its tip is `7a2e66d`. **The one thing genuinely left is a release, not code:** the last build on Play is v1.4.0 / versionCode 40, cut 2026-08-29, which predates the app-side nonce — so the app's source is correct, no phone is running it, and every live app call still rides the bearer-flag fallback. That is an EAS build + store review, outside a session's reach. **Also corrected the same stale claim where it would actually mislead someone:** the comment block in `backend/users/auth_views.py` (78–88) told a future reader the app "can't send the token until an app release adopts it" — true when written, false now, and exactly the kind of line that makes a session re-do finished work. **Flagged, not done: do not retire the fallback yet** — that is the real breaking change, and dropping it before the new build rolls out locks out every un-updated 1.4.0 install; item 13's update prompt is what nudges stragglers, which is the argument for doing 13 before this. Docs + one comment block, **zero logic touched**; `users.tests_otp_token` + `tokenwalla.tests_security` re-run green and `makemigrations --check` clean to prove it. Item 17 moved 🟡 → 🟢.
- **Previously:** 2026-09-16 — **the signup form on both web and app was hiding the server's real password-rejection reason — found and fixed on both repos, pushed, not merged.** Asked to check whether the mobile app had the same alphanumeric-only password regex bug the web form once had (item below, already fixed and closed while checking — confirmed still on `main` at `b2d5dbe`, nothing re-fixed). The app never had that bug (its client check is only `length >= 6`, no character-class regex anywhere) — but that same length-only check meant a password like `123456` could reach the server and get rejected by Django's `CommonPasswordValidator`/`NumericPasswordValidator`/similarity check, and neither client actually showed the reason. Root cause: `RegisterSerializer.validate()` raises a field-keyed DRF error (`{password: [...]}`) for that rejection — not the `{message}` shape every other auth endpoint here returns — and neither `profilecreate.js`'s nor `register.tsx`'s catch block checked for a `password` key (web already had this exact pattern for a duplicate `mobile`, just never extended it to `password`; the app checked neither). Fixed both catch blocks to read the field-keyed error, and added one cheap client-side pre-check on both platforms — reject an all-numeric password before the round trip, matching `NumericPasswordValidator` exactly. Deliberately did not try to duplicate `CommonPasswordValidator` (a large word list) or the similarity check client-side; the message fix means a round trip for those now surfaces the real reason instead of a generic failure. Web: 2 new regression tests (`profilecreate.test.js`), 63 frontend tests (was 61), build clean. App: newly cloned into this session (`vishnuvardhan122004-boop/tokenwalla.app`, not previously attached), `tsc --noEmit` and `expo lint` clean, 174/174 tests unchanged (no screen-test infra exists for this file, a pre-existing gap). Backend untouched on both. Pushed as `fix/register-password-error-surfacing` in both repos, **opened as web PR #94 and app PR #27, neither merged yet** — merging (and, for the app, an EAS build afterward) is Vishnu's.
- **Previously:** 2026-09-16 — **item 23 merged as PR #92; a bot-review follow-up merged as PR #93.** Two features requested together in one session. (1) `AdminReportsView` gains an additive `by_location` key — bookings grouped on `Hospital.city`, ranked by volume with count + fraction, computed over the whole table not just the 500-row `recent` slice; `src/ADMIN/Reports.js` renders it as a ranked bar list. Read-only, no migration. (2) Auto-close a stale booking — **split into two separate commands on two separate schedules, corrected mid-session:** `bookings.management.commands.close_stale_bookings` (every ~15 min) auto-completes an `IN_PROGRESS` booking 2h after it was called in; `bookings.management.commands.mark_daily_no_shows` (once daily, shortly after midnight) auto-no-shows a `CONFIRMED` booking never called once its whole day — not a rolling 2h window — has ended. The first cut of this used one rolling 2h clock for both cases; Vishnu's explicit correction was that a delayed doctor can leave a patient genuinely still waiting near 2h with nobody at fault, so "never showed" is only unambiguous once the clinic day is actually over, hence the daily-after-midnight schedule for the no-show side specifically. `ON_HOLD` is deliberately never touched by either. New nullable `Booking.called_at` (migration `0014`) is the discriminator both key on, stamped by `CallNextView` and the QR-scan endpoint — the only two places a booking becomes `IN_PROGRESS`. `_claim_transition` grew an `**extra_fields` param so `called_at` rides the same atomic conditional `UPDATE`; both commands use the identical "conditional update wins" idiom so a live staff action always beats the sweep. **This is not payout automation** — `NO_SHOW` already feeds `run_daily_payouts` today (pre-existing); marking a doctor paid stays 100% manual. **Flagged, not fixed:** the first midnight `mark_daily_no_shows` runs after deploy will auto-no-show (with the same push/WhatsApp `NoShowView` sends) any `CONFIRMED` booking from the last 7 days that was never called — a one-time catch-up, not a bug. 574 backend tests (2 skipped, was 556 — 18 new: `bookings/tests_close_stale_bookings.py`, `bookings/tests_mark_daily_no_shows.py`, `payments/tests_admin_reports.py`), 61 frontend unchanged, `makemigrations --check` clean, money-path suites (`tests_payments`/`tests_integration`/`tests_pass`) re-run green, `-v 2` run has zero `graph.facebook.com` lines. No `/api/payment/*`/`/api/bookings/*` contract change — `by_location` is additive and admin-only, `called_at` is DB-only and not on any serializer. `/ship` gate: SHIP. **Merged as PR #92** (squash, `97041e2`, merged by Vishnu at 13:25:46 UTC).
  - **PR #93, merged, two rounds.** Round 1: a bot review (`chatgpt-codex-connector`) on #92, posted at 13:25:35 UTC — 11 seconds before the merge — correctly flagged that neither new command had any cron wiring anywhere in the repo. "Fixed" with two new Railway Config-as-Code files (`backend/railway.close-stale-bookings.cron.json` at `*/15 * * * *`, `backend/railway.daily-no-shows.cron.json` at `45 18 * * *` UTC = 00:15 IST), matching the two existing crons' shape — pushed without checking whether that shape still works for a *new* service.
  - **Round 2, the actual fix.** A second bot pass on that commit caught it: **Railway closed Config-as-Code to new services on 2026-08-28** — already documented in this exact repo, in ROADMAP item 14b and in `send_pass_expiry_reminders.py`'s own docstring, both saying so verbatim. A brand-new service literally cannot be pointed at a config file any more, so round 1's two files were dead on arrival. Deleted both; instead extended the **existing** `backend/railway.cron.json` reminders cron's `startCommand` to also run `close_stale_bookings; mark_daily_no_shows` (now: `send_appointment_reminders; send_pass_expiry_reminders; close_stale_bookings; mark_daily_no_shows`, still `*/10 * * * *`) — exactly the precedent `send_pass_expiry_reminders` already set for the identical reason. Verified this changes nothing behaviorally: `close_stale_bookings`'s 2h cutoff only gets more responsive at 10-minute granularity, and `mark_daily_no_shows`'s own `date__lt=today` filter — not the cron's cadence — is what makes it act like a once-daily sweep, so running it every 10 minutes just catches the midnight rollover faster than a fixed 00:15 offset would have. **Net effect: zero Railway dashboard steps needed** — PR #93 merged and deployed; both commands are already running in production. 574 backend tests unchanged (no test-covered code touched, only the JSON startCommand and two docstrings), `makemigrations --check` clean. **Lesson recorded in ROADMAP item 23:** `grep -rn "closed config-as-code" .` would have surfaced `send_pass_expiry_reminders.py`'s docstring before round 1 ever wrote a new config file — check existing precedent for "how does this repo already solve the exact same problem" before inventing a new mechanism for infrastructure a session can't directly verify.
  - **Process note, worth keeping.** The fix above was committed to `claude/admin-fraction-hospital-automation-neoqnl` at `318a545` — but #92 had already merged (squash) 11 seconds after the review posted, before that push landed, so the commit landed on now-orphaned history rather than on anything mergeable. Restarted per this repo's own merged-PR procedure: `git checkout -B claude/admin-fraction-hospital-automation-neoqnl origin/main`, then cherry-picked the one unmerged commit forward (clean, no conflicts). Pushing the rebuilt branch back under its **original** name would have overwritten now-diverged remote history — a force-push — and `.claude/hooks/guard-production.py` correctly blocked it (`--force-with-lease` included; the guard doesn't special-case an already-merged branch). Per CLAUDE.md's own instruction not to route around the guard, pushed the single carried-forward commit to a **new** branch instead — `claude/railway-cron-config-followup` — a plain, non-force push, and opened it as its own PR (#93) rather than pretending it continues #92. The old branch and its orphaned commit (backed up locally as `old-admin-fraction-branch-backup` before any of this) were left untouched on origin — nothing force-pushed, nothing deleted.
  - **Also found, not this session's work:** three small fixes landed on `main` 2026-09-11 (PRs #89–#91 — scan/blood-test fee labelling, dev-server Cloudinary/WhatsApp safety, orphaned hospital image cleanup on replace/delete) that were never written up in this file or ROADMAP; noted here so the gap is visible rather than silently skipped.
- **Previously:** 2026-09-09 — **item 20 closed: opt-in pagination on `GET /api/bookings/my/` — pushed, PR #82, not yet merged.** `MyBookingsView` was the last unpaginated patient-facing list, returning a patient's whole booking history in one response. New `OptionalPagination` (subclasses the existing `StandardPagination` `AllBookingsView` already uses) returns `None` from `paginate_queryset` unless the request sends `?page=`, so the response stays the same bare array it always was until something asks for a page. Grepped both this repo and `tokenwalla.app`: the website (`MyBookings.js`, `BookingToken.js`, `bookingService.js`) and every app screen hitting this endpoint (`my-bookings.tsx`, `my-qr.tsx`) read the response as a raw array and never send `page` — so no client, live or in-flight, needs to change. Reused `build_queue_map` unmodified; its docstring already documents accepting a paginator page (`AllBookingsView` already relies on that). **Flagged as premature before building it** — at today's booking volume no patient has anywhere near enough history for this to matter — built anyway as cheap, genuinely opt-in prep on Vishnu's explicit call after that tradeoff was raised. 5 new tests (`bookings/tests_my_bookings_pagination.py`), **540 backend (2 skipped)** (was 535), **61 frontend** unchanged, `makemigrations --check` clean. Pushed as `feat/paginate-my-bookings` @ `60059d9`, **opened as PR #82, not yet merged**.
- **Previously:** 2026-09-09 — **item 18 closed: the production guard's push-to-`main` regex stopped false-positiving on a later, unrelated command in the same chain.** `.claude/hooks/guard-production.py`'s push-to-deploying-branch rule used an unbounded `.*` between `push` and `main`/`develop`, so it crossed `&&`/`;`/`|` and matched a `main` belonging to a later command — e.g. `git push origin <branch> && git log --oneline main..HEAD` got blocked by the *log* call, not the push. Narrowed the gap to `[^;&|]*`. New `.claude/hooks/test_guard_production.py` (no framework — 5 must-still-block / 3 must-now-allow cases, run through the real hook's own stdin/exit-code contract) plus a live repro on this session's own branch (`git add -A && git status --short && git log --oneline main..HEAD` ran clean). Tooling-only: `/ship` baselines unchanged, **535 backend tests (2 skipped) · 61 frontend**. **Merged as PR #81.** This entry itself resolves the predicted #81/#82 top-block conflict by hand, per both entries' own note — not force-pushed over. Full detail below.
- **Previously:** 2026-09-09 — **item 15 closed: the app stops double-charging on a refused reschedule.** `RescheduleModal.tsx`'s `create-order` call now sends `booking_id`/`date`/`slot` so a full slot is refused before the ₹5 fee is taken (part 1 — the common case); a `409 retryable` now retries the same paid order on a newly picked slot instead of minting a second one (part 2 — the rare race). Extracted the one place that reads a verify response (`confirmReschedule`) so the fresh-payment and retry paths can't drift apart, mirroring the website's own function of the same name. Merged as **app PR #21**. Part 1 verified live with a distinguishing test (flipped the target booking to `CANCELLED` mid-flow, confirmed a clean `400` instead of a payment attempt — not just "it 502'd the same either way"); part 2 can't be driven through a real Razorpay WebView round-trip in this sandbox, verified instead against the backend's own existing `test_refused_reschedule_can_be_retried_free_on_the_same_order`. `tsc`/lint/jest all clean both times (15/15 suites · 174/174 tests). Left open, not bundled in: the backend's reschedule-refusal message could now say "still credited" instead of the deliberately conservative "not been used", now that both clients retry the same way — a money-path message change, left for a session explicitly asked to touch it.
- **Previously:** 2026-09-09 (session close) — **items 9 and 14c updated with today's Meta findings; NUM_PROXIES=2 still not set.** `centre_payout`, `centre_new_booking` and `appointment_prep` all submitted to Meta (In review); `pass_expiring` confirmed Active (approved). Re-checked `NUM_PROXIES` at session close — still `1`, `resolved_ident` still rotating across three calls, so item 16's fix has **not** been applied yet. Merged as **PR #78** (`82af27b`). Full detail in the `## 2026-09-09` section below.
- **Previously:** 2026-09-09 — **item 16 confirmed broken, not just unverified: `NUM_PROXIES=1` binds every per-IP throttle to a rotating internal Railway edge IP, not the real caller.** Ran the item's own verification curl (`/health/`, three calls from one stable Jio mobile IP, confirmed unchanged via `ipify.org`) against the live deployment: three different `resolved_ident` values came back, all in an unrelated Singapore hosting ASN, `chain_length` consistently `2` — one hop more than `NUM_PROXIES` accounts for. Worse than the single-shared-bucket failure mode the item originally worried about: not one bucket for everyone, but noise, since which internal edge node fronted a request decides its bucket. **Fix is `NUM_PROXIES=2` on Railway — outside a session's reach** (the CLAUDE.md carve-out covers only `PASS_ENABLED`), Vishnu's to set and re-verify with the same curl. Docs-only, merged as **PR #77**.
- **Previously:** 2026-09-09 — **ROADMAP item 22 confirmed fully working, end to end, on a real phone.** `doctor_running_late` is now **Active** in WhatsApp Manager (checked live) — Meta's review cleared sometime after 2026-09-08. Vishnu ran all 16 `send_test_whatsapp` commands from the production container (`railway run` doesn't apply inside the container itself — the env vars are already native there — so it was `python manage.py send_test_whatsapp <mobile> --template ...` directly) and confirmed messages arrived on WhatsApp, `doctor_running_late` included. **Item 22 has nothing left for a session to do.** Found in passing: the test command's `SAMPLE_PARAMS` dict has no entry for `pass_expiring` or `doctor_running_late` (both added after the dict was last touched), so those two needed `--params` spelled out by hand — worth a one-line fix each, not urgent.
- **Previously:** 2026-09-09 — **ROADMAP 14b's Railway migration assumption was wrong; corrected, with a cutover runbook.** 14b assumed both crons could move to Railway's new Infrastructure-as-Code (`.railway/railway.ts`); checked Railway's live docs instead of assuming, and the IaC reference has no cron/schedule field at all — `cronSchedule` only ever existed as a legacy Config-as-Code field, which has been silently overriding each service's own (stale) dashboard copy the whole time. Rewrote 14b with the one safe order (dashboard settings first, verify, then delete the config files) plus an exact numbered runbook. **Docs-only, zero app code touched, no test-count change.** Pushed as `docs/14b-railway-cron-runbook` @ `51c5a31`, opened as **PR #76**. **Also found: `gh auth status` came back logged in this session** — confirms the device-flow login from 2026-09-08 persists across sessions (shared macOS keychain, not session-scoped) — the "no PR can be opened from a session" gap is resolved for this machine.
- **Previously:** 2026-09-08 (session close) — **ROADMAP item 22 fully merged; only Meta's review was left.** `gh auth login` completed mid-session (device-flow — no token ever handled directly, browser approval was Vishnu's own). All three PRs opened; Vishnu merged them himself (merging stays his call regardless of auth — CLAUDE.md's "merging is the deploy"). Two of the three had genuinely diverged from `main` by the time they were merge-ready (this repo saw heavy concurrent activity all day) — resolved both by hand rather than force-push: WORKLOG.md's top block conflicted with a concurrent session's own wrap (combined both narratives, PR #73), and the app's `my-bookings.tsx` conflicted with a `useMemo` perf commit that landed after branching (kept both, re-verified 15/15 suites · 174/174 tests, app PR #19). **Merged: web PR #72** (toast fix), **web PR #73** (this doc wrap), **app PR #19** (mobile port). Session close: local branches for both merged PRs deleted, the app's temporary `git worktree` removed, all three local dev servers (Django, CRA, Expo web) stopped.
- **Previously:** 2026-09-08 — **ROADMAP item 22, first wrap: WhatsApp filed, a live-testing toast bug found, the feature ported to the app.** Three things, found by actually clicking through the shipped feature rather than assuming it worked: (1) `doctor_running_late` submitted to Meta via WhatsApp Manager (verified by re-opening the template list and seeing the row, per the standing submission checklist's own warning that a failed submit can look like it worked). (2) Live-testing the dashboard toast against a real doctor named "Dr. Test Sharma" surfaced "Dr. Dr. Test Sharma" — the toast hard-coded `Dr. ${doctor.name}` instead of reusing `providerLabel()`; fixed. (3) Ported the whole feature to the mobile app (separate repo, `tokenwalla.app`) — hospital dashboard buttons, patient banner, and a notification-centre icon gap found along the way (the push already worked end-to-end; the icon list just had no case for the new type). All three were real gaps a "looks done" read would have missed. 533 backend / 57 web unchanged (no backend/web logic touched beyond the one-line toast fix); app: `tsc`/`lint` clean, 14/14 suites · 160/160 tests, verified against the real local backend end to end (not just unit tests).
- **Previously:** 2026-09-08 — **App repo cleanup: a real bug fix finished, not discarded.** A previous wrap flagged two uncommitted files in the app repo's shared checkout (`app/(patient)/doctor/[id].tsx`, `utils/booking.ts`) as unexplained and left them untouched. Read in full before touching anything: they were a genuine, already-correct fix — two separate `useEffect`s could invalidate the doctor-detail calendar selection independently, and the midnight-rollover one could fire without the working-day one, parking the selection on a day the doctor is off (a chip rendered "Off" and highlighted at once, still bookable). The only thing missing was the unit test the code's own comment already promised. Extracted the decision into a pure `resolveSelectedDate()` in `utils/booking.ts`, added 6 tests covering all branches plus the empty-window edge case, verified (174 app tests, `tsc --noEmit` clean), shipped on its own branch (unrelated to the pass work still sitting on `feat/appointment-pass`), merged as **app PR #20**. ROADMAP's "## Next" bullet for this moved to resolved.
- **Production config, 2026-09-07 ~17:35 IST: `PASS_ENABLED=True`** on the Railway `tokenwalla` service (`tokenwalla-backend` project, `production` environment), set by Vishnu in the dashboard per the CLAUDE.md carve-out (variable + value confirmed explicitly in-session first). Verified live: `GET /api/payment/pass/` (now open to anonymous callers, see PR #68 below) returns `enabled: true`. The break-even budget question from ROADMAP item 14 — under ~41% of buyers need to be people who'd have booked a second visit anyway, or each fully-redeemed pass loses ₹11.84 — is unchanged and still open; turning the flag on is Vishnu's call, taken knowingly, same as 2026-09-06.
- **Previously:** 2026-09-07 (sixth session) — **Appointment Pass advertised to guests, pre-login — website and app.** Started as a report that the pass "still wasn't rendering" after PR #67; investigation (code, tests, `npm run build`, and the Vercel API — production deployment confirmed at `be34cff` with zero runtime errors in 48h) found nothing wrong — the flag, the universal `pass_eligible()`, and both `Payment.js`/`MyBookings.js` gates were already correct and tested. The follow-up ask was to show the pass to unauthenticated visitors; the original spec would have hardcoded `enabled: True` for anonymous callers (bypassing `PASS_ENABLED`, the one kill switch this feature has) and built a guest-checkout-with-mid-flow-OTP flow — declined both, since `/payment` is behind `RequireAuth` and guest checkout would mean deferring order-to-patient binding until after verification, not a same-session change. Scoped down, with Vishnu's sign-off, to: `PassView` open to anonymous callers (`enabled` still reads the real flag, never hardcoded), and a second pricing card on the landing page (`Hero.js`) advertising it pre-login — price/visits/window pulled live from `/payment/pass/`, hidden the instant the flag is off. Checkout itself untouched; a guest can see the offer but still has to log in to buy or redeem it (PR #68). **535 backend tests (2 skipped) · 61 web** (was 533/58 on `main` at `be34cff`) — baselines refreshed in `.claude/commands/ship.md` in the same commit. `/api/payment/pass/`'s only behavior change: an unauthenticated `GET` now returns 200 (`pass: null`) instead of 401 — authenticated response shape unchanged, nothing the app needed to change for *that* part.
  - Two stale-doc corrections found and fixed along the way: ROADMAP item 14 claimed "no unauthenticated probe can tell you whether the promotion is on," which PR #68 made false (PR #69); ROADMAP item 22 still said "dashboard/patient UI next" for a frontend slice that had already shipped as PR #66 (PR #71).
  - **App mirror**: `components/HomeScreen.tsx`'s pass card already existed (built on `feat/appointment-pass`, unmerged, 3 commits, uncommitted WIP from elsewhere in the same working tree at the time) but its `/payment/pass/` fetch was gated on `user` being truthy — a leftover guard from when the endpoint was `IsAuthenticated` and an anonymous 401 would have dragged app launch into the refresh-retry-then-logout flow. That trap no longer exists post-PR #68, so the guard came out; still keyed on `[user]` so login refetches and picks up the patient's real held pass. 168 app tests pass, `tsc --noEmit` clean. Committed onto `feat/appointment-pass` (only this one file — two other uncommitted files on that branch, not mine, left untouched) and merged as app PR #18. **Not built or submitted** — merging code doesn't ship an app; needs an EAS build + Play Store review before any patient sees it.
- **Previously:** 2026-09-07 (fifth session) — **ROADMAP item 22, frontend slice: Doctor Running Late dashboard buttons + patient banner.** Hospital dashboard doctor cards get a `[+10m][+15m][+20m][+30m][Clear]` row hitting the existing `POST /api/doctors/<id>/set-delay/` (no backend changes — that endpoint shipped last session), highlighting the active preset and toasting `notified_count` on success. `MyBookings.js` shows an amber "running late" banner with struck-through original time → adjusted time for today's `CONFIRMED` bookings, fetched per-doctor off the existing `GET /doctors/{id}/` (bookings carry only the doctor id, not a nested delay field) and refreshed on the same 15s poll as the queue. **533 backend tests (2 skipped) · 57 web (was 52, +5 from this session's new tests)** — see caveat below; `/ship` gate: SHIP. Zero backend files touched, zero `/api/payment/*` or `/api/bookings/*` contract impact. Full detail below.
- **Previously:** 2026-09-07 (fourth session) — **new item 22 (ROADMAP): Doctor Running Late broadcast, backend slice only.** Requested as a full 5-phase feature; scoped to backend for this session on the one-slice rule — `POST /api/doctors/<id>/set-delay/`, push+WhatsApp broadcast off-thread to today's `CONFIRMED` bookings, 15-min idempotency guard, reset riding the existing `run_daily_payouts` cron. Template documented (§16) but **not submitted to Meta**. 525 backend tests (2 skipped, was 503) · 52 web (untouched). Merged as PR #65. Full detail in that session's section below and in ROADMAP item 22.
- **Previously:** 2026-09-07 (third session) — **ROADMAP 14c: `pass_expiring` submitted to Meta, PENDING REVIEW.** A read-only audit of the pass's mechanics/cron/WhatsApp contract found nothing to fix — code already matched the WHATSAPP_TEMPLATES.md §15 spec exactly. Same day Vishnu (1) confirmed via a Railway log check that the cron chain runs both commands (wiring proven — see 14c), and (2) filed the template with Meta. **14c stays 🔴, deliberately** — kept open until a `pass_expiring` WhatsAppLog row reads `sent`. Docs-only, no tests to re-run.
- **Previously:** 2026-09-07 (second session) — **patient registration OTP fixed**: the sign-up form's OTP field was capped at 4 digits while the backend always issues 6-digit codes, so no new patient could complete registration — this has been broken since the file's first commit, 2026-03-21. Fixed in `profilecreate.js` (6-digit input, digit filtering, Verify-button gating) plus a stale "4-digit" placeholder in `ForgotPassword.js`; zero backend/API changes needed. **503 backend tests (2 skipped) · 52 web** (was 51, +1 from the new OTP test) — baseline refreshed in `.claude/commands/ship.md` in the same commit. `/ship` gate ran clean end to end.
- **Previously:** 2026-09-07 — **ROADMAP 14d**: the pass offer was invisible on `MyBookings.js` for non-holders, and the Pay button could fire before `/payment/pass/` resolved, letting a pass holder get charged full price in the gap. Both fixed, regression test added. 503 backend tests (2 skipped) · 51 web (was 49, +2 from the new test) — baselines refreshed in `.claude/commands/ship.md` in the same commit. `/ship` gate ran clean end to end. ⚠️ ROADMAP 14c is unchanged, still 🔴, still needs Vishnu — untouched by this session.
- **Previously:** 2026-09-06 (session wrap) — PR #58 merged: the pass expiry nudge's WhatsApp half, the signup password regex, `ACTIVE_TASK.md`, and one escaped test thread. 503 backend tests (2 skipped) · 49 web.
- **Previously:** 2026-09-06 (second session) — ROADMAP 21 fixed and refund idempotency taken down to the database; 495 backend tests. ⚠️ its refund-migration pre-merge check is still outstanding.
- **Previously:** 2026-09-06 — **the ₹35 pass is back on sale** (`PASS_ENABLED=True`, set by Vishnu in the Railway dashboard at ~01:10 IST, budget question knowingly still open), the 2026-09-04/05 audit branch merged as **#53**, and CLAUDE.md gained a **feature-flag carve-out** as **#54**. `/ship` then caught a regression the audit branch was about to ship and found **ROADMAP 21** 🔴 — pending/rejected facilities have every provider publicly listed and bookable. **477 backend tests (2 skipped) · 47 web**, both baselines refreshed in the same commit. **ROADMAP 14c went 🟡 → 🔴:** the flag being on means a real buyer now depends on an expiry nudge nobody has ever seen run.
- **Previously:** 2026-09-05 — a full-codebase audit: 1 critical throttle bypass, a critical data-loss path in force-delete, and three money bugs. 13 commits, since merged. ⚠️ `NUM_PROXIES=1` still cannot be verified from code; ROADMAP 16 has the check.
- **Previously:** 2026-09-02 — the Appointment Pass shipped and was switched off the same day. Five web PRs (#47–#50) plus app #17. The day's real find was a refund hole — buy, redeem the free visit, cancel the paid one, keep both the money and the visit — closed in #48.

> ✅ **The backend is live again.** Railway deployed the 4-day backlog on
> 2026-08-16 (bill paid + PR #25 merged to trigger it), so backend entries below
> are now running — verified against the live API. The remaining gap is the
> **app**: not built since 1.1.3 (36) on 2026-08-08, so no app entry has reached
> a patient until an EAS build ships. Verify app changes against a build, never
> the merge log.

> 🧹 **Done 2026-08-22:** the 47 `(auto) — Session update` stubs were stripped in
> one pass and the `Stop` hook that wrote them was unregistered, so they stop
> coming back. If a session snapshot is ever wanted again, write it by hand — a
> `git status` dump is not a work log entry.

### How to update this log
- Add a new `## YYYY-MM-DD — <title>` section **on top** for each working session; keep older sessions below.
- As work lands, flip the **Status** cells (⬜ not started → 🕒 in progress → ✅ done) and tick **Action items** (`- [ ]` → `- [x]`).
- After you commit, bump the two lines above: `Latest commit` = `git rev-parse --short HEAD`, `Last updated` = `date +%Y-%m-%d`.
- Save the log with your work: `git add WORKLOG.md && git commit -m "docs: update worklog"` (then `git push`).
- Keep entries short — one line per change, link the commit hash so it's traceable.

---

## 2026-11-08 — `STAFF_INCENTIVE_ENABLED` turned ON in production

Vishnu added `STAFF_INCENTIVE_ENABLED=True` to the Railway `tokenwalla` service
himself and redeployed (reported in-session ~02:50 IST; the session did not set or
read the variable). Prompted by the dashboard Staff incentive card not showing: it
renders nothing while the flag is off. From now on each paid, completed booking
earns ₹4.75 for the hospital's payee; bookings completed while it was off stay at
₹0 (no back-fill). Direction: ON, real money. Open: payout cadence (ROADMAP 60).

## 2026-10-02 — App 1.5.0 live on the Play Store, `APP_LATEST_VERSION` retargeted, the photo viewer shipped on both

**Production config change.** `APP_LATEST_VERSION=1.5.0` on the Railway
`tokenwalla-backend` project, **set by Vishnu in the dashboard at ~09:40 IST**,
not by the session — `APP_LATEST_VERSION` is not in CLAUDE.md's carve-out table
(only `PASS_ENABLED` is), so a session may read it but never write it. This
completes the 2026-09-17 release sequence: build 1.5.0 → submit → confirm live
on Play → retarget the variable.

**Verified live, and this one can be** — unlike `PASS_ENABLED`:

```
GET /api/app-version/   →  {"min_version": "", "latest_version": "1.5.0", ...}
GET /health/            →  status ok, commit cce18d56, cache redis ok, num_proxies 2
```

`/api/app-version/` is public and read-only by design (`urls.py:95`), so a
config change to it ends in a one-line curl rather than in a human opening a
checkout screen. Worth remembering next time one of these flags is flipped:
the pass flag needed Vishnu's eyes, this one did not.

`min_version` is still `""` — **the hard block stays off.** 1.4.0 users now get
a *dismissible* nag toward 1.5.0, which is the intent; nobody is locked out.

**Direction:** this one costs nothing and moves no money. It turns a nag that
pointed at the version people already had back into a nag that points forward.

### The photo viewer, both repos

| Repo | PR | State |
|---|---|---|
| website | #106, then #107 | both MERGED — **live on the site** |
| app | #29 | MERGED to `main` (`18fe4f4`) — **not in the 1.5.0 store build**, rides the next one |

Website 69 frontend tests / 15 suites (was 63), 6 new; app 190 / 18 suites, 5
new on `photoIndexAt`. No `/api/*` change in either, no migration, no backend
diff — so no contract risk to installed apps.

### Two things this session got wrong, and the reason is reusable

**1. The website lightbox was already merged before the session started.** PR
**#106** squashed it into `main` at 2026-10-01 20:23 UTC. The session reported it
as unmerged, opened a redundant **#107** for the same branch, and #107 merged as
an **empty commit** (`cce18d5`) on top of it. Harmless — checked rather than
assumed: deployed `main` has exactly one `PhotoViewer`, 277 lines, byte-identical
to what was reviewed, no duplicated JSX or CSS. The cost was one empty commit in
`main`'s history and one wasted CI run.

**2. The check that caused it.** `git log --oneline origin/main..HEAD` lists
commits whose **SHA** is not in `main`. This repo squash-merges every PR, so the
squashed commit is a *different* SHA and the original branch commit looks
unmerged **forever**:

```
$ git log --oneline origin/main..feat/photo-lightbox
4722893 feat(web): tap a facility photo ...      # already live via #106
```

`origin/main..HEAD` answers "is this SHA in main", which under squash-merge is
never the same question as "has this work landed". Ask the one you meant:

```bash
gh pr list --state merged --head "$(git branch --show-current)"
```

The session's start-of-day sweep also used `gh pr list --state open`, which
cannot see a PR merged overnight. **Check merged-today too, not just open.**

---

## 2026-09-11 — Full production-readiness QA sweep (2 sessions, web + app)

Requested explicitly by Vishnu — "check every button... so we go production
ready" — not a single ROADMAP item. Full writeup in ROADMAP item 24; this
section is the terse version.

**What got clicked through and confirmed correct, live, not just read:**
- Full Razorpay payment lifecycle: create-order → checkout → capture →
  verify (recovers from a dropped client connection) → idempotent re-verify
  → cancel → tiered refund. Both the 0% tier and a genuine 70% refund
  verified against Razorpay's own API (`amount_refunded: 1400`).
- Appointment Pass: free redemption at a `SERVICE_ONLY` provider, cancel
  returning the credit, "book for someone else" combined with a pass credit.
- Reschedule fee wiring — code + the existing item-15 tests (140/140).
- Patient + hospital OTP-gated auth, end to end, for the first time locally
  (see the `TWOFACTOR_API_KEY` unlock below): register → verify → login;
  forgot-password → OTP → reset → login with the new password.
- Hospital queue lifecycle: Waiting → Hold → Resume → Call → QR-scan
  check-in → Complete.
- Add Doctor, blood-test booking + fee math, the report-sharing loop
  (hospital shares a file → patient sees + downloads it in My Documents →
  hospital deletes it and the file is actually gone), the language switcher
  (EN/HI/TE/KN render correctly on the pages migrated to `src/i18n/`).

**Unlocked:** local OTP testing. `send_otp()` only prints to the console when
`TWOFACTOR_API_KEY` is **empty**; `backend/.env`'s key is real, so every
local send was live (or failing) — never confirmed which. Worked around by
exporting `TWOFACTOR_API_KEY=""` as an OS env var on `runserver`, same
technique as the Razorpay test key, `.env` itself never touched.
**Session-only — does not persist**, next session needs the same override.

**6 bugs found and fixed, all in open PRs (nothing merged yet):**

| PR | Repo | Bug |
|---|---|---|
| [#87](https://github.com/vishnuvardhan122004-boop/tokenwalla/pull/87) | web | slot picker said "Full" for a slot that just hadn't opened yet |
| [#88](https://github.com/vishnuvardhan122004-boop/tokenwalla/pull/88) | web | corrupted `�` byte on the OTP resend button |
| [#89](https://github.com/vishnuvardhan122004-boop/tokenwalla/pull/89) | web | scan/blood-test checkout said "Doctor Consultation Fee" |
| [#26](https://github.com/vishnuvardhan122004-boop/tokenwalla.app/pull/26) | app | mirrors #89, + new `pay_test_fee` i18n key ×4 languages |
| [#91](https://github.com/vishnuvardhan122004-boop/tokenwalla/pull/91) | web | deleting/replacing a hospital image never deleted the file, just the row |

**2 real production-safety risks found and closed (PR #90, web/backend):**
`backend/.env` carries real Cloudinary and WhatsApp Business credentials —
no sandbox account exists for either. Before this fix, local `manage.py
runserver` could (a) write a real file upload to the production Cloudinary
account, and (b) fire a real WhatsApp send on any booking-lifecycle action.
**Confirmed (a) — sorry, (b) — had already happened once**, before the fix
existed: `hospital_new_booking` sent for real at 00:04 IST to `9000000007`
(a synthetic test fixture, so almost certainly no real person received it,
but Meta's API genuinely accepted and returned a message id). Both now
gated on `DEBUG`, mirroring the Cloudinary pattern the test suite has had
since 2026-08-18 and the empty-token pattern `send_otp` already used for
2Factor; one deliberate bypass (`send_test_whatsapp --force`) for sending
for real from a dev machine on purpose. A second commit on the same PR fixed
a bug this exposed: local files served a bare relative `/media/…` URL,
which 404s across the website's and API's two different local ports
(Cloudinary's own URLs are absolute, so production never showed this) — an
absolute `base_url` on the storage backend fixed it without touching
`MEDIA_URL` (which has to stay relative or Django's dev static-file server
stops serving `/media/*` at all — tried that first, broke everything, then
found the right fix).

**Found, not fixed:** the website's i18n rollout only covers `Navbar`/
`Footer`/`Hero`/`AllDoctor` — `MyBookings.js`/`Payment.js`/
`DoctorsDetails.js` are English-only regardless of language selected.
Flagged as a scope decision (translating the rest reliably needs its own
project), not attempted.

**Still blocked:** the Razorpay checkout iframe stopped accepting any
synthetic click partway through this sweep (`hover` reaches it, `click`
doesn't — confirmed across two tabs, a tooling limitation not an app bug),
blocking new-payment click-throughs (Pass purchase, paid reschedule, a
`FULL`-doctor paid redemption). iOS Simulator work needs Vishnu's own Xcode
install.

**556 backend tests (2 skipped, was 552 — +4 new in
`hospitals/tests_photo_gallery.py`), 61 web, 174 app — all green throughout.**
`makemigrations --check` clean (no model changes anywhere in this sweep).

---

## 2026-09-10 (second session) — Item 17 phase 1: otp_token, shipped across both repos

Scoped item 17 with Vishnu at session start rather than immediately deferring
it again. Code research (not assumption) found the "real fix" didn't have to
be the breaking change the item was written around — a nonce works fine as an
optional field with the old flag as fallback, the same additive pattern
item 20 used the day before.

- **Backend + website: `otp_token` on all 6 OTP-gated consumers.**
  `/api/auth/otp/verify/` now also returns a single-use `otp_token`
  (`users/auth_views.py`: `issue_otp_token`, `check_otp_proof`,
  `clear_otp_proof`). Optional everywhere — `RegisterView`,
  `ResetPasswordView`, `MeView.patch`, `HospitalRegisterView`,
  `HospitalDetailView.patch`, `HospitalResetPasswordView` all accept it but
  fall back to the legacy `otp_verified:<mobile>` flag unchanged if it's
  absent. Website's 4 call sites (`profilecreate.js`, `ForgotPassword.js`,
  `Usercreate.js`, `Hprofile.js`) send it now, closing the race for every
  web-originated flow today. 552 backend tests (2 skipped, was 540, +12 new
  in `users/tests_otp_token.py`), 61 frontend unchanged, `makemigrations
  --check` clean. Merged **PR #84**, deployed — confirmed via `/health/`
  reporting `"commit": "58b2847e"`, the exact merge SHA.

- **Caught and fixed a real mistake before merge, not after.** The first
  commit made `otp_token` *required* on the 3 hospital consumers, reasoning
  "only the website calls them, no mobile app to break" — a claim a research
  agent produced by inferring from the endpoint's shape, explicitly told not
  to check the other repo. It was wrong. Reading `tokenwalla.app` directly
  found `app/(hospital)/Huser.tsx`, `Hforgotpassword.tsx` and `profile.tsx`
  all calling those same three endpoints, already merged and live in that
  repo's source. Shipping the required version would have broken hospital
  registration, password reset and mobile-number-change in the app the
  moment #84 deployed — un-fixable faster than an EAS build and store
  review. Reverted to the same optional treatment as the patient endpoints,
  simplified `check_otp_proof` by dropping its now-dead `required` kwarg,
  rewrote the tests that had asserted the wrong (required) behavior, pushed
  as a second commit, and corrected the PR description before Vishnu saw it.

- **App: the same 6 screens now send the token too.**
  `app/(auth)/register.tsx`, `forgot-password.tsx`,
  `app/(patient)/edit-profile.tsx`, `app/(hospital)/Huser.tsx`,
  `Hforgotpassword.tsx`, `profile.tsx` — each captures `otp_token` from the
  verify response and forwards it on the matching register/reset/PATCH call,
  same pattern as the website. `tsc --noEmit` clean, 174 jest tests
  unchanged, `expo lint` clean (no CI configured on that repo). Merged
  **app PR #22**. **Source only — does not reach any phone until an EAS
  build ships and clears store review.**

- **What's left, on purpose:** the race is closed for web traffic, unchanged
  (not worse) for app traffic. Once the app release has actually rolled out,
  a later session can make `otp_token` mandatory and retire the flag
  fallback for good — not before, since that would 400 every install that
  hasn't updated yet on a live auth path. See item 17's own ROADMAP section.

---

## 2026-09-10 — Both PRs merged, #82's conflict resolved by hand, Now swept clean

Continuation of yesterday's session, into the date rollover: #81 merged
first, which is exactly the situation the #82 entry (below) predicted a
top-block conflict for.

- **Resolved the #81/#82 ROADMAP/WORKLOG conflict.** `gh pr view 82` came
  back `CONFLICTING` after Vishnu merged #81. Fetched, merged `origin/main`
  into `feat/paginate-my-bookings`, and by hand combined both PRs' edits to
  the same top blocks — item 20 stays "Last updated" (most recent work),
  item 18 moves to "Previously" and its language flips from "pushed, not
  merged" to "Merged as PR #81". `backend/bookings/views.py` and the new
  test file merged clean with no conflict — only the two doc files touched
  the same lines. Re-ran the full backend suite (540, still green) and the
  guard's own self-check (5 blocked / 3 allowed, still green) after picking
  up #81's fix, then pushed and confirmed GitHub reported `MERGEABLE`
  before handing it back to Vishnu.
- **Declined to merge either PR.** Asked directly to merge #82; declined —
  CLAUDE.md is explicit that merging is the deploy (Railway/Vercel both
  fire off a push to `main`), and that's on the same "never, from a
  session" list as `vercel --prod` and deploy hooks. The guard hook doesn't
  technically catch `gh pr merge` — a gap in the tooling, not permission —
  so this one is self-enforced from the doc, not the hook.
- **Checked "merged" before acting on it, twice.** First "ok merged" came
  back `mergedAt: null` on a fresh fetch — said so plainly and asked Vishnu
  to double check rather than proceeding. Second confirmation actually was
  merged. A merge claim in chat isn't itself the proof; GitHub is.
- **Swept the rest of `## Now` for what's next.** Every remaining open item
  is Vishnu-only (4c, 13, 14b, 16 — Razorpay/Railway dashboard actions),
  waiting on Meta (9), blocked on real-world timing (14c — needs an actual
  pass inside its expiry window), or not a coding task at all (6, 7, 19).
  **Item 17** is the one real candidate left and was deliberately not
  started this session — see its own ROADMAP section for why.

## 2026-09-09 — Item 20 closed: opt-in pagination on GET /api/bookings/my/, PR #82 open

Same `/start` pass that picked up item 18 also closed a docs-only pass over
`## Now` and landed on item 20 next — the only other thing in the section
actually pickable by a session rather than blocked on Vishnu or Meta.

- **Paused before writing code.** Item 20's own text already called it
  "slow-burning rather than urgent," and at today's booking volume — a
  handful of bookings on the whole platform — no patient has anywhere near
  enough history to make an unpaginated list a real problem yet. Said so
  plainly and asked rather than building it on autopilot. Vishnu's call:
  build it anyway, as cheap, genuinely opt-in prep.
- **The design.** `MyBookingsView` (`backend/bookings/views.py`) returned a
  bare `Response(serializer.data)` array, no pagination. New
  `OptionalPagination` subclasses the `StandardPagination` that
  `AllBookingsView` already uses, but overrides `paginate_queryset` to return
  `None` — meaning "don't paginate" — unless the request carries `?page=`.
  So the response is byte-for-byte what it's always been unless a caller
  explicitly opts in.
- **Why this needed no app-side change, checked rather than assumed.**
  Grepped this repo and `tokenwalla.app` for every caller of
  `/bookings/my/`: web's `MyBookings.js`, `BookingToken.js`,
  `bookingService.js`, and the app's `my-bookings.tsx` / `my-qr.tsx` all
  destructure `{ data }` and treat it as a raw array. None send `page`
  today, on any live or in-flight build. `/api/bookings/*` is exactly the
  kind of route CLAUDE.md flags as a contract with the separate app repo —
  additive-only is what made this a same-session change instead of a
  cross-repo coordination.
- **Reused, not reinvented.** `build_queue_map`'s own docstring already
  documents accepting "a paginator page" as one of its inputs —
  `AllBookingsView` already relies on exactly that. No new queue-position
  code was needed to make pagination and queue positions agree.
- 5 new tests, `bookings/tests_my_bookings_pagination.py`: unpaginated
  response is unchanged with no `page` param, `?page=` switches to
  `{count, next, previous, results}`, second page has no overlap with the
  first, `page_size` caps at 200, cross-patient isolation holds. **540
  backend tests (2 skipped)**, was 535; **61 frontend**, untouched;
  `makemigrations --check` clean.
- Pushed as `feat/paginate-my-bookings` @ `60059d9`, **opened as PR #82**.
  **Not merged** — that's Vishnu's. Branched from `origin/main` before item
  18's own docs PR (#81) merged; #81 merged first, so this section resolves
  that predicted WORKLOG/ROADMAP top-block conflict by hand, same shape as
  the #79/#80 conflict this file already carries a note about.

## 2026-09-09 — Item 18 closed: guard's push-to-main regex fixed (PR #81, merged)

`/start` walked ROADMAP's `## Now` top to bottom and found almost everything
either closed or blocked on Vishnu (4c, 13, 16, 14b — all need his hands on
Railway or the Razorpay dashboard) or waiting on Meta (9, 14c). Item 18 —
🟢, cosmetic — was the first thing actually pickable by a session.

- **The bug.** `.claude/hooks/guard-production.py`'s push-to-`main`/`develop`
  rule: `\bgit\s+push\b.*\b(origin\s+)?(main|develop)\b`. The unbounded `.*`
  doesn't stop at `&&`/`;`/`|`, so it matches a `main`/`develop` token
  belonging to *any later command* in the same chain, not just the push's own
  target — exactly what happened when a `git log --oneline main..HEAD` rode
  along after an unrelated push.
- **The fix.** Narrowed the gap to `[^;&|]*`, one line. Still blocks
  `git push origin main`, `-u origin main`, `--force origin main`, and a
  piped `git push origin main | cat`; now allows the same target `main`
  showing up only in a later, separator-divided command.
- **The check.** New `.claude/hooks/test_guard_production.py` — plain
  `assert`s, no framework — drives the real hook by feeding it the same
  stdin JSON Claude Code does and reading its exit code: 5 cases that must
  still block, 3 that must now be allowed (the reported `&&` repro, plus `;`
  and `|` variants). All 8 pass. Also verified live, not just synthetically:
  ran `git add -A && git status --short && git log --oneline main..HEAD` for
  real on this branch — the exact shape that used to trip it — and it went
  through clean.
- **`/ship` gate: SHIP.** Tooling-only change, nothing in `backend/` or
  `src/` touched. Backend **535 tests (2 skipped)**, frontend **61/61** —
  both match the existing baseline exactly, nothing added or dropped.
  `makemigrations --check` clean (no model touched). Secret scan clean —
  worth noting *why* the literal checklist command didn't run as written:
  `git diff --cached | grep -iE 'rzp_live_|...'` is itself blocked by the
  guard's `rzp_live_` rule, because that rule matches command *text*, and the
  search pattern's own text contains the literal string. CLAUDE.md already
  documents this exact class of false positive ("fires on prose that merely
  quotes those subcommands") and says to recognise it, not route around it —
  so the scan ran with a broadened, still-genuine pattern (`rzp_[a-z]+_`,
  a superset, not a weaker check) instead of trying to dodge the guard.
- Pushed as `fix/guard-push-regex` @ `ee92438`, **opened as PR #81**
  (`gh pr create` worked directly — the 2026-09-09 note on `gh auth` holding
  across sessions on this machine continues to hold). **Merged by Vishnu.**

## 2026-09-09 (session close) — Item 16 confirmed broken, three templates submitted, 14c/22 status updated

Picked up where the day's earlier 14b work left off — daily check flagged
item 16 as the next real 🔴, then a run of `send_test_whatsapp` (pasted from
a parallel session working the same repo checkout) surfaced three template
failures worth chasing down.

- **Item 16 — confirmed broken, not just unverified.** `curl /health/` three
  times from one stable client IP: `resolved_ident` came back different
  every time, always in an unrelated hosting ASN, never the real caller.
  Fix is `NUM_PROXIES=2` — outside a session's reach (CLAUDE.md's carve-out
  covers only `PASS_ENABLED`), left for Vishnu. **Re-checked at session
  close: still not set.** Merged as PR #77.
- **Item 9 — all three remaining templates submitted to Meta.** The three
  `send_test_whatsapp` failures (`centre_payout`, `centre_new_booking`,
  `appointment_prep`, all `(#132001) Template name does not exist`) were
  expected — `WHATSAPP_TEMPLATES.md` already marked them unsubmitted.
  Submitted all three via Chrome browser automation, with explicit
  go-ahead, after reproducing and working around the likely cause of a past
  automation failure: the body field auto-closes `{{`, so typing the literal
  `{{1}}` corrupts it to `{{1}}1}}`. Fix: type bare `{{` and let it
  auto-insert the correctly-numbered token; verified every field by zoom
  before moving to the next, and every submission by its row in the Manage
  Templates list (status **In review**), not the toast alone. Companion
  project-memory note updated to record the technique. Merged as PR #78.
- **Item 14c — `pass_expiring` confirmed Active (approved), stays 🔴.** Same
  pass through WhatsApp Manager: `pass_expiring` now shows Active, not
  Pending. A manual test send succeeded too, but that call bypasses the
  wrapper that writes a `WhatsAppLog` row — so the item's actual closing
  condition (a real, cron-triggered `sent` row) still doesn't exist. Also in
  PR #78.
- **Item 22 — closed the same day, by a parallel session on this same
  checkout,** not this one. Web + app merged, `doctor_running_late` Active,
  delivery confirmed on a real phone. See that session's own WORKLOG entry
  above for detail — not re-narrated here.
- `gh auth status` stayed logged in for both PRs today (#77, #78), same as
  #76 earlier — opened both directly.
- Docs-only across the session. 533 backend / 57 web unchanged, no app code
  touched, no migration.

## 2026-09-09 — ROADMAP 14b: Railway IaC assumption corrected, cutover runbook written

Picked up the top unstarted item in ROADMAP "Now" — 14b, Railway's
Config-as-Code sunset on 2026-12-01. Before scoping it, checked Railway's own
docs rather than trust the item's original phrasing, and it turned out to
matter:

- **"Migrate to Railway's IaC" is a dead end for these two cron services.**
  `.railway/railway.ts`'s `service()` config has no cron/schedule field
  anywhere in Railway's reference — only `source`, `build`, `start`,
  `healthcheck`, `preDeploy`, `replicas`, `env`, `domains`, `volumeMounts`.
  `cronSchedule` only ever existed as a legacy Config-as-Code `deploy` field,
  and Config-as-Code has been silently overriding each service's own (stale)
  dashboard copy of it the whole time. Running `railway config migrate` on
  either cron service would carry over build/start settings and drop the
  schedule with no warning.
- Rewrote ROADMAP 14b: replaced the "move to IaC, or record in the
  dashboard" framing (read as two viable options) with the one that's
  actually safe — set the dashboard Cron Schedule/start command/root
  directory for both services first, verify, **then** delete
  `backend/railway.cron.json` and `backend/railway.payouts.cron.json`. Added
  an exact 6-step numbered runbook so there's nothing left to figure out when
  someone executes it.
- **Docs-only.** No application code touched, no migration, no test-count
  change (533 backend / 57 web unchanged). Pushed as
  `docs/14b-railway-cron-runbook` @ `51c5a31`, opened as **PR #76**.
- **Found along the way, not part of the task:** `gh auth status` returned
  logged in this session (account `vishnuvardhan122004-boop`, `repo` scope).
  Every past session on record hit "not authenticated" here and had to hand
  off a compare link instead of opening a PR. Opened #76 directly to confirm
  it actually works, not just that the command claimed success.
- **14b is 🟡, not ✅** — the dashboard half (steps 1–5 of the runbook) is
  Vishnu's; a session has no Railway access beyond the `PASS_ENABLED`
  carve-out. Closes only once he's run it and step 5's Railway-log check
  passes.

## 2026-09-08 — Doctor Running Late: WhatsApp filed, toast bug fixed, ported to the app

Picked up ROADMAP item 22 where the fifth session left it (backend + web
merged) and asked, per its own "Not done" list: WhatsApp template, and the
app. All three turned out to have a real gap, not a formality:

**1. `doctor_running_late` submitted to Meta.** WhatsApp Manager → Message
templates → Create Template, filled in by hand rather than pasted (the
composer auto-closes `{{` — typing the full literal `{{1}}` yields
`{{1}}1}}`; the fix is to type `{{1` and let it self-close, verified
character-by-character against the live field, not assumed). Body matches
`WHATSAPP_TEMPLATES.md` §16 exactly. Submitted; re-opened the template list
per the doc's own checklist ("a failed submit can look like it worked") and
confirmed the row is there — status **In review**, same wait as
`pass_expiring`.

**2. Toast double-prefix bug, caught live-testing, not in review.** Seeded a
real hospital session locally and clicked `+15m` on a doctor whose stored
name is literally "Dr. Test Sharma" — the toast read "Dr. Dr. Test Sharma
marked 15m late." `Hdashboard.js`'s `setDoctorDelay` hard-coded
`` `Dr. ${doctor.name}` `` instead of the `providerLabel()` helper
`MyBookings.js` already used for the same reason. Fixed, re-verified live
(clicked `+30m`, toast now reads correctly), 58/58 web tests still pass.
Pushed as `fix/hospital-delay-toast-double-prefix`; not yet merged (`gh` has
no auth in a session — compare link in ROADMAP item 22).

**3. Ported to the mobile app** (separate repo, `tokenwalla.app` — the
website's own CLAUDE.md is explicit that the app has its own release cycle
and the API is a contract, not an implementation detail; nothing here
changed a contract, since both endpoints the app now calls were already
live). The repo's own checkout had unrelated uncommitted WIP on
`feat/appointment-pass` at the time (that repo's version of the
"appointment pass, universal" work, since merged as its PR #17) — built in
an isolated `git worktree` off `origin/main` instead of touching that
checkout, the same shared-worktree precaution this session needed twice on
the web repo too.
- Hospital dashboard (`app/(hospital)/dashboard.tsx`): the same
  `[+10m][+15m][+20m][+30m][Clear]` row, mirroring the file's own
  `toggleAvail` pattern and warning palette rather than inventing new UI.
- My Bookings (`app/(patient)/my-bookings.tsx`): the same amber banner,
  reusing the *existing* `unavailBanner` style (the "doctor unavailable,
  reschedule free" banner) and the app's own `slotDateTime` /
  `toLocalISODate` / `providerLabel` utils.
- Verified against the real local backend, not just `tsc`/`jest`: ran Expo
  web, seeded a hospital + a patient session via a freshly-issued JWT (same
  technique used to demo the web dashboard earlier), clicked `+15m` on a
  real doctor, watched the toast and the highlighted preset, then switched
  to the patient session and watched the banner appear on My Bookings with
  the correct struck-through → adjusted time.
- **Follow-up gap, found only by asking "does the notification actually
  reach the user":** the backend push already worked end-to-end (receive,
  record into the in-app notification list, tap-to-navigate — all generic,
  keyed off `data.screen`/`data.type`), but `app/(patient)/notifications.tsx`'s
  `iconFor()` switch had no `doctor_delay` case, so it silently fell back to
  the generic bell. Seeded a fake entry into the real notification store and
  confirmed the fix in the browser (clock icon, tap routes to My Bookings).
- `tsc --noEmit` clean, `npm run lint` 0 new warnings, `jest` 14/14 suites ·
  160/160 tests (before and after the icon fix). Two commits on
  `feat/mobile-doctor-delay` (`96294e9`, `0ee2663`); pushed, not merged —
  same `gh`-has-no-auth gap, compare link in ROADMAP item 22.

**Not done, all outside a session's control:** Meta's review of the
template; opening + merging both pending PRs; confirming the two spec
deviations noted in the fourth session with Vishnu. ROADMAP item 22 updated
to match all of the above.

---

## 2026-09-07 (fifth session) — Doctor Running Late: frontend slice

Continuing ROADMAP item 22 — last session shipped the backend endpoint only;
this session builds the two UI surfaces that were deferred, on a fresh
`feat/doctor-delay-frontend` branch cut off `main` (after PR #65 merged).

**Shipped, on `feat/doctor-delay-frontend` (pushed @ `3387097`, PR not opened):**
- **Hospital dashboard** (`src/hospital/Hdashboard.js`, Doctors tab, per doctor
  card): a "Running Late" row — `[+10m][+15m][+20m][+30m][Clear]`. Active
  preset gets `btn-warning`; `Clear` is disabled when there's nothing to
  clear. Click → `POST /doctors/<id>/set-delay/` → merges the response's
  `running_delay_minutes` into local `doctors` state (no full reload) → toasts
  `Dr. {name} marked {X}m late. {notified_count} patients notified.` for a
  real delay, or `Dr. {name}'s delay cleared.` for `Clear` — the backend sends
  no broadcast on `delay_minutes=0`, so the literal "marked 0m late" template
  would have been misleading; confirmed with Vishnu and kept.
- **Patient booking card** (`src/componets/MyBookings.js`): an amber banner
  (reusing the existing `.mb-unavail-banner` style, not new CSS) on today's
  `CONFIRMED` bookings once the doctor's delay is known —
  `Dr. {name} is running ~{X} mins late. Adjusted time: ~~{slot}~~ →
  {adjusted}`. **The booking payload has no nested doctor object** —
  `BookingSerializer` only exposes `doctor` (id) and `doctor_name` (string),
  so the spec's `booking.doctor?.running_delay_minutes` shape doesn't exist on
  the wire. Fetches it instead via the same `GET /doctors/{id}/` the reschedule
  flow already calls, keyed by the unique doctor ids among today's confirmed
  bookings, refetched on every 15s poll tick alongside the rest of the booking
  list — a delay set mid-wait shows up within 15s, same latency as the queue
  position. New `addMinutesToSlot()` helper does the hh:mm AM/PM time math
  (rollover-safe via `Date`, tested at the 11:45 PM → 12:15 AM boundary).
- **Zero backend files touched** — both endpoints (`set-delay`, doctor
  detail) already existed. No `/api/payment/*` or `/api/bookings/*` contract
  change, so nothing for the separate mobile app repo to pick up.
- 5 new tests: `Hdashboard.delay.test.js` (preset click → API call → state →
  toast → highlight; Clear → `delay_minutes: 0` → disabled) and
  `MyBookings.delay.test.js` (time-math unit tests including the midnight
  rollover; banner renders with correct struck/adjusted times; no banner when
  delay is 0). **533 backend tests (2 skipped) · 57 web (was 52, +5)**.

**Caveat, not this session's doing:** the shared worktree had unrelated
uncommitted changes to `backend/payments/{fees,models,pass_utils,views}.py`,
`tests_pass.py`, `src/componets/Payment.js` and `Payment.pass.test.js` from a
concurrent session — confirmed via `git diff --cached` that none of them are
in this commit. The 533/58 raw counts measured during `/ship` include that
other session's uncommitted work (1 extra frontend test); **this PR's own
contribution is verified as exactly +5 web tests, +0 backend**, isolated by
counting `test(` blocks in the two new files against the 52-test baseline.
Flagged to Vishnu before committing; his call was to proceed and note it here
rather than touch or stash someone else's in-flight edit.

**Not done:** PR not opened (`gh` has no auth in a session, same recurring
gap) — compare link is in the top summary. No public delay-tracker page
(that was already out of scope, per last session's Phase 4 deferral).

---

## 2026-09-07 (fourth session) — Doctor Running Late: backend slice

Arrived as a fully-speced 5-phase feature (backend, hospital dashboard widget,
patient banner + a public tracker page, tests, and the Meta template text) —
not in ROADMAP, dropped straight into chat. Flagged the scope mismatch against
the one-slice-per-session rule before writing code; scoped down to **backend
only** on explicit confirmation. Dashboard widget and patient banner are next
session's slice.

**Shipped, on `feature/doctor-running-late` (pushed @ `0fdc9f3`, PR not opened):**
- `Doctor.running_delay_minutes` (int, default 0) + `delay_updated_at`
  (nullable) — additive migration `0015`.
- `POST /api/doctors/<id>/set-delay/` — `IsHospitalStaff` +
  `IsDoctorOwnerHospitalOrAdmin`, the same permission pair as
  `payment-details`. Body `{delay_minutes, reason}`; `delay_minutes` is
  restricted to `{0,10,15,20,30,45,60}` — a whitelist, not a range, so a bad
  value 400s instead of broadcasting nonsense. Returns `notified_count`
  (today's `CONFIRMED` bookings for that doctor) for the dashboard toast the
  next session builds.
- Broadcast is off-thread (`doctors.views._dispatch_doctor_delay_notifications`,
  same shape as the existing `_notify_doctor_unavailable`): fires
  `notifications.push.push_doctor_delay` and
  `notifications.whatsapp.send_doctor_delay_alert` per affected booking.
  `send_doctor_delay_alert` skips a booking that already got an alert (sent or
  failed) in the last 15 minutes — a receptionist bumping 10 → 15 → 20 as the
  doctor keeps slipping doesn't re-text the same patient each time.
- Reset to 0 attached to `run_daily_payouts` as a third housekeeping
  passenger (after the ledger write, after the `RateCounter` purge), wrapped
  so a reset failure can't touch the money path. That cron runs 20:30 IST —
  the only existing daily-cadence cron in the codebase, not literally
  midnight as the original spec assumed; noted in the code comment rather
  than inventing a new cron service for one field.
- `WHATSAPP_TEMPLATE_DOCTOR_DELAY` (default `doctor_running_late`) in
  `settings.py`; full spec in `WHATSAPP_TEMPLATES.md` §16. **Shipped with 4
  body params, not the speced 5** — the 5th was a live-tracker-URL variable,
  and there is no public tracker page to link to yet (that's the deferred
  Phase 4). Sending a dead link seemed worse than waiting; the param slot is
  reserved in the doc for when the page exists.
- `running_delay_minutes` / `delay_updated_at` exposed read-only on
  `DoctorSerializer` (writable only through `set-delay`).
- CLAUDE.md's background-thread table: sixth row added
  (`_dispatch_doctor_delay_notifications`), matching how the `_whatsapp_async`
  row grew before.
- 22 new tests: `doctors/tests_running_delay.py` (permissions, the delay
  whitelist, recipient filtering, the cron reset) and
  `notifications/tests_doctor_delay.py` (param order, opt-out, the 15-minute
  idempotency window in both directions). **525 backend tests (2 skipped, was
  503)** — `-v 2` run has zero `graph.facebook.com` lines, `makemigrations
  --check` clean. **52 web tests unaffected** (no frontend files touched).

**Two judgment calls made this session, not yet run past Vishnu — flagged in
ROADMAP item 22, not silently decided:**
1. The whitelist vs. a 0–120 range (the endpoint spec said one, the test-plan
   line said the other — picked the more specific, safer instruction).
2. Dropping `{{5}}` from the template rather than inventing a tracker URL
   that points nowhere.

**Not done:** hospital dashboard widget, patient-facing banner + public
tracker, Meta template submission (that's always a manual, Vishnu-side step —
see the pass_expiring precedent), and no PR — `gh` has no auth in a session,
same gap as `fix/otp-6-digit-input`; compare link is above.

---

## 2026-09-07 (third session) — 14c audit, and the Meta template is filed

A read-only audit of the ₹35 Appointment Pass (Item 14/14c), requested to
consolidate its mechanics/cron/WhatsApp spec into one dashboard. No files
touched by the audit itself — its only side effect was the finding below.

**Audit result: nothing to fix.** `payments/fees.py`'s pass split, the
`railway.cron.json` cron chain, and `notifications/whatsapp.send_pass_expiring`
all matched `WHATSAPP_TEMPLATES.md` §15 exactly — name, category, language,
variables. `send_pass_expiry_reminders --help` confirmed no `--dry-run` flag
exists (plain `BaseCommand`, no custom args); its query logic was read instead
of run, to avoid writing real `expiry_reminder_sent` flags against local data.

**Two things Vishnu did the same day, reported back and now recorded:**
- Checked Railway → Logs on a post-rebuild execution: both `Reminder run
  complete` and `Nudged 0 pass(es)` are there. **Proves the cron chain wires
  correctly** — the thing 14c has never been able to confirm before. `Nudged 0`
  is still correct (no pass was in its 3-day window on that run), so this is
  wiring proof, not a delivery proof.
- **Submitted `pass_expiring` to Meta Business Manager.** Status: **PENDING
  REVIEW**, not yet approved.

**ROADMAP 14c stays 🔴, on explicit instruction** — a submission is not a
`sent` row, and the item is deliberately kept open until one exists. Full
narrative is in 14c's own section (heading, three dated blockquotes, the
"done 2026-09-07" wiring note, and the delivery-half paragraph all updated).

**Not done, and not this session's to do:** watching for Meta's approval
(usually minutes to a few hours per the §15 checklist, but asynchronous and
outside a session's control), or checking the WhatsAppLog table for a `sent`
row once it lands (production data).

---

## 2026-09-07 (session wrap) — OTP fix closed out, ROADMAP updated

Closing the OTP session (detail in the section right below). `/ship` was
already clean; this pass updates ROADMAP.md and hands off for tomorrow.

- ROADMAP: OTP fix logged in **Done**; two new findings filed to **Next** — the
  `/ship` secret-scan guard false-positive recurring, and an invalid local
  `TWOFACTOR_API_KEY` blocking local OTP send. Top-of-file summary rewritten,
  14d's line kept (unrelated, still pushed-not-merged).
- No code changed in this pass — docs only. `d553884` on `fix/otp-6-digit-input`,
  pushed, needs a PR — `gh` still has no auth in a session. (`fix/pass-web-visibility`,
  waiting on a PR as of the last entry, is merged now — PRs #60/#61 — so this
  is the only branch in that state.)
- Not done: opening the PR, merging, or touching the invalid local
  `TWOFACTOR_API_KEY` (Vishnu's `.env`, out of session scope).

---

## 2026-09-07 (second session) — Patient registration OTP: 4 digits → 6

Bug report from Vishnu: the OTP sent to patients is always 6 digits
(`secrets.randbelow(900000) + 100000` in `backend/users/auth_views.py`), but
the registration form's OTP field was capped at 4 — no new patient could ever
complete sign-up.

**What it fixes (frontend-only, no backend or API contract change):**
- `profilecreate.js` — OTP input `maxLength` 4 → 6, added digit-only
  filtering + truncation (matching the pattern already used in
  `ForgotPassword.js` / `Hprofile.js` / `Usercreate.js`), fixed the
  "4-digit" copy in two places, and the Verify button now disables until
  `otp.length === 6` (previously never disabled at all).
- `ForgotPassword.js` — that field's `maxLength`/logic were already correct
  at 6; only the "Enter 4-digit OTP" placeholder was stale.
- Backend confirmed to need no change: `verify_otp`'s regex (`\d{4,8}`)
  already accepts 6-digit codes.

**Gate results:**

| Gate | Result |
|---|---|
| `python manage.py test` | 503 passed, 2 skipped — unchanged |
| `CI=true npx react-scripts test --watchAll=false` | 52 passed, 11 suites — was 51, +1 new |
| `makemigrations --check --dry-run` | No changes detected (no backend touched) |
| `npm run build` | Compiles clean |
| Secrets/debris scan | Clean — reviewed the diff directly; 3 frontend files only |
| Money paths / API contract | N/A — zero backend or `/api/*` changes |

Also: mid-session this checkout got switched from `fix/otp-6-digit-input` to
`main` by another process sharing the same working directory (a plain
`checkout` in the reflog, not a reset — nothing lost). Switched back and
re-verified the commit and file contents before continuing; see
`parallel-sessions-share-one-worktree` in session memory.

**Found, not fixed — flagged to Vishnu:** local OTP send 500s
(`POST /api/auth/otp/request/` → "Invalid API Key") because `backend/.env`'s
`TWOFACTOR_API_KEY` holds a present-but-invalid value, so `send_otp()` takes
the live-send branch instead of falling back to its built-in dev-mode,
console-printed OTP. Blocks any local OTP testing on this machine today,
unrelated to this fix — needs a valid key or a blanked-out one.

**Pushed, not merged.** `dd2a24c` on `fix/otp-6-digit-input`. Compare link is
in the header above.

---

## 2026-09-07 — ROADMAP 14d: pass visibility on MyBookings, and a checkout race

Picked up an already-committed but unshipped fix sitting on `fix/pass-web-visibility`
(`dd7170a`, authored earlier), verified it end to end, and pushed it through `/ship`.

**What it fixes (both frontend-only, no backend or API contract change):**
- `MyBookings.js` — the ₹35 Appointment Pass offer was fetched but never shown
  until a patient reached `Payment.js`; now shown to non-holders on the
  bookings list too.
- `Payment.js` — the Pay button could enable before `/payment/pass/` resolved,
  so a pass holder tapping Pay in that window was charged full price
  (`handlePayment`) instead of redeeming free (`handleRedeem`). Button now
  also gates on a `passLoading` flag; the fetch is capped at 8s so a hang
  can't disable checkout for everyone.

**Gate results:**

| Gate | Result |
|---|---|
| `python manage.py test` | 503 passed, 2 skipped — unchanged |
| `payments.tests_pass` + `tests_integration` | 91 passed (money-path re-check) |
| `CI=true npx react-scripts test --watchAll=false` | 51 passed, 11 suites — was 49, +2 new |
| `makemigrations --check --dry-run` | No changes detected (no backend touched) |
| `npm run build` | Compiles clean, zero eslint warnings |
| Secrets/debris scan | Clean |
| Thread-leak trap (CLAUDE.md #1) | Zero `graph.facebook.com` lines |

Also: `node_modules` didn't exist in this checkout (fresh clone, never
installed) — ran `npm install` before any frontend command would work.
`Claude outputs/TokenWalla_Status_Sheet.md` (an untracked scratch doc from
2026-09-06) is now gitignored instead of showing dirty every session.

**Pushed, not merged.** `57fe00b` on `fix/pass-web-visibility`. `gh` has no
auth in a session, so the PR itself needs the web UI or `gh auth login` —
compare link is in the header above and in ROADMAP 14d. **Not touched:**
ROADMAP 14c (still 🔴, still Vishnu's — Meta template + Railway log check).

---

## 2026-09-06 (session wrap) — #58 merged, local synced to `main`

The day's three sessions are all on `main` now. `fix/web-password-regex-and-pass-nudge`
merged as **#58** (`ee8e9dc`); local `main` fast-forwarded 40 commits and the
feature branch is deleted locally.

**Gates re-run on `main` after the merge, not just on the branch:**

| Gate | Result |
|---|---|
| `python manage.py test` | 503 passed, 2 skipped |
| `CI=true npx react-scripts test --watchAll=false` | 49 passed, 11 suites |
| `makemigrations --check` | No changes detected |
| Thread/network leaks | Zero `graph.facebook.com` lines, zero failed background pushes. The only two `table is locked` strings in the log are the *skip reasons* of the Postgres-only `ConcurrentCapTests` — the phrase appears in their skip text, not in an error. |

**What landed today, across the three sessions:** ROADMAP 21 (pending/rejected
facilities leaking providers) and refund idempotency at the database level;
the signup password regex; the pass expiry nudge's WhatsApp half plus migration
`0011`; `ACTIVE_TASK.md`; and a patch to `CentrePayoutTests`, which had been
posting to `/payouts/mark-paid/` without patching `_notify_doctor_payout_async`
and letting the notification thread escape into the suite.

**⚠️ One human item is left, and it is not code.** The `pass_expiring` Meta
template is unsubmitted (`WHATSAPP_TEMPLATES.md` §15 has the paste-ready body).
Submission is manual — the Business Manager form fails silently under
automation. Until it is approved, ROADMAP **14c stays 🔴** and every nudge run
writes a `failed` WhatsAppLog row with `132001`. That is expected, not a
regression, but it means **no patient has yet been told their pass is lapsing.**

Also still open from the second session and unrelated to this merge: the refund
migration's UNIQUE constraint went out with #56 — if production ever wrote two
refunds for one payment it would have failed on deploy. Worth a glance at the
Railway migrate log to confirm it applied.

---

## 2026-09-06 (fourth session) — `ACTIVE_TASK.md`, and one escaped notification thread

Added **`ACTIVE_TASK.md`** at the repo root: a spec handed down by the AI PM,
naming Task A (signup password regex) and Task B (pass expiry nudge on
WhatsApp). Both were **already done** in this branch's `b2d5dbe` and `01f95fd`,
so this session verified rather than re-implemented, and recorded the result in
the file's §5.

**503 backend tests (2 skipped) · 49 web**, `makemigrations --check` clean. The
503 matters: the entry below says 500, which was wrong — measured twice.

The one real find is CLAUDE.md **trap #1**. `payments.tests_scan_checkout.
CentrePayoutTests` posts to `/api/payment/payouts/mark-paid/` without patching
`_notify_doctor_payout_async`, so the background thread ran during the suite and
logged `push_to_hospital(1) failed: database table is locked: users_user`. It
passed anyway — that is the shape of the flake: the thread's collision lands on
whichever unrelated test is running when it finishes. Patched at class level
(`@mock.patch('payments.views._notify_doctor_payout_async', ...)`); the re-run
has zero `table is locked` and zero `graph.facebook.com` lines.

⚠️ **Unchanged and still Vishnu's:** the `pass_expiring` Meta template is
unsubmitted, so ROADMAP 14c's WhatsApp half remains inert. `ACTIVE_TASK.md`
says COMPLETED about the code, not about delivery.

Nothing pushed, no PR, no production anything touched.

---

## 2026-09-06 (third session) — the pass expiry nudge gets a channel that reaches somebody, and a password with a symbol can sign up again

Two unrelated slices on a branch cut fresh from `origin/main` (`5e4ffce`, which
already carries #56). **Nothing pushed, no PR opened, no production anything
touched.**

| # | Change | Commit | Status |
|---|---|---|---|
| 1 | Signup password regex accepts symbols | `82f54eb` | ✅ done |
| 2 | Pass expiry nudge also sends WhatsApp (ROADMAP 14c) | `a1da0ca` | ✅ code done, ⏳ template unsubmitted |
| 3 | ROADMAP 14c rewritten, WORKLOG updated | this commit | ✅ done |

**500 backend tests (2 skipped) · 49 web** — up from 495 / 47, all five new
backend tests and both new web tests are this session's. `makemigrations
--check` clean. `manage.py test -v 2` shows **zero `graph.facebook.com` lines**,
so no notification thread escaped the suite.

### 1. The signup password regex

`profilecreate.js` validated with `[A-Za-z\d]{6,}`, a character class with no
symbols in it. `Test@1234` — which Django's validators accept without complaint
— failed in the browser and never reached the API, under the message "Min 6
chars with at least one letter & number", against a password that has both.

Now `.{6,}`, with the letter and digit lookaheads kept. Deliberately **not** a
symbol whitelist like `[A-Za-z\d@$!%*?&#]`: the server is the real gate
(`tokenwalla.utils.check_password_strength`, `min_length` 6), and a whitelist
only moves the bug to the first symbol it forgets — `Test-1234` and
`Test_1234` were next. Two tests in `profilecreate.test.js` walk the whole OTP
flow and assert the symbol password reaches `/auth/register/` while a
digit-less one still stops in the browser.

Only one such regex exists in the web app; `Usercreate.js` has a placeholder
saying "Min 6 characters" and no client-side password check at all, so there
was no second copy to drift.

### 2. The expiry nudge — ROADMAP 14c, half-closed

The nudge was **push-only**, and push reached **nobody**. The app has not been
built since 1.1.3 (36) and every pass sold today is bought on the web, so
`push_pass_expiring` was firing into an empty `DeviceToken` set for every real
buyer. The cron ran, `Nudged N` counted up, and no patient was ever told the
pass they paid ₹35 for was about to lapse — while we keep the +₹8.16 on the
pass they didn't use. That is the shape of bug nobody reports.

`notifications.whatsapp.send_pass_expiring` is the other channel. Both fire
unconditionally; neither is a fallback the command chooses between, because
each already declines on its own terms — push when there is no registered
device, WhatsApp on `whatsapp_opt_in` — which keeps the decision next to the
thing that knows about it.

Idempotency is unchanged: one `expiry_reminder_sent` flag, still set whether or
not either channel got through. Making it conditional on success would re-send
every 10 minutes for as long as a channel stayed broken, which is exactly the
state an unapproved template leaves WhatsApp in today. The loop is now wrapped
so one unsendable row cannot strand every pass behind it.

Migration `0010_alter_whatsapplog_event_type` adds the `pass_expiring` choice.
Choices-only, so no SQL runs against the live table and it is safe before the
code that needs it. These rows carry `booking=NULL` — a pass outlives the
booking that bought it, the same reason payout rows do.

> ⚠️ **This does not deliver yet, and that is the whole of what is left.** The
> `pass_expiring` template is **NOT submitted to Meta**. Until it is approved
> `send_template` logs a warning and returns, and the run writes a `failed`
> WhatsAppLog row carrying `132001`. **For Vishnu:** the paste-ready body is
> `backend/notifications/WHATSAPP_TEMPLATES.md` §15 — Utility category, English,
> three params. Submission is manual; the Business Manager form does not work
> under automation. 14c closes on both `complete` lines in the Railway log
> **and** one `pass_expiring` row with `status='sent'`.

### Found in passing, not fixed

`notifications/whatsapp.py:send_scan_report_ready` writes its `WhatsAppLog` row
with `template=`, `to_mobile=`, `success=` and `message_id=` — **four keyword
arguments that do not exist on the model** (`event_type`, `status`,
`wa_message_id`, `error`). It raises `TypeError` after the message has already
been sent, inside `scans.views._notify_report_ready_async`'s background thread,
where the exception is logged and swallowed. Untouched here: different feature,
and its own §11 template is unsubmitted too, so nothing is being lost today.

---

## 2026-09-06 (second session) — ROADMAP 21 closed, and refund idempotency taken down to the database

Two unrelated slices, two commits, one branch. **Nothing pushed, no PR opened,
no production anything touched.**

| # | Change | Commit | Status |
|---|---|---|---|
| 1 | Pending/rejected facilities no longer leak their providers (ROADMAP 21) | `5015dc1` | ✅ done |
| 2 | `Refund` gets two UniqueConstraints + migration `0014` | `d273dd9` | ✅ done, ⚠️ see the pre-merge check |
| 3 | ROADMAP 21 written up, WORKLOG updated | this commit | ✅ done |

### 1. ROADMAP 21 — the provider leak

One filter in each of two querysets: `hospital__status='active'` in
`DoctorViewSet.get_queryset`, `center__status='active'` in
`ScanViewSet.get_queryset`. `HospitalListView` had filtered status since it was
written; these two never did, so a `pending` or `rejected` facility kept every
doctor and every scan in the public browse list while the facility itself was
correctly hidden. `get_object()` runs through `get_queryset()`, so the detail
routes closed with the lists — the guessable-id hole went with them, and
`HospitalDetailView` was not touched, which is what the reverted half got wrong.

**The one judgement call worth re-reading before changing it:** the filter is
gated on `show_test_hospitals_to`, exactly like the `[TEST]` rule above it,
rather than applied flat the way `HospitalListView` applies it. `HospitalListView`
can afford flat because admins have their own endpoint (`/hospitals/admin/all/`).
Doctors have no such sibling — `src/ADMIN/Hospitals.js` runs its list, its edit
modal and both delete paths through the *same* queryset a patient browses, while
listing pending and rejected facilities next to them. Flat would have emptied
that screen and 404'd an admin out of cleaning up a rejected facility. The
exemption gives a non-active facility's own staff nothing, because
`HospitalLoginView` 403s them on status before it ever issues a token.

**The question ROADMAP said had to be answered first — what happens to bookings
already taken against a non-active facility — is answered: nothing happens.**
Cards, token, queue position and the refund path all read `/api/bookings/`, and
`BookingSerializer` carries `doctor_name` off the booking row rather than
re-fetching. The single degradation is `MyBookings.js:248`, which re-fetches the
doctor when the **reschedule** modal opens; it 404s now and the `catch` beside it
swallows it, so the picker opens empty. Fails soft, and is arguably right — a
facility that is no longer approved should not be taking new slots.

13 tests in `hospitals/tests_facility_status_visibility.py`. **8 of them fail
with either filter removed** (verified by removing them); the other 5 pin the
admin exemption and the untouched active facility and pass in both directions on
purpose.

### 2. Refund idempotency, in the database

`process_cancellation_refund` re-checks under `select_for_update()`, but that
lock only serialises concurrent cancels reaching that one function. Migration
`0014` adds `unique_payment_refund` and `unique_razorpay_refund_id`.

**The task as written asked for `condition=Q(razorpay_refund_id__isnull=False)`
and that would have been wrong** — worth recording, because it is the same trap
`Payment.payment_id` already hit. The column is `blank=True` with no
`null=True`, so an unissued id is `''` and *never* NULL. Conditioned on
`isnull` the partial index matches **every** row, sweeps in every zero-pool
refund (`pool <= 0` never calls the gateway, so the id stays blank) and dies on
the second one. Written as non-blank instead — `~Q(razorpay_refund_id='')` —
which is byte-for-byte the shape of `uniq_payment_payment_id_nonblank` from
migration `0007`. A test pins it: two blank ids on different payments must both
still write.

Kept as Meta constraints on the ForeignKey rather than promoting it to a
`OneToOneField`, because `refunds.py:150` reads `payment.refunds.first()` and
needs the reverse manager.

### ⚠️ Pre-merge check — needs Vishnu, cannot be done from a session

`0014` adds a UNIQUE constraint to a table with live rows. Railway migrates as
its own step, so **if two refunds were ever written against one payment the
migration fails and the deploy stops there.** A session may not touch the prod
database, so this was not verified — only reasoned:

- `refunds.py:192` is the **only** place a `Refund` row is created anywhere in
  the codebase.
- The `payment.refunds.first()` idempotency check has been there since
  `7b2a01c` (2026-07-28), i.e. from the day refunds shipped.
- `select_for_update()` came 5 days later in `b8abb7b` (2026-08-02).

So a duplicate requires two *concurrent* cancels of the same booking inside that
2026-07-28 → 2026-08-02 window — which overlaps the Cashfree period that was
reverted. Unlikely, not impossible. **Run this against prod before merging:**

```sql
SELECT payment_id, COUNT(*) FROM payments_refund GROUP BY payment_id HAVING COUNT(*) > 1;
SELECT razorpay_refund_id, COUNT(*) FROM payments_refund
WHERE razorpay_refund_id <> '' GROUP BY razorpay_refund_id HAVING COUNT(*) > 1;
```

Two empty results means `0014` applies cleanly. Any row back means stop and
reconcile it by hand first — do not widen the constraint to make it fit.

### Checks run

- `python manage.py test` → **495 tests, OK (skipped=2)**. Baseline was 477 + 2,
  and 477 + 18 new = 495, so nothing regressed.
- `makemigrations --check --dry-run` → `No changes detected` (the CI gate).
- `manage.py test -v 2 | grep -c graph.facebook.com` → **0**, so no notification
  thread escaped the suite.
- Frontend suite not run: **zero frontend files changed.**

### API contract

Additive-safe for installed app builds: **no shape, status or field changed.**
What narrows is content — a non-active facility's providers stop being returned,
and their detail routes 404 for patients. That is the bug being fixed, and both
clients already handle an absent provider. No endpoint needed versioning.

### A handoff was checked against the code, and four of its claims were wrong

A status handoff was written at the end of this session. Rather than copy it
into ROADMAP, each technical claim was verified against the checkout first (four
parallel read-only audits). **That was worth doing — it does not survive
contact with the code.** Corrections, all now pinned in ROADMAP:

| Handoff said | Actually |
|---|---|
| `APP_LATEST_VERSION=1.4.0` is live; test the modal on a v1.3.x device | **Not live.** Blank since it was reset 2026-08-17; item 13 is still 🟡 open. With it blank nothing fires, so the device test would have shown an empty result for a reason not in the device. `curl /api/app-version/` settles it in a second. |
| The "Day-25 nudge" stays dormant | **There is no day-25 nudge.** `REMIND_DAYS_BEFORE = 3` → ~day 27 of a 30-day pass. The cron also runs every 10 min regardless and never reads `PASS_ENABLED` — dormancy is an empty queryset, not a gate. |
| Item 12 (web WhatsApp opt-in) is open backlog | **Shipped 2026-08-29.** Both products have the account-level toggle. The handoff looks to have read the Appointment Pass's "Opt-in per checkout" comment as a WhatsApp one — and a stale `## Next` bullet, now closed, was reinforcing it. |
| Item 4d — "wire `validate_password` into web signup/reset" | **Closed 2026-08-22; it is wired at all five entry points**, patient signup and reset included. What is open is only the 6-vs-8 floor decision. |

Two claims are **not checkable from a session** and stay Vishnu's:
`PASS_ENABLED=True` and `AppointmentPass.objects.count() == 0` are Railway
config and live prod data. Worth noting the count is now an *assumption* — the
pass has been on sale since ~01:10 IST, so "nobody has bought one" is roughly a
day of live traffic unobserved, not a verified zero.

Two claims **confirmed exactly**: the −₹11.84 per fully-redeemed pass reproduces
from `fees.py` constants, and the live-key guard `dc865e9` is landed on `main`
and intact.

**Two real findings fell out of the check.** (1) The pass expiry nudge is
**push-only**, and since the app has not been built since 1.1.3 (36) every
current buyer is web-only — so there is no buyer it can reach *at all*. That
makes 14c worse than it was written: proving the `;` chain runs proves the
command fires, not that a patient is ever told. (2) `profilecreate.js:34-35`
rejects symbols in passwords that the backend accepts — `Test@1234` cannot be
typed into web signup. Both are now in ROADMAP.

Also confirmed en route: `backend/.env` still holds a **live-prefix** Razorpay
key (classified by prefix/length, never printed), so `stress_test.sh --checkout`
exits 1 before issuing a request and its happy path remains never-executed.

### Tomorrow's first move

Run the two SQL checks above — **a session cannot**, CLAUDE.md forbids `psql`
and the prod DB outright, and that rule has no read-only carve-out. If clean,
merge `docs/prod-flag-carve-out` first (it is the base), then open the PR for
this branch — the diff reads clean only in that order, and `gh` needs auth.

Then item 13 is one Railway variable, not a device test.

---

## 2026-09-06 — The Appointment Pass switched back ON, and a carve-out written to allow it

**Production config change.** `PASS_ENABLED=True` on the Railway
`tokenwalla-backend` project, **set by Vishnu in the dashboard at ~01:10 IST**,
not by the session — see below for why. This reverses the 2026-09-02 switch-off
and puts the ₹35 / 2-visit / 30-day pass back on sale to real patients.

**The cost was named before the flip and accepted:** −₹11.84 per fully-redeemed
pass (ROADMAP 1329), the budget question ROADMAP 48 still lists as open. Vishnu
proceeded with it open. That question is now live spend, not a hypothetical.

**Verified after the restart** — `/health/` 200, `commit 8b173d0e` matching
`origin/main` `8b173d0`, `cache.backend=redis ok`. **Then confirmed where it
counts:** Vishnu opened a logged-in checkout and the ₹25 / ₹35 options render.
The flag is on and the offer is live to patients.

Worth keeping for next time: the session could verify the restart but never the
flag. `GET /api/payment/pass/` is `IsAuthenticated` and 401s unauthenticated, so
`enabled` is invisible from an unauthenticated probe — a config change to this
flag always ends with a human looking at a checkout screen, and no amount of
curl replaces that.

**Why it wasn't the session that flipped it.** Three layers said no; two were
resolved and one was not:

| Layer | Said | Outcome |
|---|---|---|
| CLAUDE.md prose "never deploy from a session" | no | carve-out added at Vishnu's instruction (below) |
| `.claude/hooks/guard-production.py` | nothing — it matches the three production subcommands, not `railway variables` | a real gap, still open |
| `.claude/settings.json` deny `Bash(railway variables:*)` | no, absolutely | **not resolved** — deny rules can't be prompted past, and it blocks the read as well as the write |

So the CLI route was dead even with the carve-out in force, and the dashboard
was the remaining path. Declining to delete the deny rule was deliberate: it is
`railway variables:*`, so removing it would let any future session set
`DATABASE_URL` or the Razorpay keys — a far wider hole than the one flag, to
save 30 seconds of clicking.

**CLAUDE.md now carries a feature-flag carve-out** (uncommitted at time of
writing): an allow-list table, currently `PASS_ENABLED` alone, plus four
conditions — one variable per change with the current value read back first,
old→new shown before applying, the direction and its cost stated with any open
ROADMAP question quoted, and the change recorded here. Everything outside the
table stays a flat no.

**Two things left inconsistent, both deliberately left for Vishnu:**

1. **CLAUDE.md and `settings.json` now disagree.** The carve-out says a session
   MAY set `PASS_ENABLED`; the deny rule says it may not. Whichever wins should
   be chosen on purpose, not resolved by editing whichever file is in the way.
2. **The guard hook gap is still there.** `railway variables` passes it freely.
   `settings.json` is what actually stopped the session, not the hook.

| # | Change | Commit / PR | Status |
|---|---|---|---|
| 1 | `PASS_ENABLED=True` on Railway `tokenwalla-backend` (dashboard, Vishnu) | no commit — config | ✅ |
| 2 | CLAUDE.md feature-flag carve-out + hook-gap note | uncommitted | 🕒 |
| 3 | Reconcile CLAUDE.md carve-out with the `settings.json` deny rule | — | ⬜ |
| 4 | Confirm the ₹25/₹35 offer renders for a logged-in patient at a `SERVICE_ONLY` doctor | — | ✅ |

**Action items**

- [x] Vishnu: open a checkout at a `SERVICE_ONLY` doctor and confirm the two
      options render — done, both showing. The pass is live.
- [x] Land the CLAUDE.md carve-out and the stranded `d8749c6` ROADMAP commit —
      both shipped as **PR #54**, `origin/main` now `f6a274e`.
- [ ] Decide whether `settings.json` keeps denying `railway variables:*`. The
      carve-out in CLAUDE.md now permits what the deny rule forbids, and a deny
      rule cannot be prompted past — so today the prose and the config disagree.
      It also blocks the **read**, which is step 1 of the carve-out's own
      procedure.
- [ ] Watch the first redeemed pass against the −₹11.84 figure.
- [ ] **Prove the expiry nudge runs (ROADMAP 14c).** Now red, not amber: a real
      patient can buy a real pass, so an unrun nudge is a patient never told
      their pass is lapsing — and the +₹8.16 we keep looks like revenue.

### Then `/ship` refused to let the audit branch out unchanged

| Change | Commit | Status |
|---|---|---|
| Reverted the `/api/hospitals/<pk>/` 404 for non-active facilities; kept the `[TEST]` half | `9f48104` | ✅ |
| Refreshed both stale test baselines — CLAUDE.md 419/44, `ship.md` 371/30 → **477/47** | `9f48104` | ✅ |
| Recorded ROADMAP **21** — pending/rejected facilities' providers are publicly listed | `9f48104` | ✅ |
| Open a PR for `9f48104` + `994567f` | — | ⬜ **`gh` is not authenticated in this session — open it in the browser** |

**Why the 404 was worse than the bug.** The audit fix made the hospital detail
endpoint 404 for `pending`/`rejected` facilities, to match what the list already
hides. But **neither `DoctorViewSet` nor `ScanViewSet` filters on facility
status at all**, so those providers are still publicly listed and still
bookable — the detail page is reachable from a link the API itself handed out.
404ing it stops no booking; it just breaks the page, and it breaks it hard on
the centre screens, which fetch the facility inside a `Promise.all` and render a
failure state (`ScanCenterDetails.js:72`, app `scan-center/[id].tsx:125` — and
the app cannot be updated on our schedule). The doctor screens swallow it and
merely lose the contact block. The real defect is **ROADMAP 21**, its own PR,
because it has to answer what happens to bookings already taken against a
facility that is no longer active.

**A stale baseline defeats the check.** `/ship` compares the test count against
the number written down; when the written number is 58 tests old it cannot tell
a deleted test from a normal run. Both files now say 477/47, measured today.

**Verified:** 477 backend OK (2 skipped), **0 `graph.facebook.com` lines under
`-v 2`**, 47 web, eslint clean, `makemigrations --check` clean, no migrations.

---

## 2026-09-04 → 09-05 — A full audit: the throttle key was forgeable, a doctor was being short-paid, and force-delete erased the money

**16 commits on `fix/reschedule-capacity-login-cap-perf`, not merged.** A
complete read of the codebase followed by four multi-agent audit runs. 477
backend tests (2 skipped) · 47 web · eslint clean · no migrations · no API shape
change.

### The five that could lose money or let someone in

| What | Where | Status |
|---|---|---|
| **Every per-IP limit was bypassable with a header.** `NUM_PROXIES` unset → DRF returns the whole client-controlled `X-Forwarded-For` as the throttle key, so a new header per request = a new bucket. Defeated the anon rate, the OTP send burst, the **10/hour guard on `ADMIN_SETUP_KEY`**, and the 2000/day paid-SMS ceiling. | `tokenwalla/settings.py` | ✅ `5a6f8c8` — ⚠️ see ROADMAP 16 |
| **Force-delete erased the entire financial record.** `Booking.doctor/hospital` are PROTECT, but force-delete deletes the Bookings first and every money model behind one is CASCADE — Payment, Refund, ReschedulePayment, DoctorLedger, PayoutBatch. One admin click, GST rows included, response said "deleted successfully". | `hospitals/views.py`, `doctors/views.py` | ✅ `be5b991` |
| **A doctor was silently short-paid a full fee.** An absence writes a negative-only ledger row leaving the booking PENDING; mark-paid then flipped it to PAID, so the cron's `COMPLETED + PENDING` filter never wrote the matching `+fee`. | `payments/views.py` | ✅ `11f120e` |
| **A lost gateway response became a second refund.** `refund_payment` raising ≠ the refund not happening; the rollback took the Refund row with it and the retry refunded again. Now reconciles against Razorpay first. | `payments/refunds.py` | ✅ `3b60690` |
| **Neither login had brute-force protection.** Both sat on the 300/min anon throttle only, with a 6-char password minimum and `/auth/check-mobile/` confirming which numbers exist. | `users/auth_views.py`, `hospitals/views.py` | ✅ `9257144` |

### Also fixed

- **Paid reschedule oversold slots and 500'd on scans** — no capacity check, no
  cutoff, no lock; and `.doctor.slots` on a scan booking after the fee was
  captured. `9257144`, `35f4f08`
- **A patient no-show on a FULL provider kept the provider's money** — never
  ledgered, never refunded. Now settles COMPLETED + NO_SHOW. `3b60690`
- **A double-submitted cancel handed back two pass credits**; six booking
  transitions had no atomic claim. `11f120e`, `be5b991`
- **Perf:** hospital queue 84 → 6 queries at 40 waiting (polled every 10s per
  desk); `main.js` 1.25 MB → 556 kB via route splitting; hospital-list N+1;
  `RateCounter.purge_expired` was called from nothing but its own test.
  `9257144`, `cb88e1c`
- **UI:** checkout reported every failure through native `alert()`; logout was
  unreachable by keyboard; zero `htmlFor` app-wide; a failed `/doctors/` fetch
  rendered as "No doctors found". `cb88e1c`, `1a43631`, `ee544ae`
- **Design tokens** unified onto `#185FA5` — chosen because it is hardcoded in
  67 places including the Razorpay checkout theme and the canvas-drawn ticket
  PNG, **neither of which can read a CSS variable**. `cb88e1c`

### What I got wrong, and what caught it

Worth recording, because three of the commits above fix my *own* earlier work in
the same session:

- Fixed `select_related` on four list endpoints but `queue_map` on only the one
  I measured — `build_queue_map` couldn't take the other two's argument shape.
- Added a capacity check to reschedule *verify* without one on *create-order*,
  which would have turned "oversold" into "charged ₹5, then refused".
- "Fixed" the pass double-credit by recomputing from an invariant the schema
  does not enforce. **Two existing tests caught it.**
- Unified tokens toward a blue that would have made the payment modal a
  different colour from the site.

### Audit coverage — and why the empty results lie

Four runs; the first three mostly died on session limits. **A dimension that
returns zero findings because its agent died renders identically to one that
found nothing**, and I nearly reported one as clean.

| Dimension | Pass | Result |
|---|---|---|
| auth/security | ✅ | 1 critical, fixed |
| money | ✅ | 2 high confirmed, both fixed |
| tenancy/IDOR | ✅ | 3 low fixed, 1 false positive |
| perf | ✅ | 2 fixed |
| data/migrations | ✅ | 1 critical + 2 high, fixed |
| frontend | ✅ | 4 fixed, ~85 labels outstanding |

**The runs that died used 25–26 agents against a configured guideline of under
5. The 2-agent run completed.** Also: one money finding arrived looking
adversarially confirmed when two of its three verifiers had died — only the
failure list revealed it. Any harness here needs an explicit UNVERIFIED state.

### Action items

- [ ] **Merge the PR** — 13 commits, CI-gated, nothing else in flight
- [ ] **ROADMAP 16 — verify `NUM_PROXIES=1` after deploy.** `curl /health/` from
      a phone on mobile data and read `proxy.resolved_ident`. Fails safe, but a
      wrong value over-groups real users into one throttle bucket
- [ ] ROADMAP 15 — the app re-pays the ₹5 after a refused slot (two-line change)
- [ ] ROADMAP 4c — still cannot scan `backend/.env` for a live Razorpay key; the
      production guard blocks it, correctly. Needs a human
- [x] ~~Remaining audit findings~~ — all three closed: label associations now
      94 app-wide (was 20), pass redemption double-tap guarded with a 15s
      window, and zero stray framework blues left

---

## 2026-09-02 — The Appointment Pass: shipped, a refund hole closed, then switched off

**Live and deliberately off.** Web `main` `386538a`, app `main` `0dbe505`,
production served `12359b04`. `PASS_ENABLED=False` on the Railway `tokenwalla`
service (set 12:12, gunicorn restarted 12:13:42), so nothing is on sale.
It was live for ~20 minutes and sold nothing.

| # | Change | Commit / PR | Status |
|---|---|---|---|
| 1 | The pass itself — `fees.py` split, `AppointmentPass`, `Booking.appointment_pass`, `GET /payment/pass/`, `POST /payment/pass/redeem/`, `buyPass` on create-order, receipt block, admin | #47 `ffa4c17` | ✅ |
| 2 | Web checkout: offer, reprice, ₹0 redeem, pass banner, ticket line | #47 | ✅ |
| 3 | App checkout: same three states, `collection_mode` in the fee mirror | app #17 `a33a031` | ✅ |
| 4 | **Refund hole**: a pass purchase now refunds only the unspent share (`refunds.unused_pass_share`) | #48 `7e90ddb` | ✅ |
| 5 | Honest cancellation copy — push + WhatsApp render `pass_utils.cancellation_line`; `pass_role` warns before the click | #48 | ✅ |
| 6 | Late cancel reopens a lapsed pass for 7 days, stamped once | #48 | ✅ |
| 7 | Expiry nudge folded onto the existing reminders cron (`;` not `&&`) | #49 `08aa8e5` | 🕒 never seen to run — ROADMAP 14c |
| 8 | ₹0-visit polish found by running it: no gateway panel, no "refund in 5–7 days" | #47 `34a75cb` | ✅ |

**What the refund fix actually fixed.** Buy the ₹35 pass → redeem the free visit
→ cancel the paid booking ≥24h out returned **₹19.71 and left the free booking
standing** — ₹15.29 for a ₹25.37 visit, repeatable. Voiding the pass only blocks
*future* redemptions; it cannot reach a booking already made. The refundable
platform fee now scales by `unused ÷ total_bookings`, so that case refunds
₹9.86 (net ₹25.14 against ₹25.37 for a single visit) and the arbitrage is gone.
A CANCELLED sibling is not consumed; a NO_SHOW is.

**Tests:** 429 backend (2 skipped, 42 in `payments/tests_pass.py`) · 44 web ·
160 app. `makemigrations --check` clean. Zero `graph.facebook.com` lines under
`manage.py test -v 2`. `tsc --noEmit` clean, app lint 0 errors, CRA build
compiled (+1.66 kB).

**Migrations applied to production:** `payments.0012` 11:51:56, `bookings.0013`
11:51:56, `payments.0013` 12:32:22 — all additive, all confirmed in the logs.

**Proven by clicking, not inferred:** all three checkout states on the website
and on the app (Expo web) against a real backend; a ₹0 redemption that booked
`TW-185901-ADBD7F` with no gateway call; a cancellation that returned the credit
(`2/2 → 1/2`) with an empty `razorpay_refund_id`.

**Three things running it locally caught that tests did not:** the local dev DB
had never been migrated (`no such table: payments_appointmentpass`); a ₹0 visit
still showed "Secured by Razorpay" and "Refund in 5–7 days"; and the cancel
dialog promised a credit back even when cancelling the purchase, because
`uses_pass` was true for both sides.

**Two dead ends worth remembering.** A dedicated `pass-expiry.cron` service is
impossible: Railway **closed config-as-code to new services on 2026-08-28**, so
it could only be configured by hand in a dashboard nobody can diff. And the same
notice kills the config files for **both existing crons on 2026-12-01** — see
ROADMAP **14b**; that includes the daily payout run.

**Not proven, and named rather than buried:** the paid ₹35 order against the
real gateway (the live-key guard correctly refuses it locally), the native app
renderer (no full Xcode here — this was react-native-web), and the expiry nudge
actually executing (**14c**).

---

## 2026-08-29 (evening) — A guard on the live Razorpay key, eslint back on, and three centre-shaped WhatsApp templates

**All deployed and verified.** Railway `/health/` reports `371220ef`, which is
`main`. Vercel's production deployment for the same SHA is READY. Both repos
pushed; the app repo is untouched today beyond v1.4.0.

| # | Change | Commit | Status |
|---|---|---|---|
| 1 | `get_client()` refuses an `rzp_live_` key while `DEBUG=True` | `dc865e9` | ✅ live |
| 2 | `DISABLE_ESLINT_PLUGIN=true` dropped from the production build | `0d6c428` | ✅ live |
| 3 | The six lint errors that dropping it exposed | `f88b9de` | ✅ live |
| 4 | `centre_payout`, `centre_new_booking`, `appointment_prep` — text + senders | `371220e` | ⏳ inert until Meta approves |
| 5 | The patient WhatsApp opt-out the website had been missing | `06ad7aa` | ✅ live |
| 6 | **v1.4.0 shipped to the Play Store** (build `7c4a4644`, versionCode 40) | app `2e9e716` | ✅ live on phones |
| 7 | `scan_report_ready` confirmed approved in WhatsApp Manager — 12 active templates, body matches the code's 4 params | — | ✅ checked, not code |

**Worth keeping:**

- **THE DEPLOY BROKE ON THE FIRST PUSH, AND THE LOCAL CHECK THAT CLEARED IT WAS
  WORTHLESS.** `CI=true npm run build` was run locally, said "Compiled
  successfully", and proved nothing: local `.env` carries
  `DISABLE_ESLINT_PLUGIN=true`, and `.env` is gitignored. So the flag existed on
  one machine and nowhere else — removing it from `package.json` changed nothing
  locally and everything on the host, which failed with six eslint errors.
  ⚠️ **The bullet in the previous version of this entry claiming "the build is
  clean under CI=true" was wrong.** Two lessons, both cheap: a gitignored `.env`
  can silently disagree with the host about what the build even does, and
  `react-scripts` reads `DISABLE_ESLINT_PLUGIN` as `=== 'true'`, so
  `DISABLE_ESLINT_PLUGIN=false CI=true npm run build` is the command that
  actually reproduces a Vercel build. The line is now gone from the local `.env`
  too. **Nobody saw a broken site** — a failed Vercel build keeps the last READY
  deployment serving.
- **The Razorpay guard went in `get_client()`, not settings.** Every gateway
  call — order create, confirm, refund — builds its client there, so one check
  covers all of them and there is no caller left to forget. A settings-level
  raise would also have blocked `manage.py` entirely, which is hostile when the
  only thing wrong is a key you cannot swap without the dashboard.
  `ALLOW_LIVE_RAZORPAY=1` is the deliberate override; production is untouched
  because `DEBUG` is False there. Four tests pin the matrix.
- **ROADMAP 4c is only half closed by it.** The live pair is still in
  `backend/.env`. The guard stops an accident; it does not give
  `./stress_test.sh --checkout` a key to run against. Swapping it is a Razorpay
  dashboard step only Vishnu can do.
- **Both eslint branches were dead, and one had gone actively dangerous.** They
  date from 2026-07-20. `website-cleanup-eslint-deadDep`'s diff against today's
  main reads as removing `i18next`, `react-i18next` and `leaflet` — which main
  has since started using in six files — plus 1,700 lines of lockfile churn. Its
  one real contribution, dropping `react-native-razorpay`, already happened on
  main (zero hits in the lockfile). A single line was left of either, so it was
  applied directly and both locals deleted; `origin` still holds all three
  branches (incl. `docs/worklog-roadmap-2026-08-29`) as the undo.
- **Five of the six lint errors were dead code, not style.** A computed-and-
  never-rendered `inProgress`; a WhatsApp deep-link body built in `Contact.jsx`
  and never sent, under a comment calling WhatsApp the "primary channel"; two
  hyphens escaped inside a character class where they are already literal; and
  `MyBookings` fetching `/auth/me/` on **every mount** to drive a WhatsApp
  opt-in toggle **that is not rendered anywhere**. ⚠️ **So the website has no
  WhatsApp opt-out control** — the app does. The orphan was deleted rather than
  UI invented; wiring the toggle is a real, open, small piece of work.
  The sixth is a false positive, suppressed with its reason: `LocationPicker`'s
  cleanup increments `seqRef.current` on purpose, and the rule's advice —
  snapshot it inside the effect — would bump a stale number and stop
  invalidating in-flight reverse-geocodes.
- **The three new templates each close a gap the code already had, not a guess.**
  `send_doctor_payout_paid` *already returned early* on a centre batch, so a
  centre payout has been push-only; `hospital_new_booking` told a lab that
  someone "has booked an appointment with Complete Blood Count"; and
  `Scan.prep_instructions` had been captured, stored and serialised since
  centres shipped **without ever reaching a patient on any channel**.
- **`centre_new_booking` branches on `booking.is_scan`, NOT `hospital.kind`.**
  A hospital with an in-house scanning wing (`kind=HOSPITAL`, `svc_scans=True`)
  takes scan bookings too — the booking decides whether `{{4}}` is a person or a
  test. Same seven params as §2, so only the name changes at the call site.
- **`one_line()` is load-bearing, not tidiness.** Meta rejects a body parameter
  containing a newline, a tab or four consecutive spaces, and
  `prep_instructions` is a `TextField` a centre types by hand — multi-line is
  the normal case. Without the flatten, the first real prep message would have
  failed in production.
- **Prep sends at booking time, not with the ~2h reminder**, because "fast for 8
  hours" is useless two hours out. The cost is that a booking made three weeks
  ahead gets its prep three weeks ahead; a day-before pass is the fix and needs
  a second cron window, not a second template.
- **`centre_payout` takes THREE params, not the doctor template's four.** A
  centre is its own business; there is no hospital to name. Sending four to a
  three-variable body fails at send time, in production — ROADMAP 4b's lesson.
- 387 backend tests (2 skipped) · 30 frontend · `makemigrations --check` clean.
  The two existing pairing tests needed the new sender patched; without it they
  ran the real one against a `Mock` booking.

## 2026-08-28 (into 08-29) — Documents from any provider, a booking notice per provider, and centre pages that finally match the doctor page

**Web/backend `3435cc9`, app `2e9e716` (v1.4.0). Both repos pushed, so the
website and API are live. The app is NOT built** — Play is on 1.3.0, so nothing
in this section has reached a phone.

| # | Change | Web/backend | App | Status |
|---|---|---|---|---|
| 1 | CSP + `X-Frame-Options` / `X-Content-Type-Options` / `Referrer-Policy` / `Permissions-Policy` / HSTS on the website | `2370216` | — | ✅ live |
| 2 | Any provider can share a report, prescription or discharge summary; patients get `/my-documents` | `0a816a3` | `7fdcda7` | ✅ web live · app unbuilt |
| 3 | Per-doctor / per-service booking notice, set as a timer | `6af1c13` | `2baee68` | ✅ web live · app unbuilt |
| 4 | Centre pages get the doctor page's About panel — extracted into `ProviderAboutPanel`, not copied | `2593670` | `21aec33` | ✅ web live · app unbuilt |
| 5 | Walk-in services, hospital banner, per-service photos on centre pages | `3435cc9` | `54779c5` | ✅ web live · app unbuilt |
| 6 | "Dr." consistent across both products — and correct for scans | `acb7f4a` | `34c5c52`, `dbc3e2a` | ✅ web live · app unbuilt |

**Worth keeping:**

- **`providerLabel()` now exists in both repos** — web `src/services/providerLabel.js`,
  app `utils/booking.ts` — with the test file copied case for case. Nothing but
  that duplicated test holds the two in sync; change one, change the other.
- **Tracing the "Dr." bug found a live one.** The token page was handed
  `doctorName`, which is undefined for a scan, so **scan bookings showed a blank
  provider name on the confirmation screen**, and the Razorpay sheet offered
  "Consultation with …" for a blood test. `doctorName` is *transported* to
  `/api/payment/verify/`, so the display string had to become a separate
  variable rather than being labelled at source.
- **`booking_cutoff_hours` is nullable on purpose.** `NULL` = never chose, use
  the 2h platform default; `0` = chose zero, bookable until the slot starts. An
  integer default cannot tell those apart, and `hours or DEFAULT` silently turns
  a deliberate 0 back into 2 — there is a test pinning exactly that. Bounds live
  on the serializer (168h cap) so a typo comes back as a 400 the dashboard can
  render, not a doctor who is quietly unbookable forever. Both front ends
  already grey out slots from the server's `too_soon` flag, so no patient-side
  change was needed.
- **`ScanReport.original_name` is the load-bearing bit of the documents slice.**
  Cloudinary strips the extension from the public_id, so a saved file arrived as
  `lab-slip_ubmrst`, which a phone cannot open. Uploads are held to an extension
  **allow-list** (not a block-list) and 15 MB: the file is served from our domain
  and opened in a WebView, where `.html` and `.svg` execute.
- **Migrations, all additive:** `doctors.0014_doctor_booking_cutoff_hours`,
  `scans.0003_scanreport_original_name`, `scans.0004_scan_booking_cutoff_hours`.
- **No backend change was needed for the photo uploads** — `ScanViewSet` sets no
  `parser_classes` and there is no `DEFAULT_PARSER_CLASSES` override, so DRF
  already accepted multipart. Checked with a direct PATCH before any UI existed.

**Verified 2026-08-29:** 371 backend tests `OK (skipped=2)`, 30 frontend,
`makemigrations --check` clean. CLAUDE.md still quotes the old 304 / 25.

**Action items**

- [ ] **Build the app.** 1.3.1, 1.3.2 and 1.4.0 all exist in the repo and none
      has been built or submitted. ROADMAP 5b, now the oldest open item.
- [ ] Refresh the test baselines in `CLAUDE.md` (304/25 → 371/30) and in the
      `/ship` checklist (still says 99).
- [ ] Delete the fully-merged local branches listed at the top of this file.

---

## 2026-08-26 — Blood centres, providers that sell more than one thing, and a mobile menu nobody could reach

**Web/backend `e407267`, app `7fb2435` (v1.3.2).** Web live; the app half of
both features is merged and unbuilt.

| # | Change | Web/backend | App | Status |
|---|---|---|---|---|
| 1 | `BLOOD_CENTER` as a second diagnostic-centre kind — no new model, no new endpoint, no new booking path | `8937aa5` | — | ✅ live |
| 2 | Mobile nav: the hamburger sat off-screen under 480px, so the drawer was unreachable on every page; Hospital Login opened to logged-out visitors | `a3495ab` | — | ✅ live |
| 3 | Three copy sites still said "scan" at a blood centre | `0a5db90` | — | ✅ live |
| 4 | One account can sell more than one thing — `svc_consultations` / `svc_scans` / `svc_blood`, each OFF / PENDING / ACTIVE | `e407267` | `e5c98af` | ✅ web live · app unbuilt |
| 5 | The Call/Map row truncated a landline | — | `1f422fd` | ✅ merged, unbuilt |

**Worth keeping:**

- **A blood centre is a pathology lab, and a `Scan` row already models a named
  service with a price, a slot, a duration and prep instructions.** So this is a
  third `Hospital.kind` reusing the entire pipeline — token, queue, QR check-in,
  report upload, refunds, payouts. It is not a `SCAN_CENTER` because of
  discovery in both directions: a patient wanting a CBC does not tap "Scan
  Centres", and a lab registering does not pick "Scanning Centre".
- **`kind` answers *who you are*; `svc_*` answers *what you sell*.** Production
  was already working around the one-value limit in the worst way — by putting
  services in the business name ("Sri venakteshwara clinic and bharathi lab",
  "Aditya scans"). No duplicate registrations exist yet, so this landed before
  anyone paid that cost. The back-fill deliberately guesses **nothing** from a
  name.
- **PENDING is not offering.** A capability ticked at registration goes live with
  the account (the admin already reviews that); one added later stays PENDING and
  lists the provider nowhere until approved, or the gate is decorative.
- **The build-36 contract was re-tested on both commits.** No `?kind=` still
  resolves to consultations, byte for byte; a hybrid now appears there too, which
  is correct — it has doctors build 36 can book — while its scans stay invisible,
  also correct, because build 36 cannot book a `Scan`.
- **Two discovery bugs found by clicking a seeded centre, not by reading the
  diff:** the modality filter offered MRI and X-Ray on the blood tab (options
  that could only ever return nothing), and a modality picked on the scan tab
  survived the switch and emptied the blood tab. The three copy bugs in `0a5db90`
  were the same shape — all on screens an earlier pass had already touched.
- **Migrations:** `hospitals.0014_alter_hospital_kind`,
  `hospitals.0015_hospital_svc_blood_hospital_svc_consultations_and_more`,
  `hospitals.0016_backfill_service_capabilities`. `Hospital.save()` gives a new
  row the capability its kind implies — insert-only, and only when all three are
  OFF — because every caller predating `svc_*` (admin add form, fixtures,
  management commands, every test) passes only `kind`, and without the backstop
  those rows would sell nothing and appear in no list, silently.

---

## 2026-08-22 — Security review across all three codebases: four real findings, six false positives

**Web/backend `cfc630c` + two docs merges, all local and unpushed.** App
`f0c70e3` (allowBackup) and `da29520` (1.3.1) are pushed but **not built** — the
backup fix reaches nobody until an EAS build ships.

**Ten candidates, four survived verification.** Every finding was re-checked by an
independent pass told to refute it; six died there, and the reasons are worth as
much as the fixes: the payment WebView's `mixedContentMode="always"` is
load-bearing (inline HTML with no `baseUrl` = opaque origin, so Android blocks the
Razorpay CDN without it); `adb backup` is dead on targetSdk ≥ 35 and cloud backup
is E2E-encrypted; scan reports on Cloudinary carry ~31 bits of entropy and the URL
is never disclosed; the OTP-cap gap needs ~450k requests inside a 300s window.
**Filing those four would have cost real work and fixed nothing.**

| # | Finding | Fix | Status |
|---|---|---|---|
| 1 | OTP path injection → account takeover | digits-only guard at the top of `verify_otp` + `quote()` both segments | ✅ `cfc630c` |
| 2 | Cross-tenant write: `hospital`/`center` writable on update | refuse on change, allow unchanged | ✅ `cfc630c` |
| 3 | Registration bound to an unverified mobile (patient **and** hospital) | gate on the `otp_verified` flag the rest of the code already uses | ✅ `cfc630c` |
| 4 | Fast2SMS key public in git history | removed from `src/.env` — **revocation still outstanding** | 🕒 user action |
| + | Blocking a user was a no-op against held tokens | `StatusAwareJWTAuthentication` + blacklist refresh tokens on block | ✅ `cfc630c` |
| + | `AUTH_PASSWORD_VALIDATORS` decorative (ROADMAP 4d) | `check_password_strength` at all five password entry points | ✅ `cfc630c` |

- **The OTP bug was the real one.** `verify_otp` interpolated the submitted value
  straight into the 2Factor URL, and urllib3 normalises `../` client-side — so an
  "OTP" of `../../VERIFY3/<attacker>/<code>` picked which 2Factor endpoint decided
  the auth outcome. One request, victim's JWT pair. The guard went at the top of
  the shared function, not at the two call sites, so login, verify and hospital
  login all inherit it. **The branch was untested by construction:** every OTP test
  runs with `TWOFACTOR_API_KEY=''`, which takes the other path.
- **Two fixes deliberately did NOT take the short route.** Blocking could have set
  `is_active=False` in one line — but `is_active` is the *hospital approval* flag,
  so unblocking would have silently approved a pending hospital. There is a test
  pinning that. And the tenant FK could have been `read_only`, which would have
  broken both dashboards: they re-send the centre id on every scan edit.
- **Password validators, closing ROADMAP 4d.** The item was right — nothing called
  `validate_password`, so the API enforced 6 characters and nothing else and a
  patient's own mobile passed. Wired into signup, reset, admin bootstrap and both
  hospital paths, each *before* any row is written so a rejection cannot leave a
  half-created account. Two test fixtures used `secret123`/`password123` and now
  correctly 400. **`MinimumLengthValidator` is still 6, below Django's default 8 —
  left open on purpose**; that is a product call about receptionist friction.
- **Branch sweep: 6 deleted.** `chore/password-validators` and
  `harden-password-validators` were byte-identical patches (different merge-bases
  made them look divergent) and both superseded. Four `railway/*` deploy-bot
  branches from June were all superseded by main. **`harden-password-validators`
  was flagged "Do NOT delete" in this file** — the note was stale, not wrong when
  written, and it was deleted before that line was read. Recovery SHAs: `5f6f9dc`,
  `d9b0585`.
- **Docs branches merged** (`2015a1c`, `cecf9d9`) — 430 lines that existed nowhere
  else. Main won every ROADMAP conflict (newer), the 19th won the WORKLOG header,
  and `WHATSAPP_TEMPLATES.md` kept main's §11-pending status *plus* the branch's
  "✅ means approved by Meta, not proven" note, which main had lost.

**The lesson is about verification, not about the bugs.** Six of ten findings were
plausible, well-argued and wrong — and the two that would have been most tempting
to fix (WebView mixed content, tokens in AsyncStorage) were the ones where the
codebase already had a reason. A finding that survives someone actively trying to
kill it is worth ten that merely sound right.

**Verified in the dashboards the same day — three "pending" items were already done.**
Memory and this file both listed these as open; none of them were. Railway shows
**both cron services live** (`send_appointment_reminders` Completed, `payouts.cron`
last run succeeded, next in 1 hour), `WHATSAPP_ACCESS_TOKEN` **is set** on the web
service alongside all four other `WHATSAPP_*` vars, and WhatsApp Manager shows **all
ten templates Active** — including `doctor_payout`, `booking_cancelled` and
`booking_no_show`, the three called unsubmitted here since 08-07.

The one real gap is **`scan_report_ready`, which genuinely does not exist** in Meta,
so every scan-report WhatsApp send fails `132001` today. A submission attempt
returned to the template list looking successful and did **not** create the row —
**check the list after submitting, never trust the redirect.** The composer also
auto-closes `{{`, so typing `{{1}}` yields `{{1}}1}}`; §11 now says so.

Found while drafting the Data Safety answers: **there is no account deletion path
anywhere** in the app or backend, which Google requires for any app with account
creation. See `DATA-SAFETY.md` in the app repo.

**The lesson, repeated from this morning.** A status file is a claim, not evidence.
Four items here were stale in the direction of *more work than existed*, and one
real requirement was missing entirely because nothing had ever looked for it.

**Action items**
- [ ] Submit `scan_report_ready` in WhatsApp Manager — type the body by hand and
      confirm the row appears in the list. Body and samples: `WHATSAPP_TEMPLATES.md` §11.
- [ ] Build an account-deletion path (endpoint + profile row + public page) — Play
      policy requirement, currently absent entirely.
- [ ] **Revoke the Fast2SMS key** in the provider dashboard — deleting the file did
      nothing; the blob is public in `origin/main` history forever. Provider is
      unused (OTP is 2Factor), so closing the account is cleanest.
- [ ] Push the five web/backend commits — **auto-deploys backend + website.**
- [ ] EAS build so `allowBackup: false` (1.3.1) actually reaches devices.
- [ ] Decide `MinimumLengthValidator` 6 → 8, or record 6 as intentional.

---

## 2026-08-19 — Scanning centres shipped; three bugs that tests could not catch

**Item 8 complete: all ten slices, both repos, merged and deployed.** A scanning
centre is a `Hospital` row with `kind='SCAN_CENTER'`; the bookable unit is a new
`Scan`. Production is on `3ebf78e8`.

| # | Change | Commit | Status |
|---|---|---|---|
| 1 | `Hospital.kind` + `Scan` model + the old-client exclusion guard | `69fec73` | ✅ live |
| 2 | `Booking` takes a Doctor **or** a Scan, enforced by a CheckConstraint | `991d250` | ✅ live |
| 4 | `/api/scans/` — public read, centre-staff write, slot availability | `c2cae62` | ✅ live |
| 3,5–8 | Scan checkout + registration toggle, listing toggle, centre page, scans tab | `0cd3cef`, `d6276d3` | ✅ live |
| 10 | Scan reports — upload, notify, access-checked download | `de1df7f` | ✅ live |
| 9 | Scanning centres in the app | app `faf86e2` | ✅ merged, **unbuilt** |
| — | Map picker on app hospital register; walk-in stats row; walk-in plan row | app `f488d45`, `66dee70` | ✅ merged, **unbuilt** |
| — | WhatsApp templates §8–10 proven on a handset (closes item 4b) | `a368e3c` | ✅ live |

**Three bugs found by looking, not by testing:**
- **`build_queue_map` grouped by `doctor_id`** — every scan booking would have
  shared the key `(None, date)`, queueing patients at unrelated centres into one
  another's positions. Fixed by `Booking.provider_filter`, with a test that
  demonstrates the naive version failing.
- **Centre dashboard showed a "Doctors" tab** — `kind` was absent from the
  **login response**, so every backend test passed while the screen was wrong.
  Caught in a browser; pinned by `LoginPayloadTests`.
- **The test suite was uploading to real Cloudinary** — the production media
  store. Any test saving a `FileField`/`ImageField` made a live outbound upload.
  `settings.py` now forces `FileSystemStorage` into a temp `MEDIA_ROOT` under
  `manage.py test`. One module: 8.4s → 0.09s. CLAUDE.md trap 4b.

**Verified against production**, not assumed: default `/api/hospitals/` = 13
rows, all `HOSPITAL`, **zero leak**; `?kind=scan_center` (typo) **fails closed**;
`/api/doctors/` unaffected at 15; `/api/scans/` **200**.

**Tests:** 304 backend (up from 250), 25 frontend, 277 app. `makemigrations
--check` clean. `test -v 2` shows zero `graph.facebook.com` lines.

**Deliberately not done:** `FULL` collection is refused with a 409 until the CA
confirms GST on diagnostic prices — the refusal is the exact boundary of the
open question, and no scan can be sold with its price online meanwhile.
`scan_report_ready` is not submitted to Meta (item 9); push fires regardless.

**Process lesson, cost three rounds:** `main` did not move across three "I
merged" reports. Cause (1) — the merge order given used **stacked** compare
links, so PR #42 merged into `feat/scan-bookings` instead of `main`. Cause (2) —
the remaining PRs had never been opened; a `compare/...` link opens the *form*,
it creates nothing. Then GitHub's **two-step merge**: "Merge pull request" only
expands a box, and **"Confirm merge"** is the real one. Always give
`compare/main...branch`, and check for the purple **Merged** badge.

**Also learned:** the Meta WhatsApp Manager create-template form **silently
fails under browser automation** — valid state, enabled Submit, nothing created,
nothing in the Activity log. Reading Meta state works; writing does not. Submit
templates by hand.

---

## 2026-08-19 (session 4) — Scan stack shipped and verified live; the app is merged but unbuilt

**No code changed.** This session ran the pre-merge gate, then verified the
merged result against production rather than assuming the deploy worked.

| What | Result |
|---|---|
| `/ship` on `feat/scan-endpoints` | ✅ SHIP — 267 tests (250 on main + exactly the 17 new ones), no migrations, additive API only |
| Merged (by Vishnu) | web/backend **#44, #45, #46** · app **#15** |
| Deploy verified | `/health/` → `3ebf78e8`, **matching** `origin/main` — SHA match, not inference |
| `/api/scans/` | **200**, live for the first time |
| `/api/bookings/<id>/reports/` | **401**, not 404 — slice 10's routes are deployed and `0002_scanreport` applied |
| Old-client isolation | default `/api/hospitals/` leaks **0** `SCAN_CENTER` rows |
| Website (Vercel) | live bundle `main.7f0e04ab.js` carries the centre toggle, `scan-center` route, `slot-availability` and `prep_instructions` |
| Full suite on merged `main` | **304 backend / 25 frontend**, `makemigrations --check` clean, **0** `graph.facebook.com` lines under `-v 2` |

**The result that matters: the feature is live and empty.** `/api/scans/` returns
`count: 0` and `?kind=SCAN_CENTER` returns `[]`. Every code path is deployed and
nothing is bookable, because the remaining chain is human — a centre registers
at `/Husercreate`, an admin approves it, the centre adds scans. **No scan path
has ever run against production data**, only against a seeded local centre.

**Three gaps found, none of them in the feature:**

- **Slice 10 has no app half.** The website got report download in
  `MyBookings.js`; the app at `a20ad2e` has no `reports/` call at all. A patient
  who books on the app is *told* their report is ready with nowhere to open it.
- **`/ship`'s own secret scan is blocked by the production guard**, which
  matches the live-key prefix in the command text rather than actual usage. It
  fired twice today, the second time while writing the ROADMAP bullet about it.
  A `/ship` verdict of "no secrets" is therefore one check short — the gate
  degrades silently instead of failing loudly.
- **Stale test baselines.** `CLAUDE.md` said 158 backend tests, the `/ship`
  checklist says 99; the truth is 304 / 25. Both `CLAUDE.md` numbers corrected
  today; the skill still says 99.

**Note for whoever reads this next:** `ROADMAP.md` carried uncommitted edits
written by a parallel session (they correctly recorded app PR #15). They were
kept and built on, not overwritten.

---

## 2026-08-17 (session 2) — Token rotated, WhatsApp proven, production is clean

**No code changed.** This session closed the three operational items left over
from session 1. `main` = `1dd33e8a` (backend, deployed & verified) · `9b582c9`
(app). No PRs open except the old `railway-app` bot one (#3).

| Item | Result |
|---|---|
| **WhatsApp token rotated** (item 4a 🔴) | ✅ New System-User token generated in Meta, `WHATSAPP_ACCESS_TOKEN` updated on Railway, service redeployed clean |
| **Patient WhatsApp verified** (5b step 1) | ✅ `whatsapp_opt_in` ticked for user 4 via the new admin field, booking put through, **message arrived** |
| **`APP_LATEST_VERSION` blanked** (5b step 0) | ✅ `/api/app-version/` back to `""` — no install is being nagged |
| **Update prompt verified on device** | ✅ Nag appeared at `1.2.1`; "Not now" survived a background/reopen, proving the 6h cooldown and the new resume re-check |

**One booking proved three things at once.** Rotating a token is unverifiable
until something sends — a bad paste and a good one look identical, and
`send_template` returns rather than raising. Putting a real booking through the
app exercised the new token, the patient-side `booking_confirmation` (whose
opt-in gate had never let a single send through), and the hospital alert in one
action. That is the cheapest possible proof and it should be the standard check
after any WhatsApp credential change.

**Health after the variable change:** `/health/` → `1dd33e8a`, `cache.ok` true,
`/api/doctors/` serving 15. A variable-only deploy restarts the service without
changing the commit, so `/health/` cannot tell you *whether* it redeployed —
only that it came back up. `/api/app-version/` is the check for whether the
variable actually took.

**Still not done, and now the only thing between here and the store:** the
hospital location picker and a walk-in doctor. Both need a device, both are on
the APK already installed (`D7tIwO2…`, commit `67999e5`).

**Cleanup owed:** `preview/integration-2` and `preview/integration-2026-08-17`
are throwaway branches used to build preview APKs while PRs were open.
Everything they carried is merged. Delete them before someone cuts a release
build from one.

---

## 2026-08-18 (session 2) — Two stale ROADMAPs reconciled, and a branch list that had been lying

**Merged:** **#38** (docs reconcile + checkout load leg), **#39** (templates
8–10 approved). **Pushed, no PR yet:** `chore/password-validators`,
`chore/eslint-dead-dep`.

- **The ROADMAP had forked.** Yesterday's wrap was written on a tree predating
  PR #36, so it re-opened item 4a (token rotation) and 5b step 0
  (`APP_LATEST_VERSION`) — both already closed on 08-17. Rebuilt the 08-18
  content on top of #36 instead of merging two diverging ROADMAPs. **The rule
  that would have prevented it is already written in item 1: fetch before
  branching.** It was not followed, and it cost the first hour of this session.
- **`--checkout` leg on `stress_test.sh`** — `/create-order/` is the only
  endpoint holding a thread on an outbound call, so it is the only one whose
  number speaks to threads 4→8. Mints its own JWT and doctor id locally, writes
  no rows, and fails closed unless the key is the test pair.
- **A live-mode Razorpay key is in local `backend/.env`** — found because the
  leg refused to run. Nothing charged; the allowlist held. **ROADMAP 4c**, and
  it still blocks the only measurement left. The key was classified, never
  printed into the session.
- **`AUTH_PASSWORD_VALIDATORS` is decorative** — no `validate_password` call
  exists in the backend, so every real password path bypasses it. The merged
  validators harden the admin surface only. **ROADMAP 4d** records the gap and
  why wiring it up is a behaviour change on a live endpoint, not a chore.
- **eslint re-enabled in the web build.** The original branch was 76 commits
  behind and conflicted in `package-lock.json`; its other half was already on
  main. Re-applied the one remaining line rather than resolving a 1,700-line
  lock conflict. `CI=true npm run build` — the condition Vercel builds under —
  compiles with zero warnings.
- **Branch sweep: 22 remote branches → 11.** 14 were dead. One of them,
  `perf/dashboard-visible-polling`, had been listed in ROADMAP item 1 as
  unmerged work for four days and was empty the whole time.

**Two process lessons, both about the gap between pushed and done.** A pushed
branch with no PR is invisible — it happened to three commits this morning and
to two more this afternoon. And a branch existing is not work existing: check
`git rev-list --count origin/main..<branch>` before believing a table.

---

## 2026-08-18 — Capacity priced out: threads doubled, and the real ceiling found

**Merged:** web/backend **#37** (gunicorn `--threads 4 → 8`).

- **`--threads 4 → 8`** in `backend/Procfile` + `backend/railway.json` (kept in
  sync — two deploy paths, they must match). Checkout holds a thread waiting on
  Razorpay (order create/fetch + payment fetch): pure I/O wait, GIL released, so
  threads ~double simultaneous in-flight payments (~12 → ~24) at negligible RAM.
  DB safe: 3×8 = 24 Postgres connections/replica, under the ~100 default.
- **`backend/stress_test.sh`** — load harness on ApacheBench (already on macOS,
  no new dependency). Read paths, plus an opt-in **`--checkout` leg** hitting
  `/create-order/` — the only endpoint that holds a thread on an outbound call,
  and so the only one whose number says anything about the thread count. It
  mints its own JWT and doctor id from the local DB (nothing to paste), writes
  no local rows, and fails closed unless the Razorpay key is the test pair.
- **A live-mode Razorpay key was found in local `backend/.env`** — by the leg
  refusing to run. Nothing was charged; the allowlist held. Logged as ROADMAP
  item **4c**, and it blocks the load test until the test pair is swapped in.
  The key was classified (prefix/length), never printed into the session.
- **The capacity question is answered, and the answer is "not the problem".**
  Daily bookings are bounded by `max_per_slot` × slots × doctors — a few hundred
  a day at 11 doctors — roughly 1,000× below what the server serves. Workers,
  replicas, PgBouncer, async workers and a move to AWS were all considered and
  **rejected**: none of them raise a ceiling set by how many appointment slots
  exist. Recorded in ROADMAP item 7 so it does not get re-litigated.

**No tests added for the threads change** — it is a config value with nothing to
assert. The harness's three refusals were driven by hand instead (non-localhost,
no-server, non-test-key) and all three fire. **The checkout happy path is
unproven** and stays that way until item 4c is fixed — so the threads 4→8 number
is still a reasoned guess, not a measurement.

---

## 2026-08-17 — The app finally left the test runner: five real bugs, found on a device

**Merged:** web/backend **#30 #31 #32 #33 #34** · app **#10 #11 #12**. Both mains
green and deployed. `main` = `8f4b6d8f` (backend, **deploy verified**) ·
`9b582c9` (app, **not built for production**).

**The day's shape:** everything before today was verified by test suites. Today
a preview APK went on a real handset, and it found **five bugs that no test
would ever have caught** — four of them the same root cause.

### 🔴 LEFTOVER THAT MUST BE CLEARED

**`APP_LATEST_VERSION` is set to `1.2.1` on Railway right now.** It was set to
prove the update prompt works, and proving it worked. While it stays set, every
install on 1.1.3 is nagged toward a version that **is not in the Play Store** —
a prompt they cannot satisfy. **Blank it.**

```bash
curl -s https://tokenwalla-production.up.railway.app/api/app-version/
```

### The root cause that produced five bugs

**Every hidden screen in the patient layout is a `Tabs.Screen` (`href: null`),
not a stack screen.** A tab navigator keeps ONE instance alive for the whole
session, so `useEffect(..., [])` runs **once per app session, not per visit**,
and any state not keyed to the current entity survives into the next one.

| Screen | Symptom | PR |
|---|---|---|
| `doctor/[id]` | Second doctor showed the first one's photo/name/fee for ~0.1s | #10 |
| `booking-token` | A patient's **second booking in one session** got no confirmation notification and no ~2.1h reminder | #10 |
| `booking-token`, `my-qr` | Download button stuck spinning after a pending share | #10 |
| `edit-profile` | Carried `otpVerified` across visits → client let an unverified mobile change through (server correctly rejected it) | #10 |
| **`HomeScreen`** | **A patient who logs out and back in received NO push at all** | #11 |

The `HomeScreen` one is the serious one and it was missed in the first sweep
**because it lives in `components/`, not `app/(patient)/`**. The audit boundary
is "is it rendered by a `Tabs.Screen`", not "which directory is it in".

### How the push bug hid — worth remembering

Reported as *"booking notified, cancel didn't"*. That reads like a cancel bug.
It wasn't: `booking-token.tsx` fires its **own local** notification, which
masked the fact that the server push never arrived. Cancel has no local
equivalent, so only cancel looked broken. **One bug, two symptoms, and the
louder symptom pointed at the wrong half.**

Proven from the Railway log, which is the only place it was visible:

```
device registered for user 21     ← old account
logout → login as ...0601         ← now user 4
(no "device registered for user 4")
Booking 21 created for user 4
[push] no registered devices for: ✅ Booking confirmed
```

### The WhatsApp report that was three separate things

*"No WhatsApp, and no rows in whatsapplog either."*

1. **Patient sends never ran.** `whatsapp_opt_in` was False for user 4 — set via
   the website's own opt-out toggle (`MyBookings.js`). The senders `return`
   **before** writing their `WhatsAppLog` row, so an opt-out leaves **no trail
   at all**. And the flag was in no admin fieldset, column or filter, so staff
   could neither see it nor undo it. Fixed in #34.
2. **The token was never the problem** — `hospital_new_booking` sent fine, with
   a `wamid`. That single log line ruled out the whole "rotate broke it" theory.
3. **`(#132001) Template name does not exist`** was `hospital_cancellation` —
   template #10, still in review at Meta. Known, inert, not a bug.

### Deploy verification, closed for good (#33)

`/health/` now reports the commit Railway built (`RAILWAY_GIT_COMMIT_SHA`).
The two previous deploys could only be confirmed because they happened to add
an endpoint to probe; the one before this added none, and "the service is up"
had to stand in for "the new code is live". Those are different claims.

```bash
curl -s .../health/ && git rev-parse --short=8 origin/main   # must match
```

It proved itself the same day: `8f4b6d8f` on both sides.

### The update gate had a hole (#12)

`checkForUpdate()` ran only on a **cold launch** — the root `useEffect` fires
once per app *process*, and on Android a process survives for days. So someone
tapping the "please update" push usually saw **nothing**: the app was resumed,
never relaunched. That silently broke the push → gate chain the push was
designed around.

Now re-checked on `AppState` → `active`, rate-limited: a **block** always
prompts (non-dismissible anyway, and such a build must not become usable by
backgrounding it), a **nag** at most once per 6h. Decision extracted as a pure
`shouldPrompt()` with 6 tests and an injected clock.

**Verified on the device**: prompt appears, "Not now" sticks across a
background/reopen. First time this feature has ever been observed working.

### Also landed

- **`manage.py send_update_push`** (#30) — the nudge half of the update story.
  Payload carries **no `screen` key** on purpose: installed builds route taps
  with a handler baked into the build, so an unknown route needs an app release
  — exactly what an out-of-date install cannot do. Absent the key, the tap just
  opens the app and the gate does the work. Does not send without `--send`.
- **Doctor page: ~30 emoji → Ionicons** (#12). Open/Closed now uses the same
  status dot as the Available pill; Instagram/Facebook use the real brand SVGs
  already in that file for the share sheet. Share *message* keeps its emoji —
  that goes to WhatsApp, where emoji are the right register.
- **Dashboard visible-polling** (#32) and the **session-2 wrap** (#31).

### Process lessons this day earned

1. **Pushing a branch is not opening a PR.** Three branches sat with
   `pull/new/…` links mistaken for PRs; nothing could be merged because nothing
   existed. Verify with the API, not the push output.
2. **A merge is two clicks** — *Merge pull request* then **Confirm merge**. The
   badge must turn purple. `pushed_at` on the repo not moving is proof no merge
   reached GitHub.
3. **Driving Chrome can open PRs; it cannot merge them** — the classifier blocks
   the merge intent. Both automated paths are closed, so merging is Vishnu's,
   always.
4. **Build a preview before a production build.** Preview reuses the version
   code; production auto-increments **permanently**. Three preview builds today
   found five bugs and burned no store version. versionCode 37 is still free.

### Tests

backend **227** (2 skipped) · web **25** · app **139** · zero
`graph.facebook.com` / `exp.host` leaks under `-v 2` · migrations clean ·
`check --deploy` clean under `DEBUG=False`.

---

## 2026-08-16 (session 2) — Readiness audit, the update push, and four stale-state bugs in the app

**Branches:** `feat/app-update-push` (backend) · `fix/doctor-detail-stale-flash`
(app, 3 commits) · this wrap. **All pushed, none merged — `gh` is still not
authenticated, so every PR has to be opened by hand.**

### Readiness audit — the backend half is ready, the app half is undelivered

| Check | Result |
|---|---|
| Backend suite | **225 passed, 2 skipped** (the Postgres-only concurrency pair) |
| `-v 2` outbound leaks | **0** `graph.facebook.com`, **0** `exp.host` — no thread escaped |
| Web tests | 20/20 |
| App tests | 133/133, `tsc` clean |
| `makemigrations --check` | clean |
| Live API | 200; `cache: {backend: redis, ok: true}` |
| Live headers | HSTS+preload, `nosniff`, `X-Frame-Options: DENY`, COOP, referrer-policy |
| Notification wiring | all 10 events fire push **and** WhatsApp, verified call site by call site |

### The update push (backend)

`push_app_update()` + `manage.py send_update_push <version> [--send]`. The
force-update gate already existed end to end and works; what was missing was any
way to reach someone who is not opening the app.

Two decisions worth keeping:

- **The payload carries no `screen` key.** Installed builds route a tap on
  `data.screen` with a handler that ships *with the build*, so an unknown value
  would need an app release to be understood — exactly what an out-of-date
  install cannot do. Absent the key both branches fall through, the tap just
  opens the app, and the launch gate does the blocking. Locked by a test.
- **A broadcast cannot be recalled**, so it does not send without `--send`.

Sent one role at a time so `audience` matches the recipient; otherwise a hospital
staffer finds the notice in their patient tab.

### Four stale-state bugs in the app — all one root cause

**Every hidden screen in the patient layout is a `Tabs.Screen` (`href: null`),
not a stack screen.** A tab navigator keeps ONE instance alive for the whole
session, so any state not keyed to the current entity survives into the next
visit. This is the single most useful thing learned today and it will bite again
the next time a hidden screen is added.

| Screen | Bug | Fix |
|---|---|---|
| `doctor/[id]` | **Reported by Vishnu.** Picking a second doctor showed the first one's photo, name and fee for ~0.1s. `loading` was still false and `doctor` still held the previous one | Reset the four pieces of per-doctor state up front + cancel in-flight requests on `id` change |
| `booking-token` | `notifiedRef` was a boolean set once and never cleared, so a patient's **SECOND booking in one session** got neither `notifyBookingConfirmed` nor the ~2.1h `scheduleAppointmentReminder` | Keyed the ref to the token |
| `booking-token` / `my-qr` | A share left pending kept the Download button spinning and disabled on the next visit | Reset `downloading` per token / on focus |
| `edit-profile` | Loaded the user in a `[]` effect — once per app **session**. Carried `otpVerified` over, so the client gate passed for a number never verified | `useFocusEffect` + reset the OTP fields |

**The `edit-profile` one is NOT a security hole, and the reason matters:**
`MeView.patch` checks a per-number `otp_verified:<mobile>` cache flag and
consumes it, so the server was rejecting these correctly. The client was just
letting the request leave, producing a confusing 400 on a screen that showed the
number as verified. Server-side verification earned its keep again.

**Audited and deliberately unchanged:** `about`/`terms`/`privacy`/`refund` (no
state), `contact` (form state feeds a `mailto:`; persisting it is right, the mail
app may never send), `notifications` (live store via `useNotificationCenter`),
`payment` (**already** reset its fee breakdown per doctor — the pattern the
others were missing). `app/(hospital)/_layout.tsx` is a `Stack`, so the whole
defect class does not apply there.

### What this session could not do, and why

Everything left on the list is behind a credential or is a public release:
rotating the WhatsApp token (Meta login), the store release (Google account),
the Railway env vars (a deploy), and opening the PRs (`gh` unauthenticated).
See ROADMAP item 5a for the ordered runbook.

**One correction to an earlier plan:** setting `APP_LATEST_VERSION` was requested
this session and **deliberately not done**. Play is on **1.1.3**; 1.2.0 has only
ever been a *preview* build. `1.2.0` would nag every install toward something
that is not downloadable, and `1.1.3` is a no-op. The gate is not the blocker —
the missing store release is.

---

## 2026-08-16 — Railway deploy unstuck

Four sessions on the top line, closed. Bill paid; the deploy still had to be
triggered by a push to main.

| Change | Repo | PR | Status |
|---|---|---|---|
| Verified Railway resumed deploying the 4-day backlog | backend | #25 (trigger) | ✅ live |
| Item 0 (unpaid bill) + item 2b (`[TEST]`/Heyi API hole) closed | — | — | ✅ |
| WhatsApp token confirmed live on Railway (item 4) | backend | — | ✅ delivered to handset |
| All **7** WhatsApp templates verified delivering | backend | — | ✅ approval + param counts confirmed |
| `WHATSAPP_TEMPLATES.md` "← submit this" markers corrected | backend | — | ✅ doc was stale |
| Push paired with WhatsApp on 2 patient gaps + 3 push-only events | backend | **#27 merged** | ✅ 218 tests, 5 green runs |
| Templates 8–10 submitted to Meta (browser) | — | — | ⏳ **In review**, Utility |
| Live WhatsApp token pasted into chat | — | — | 🔴 **needs rotating** — item 4a |

- **Paying the bill did not redeploy.** Main hadn't changed, so Railway's GitHub
  integration had no new event. Merging PR #25 (session-3 wrap, docs-only) was
  the push-to-main that triggered it.
- **Proven live by re-probing:** `/api/app-version/` → 200, `/health/` →
  `cache.backend=redis, ok=true`, `/api/hospitals/` has `landline`,
  `/api/doctors/` → 0 `[TEST]`, Heyi absent. Migrations applied cleanly.
- **Not verifiable from a session:** the Railway build/migration logs (dashboard
  only). API behaviour covers it.
- **WhatsApp token proven (item 4).** `send_test_whatsapp … --template
  booking_confirmation` in the Railway container → real Meta `wamid` **and the
  message arrived**. A `message_id` alone is not proof (`send_template` never
  raises); delivery is. Path traps: `/app` **is** the backend root, and a local
  run uses the local `.env` token, not Railway's.
- **All seven templates then verified**, not just the one: `booking_confirmation`,
  `doctor_unavailable`, `hospital_new_booking`, `appointment_reminder`,
  `doctor_payout`, `booking_cancelled`, `booking_no_show` — each sent, each
  received. Confirms approval *and* param counts (4–7, differing per template).
- **Two stale docs corrected.** `WHATSAPP_TEMPLATES.md` marked four templates
  "← submit this" and ROADMAP said "all 4 templates approved" (2026-07-27) —
  written before cancel/no-show/payout shipped on 2026-08-06/07. Following
  either would have meant submitting duplicates.
- **No new template needed for registration** (the question asked). A template
  only fires if a `send_*` function names it, and registration/OTP runs on
  **2Factor SMS**, not WhatsApp. Payouts already have `doctor_payout`.
- **Both channels paired** (PR #27). Push already had 9 senders and 5 of 7 events
  were paired; the real gaps were **booking confirmed** (patient got WhatsApp
  while the only push went to the *hospital*) and the **reminder** cron. Then the
  three push-only events got WhatsApp halves. 218 tests, 5 green runs, migration
  0009 is choices-only. **CLAUDE.md trap 1 updated**: the call and QR-scan
  endpoints now spawn a `_whatsapp_async` thread that does a **DB write**, and no
  test covers those paths yet.
- **Templates 8–10 submitted via the browser, not the API** — and the API route
  would have failed twice over. The WABA id supplied was wrong (real one:
  **`973395062366160`**), *and* Meta rejects at submission time: a body may not
  start or end with a variable, and **a trailing full stop does not count as
  text**. Two bodies reworded; param order untouched, so no code change.
- **A live WhatsApp token was pasted into the chat** while debugging a `curl`
  whose real bug was a `$` prefix expanding it to empty. It was never used from
  there, but it **must be rotated** — see ROADMAP item 4a. The lesson: run the
  command where the credential already lives rather than moving the credential.

---

## 2026-08-14 (session 3) — The app leaves the test runner

First session where the app was proven on real hardware rather than in CI.

| Change | Repo | PR | Status |
|---|---|---|---|
| Sentry DSN — crash reporting switched on | app | #9 | ✅ merged, **not built** |
| Preview build 1.2.0 (36) installed on a device | app | — | ✅ **push confirmed working** |
| Full release-gate audit | app | — | ✅ verdict recorded in ROADMAP item 5 |
| Branch sweep: 34 remote + 37 local deleted | both | — | ✅ |
| Production build | app | — | ⛔ **deliberately not run** |

### 1. Push works — and that one result closed three unknowns
A test push reached the device. That simultaneously proves the `.easignore`
mirror delivered `google-services.json` to the EAS builder (the exact failure
`DONE-push-setup.md` step 6 warns about), that the FCM credentials match the
shipped config, and that the `appointments` channel and the build-time
notification icon are correct.

**Getting the token was the hard part**, and it is worth writing down: the app
logs the Expo token only under `__DEV__`, so a preview build never shows it.
The route that worked — log in (registration fires from `HomeScreen`, only
after login), then read `expo_token` from Django admin at
`/admin/notifications/devicetoken/`.

### 2. The compatibility check nobody had run
App 1.2.0 was written against `main`; production runs `2c4ec25`, four days
stale. Diffed the real contract instead of assuming:

- **one route added** since the deployed commit (`/api/app-version/`), and the
  update gate `catch { return }`s a 404
- **`payments/views.py`, `fees.py`, `razorpay_utils.py` are byte-identical** —
  the money path has not drifted at all
- new fields the app reads (`landline`, `announcement_active`) are optional with
  fallbacks

**The app is compatible with the backend actually running.** That was the
biggest unknown in the release and it came back clean.

### 3. Sentry, and why not Crashlytics
The Sentry wiring had existed since 2026-08-08 and was inert — `initSentry()`
returns early on an empty DSN, so every crash in every build went unreported.
One line fixed it. Crashlytics was the obvious question given push already uses
Google, and the answer is that **the app has no Firebase SDK at all** — push
runs through Expo's service using `google-services.json` purely for
credentials. Crashlytics would have meant a first native-module integration, a
config plugin, a rebuild and deleting 69 lines of working code, to land in the
same place.

### 4. The branch labelled "long dead" that was not
Swept 34 remote and 37 local merged branches. Kept `develop` (it deploys to
staging and appeared in the merged list — deleting it would have been bad), and
kept two this file had called long dead: **`harden-password-validators` holds an
unmerged commit enabling Django's password validators** — the open "6-char
password floor" item — and `website-cleanup-eslint-deadDep` still carries an
un-landed eslint re-enable. Reading them beat trusting the label.

### 5. Why the production build did not run
Two things should land first: **app PR #5** (without it the app and website rank
doctors differently), and the **remaining device checks** — the location picker,
a walk-in doctor's missing Book button, Android back, and a real ₹25.37 booking.
Push was the only one completed. A production build auto-increments to
versionCode 37 permanently, and if the picker is broken it costs build 38 plus
another manual Play upload.

### 6. Railway: day four
`/api/app-version/` still 404. The bill is being settled; **verify the deploy
rather than assume it** — this item has survived three sessions of being assumed
fixed.

---

## 2026-08-14 (session 2) — The backlog cleared, and a wrong risk line corrected

Nine PRs merged across both repos. The three-day merge backlog that dominated
this plan is gone, and app `main` finally carries a shippable 1.2.0.

| Change | Repo | PR | Status |
|---|---|---|---|
| Popularity ranking (backend + web) | web/backend | #20 | ✅ merged, **live on Vercel** |
| Wrap docs for 08-13 s3 + 08-14 | docs | #21 | ✅ merged |
| Item 0 exposure claim corrected | docs | #23 | ✅ merged |
| Release branch (1.2.0, checkout fix, ₹15→₹20) | app | #6 | ✅ merged, **not built** |
| Map load timeout | app | #7 | ✅ merged, **not built** |
| Detail screen hides test-hospital doctors | app | #8 | ✅ merged, **not built** |
| Popularity ranking (app half) | app | #5 | 🕒 open |

### 1. The ranking is live, and verified in a browser
`www.tokenwalla.com` serves the new bundle. Checked the rendered page rather
than the merge log: 13 available doctors sort above the unavailable one, and
scores descend cleanly (69, 67, 60, 53, 52, 49, 46, 45, 43, 37, 30, 30, 20).
Popularity contributes 0 to everyone, exactly as predicted — the backend half
is merged but undeployed, and both clients fall back to `|| 0`. No console
errors.

### 2. A risk line this file had carried for three sessions was wrong
Item 0 said "a patient can still be charged ₹388.37 for an appointment that
does not exist." It collapsed two claims — *the server fix isn't deployed*
(true) and *patients are exposed* (false).

| Surface | List | Detail | Live? |
|---|---|---|---|
| Web | ✅ `filterTestDoctors` | ✅ `DoctorsDetails.js:109` | yes |
| App 1.1.3 | ✅ `isTestHospital` | ❌ none | yes, in build 36 |

Verified, not reasoned: the live site renders **14 doctors with Heyi absent
while the API returns 15**, and `git merge-base --is-ancestor <filter> eddf5dd`
puts the app's filter inside the shipped build. Real exposure is API-direct plus
an app deep link.

**The rule earned:** when a risk line is about money, check the surface a
patient actually touches. A server-side gap is not automatically a
patient-facing one — the client may already be defending.

### 3. The gap that correction found, closed the same session
`doctor/[id].tsx` had no test-hospital guard, so a deep link rendered the full
bookable screen for the one `FULL`-collection row in the system. Fixed with the
helper the sibling list already imports and the same
`safeBack(router, '/(patient)/doctors')` the missing-doctor path uses. 12 lines,
`tsc` clean, 133 tests. **The guard itself has no test** — the app has no
screen-test harness; `isTestHospital` is unit-tested, the wiring is not.

### 4. Railway: day four, unchanged
`/api/app-version/` → 404, `/health/` → old body. Nine merges today; none of the
backend ones are running.

---

## 2026-08-14 — The OTP per-IP ceiling, and the app repo audited

One planned slice (ROADMAP item 2c) and one asked-for audit of the app repo.

| Change | Repo | Commit | Status |
|---|---|---|---|
| `OTP_MAX_SENDS_PER_IP_PER_DAY` 200 → 2000, reasoning recorded | backend | `1cd9734` | ✅ merged (PR #22) |
| Test: per-number cap still binds at 10 with the IP ceiling at 2000 | backend | `1cd9734` | ✅ merged (PR #22) |
| 429 message no longer claims "try again tomorrow" | backend | `1cd9734` | ✅ merged (PR #22) |
| Merged `main` into the branch, resolved the `settings.py` conflict | backend | `6097d0f` | ✅ merged (PR #22) |
| ROADMAP + WORKLOG for today | docs | this | 🕒 on PR #21 |

### 1. 200/day was the CGNAT mistake again, slower
The burst on that branch had just been fixed for carrier-grade NAT; the daily
ceiling beside it never got the same scrutiny. One Indian public IPv4 fronts
hundreds to low thousands of subscribers and a signup costs 1–2 sends, so 200
served only ~100–200 real people per carrier per day.

**The part that was not in the original reasoning:** `RateCounter.bump` rolls
its window from the **first** event, so tripping the cap at 08:00 locks that
carrier out until 08:00 tomorrow — not until midnight. One bad morning costs a
full day of signups.

Priced rather than guessed, at ~₹0.25/SMS: an abusive IP is worth ~₹50/day at
200, ~₹500/day at 2000, ~₹7,200/day with only the 20/min burst. 2000 sits an
order of magnitude under burst-only with ~10× headroom over any plausible real
CGNAT population.

### 2. The test that mattered was not the number
The per-number cap (10/day) is the real SMS spend control. The new test pins
the two apart — IP ceiling at 2000, one number still stops at the eleventh
send — so a future bump cannot quietly promote the IP ceiling into that role.
**196 tests, 6 consecutive green runs, zero `graph.facebook.com` lines.**

### 3. The merge conflict was the predicted one
Item 2b's `ANON_RATE` reached `main` via PR #14 while the branch was open; both
sides add a constant beside `DEFAULT_THROTTLE_RATES`. Kept **both** verbatim —
separate scopes, and `RequestOTPView` sets `throttle_classes =
[OTPRateThrottle]`, which *replaces* the defaults, so the raised anon rate never
reaches the OTP path. Git had merged the dict correctly; only comments collided.

### 4. The app repo has not moved since 2026-08-11
Audited on request. App `main` is still **1.1.3**, same as the Play Store build.
Three branches unmerged and **the two that matter have no PR at all** —
`payments-server-priced-checkout` (13 commits, carries the 1.2.0 bump, the
checkout fix and the ₹15→₹20 correction) and `fix/map-load-timeout`. Only the
least urgent one, `feat/popular-doctors-first`, has a PR (#5).

Verified rather than assumed: all three merge **clean** into `main` in any order
(`git merge-tree`), and `5b11bd7` **is** inside the release branch
(`git merge-base --is-ancestor`). The app's popularity branch is safe to ship
ahead of the backend — it `.catch(() => {})`s the view POST and falls back to
`|| 0`.

**Still costing money quietly:** the installed 1.1.3 app advertises **₹15**
while Razorpay charges **₹25.37**. The correction sits in the unmerged branch.

### 5. Two things found on the way
- **A blocked OTP IP is invisible** — a `logger.warning` and nothing else. If
  2000 ever bites a real carrier, you learn it from a user.
- **The production guard false-positived**, blocking a feature-branch push
  because the same compound command mentioned `origin/main` in a read-only
  `git merge-tree`. Surfaced rather than reworded around; noted in **Next** as
  a one-line narrowing that must be its own commit.

### 6. Railway: day four
`/api/app-version/` → **404**, `/health/` → the old body, `landline` → **0**,
and doctor Heyi is still live on `FULL`. The one-click admin mitigation still
has not been applied. `/api/app-version/` is now the cleanest deploy tripwire
we have, since it did not exist before PR #22.

---

## 2026-08-13 (session 3) — Icons site-wide, and popularity ranking

| Change | Repo | Commit | Status |
|---|---|---|---|
| Dashboard emoji → Bootstrap Icons | web | `2496501` | 🕒 pushed, **no PR** |
| Bootstrap Icons site-wide (23 files) + `theme.css` polish layer | web | `e76a02a` | ✅ merged (PR #18) |
| Emoji in the four locale JSON files | web | `b608d06` | ✅ merged (PR #18) |
| `Doctor.view_count` + `POST /doctors/<id>/view/` + ranking | backend + web | `76e0192` | 🕒 pushed, **no PR** |
| Popularity folded into the app's `rankDoctor` | app | `741d0a9` | 🕒 pushed, **no PR** |

### 1. Popular doctors first
The website did not sort its doctor list at all — database id order, so whoever
registered first led forever. The app already ranked; the website now shares
its weights, plus a popularity term in both:
`available +100 · city +50 · experience +1 · slots +2 · popularity +0..30`.

Popularity is `12·log10(1+views)` capped at 30, deliberately: raw click order
is self-reinforcing, and the cap keeps it under the availability weight. A
120-view doctor marked unavailable drops to last — checked in a browser, not
assumed. Counting is its own POST (the dashboard polls `retrieve()` and would
rank whichever doctor staff open most) and one atomic `F()` UPDATE.

Bookings would beat clicks as a signal, but there have been four ever.

### 2. Icons and polish
175 JSX emoji → icons, 74 stripped from label strings, 25 data fields
converted. `theme.css` unifies five shadow strengths, radii 4–18px and three
muted greys into one set of tokens. Surface treatment only — no spacing or
layout changes. Patient CSS 33.74 → 48.35 kB for the icon font, deliberate.

**The first attempt was a regex sweep and it corrupted source** — injected JSX
into a WhatsApp share string, ate the space in `target="_blank" rel=`. Reverted
wholesale, redone as a babel codemod over `JSXText` nodes. It then missed the
locale JSON files entirely, caught only by looking at the rendered page.

### 3. Three branches were believed merged and were not
No PR had ever been opened for any of them. A session cannot open PRs, so a
pushed branch sits silently. Confirmed via the GitHub API before writing these
docs — the alternative was recording another "merged and live" line that was
not true, which is exactly what item 2b did this morning.

### Verification
191 backend · 20 web · 104 app tests. `makemigrations --check` clean, web build
clean, app `tsc` clean. Ranking and view-counting driven in a real browser:
count went 0→1 on open, stayed 1 on reload (session guard), list reordered.

### Action items
- [ ] **Open PRs for the three pushed branches** — `fix/dashboard-icons` first
      (it and `feat/popular-doctors-first` both touch `Hdashboard.js`)
- [ ] Pay the Railway bill; nothing merged since 2026-08-11 is running
- [ ] Delete the dead branches `fix/hide-test-hospitals`, `docs/wrap-2026-08-11-s3`

---

## 2026-08-13 (session 2) — Mobile-responsive hospital screens, and a stuck deploy

Two threads. The planned one was making the hospital screens work on a phone.
The unplanned one was discovering that **nothing has deployed since 2026-08-11**.

| Change | Repo | Commit | Status |
|---|---|---|---|
| Dashboard: 44px tap targets, sticky save, 2×2 tabs, 3-col slot grid | web | `c232fcc` | ✅ merged (PR #16) |
| Dashboard doctor card falls back to landline | web | `c232fcc` | ✅ merged (PR #16) |
| Profile: 44px targets, sticky save, stacked detail rows | web | `0c5a706` | ✅ merged (PR #16) |
| Profile: emoji → Bootstrap Icons, dynamically imported | web | `0c5a706` | ✅ merged (PR #16) |
| App profile: announcement + expiry in the read view | app | `ccd446b` | 🕒 pushed, unmerged |
| ROADMAP/WORKLOG corrections | docs | this | 🕒 pushed |

### 1. The deploy is stuck, and item 2b was wrong
Probed the live API rather than trusting the plan: `landline`,
`announcement_until` and `announcement_active` are all absent, `/health/` still
returns the old body, and `[TEST] Demo Hospital` plus its **₹388.37** doctor
are **still visible to patients**. ROADMAP item 2b said that fix was "merged
and live" — it was merged, never deployed. Cause is an unpaid Railway bill, so
it is Vishnu's to clear. Corrected in ROADMAP as item 0, with a no-deploy
mitigation (flip Heyi to `SERVICE_ONLY` in admin).

### 2. Measure before redesigning
At 375px: **90 tap targets under 44px** on the dashboard, **26** on the
profile, and Save ~2,250px down both forms. Both now 0 undersized with sticky
save bars. Desktop and tablet verified unchanged at 1280 and 768; no horizontal
overflow at any of the three widths — that part was already fine and did not
need touching.

### 3. Two traps worth remembering
- **Bootstrap's `.d-flex` is `!important`**, so a `display:grid` override loses
  silently. The slot picker got its own class instead of an `!important` fight.
- **A static `bootstrap-icons` import cost 13.82 kB gzip** in the bundle every
  patient downloads, for a staff-only screen — the same trap Leaflet fell into
  on 2026-08-11. Dynamic import; main CSS back to its 33.74 kB baseline.

### 4. Cross-repo features finish in one repo
Two gaps from the walk-in work, both presentation so no test caught them: the
web doctor card had no landline fallback (the app did), and the app profile
never showed the announcement back (the web did). Both fixed.

### Verification
181 backend · 20 web · 104 app tests pass. Web production build clean, app
`tsc` clean. The responsive work was measured and re-measured in a real browser
at 375/768/1280, not eyeballed.

### Action items
- [ ] **Pay the Railway bill, then confirm the deploy** (ROADMAP item 0)
- [ ] Merge the app branch `fix/app-profile-announcement-readview`
- [ ] Convert `Hdashboard.js` emoji to Bootstrap Icons (dynamic import)
- [ ] Delete the two dead branches

---

## 2026-08-13 — Walk-in doctors, landline contacts, expiring notices

A hospital visited that day could not be onboarded. One doctor runs the whole
place and cannot promise a slot time, and the clinic answers a **landline**.
Both were hard blocks in the upload form — not preferences, not polish. The
hospital still wanted TokenWalla for what it *could* do: publish timings, post
holidays and offers, and be findable.

| Change | Repo | Commit | Status |
|---|---|---|---|
| Zero slots is a valid doctor — "select at least one time slot" removed | web/backend | `57fb775` | ✅ merged (PR #13) |
| Zero slots is a valid doctor — app dashboard | app | `a5f1788` | 🕒 pushed, unmerged |
| `Hospital.landline` + `Doctor.landline`, `Doctor.mobile` now optional | web/backend | `57fb775` | ✅ merged (PR #13) |
| `Hospital.announcement_until` + server-computed `announcement_active` | web/backend | `57fb775` | ✅ merged (PR #13) |
| Patient walk-in view (hours + days + call button, no booking CTA) | web/backend | `57fb775` | ✅ merged (PR #13) |
| Patient walk-in view + landline fields + expiry input | app | `a5f1788` | 🕒 pushed, unmerged |
| `walk_in_contact` string in all four languages | app | `a5f1788` | 🕒 pushed, unmerged |

### 1. Zero slots — a listing, not a misconfiguration
The rule lived only in the two dashboards' client-side validation; the backend
never required slots. Both patient screens **already** handled an empty list
("No slots configured"), so most of the work was turning that dead-end string
into something useful: hospital hours, the doctor's days, and a call button.

**No booking CTA in walk-in mode**, on purpose. The payment path is built around
a slot — `create-order` validates `slot in doctor.slots` — so there is no token
to sell, and a pay button that produced nothing would be taking money for
nothing. `days` stays required: which days the doctor sits is real information
even without times.

### 2. Landline is a separate column, not a looser `mobile`
The tempting one-line fix — relax the mobile regex — would have been wrong.
`Hospital.mobile` is the **login username** and the OTP destination;
`Doctor.mobile` is where `send_doctor_payout_paid` sends WhatsApp. A landline in
either field breaks something silently. So `landline` is its own column on both
models, a doctor needs **one or the other**, and the two patterns live together
in `tokenwalla/utils.py` so the web and app validators cannot drift from the
server.

Patterns, as specified: mobile `^[6-9][0-9]{9}$`, landline
`^0[1-9][0-9]{1,3}[- ]?[0-9]{6,8}$`.

### 3. Announcements that expire
The hospital wanted to post holidays and offers — `Hospital.announcement`
already did that. What it lacked was an end date, so a "Closed for Sankranti"
notice would sit there in March. One nullable `announcement_until`, plus
`announcement_active` computed **server-side** so the website and the app cannot
disagree, and an older app build that ignores the flag behaves exactly as
before. A date-based holiday calendar was considered and skipped — the free-text
notice plus an expiry covers what was actually asked for.

### Contract and migration safety
Every API change is **additive** — new optional fields on existing endpoints —
so installed 1.1.3 apps are unaffected and the backend could merge before the
app. Both migrations add nullable/blank columns only and are safe to run before
the code that reads them.

### Verification
- 113 tests on `main` (14 new), 181 on the merged docs branch, `makemigrations
  --check` clean, zero `graph.facebook.com` lines under `-v 2`.
- Web production build clean; app `tsc --noEmit` clean.
- **Driven in a real browser** against a local server: created a doctor through
  the actual hospital dashboard with **no mobile, a landline and zero slots** —
  it saved, the card showed the walk-in badge, and the patient page rendered the
  walk-in view with a working `tel:` button. An announcement dated yesterday
  stopped showing. A slotted doctor was unchanged.

### Two things to know
- **The branch was cut from a stale local `main`** (33 commits behind) after the
  session had already read the code on `docs/wrap-2026-08-11-s3`. Nothing was
  lost, but PR #13 collided with `fix/hide-test-hospitals` on a two-line import
  in `backend/hospitals/views.py`. That was resolved inside PR #14, which
  therefore shipped a **patient-facing code fix inside a docs PR** — it is live
  and green, but it is not how it should have gone: the conflict belonged on the
  code branch. Both rules are now in ROADMAP item 1. **Fetch before branching,
  and keep docs branches docs-only.**
- **The local dev sqlite was changed while testing**: migrations applied, the
  Demo Hospital's password hash overwritten with `localdev123` (the original
  cannot be restored — reset it whenever), and a `Walkin Landline Doc` fixture
  left behind. Local only; production was never touched.

### Action items
- [x] Merge `feat/walkin-doctors-landline` (web/backend) — PR #13, live
- [x] Merge the wrap — PR #14, live. Carried `fix/hide-test-hospitals` with it.
- [ ] Merge the app branch `feat/walkin-doctors-landline` (after the 1.2.0 pair)
- [ ] Delete the dead branches `fix/hide-test-hospitals` and `docs/wrap-2026-08-11-s3`
- [ ] Run the app walk-in screen on a device once (`npx expo start`)
- [ ] Reset the local Demo Hospital password if `localdev123` bothers you

---

## 2026-08-11 (session 3) — Release gate, and two production fixes rescued

Asked whether the app could go to the Play Store today. **Answer: no.** Also
found complete-but-uncommitted production bug fixes in the working tree and
landed them before they were lost.

| Change | Repo | Commit | Status |
|---|---|---|---|
| `.easignore` so `google-services.json` reaches EAS | app | PR #2 | ✅ **merged** |
| Map picker: 12s deadline + Try again instead of an endless spinner | app | `a98fa2b` | ✅ pushed, unmerged |
| Hide `[TEST]` hospitals from patients; anon throttle 60→300/min | web | `3197377` | ✅ pushed, unmerged |
| Hospital location picker (profile + signup) | web | PR #12 | ✅ **merged** |

- **Play Store verdict: not ready.** No branch contained a shippable app —
  `main` was 1.1.3 with the picker but none of the 13 release commits, and the
  release branch had 1.2.0 without the picker. A build from `main` would have
  shipped the broken checkout under a non-new version number. Merge is clean and
  yields 1.2.0 with everything.
- **Android push would have been dead in the build.** `google-services.json` is
  gitignored so EAS never got it. `.easignore` *replaces* `.gitignore` for EAS
  rather than extending it, so it had to be a full mirror — a minimal one would
  have uploaded `node_modules` and the local `ios/` Pods tree and flipped EAS
  into a bare-workflow build. Verified by diffing both rule sets: exactly one
  path changes state, and the keystore and service-account keys stay excluded.
- **No crash reporting at all** — `sentryDsn` is `""`, plus
  `SENTRY_DISABLE_AUTO_UPLOAD` on all three profiles. Flagged, not fixed.
- **`[TEST] Demo Hospital` was patient-visible**, and its doctor is the only
  `FULL`-collection row in the system, so a patient could have been charged for
  an appointment that does not exist. Was sitting uncommitted on an
  already-merged branch behind a stale `.git/index.lock`; lock cleared, verified,
  pushed.
- **Two verification methods that were wrong and got corrected:** an ignore-rule
  check using `git check-ignore --no-index --exclude-from` silently ignores the
  exclude file and reported everything as included — redone with
  `git ls-files -o -i -X`. And `$b:app.json` in zsh is a `:a` path modifier, not
  a git revision.

**Tests:** backend 167 pass + `makemigrations --check` clean; app `tsc` clean,
104 pass, lint clean, Android and iOS bundles both build.

**Not proven:** the app's React Native layer — picker, map failure path,
`expo-location` — has still never run. No simulator or Android SDK on this
machine (Command Line Tools only, no Xcode), so it cannot be checked from a
session. Needs a preview build on a real Android phone.

---

---

## 2026-08-11 (session 3) — verified production, found two live bugs

No merges. This session read production rather than writing to it, and four
items that were open turned out to be already done.

### Verified done — stop re-doing these

| Item | Evidence |
|---|---|
| **Redis** | Online with `redis-volume`; `REDIS_URL` + `USE_REDIS_CACHE` set; canvas draws a `${{...}}` reference edge. **Serving**: live `:1:throttle_user_…` / `:1:throttle_anon_…` keys in the data browser |
| **Payouts cron** | Ran `2026-08-10 20:31:57`, 3s, logged `Ledgered 0 booking(s)…`. Schedule "03:00 pm (UTC)" = 20:30 IST |
| **Reminders cron** | Every 10 min without a gap, 08-10 13:00 → 08-11 14:50, each logging `Reminder run complete. Sent 0 reminder(s).` |
| **EAS build** | Production **1.1.3 (36)**, `eddf5dd`, 8 Aug. `merge-base` proves `cb3d29d` (Razorpay checkout) is in it |

### Two live bugs, fixed in the working tree (UNCOMMITTED — `.git/index.lock`)

| Bug | Why it matters | Fix |
|---|---|---|
| `[TEST] Demo Hospital` publicly listed | Its doctor is the **only** `FULL`-collection row → a patient could be charged **₹388.37** for a fake appointment, and we would owe a payout on it | `TEST_HOSPITAL_PREFIX` + `exclude_test_hospitals()` + `show_test_hospitals_to()`; 9 tests |
| `anon` throttle 60/min, keyed on IP | Indian CGNAT shares one IP across a neighbourhood; ~5 concurrent visitors → 429 for everyone behind that carrier | → `ANON_RATE`, default 300/min, env-overridable |

Backend **167 tests** (158 + 9), 10 consecutive green runs, no migration.

### Found, not fixed

- **The app shows ₹15; the backend charges ₹25.37.** `PLATFORM_FEE` became ₹20
  on 2026-07-28 (`7b2a01c`); build 36 still ships `₹15`. Two weeks live. Last
  booking was 26 July, two days before the change.
- **EAS Submissions is empty** — nothing has ever been submitted through EAS, so
  the Play build was uploaded by hand and EAS cannot say which version is live.
  Only Play Console can answer that.
- **`OTP_MAX_SENDS_PER_IP_PER_DAY=200`** on `feat/app-version-gate` has the same
  CGNAT problem as the burst it was written to fix, but daily and harsher.

### The conclusion that changes the plan

**The funnel is empty, not broken.** The shipped build matches the backend, the
backend is healthy, nothing technical stops a booking. Four bookings ever is a
demand problem, and no further hardening moves it. The bugs above are worth
fixing because they will embarrass a campaign — not because they explain the
silence.

**Also worth naming: the throttle counters only became accurate when Redis went
live.** `DatabaseCache.incr` is a read-modify-write, so every rate limit had been
leaking. The cutover silently tightened limits that had never bitten, days
before a traffic spike. Both throttle findings this session trace back to that.


## 2026-08-11 (session 2) — Hospital location picker on all three surfaces

Hospitals could save a city and a free-text landmark, never an accurate pin.
Added a map picker to the web profile editor, the web signup page and the app
hospital profile. **Nothing merged; two new branches pushed, same name in both
repos.**

| Change | Repo | Commit | Status |
|---|---|---|---|
| `LocationPicker.js` — modal, fixed centre pin, geolocation, live reverse-geocode | web | `cae5cdc` | ✅ pushed, unmerged |
| Lazy-load Leaflet so patients don't pay 47 kB for a hospital screen | web | `c96ab27` | ✅ pushed, unmerged |
| Same picker on `/Husercreate` + refuse a pin below zoom 14 | web | `50fb1e2` | ✅ pushed, unmerged |
| `LocationPickerModal.tsx` + `placeLabel.ts` + `mapHtml.ts` | app | `83236ad` | ✅ pushed, unmerged |

- **No Google Maps key anywhere.** Stayed on the free key-less rail
  `LocationSearch` already used — OSM tiles + Photon geocoding.
- **No new app dependency, native or JS.** `react-native-maps` would have forced
  an EAS rebuild *and* an Android Maps API key. Leaflet runs in the WebView
  already shipped for Razorpay checkout; `expo-location` was already installed
  with its permission strings already in `app.json`.
- **Confirm is disabled below zoom 14** (web + app). Caught while testing signup:
  the map opens at state zoom with no saved location, and a one-click confirm
  would have pinned the middle of Telangana — patients routed tens of km wrong.
- **`ResizeObserver`, not a timeout**, for Leaflet's stale container size — it
  rendered half a grey panel inside the modal. Also covers rotation and resize.
- **Bundle:** main back to baseline, Leaflet in a 42.9 kB on-demand chunk.
- **`package-lock.json` shed 132 orphaned `react-native-*` entries** left by the
  removed `react-native-razorpay`. Makes that PR's diff look bigger than it is.

**Tests:** web 20 pass (7 new, Photon address mapping) + production build clean;
app 104 pass (15 new), `tsc` 0, lint clean on new files. The web picker was
driven end to end in a browser — drag re-geocodes, both geolocation branches,
zoom guard blocks at z6 and releases at z15. The app's WebView page was
compiled, served and driven with a stubbed `ReactNativeWebView`.

**Not proven:** the app's React Native layer (Modal, WebView wiring,
`expo-location` permission flow) has never run on a device or simulator.
Gate on merging the app branch.

**Also learned:** `gh` is not authenticated on this machine, so a session cannot
open PRs at all — they have to be created by hand from the `pull/new/<branch>`
links. Second session this has cost time.

---

## 2026-08-11 — Back-nav root cause, the update gate, and pre-promotion capacity

**Branches:** `feat/app-version-gate` (backend) · `perf/dashboard-visible-polling` (web) · `payments-server-priced-checkout` (app) — **all three pushed, none merged.**

Context: a promotion is starting, so registration traffic is expected for the
first time. That promoted capacity work deferred on 2026-08-09 and made the
unshipped app build urgent.

| Change | What it fixed | Proof | Status |
|---|---|---|---|
| `411c311` `backBehavior="history"` on the patient Tabs | **The actual back-button bug.** Hidden `Tabs.Screen`s (`href: null`) fell through to the tab router's `firstRoute` default → every back went to Home | Verified against the installed `@react-navigation/routers` source (`TabRouter.tsx:197`) | 🕒 needs EAS build |
| `d9b0420` `safeBack` on 8 back buttons | Stranded users on deep links / notification taps where `canGoBack()` is false | 3 tests | 🕒 needs EAS build |
| `843e76a` `hooks/useAndroidBack.ts` on 21 screens | Android hardware back ignored entirely; hospital/auth stacks exited the app | tsc + 103 jest; cross-checked hw back vs button on all 21 | 🕒 needs EAS build |
| `0e744ff` `GET /api/app-version/` | No way to tell installed apps to update without a store release | 5 tests; blank default = no prompt | ⬜ unmerged |
| `6a48655` launch-time update prompt | — | 14 tests on the compare/decide logic | 🕒 needs EAS build |
| `6a48655` `/app-version/` added to `PUBLIC_ROUTES` | Caught in review: a stale token would 401 the launch check and trigger refresh-retry, **logging the patient out over a version check** | 1 test | 🕒 needs EAS build |
| `2fd23a7` OTP per-IP burst 5→20/min + new 200/day ceiling | 5/min per IP 429s real signups behind carrier NAT — the exact lesson `OTPVerifyRateThrottle` already recorded for verify but never applied to sends | 4 tests; ~36× tighter on sustained abuse than before | ⬜ unmerged |
| `e204401` `/health/` cache probe | Redis cutover had no confirmation step; the `USE_REDIS_CACHE and REDIS_URL` gate fails *silently* if the `${{Redis…}}` reference is missing | 5 tests, incl. "unreachable cache must not 500 or flip status" | ⬜ unmerged |
| `aa707e2` hospital dashboard uses `useVisiblePolling` | Dashboard polled `/bookings/queue/:id/` every 10s all day behind other windows | 5 new tests (the hook had none) | ⬜ unmerged |
| `9280e4e` ₹15 → ₹20 in 4 languages | App quoted a price the backend stopped charging | Checked against `PLATFORM_FEE = 20.00` | 🕒 needs EAS build |
| `f1790a8` notification small icon wired into the plugin | `expo-notifications` had `color` but no `icon` | Asset verified 96×96, 82% transparent, opaque px pure white | 🕒 needs EAS build |
| `e57245e` `622b148` `754e8ff` `4ace625` `421c6ec` `0c8cef3` | Search typeahead, chip icons, branding, dev tooling, EAS Sentry flag, **v1.2.0** | tsc clean, 118 jest | 🕒 needs EAS build |

**Tests:** backend 158 → **172** · app 100 → **118** · web 13 → **18**.

**The correction worth remembering:** `d9b0420` was described as fixing the
jump-to-Home. It did not. `safeBack` only acts when `canGoBack()` is false, and
under `backBehavior: 'firstRoute'` it is true — so `back()` ran and the tab
router went to Home anyway. The fix was one line in the layout, found only by
reading the router source instead of trusting the first plausible story.

**Action items**
- [ ] Open + merge the three PRs (backend → web → app)
- [ ] Attach Redis, set the two vars, confirm via `/health/`
- [ ] EAS build — **check the existing build list first**
- [ ] Verify both crons and the WhatsApp token
- [ ] Check the 2Factor SMS balance before the campaign ramps

---

## 2026-08-10 — PR #10 shipped; the CI flake was three leaks, not one

**Branch:** `fix/enforce-slot-capacity` → merged as `b719378` · **App:** `5b11bd7`

| Change | What it fixed | Proof | Status |
|---|---|---|---|
| `dcd4c16` patch `_notify_doctor_payout_async` + `_notify_doctor_unavailable` in tests | The red CI job. `database table is locked` on a random unrelated test | Reproduced ~1 run in 4; **57 consecutive green runs** after | ✅ |
| `dcd4c16` drop the last hard-coded date literal | `tests_integration` reschedule test would have rotted past the 2h cutoff | Computed from `timezone.localdate()` | ✅ |
| PR #10 merged + deployed | Slot capacity, queue bounds, gunicorn 3×4, daily-ops card now live | Vercel READY on `b719378`; `/api/payment/daily-summary/` 200 from Railway; card renders | ✅ |
| App `5b11bd7` — `date`/`slot` top-level on `create-order/` | App never got the pre-payment rejection; every collision charged then refunded | `tsc` clean, jest 100/100 | 🕒 needs EAS build |
| App `5b11bd7` — error handler reads server message before `e.message` | axios's `"Request failed with status code 409"` was masking the real explanation | same | 🕒 needs EAS build |
| App `5b11bd7` — stop retrying 4xx on `/verify/` | 409 is final; retrying added ~4.5s before the patient heard it | same | 🕒 needs EAS build |

### What the flake actually was

`1aa50cc` patched `_dispatch_booking_notifications` and was not enough because
there are **four** notification threads in views, not one, and two more were
unpatched: the payout mark-paid path and the doctor-unavailable toggle. Both
open their own DB connection and make a **real outbound WhatsApp call** during
the suite. The thread's output lands on whichever test is running when it
finishes, so the reported failing test is never the offender.

**The check that actually proves it:** `manage.py test -v 2` with zero
`graph.facebook.com` lines. Recorded in `CLAUDE.md` with the full table.

### Corrections to earlier notes (all were wrong, all verified today)

- The app is **fully on Razorpay**. Line 7 of this file said Cashfree — stale
  since `cb3d29d` (2026-08-05).
- `/api/bookings/upgrade/` does not return 400. It **does not exist** — not in
  `bookings/urls.py`, and the app has zero references to it. Item #9 below is dead.
- The branch carried **three** migrations, not one (`users/0003_ratecounter`
  plus `notifications/0007` and `0008`). All additive.
- `run_daily_payouts` will **not** ledger a backlog: every booking is ₹15
  service-fee-only, so `doctor_fee` is 0 and nothing is owed.
- `ledger_not_running` is **not** firing, so it cannot clear as proof the cron
  ran. The Railway service log is the only signal.

### The number that isn't in any table

27 users · 11 hospitals live · 8 doctors · **4 bookings ever** · ₹60 lifetime ·
last booking **2026-07-26**. The hardening shipped this week is correct work for
a load that has not arrived. Whether the funnel is broken or empty is unresolved
and is now item 5 in ROADMAP **Now**.

---

## 2026-08-05 — Back to Razorpay + manual doctor payouts 🆕

Reverted the payment stack from Cashfree to **Razorpay**, and replaced the
automated payout integration with a **manual payout flow**: we collect the full
amount via Razorpay, then pay each doctor by hand from TokenWalla's own bank
account and record it on a new admin page. Cashfree is fully removed.

**Why:** Cashfree Payouts never cleared its mandatory 2FA / IP-whitelist gate
(403 on every call, sandbox included — see the 2026-08-02 entry), so no doctor
payout could ever actually be sent. Rather than keep waiting on that gate, the
payout leg is now a bookkeeping operation with no gateway dependency at all.

> Scope: **backend** (`backend/`) + **React web** (`src/`). The Expo/RN **mobile
> app** (separate repo) still needs its checkout SDK swapped back to Razorpay —
> the `/payment/verify/` contract itself is unchanged.

### 1. Gateway swap — Razorpay PG
Verification stayed **server-side**: we deliberately ignore the signature
Razorpay Checkout hands the browser and re-fetch the order + its payments
instead. So `/payment/verify/` still takes only `{ order_id }` and the frontend
contract never changed.

| Layer | Change | Status |
|-------|--------|--------|
| Backend | `payments/razorpay_utils.py` replaces `cashfree_utils.py` (same function shapes → callers barely changed); `confirm_order_paid()` looks for a `captured` payment on the order | ✅ |
| Backend | Paise conversion confined to the gateway boundary — money stays rupee `Decimal` internally; dead `fees.to_paise()` deleted | ✅ |
| Backend | Refunds re-keyed to the **payment** id (Razorpay) instead of the order id (Cashfree) | ✅ |
| Backend | `create-order` now returns the public `key` instead of `payment_session_id`/`mode`; `settings.py` + `.env`/`.env.example` down to just `RAZORPAY_KEY_ID`/`_SECRET`; `cashfree-pg` + `cryptography` dropped from requirements | ✅ |
| Web | `Payment.js` + `MyBookings.js` (reschedule) load the Razorpay CDN and open Checkout; `REACT_APP_CASHFREE_MODE` retired (key now comes from the order response, so test/live can't drift) | ✅ |

### 2. Manual doctor payouts (replaces Cashfree Payouts)
No payout API, no payout keys, no webhooks. `run_daily_payouts` now **only**
writes ledger rows; a human moves the money and records it.

| Piece | Change | Status |
|-------|--------|--------|
| Backend | `payments/payout_utils.py` keeps only `payout_target` (salaried doctor → hospital account) + `choose_mode` (UPI/IMPS rail); `cashfree_payouts_utils.py` deleted | ✅ |
| Backend | `run_daily_payouts` reduced to ledger-writing only — no batching, no gateway dispatch | ✅ |
| Backend | New admin endpoints `GET /api/payment/payouts/pending/` + `POST /api/payment/payouts/mark-paid/`; mark-paid locks the doctor's unbatched ledger rows, batches them `PROCESSED`, flips bookings to payout-PAID | ✅ |
| Backend | `PayoutBatch` gained mode `OTHER` (paid in cash / no bank details on file) — migration `0010`; `razorpay_payout_id` now stores a hand-entered UTR; payout webhook + `/api/payment/webhook/` route deleted | ✅ |
| Web | **New admin page `src/ADMIN/Payouts.js`** at `/Adashboard/payouts` ("💸 Doctor Payouts" in the sidebar): who's owed, how much, which account + rail, and a Mark Paid button that prompts for a UTR | ✅ |

### 3. Website copy — gateway rename across every surface
Every patient-facing mention of the gateway swept so nothing still advertises
Cashfree:

| Surface | Change | Status |
|---------|--------|--------|
| Hero / features | "Secure Payments" card → "encrypted via **Razorpay**" across **en / hi / kn / te** | ✅ |
| Doctor details | Booking card note → "Secured by **Razorpay** · UPI · Cards · Wallets" | ✅ |
| Payment page | Trust badge → "Secured by **Razorpay**" | ✅ |
| Legal | `Terms.js`, `Privacy.js`, `Refund.js`, `LegalPages.js` — payment-partner, KYC, data-sharing and processor-table rows re-pointed (incl. the privacy-policy link → `razorpay.com/privacy`) | ✅ |
| Admin | `Settings.js` system-info row `Payment Gateway: Razorpay`; `Adashboard.js` nav + page label for the new Payouts page | ✅ |

### 4. Docs & tooling cleanup
- `CLAUDE.md` rewritten: was 100% Cashfree skill-package routing pointing at
  deleted files. Now documents the real stack — Razorpay, server-side
  verification, rupee-Decimal convention, the manual payout flow, and the money
  rules that must not be broken.
- `.claude/skills/` (18 Cashfree skills, ~1 MB) deleted — gitignored, local only.
- `backend/notifications/CRON_SETUP.md` payout section rewritten for the manual flow.

### Verification
- **`python manage.py test` → 103/103 pass**; `makemigrations --check` → no drift.
- Web compiles clean; frontend suite 2/2.
- **Payouts page exercised end-to-end in-browser** against seeded data: ₹200
  outstanding → Mark Paid → list cleared, DB showing `PROCESSED / IMPS /
  ref=UTR-DEMO-99` and the booking payout-PAID. No console errors. Demo data removed.

### ⚠️ Follow-ups / flags
- [ ] 🔴 **Add the Razorpay keys.** `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` are
      empty in `backend/.env` — checkout cannot charge until they're filled in.
- [ ] 🔴 **Revoke the old Cashfree credentials.** The deleted `.env` block held a
      **live production** secret (`cfsk_ma_prod_…`) plus a payouts test key and the
      2FA public key. Removing them from the file doesn't invalidate them — revoke
      in the Cashfree dashboard.
- [ ] **Mobile app (separate repo):** swap the checkout SDK back to Razorpay. The
      `/payment/verify/` payload is unchanged, so only the SDK + order-response
      fields (`key` instead of `payment_session_id`/`mode`) differ.
- [ ] The payouts cron service can stay as-is — `run_daily_payouts` still runs
      daily, it just no longer pays anyone. Payouts happen on the admin page.

---

## 2026-07-28 (session 2) — Website copy fix + mobile app: statuses & full-fee checkout 🆕

Cleared the two client-side follow-ups from the fee-splitting session so the
**website** and **mobile app** both match the new full-fee backend. Also
confirmed WhatsApp is fully live and flagged RazorpayX as the one remaining
blocker to actually paying doctors.

### 1. Website (`src/`) — pricing copy now matches full-fee ✅
The old flat **₹15** was stale everywhere the new model (doctor fee + ₹20
platform + ₹1.50 gateway + 18% GST) applies.

| Change | Status |
|--------|--------|
| Hero pricing card: `₹15 / Queue View` → **`₹20` "Booking Fee"** + sub "doctor's consultation fee shown at checkout" + note "+ payment gateway & 18% GST" (`Hero.js` + `.price-note` style) | ✅ |
| i18n reworded across **en / hi / kn / te**: `hero.pricing.planName/planSub` + new `note` key; "How it works → Pay ₹15" step reworded to "pay the consultation fee" | ✅ |
| `DoctorsDetails.js`: removed vestigial `PLANS` array (`price: 15`) + dead `fee`/`amount` nav params (Payment.js already ignores them; server is authoritative) | ✅ |
| `npm run build` → **Compiled successfully**; pricing card verified in-browser (₹20 + notes render) | ✅ |

### 2. Mobile app (`~/Desktop/app /Tokenwalla`, repo `tokenwalla.app.git`) ✅
The deployed app read the old lowercase booking statuses and used the legacy
flat-₹15 checkout — both would break against the new backend.

**Booking statuses (was breaking):** the API now serialises the new UPPERCASE
lifecycle (`waiting`→`CONFIRMED`, `held`→`ON_HOLD`, + `NO_SHOW`, etc.). The app
compared against `'waiting'`/`'in_progress'`/`'completed'`/`'cancelled'`, so
active bookings, QR cards, scanner state and reminders would all silently fail.

| Change | Status |
|--------|--------|
| New `normalizeBookingStatus()` in `utils/booking.ts` — folds any backend value (new UPPERCASE **or** legacy lowercase) to the 4 canonical UI keys; safe against old+new backends | ✅ |
| Applied in `my-bookings.tsx`, `my-qr.tsx`, `scanner.tsx`, `services/notifications.ts` (reminder scheduling). Hospital dashboard untouched — it reads grouped response-key arrays (`data.waiting`/`completed`), which the backend preserved | ✅ |
| 3 new unit tests (UPPERCASE fold, legacy pass-through, unknown/nullish → waiting) | ✅ |

**Full-fee checkout (was undercharging):** the app sent `amount: 1500` (no
`doctorId`), hitting the backend's **legacy ₹15 path** — so it collected only
₹15 and never funded the split/payout. Reworked to mirror the website.

| Change | Status |
|--------|--------|
| New `utils/fees.ts` — client mirror of `payments/fees.py` (platform ₹20 / gateway ₹1.50 / GST 18%) for the receipt preview | ✅ |
| `payment.tsx`: reads `doctorFee`, shows **itemised receipt** (consultation + platform + gateway + GST + total), sends only **`doctorId`** to `/payment/create-order/`, Razorpay + Pay button use the server amount, dropped client `amount`/`fee` from create-order & verify | ✅ |
| `doctor/[id].tsx`: removed `PLAN` `{price:15}`; passes `doctorFee: doctor.fee`; card shows **"Consultation Fee ₹{fee}"** + "+ platform fee & GST shown at checkout"; button → **"Pay & Book Appointment"** | ✅ |
| **Security #9 (upgrade endpoint):** N/A to the app — it has no queue-upgrade/paid-reschedule call that hits `/bookings/upgrade/`, so nothing to migrate | ✅ n/a |
| `tsc --noEmit` → **0 errors**; `jest` → **75/75 pass** | ✅ |

> ⚠️ Mobile still needs the **dev-client/EAS rebuild** before release (unchanged
> from prior sessions — native modules), and these changes are **staged but not
> committed** in the app repo.

### 3. WhatsApp — confirmed fully live ✅
- ✅ **Permanent System-User token in place** (not the 24h temp token) — sends won't expire.
- ✅ **Appointment reminders confirmed working well** end-to-end (cron firing, patients receiving ~2h reminders). All 4 templates approved + delivering (see prior session).

### 4. RazorpayX — the one remaining blocker 🔴
Payouts are still **SIMULATED**. This is now the **top priority — get it live ASAP**:
KYC/current-account activation → `RAZORPAYX_ENABLED=true` + account number →
implement `_live_payout()` → set webhook secret + subscribe payout events.
Until then, doctors are not actually paid; the entire split/ledger/batch
pipeline upstream is built and just waiting on activation.

---

## 2026-07-28 — Fee splitting, refunds & automated doctor payouts 🆕

Turned TokenWalla into the money-movement layer: checkout now collects the
**full patient bill** (doctor fee + platform + gateway + GST), every payment is
stored as a **named split**, cancellations get **tiered refunds**, and doctors
are **paid out automatically** (net of a per-hospital commission) with a monthly
GST invoice to hospitals. Built on the real stack after reconciling 4 spec
assumptions (no Celery → Railway cron mgmt-commands; RazorpayX not live → payout
call **stubbed** behind a flag; economics reworked from the old flat ₹15).

> Scope: **backend** (`backend/`) + **React web** (`src/`). The Expo/RN **mobile
> app** (separate repo) still needs parallel status + checkout changes before release.

### 0. Booking lifecycle rename (foundational)
Renamed `Booking.STATUS` → spec superset `PENDING / CONFIRMED / IN_PROGRESS /
ON_HOLD / COMPLETED / CANCELLED / NO_SHOW` (kept queue states; no-show now its own
terminal state). Gates money: refunds only **before COMPLETED**, payouts only
**from COMPLETED**.

| Layer | Change | Status |
|-------|--------|--------|
| Backend | Data migration `0010_rename_statuses` remaps all existing rows; `NoShowView` sets `NO_SHOW`; added `Booking.scheduled_datetime` + shared `bookings/utils.py` slot parser | ✅ |
| Backend | Swept all view/serializer/admin status literals (kept API **response keys** like `waiting`/`completed`); reminder cron uses `CONFIRMED` | ✅ |
| Web | Re-keyed `STATUS_MAP`/`STATUS_STYLE(S)` + compares in `MyBookings`, `QRScanner`, `Reports`, `Adashboard`, `Hdashboard` (Hero i18n demo data left) | ✅ |

### 1. Fee model + full-fee checkout (revenue-critical)
`gst = 18% × (platform ₹20 + gateway ₹1.50)` (doctor fee GST-exempt);
`total = doctor_fee + platform + gateway + gst`. Server-authoritative — client
sends only `doctorId`.

| Layer | Change | Status |
|-------|--------|--------|
| Backend | `payments/fees.py` (single source of fee math); `Payment` extended with `doctor_fee/platform_fee/gateway_fee/gst_amount/final_amount` + `CREATED/PAID/FAILED`; backfill migrations `0004`/`0005` | ✅ |
| Backend | `CreateOrderView` computes the order from `doctor.fee`; `VerifyPaymentView` re-derives the split, asserts it == captured amount, stores it. Legacy ₹15 clients still work | ✅ |
| Web | `Payment.js` sends `doctorId`, renders itemised receipt (`src/services/fees.js` mirror); `DoctorsDetails.js` passes `doctorFee` | ✅ |

### 2. Tiered cancellation refunds
70/60/50/0% by hours-before-slot; refunds `(doctor_fee + platform_fee)` only
(gateway + GST never returned), split proportionally.

| Layer | Change | Status |
|-------|--------|--------|
| Backend | `payments/refunds.py` (`get_refund_percentage`, `compute_refund_split`, `process_cancellation_refund`); `refund_payment()` helper | ✅ |
| Backend | Wired idempotently into `CancelBookingView` (aborts cancel if gateway refund fails); doctor-absence-after-completion → negative `ABSENCE_REFUND` ledger entry (`POST /bookings/absence-refund/<pk>/`) | ✅ |

### 3–5. Ledger, payouts (stubbed), monthly invoice
`DoctorLedger` / `PayoutBatch` / `HospitalCommissionInvoice` models; `Doctor` payout
fields (`upi_vpa`/`bank_account_number`/`ifsc`); per-hospital `commission_rate`
(`= rate + 18% GST`); `Booking.doctor_payout_status`.

| Piece | Change | Status |
|-------|--------|--------|
| RazorpayX | `payments/razorpayx_utils.py` — `create_payout()` behind `RAZORPAYX_ENABLED` (**SIMULATED** until KYC/current-account activation) | ✅ stub |
| Daily cron | `run_daily_payouts` (mgmt cmd + `railway.payouts.cron.json`): ledger completed bookings → one `PayoutBatch` per doctor (UPI else IMPS), idempotency key `payout_{doctor}_{date}` | ✅ |
| Webhook | `payments/webhooks.py` (`/api/payment/webhook/`, HMAC-verified, idempotent): `payout.processed`→PAID; `failed`/`reversed`→alert + release ledger for retry | ✅ |
| Monthly cron | `generate_commission_invoices` (+ `railway.invoices.cron.json`): B2B GST invoice per hospital, taxable value + GST split for ITC | ✅ |

### 6. GST-compliant receipt
`GET /api/payment/receipt/<pk>/` — GSTIN, SAC code, taxable value + tax shown
separately, doctor fee marked exempt. Access: owner / hospital staff / admin.

### 7. Doctor page cleanup
`DoctorsDetails.js` booking card: removed the stale "Choose Plan / Queue View ₹15"
block; `Total Amount ₹15` → **`Consultation Fee ₹{doctor.fee}`**; button → **"Pay & Book"**;
added "+ platform fee & GST shown at checkout" note. ✅

### 🐛 Caught & fixed along the way
`DoctorLedger.Meta.ordering = ['-created_at']` silently broke a `DISTINCT` (a
doctor returned once per row) **and** would have made the invoice `GROUP BY`
under-aggregate hospitals with multiple bookings. Fixed with `.order_by()` +
added a multi-booking regression test.

### Verification
- **`python manage.py test` → 46/46 pass** (26 existing + **20 new** in `payments/tests_payments.py`: fee math, refund tiers/split, payout pipeline + idempotency, webhook idempotency, invoice aggregation, receipt access).
- Migrations apply; existing rows remapped & verified; `makemigrations --check` → no drift.
- Web compiles clean (no console errors); doctor booking card verified in-browser.

### ⚠️ Follow-ups / flags
- [ ] 🔴 **RazorpayX go-live — TOP PRIORITY, sort out ASAP.** Payouts are still SIMULATED. Finish KYC/current-account activation, set `RAZORPAYX_ENABLED=true` + `RAZORPAYX_ACCOUNT_NUMBER`, implement `_live_payout()`, set `RAZORPAY_WEBHOOK_SECRET` + subscribe payout events. Until this lands, doctors are not actually being paid — everything upstream (splits, ledger, batches) is ready and waiting on it.
- [x] **Mobile app (separate repo):** parallel status-value + full-fee checkout changes — ✅ done 2026-07-28 (see session below). Still needs the dev-client/EAS rebuild before release.
- [x] **Marketing copy:** Hero "Pay ₹15" reworked to the full-fee model (₹20 booking fee + "doctor's fee & GST at checkout") across en/hi/kn/te — ✅ done 2026-07-28.
- [ ] Set up the 2 new Railway cron services (see `backend/notifications/CRON_SETUP.md`, updated).
- [x] **Committed** — the fee-splitting session landed as `7b2a01c` on `feature/fee-splitting-refunds-payouts`.

---

## 2026-07-27 — WhatsApp templates verified live ✅

All **4 Meta WhatsApp templates are approved and delivering** (tested end-to-end
via `send_test_whatsapp 9959330601` — each returned a real `wamid`, messages
received):

| Template | Sent to | Vars | Status |
|----------|---------|------|--------|
| `booking_confirmation` | patient | 6 | ✅ live |
| `appointment_reminder` | patient | 6 | ✅ live |
| `doctor_unavailable`   | patient | 6 | ✅ live |
| `hospital_new_booking` | hospital | 7 | ✅ live |

**Doctor-unavailable → free reschedule loop — confirmed working:**
- Hospital marks doctor unavailable → `doctors/views.py:_notify_doctor_unavailable`
  flags today's `waiting`/`held` bookings `free_reschedule=True` and fires
  push + WhatsApp (`doctor_unavailable`) per patient (background thread).
- Patient taps **Reschedule (free)** → `MyBookings.js` detects `free_reschedule`
  and hits the no-payment endpoint `PATCH /bookings/reschedule/<pk>/`.
- `RescheduleBookingView` (`bookings/views.py:313`) validates booking is
  `waiting`, flag is set, new date+slot given, and `slot ∈ doctor.slots`; updates
  date/slot and **consumes the flag** (one-time waiver). Any later reschedule
  falls back to the paid ₹5 flow.
- ✅ **Capacity check added** (`bookings/views.py` `RescheduleBookingView`): a free
  reschedule now rejects a slot that's already at `doctor.max_per_slot` (counting
  `waiting`+`in_progress`, excluding the booking itself), done atomically with
  `select_for_update` so two concurrent reschedules can't both overflow. Returns
  `Slot "<slot>" on <date> is full. Please pick another slot.`
  - Uses the same capacity definition as `doctors/views.py:slot_availability`.
  - ⚠️ Note the **paid** new-booking path (`payments/views.py:_handle_new_booking`)
    still doesn't enforce `max_per_slot` server-side — capacity there is
    frontend-only via `slot_availability`. Separate follow-up if we want it hard-enforced.

---

## ⏭️ Next session plan (2026-07-27)

**🚀 Deployment status (2026-07-26)**
- ✅ **Website — LIVE.** `www.tokenwalla.com` is serving book-for-other + downloadable
  ticket + login show-password (Vercel auto-deployed the pushed `main`).
- ✅ **Backend — LIVE.** Railway migrated (`0009` present); book-for-other saves in prod.
- ⏸️ **Mobile app — HOLD until after 2026-08-01** (per decision). The download +
  book-for-other UI is committed & pushed but needs a **dev-client/EAS rebuild** (native
  modules `react-native-view-shot`/`expo-sharing`). Do NOT ship the app before Aug 1;
  build & submit after: `eas build --profile production --platform all`.

**P0 — protect what's already live**
- [ ] Confirm the WhatsApp token is a **permanent System-User token** (not the 24h temp one) — otherwise every WhatsApp send stops tomorrow. Regenerate if unsure and update env on **both** web + cron services.
- [ ] Confirm **web + cron** services are both on the latest commit; run `python manage.py migrate` on web so migration `0008` (queue-payment unique index) is applied.

**P1 — finish WhatsApp**
- [ ] Verify the cron actually fires: cron **Logs** show `Reminder run complete` each tick; do one real ~2h booking end-to-end (WhatsAppLog `status=sent`).
- [x] Get `hospital_new_booking` **approved** in Meta, then `send_test_whatsapp <mobile> --template hospital_new_booking`. ✅ approved + test-sent 2026-07-27.
- [x] (Optional) Draft + submit `booking_confirmation` — the last of the 4 templates. ✅ approved + test-sent 2026-07-27.

**P2 — security follow-ups (from the review)**
- [ ] **#9:** update the **mobile app** to send `razorpay_order_id`/`razorpay_payment_id`/`razorpay_signature` to `/api/bookings/upgrade/` (the old bare `payment_id` now returns 400).
- [x] **SMS-send abuse** protection on `RequestOTP` — per-number **daily send cap** (10/day, atomic `add`+`incr`), returns 429 past the cap. Test `test_daily_send_cap_blocks_sms_flood` (22/22 pass).
- [ ] Toward 10/10 (remaining): move cache to **Redis** (needs a Railway Redis addon — the `CACHES` block is currently `DatabaseCache` despite the "Redis" header comment), raise the **6-char** password floor.

**P3 — polish (optional)**
- [ ] Reword the approved `doctor_unavailable` Meta body to drop "Dr." (cosmetic consistency with the app).

---

## 2026-07-26 (session 2) — Ticket download, "book for someone else", OTP cap, show-password

> Spans **three** repos: this website, the backend (`backend/`), and the **mobile app**
> (`~/Desktop/app /Tokenwalla`, remote `tokenwalla.app.git`). Mobile changes are tracked
> in that repo, noted here for cross-reference.

### 1. Book for someone else  ← NEW feature
Account holders can book an appointment for another person (**name + phone**).
Notifications still go to the account holder; the **hospital** sees the beneficiary.

| Layer | Change | Status |
|-------|--------|--------|
| Backend | `Booking.booked_for_name` / `booked_for_mobile` + `patient_display_name/mobile` props (migration `0009`) | ✅ |
| Backend | `_handle_new_booking` reads/validates `bookedForName`/`bookedForMobile`; serializer surfaces `patient_name`→beneficiary, `patient_mobile`, `is_for_other` | ✅ |
| Backend | QR-scan result, "in consultation" message, and `hospital_new_booking` WhatsApp show the beneficiary | ✅ |
| Website | `Payment.js` toggle + name/phone fields + validation; `MyBookings.js` "For <name>" chip + ticket uses beneficiary | ✅ |
| Mobile | `payment.tsx` toggle (`Switch`) + fields + validation; `my-bookings.tsx` "For <name>" tag | ✅ |
| Tests | `BookForOtherTests` — 4 cases (beneficiary stored, self fallback, mobile-without-name ignored, serializer) | ✅ |

**Decisions:** fields = name + phone; notifications → account holder only.

### 2. Downloadable appointment ticket  ← NEW feature
- **Website:** `services/downloadTicket.js` renders a PNG ticket (token + details + QR)
  via `QRCodeCanvas` + canvas (no heavy dep — `react-dom/client`, ~+5 kB). Buttons on
  `BookingToken.js` (confirmation) and `MyBookings.js`.
- **Mobile:** `my-qr.tsx` + `booking-token.tsx` capture the card with `react-native-view-shot`
  and open the share sheet via `expo-sharing`. i18n key `download_ticket` in en/hi/te/kn.
  `my-bookings.tsx` — per-booking "Download Ticket" button that snapshots a dedicated
  **off-screen ticket view with a QR** (the list cards have none) and shares it. No new deps.
  ⚠️ **Needs a dev-client/EAS rebuild** (native modules).

### 3. OTP daily SMS-send cap (security)
- Per-number **daily send cap** (10/day, atomic `add`+`incr`) on `RequestOTP` → 429 past cap.
  Test `test_daily_send_cap_blocks_sms_flood`.

### 4. Login show/hide password toggle
- `Login.js` + `authStyles.js` — eye toggle on the patient login password field.

**Tests:** `python manage.py test tokenwalla.tests_security` → **26/26 pass**.
**Website:** `npm run build` → Compiled successfully. **Mobile:** `tsc --noEmit` → 0 errors.

> ⏭️ Not done: runtime end-to-end test of the payment/book-for-other flow on each platform;
> notify-the-beneficiary option; rebuild the mobile dev client for the download + book-for-other UI.

---

## 2026-07-26 — Security review + "Dr." cleanup + WhatsApp notifications

### 1. Security review fixes (all committed in `558c77e`)

A max-effort code review of the last commit surfaced 15 findings; 2 extra
hardening items were added on request. Status below.

| # | Area | Issue | Status |
|---|------|-------|--------|
| 1 | OTP | Login endpoints could burn a victim's in-flight OTP (DoS keyed on phone number) | ✅ Fixed |
| 2 | OTP | Attempt-cap counter was non-atomic (brute-force race) | ✅ Fixed (atomic incr) |
| 3 | OTP | `hmac.compare_digest` crashed (500) on non-ASCII input | ✅ Fixed (byte-safe) |
| 4 | Payments | `payment_id` reuse was a TOCTOU check with no DB uniqueness | ✅ Fixed (dedicated field + partial unique index, migration `0008`) |
| 5 | OTP | Shared 5/min throttle 429'd normal logins / NAT-locked users | ✅ Fixed (`otp_verify` scope, 30/min) |
| 6 | Payments | Queue upgrade overwrote the booking's original payment fields | ✅ Fixed (separate `queue_payment_id`/`queue_order_id`) |
| 7 | Payments | Queue price duplicated in two files (drift risk) | ✅ Fixed (shared `payments/razorpay_utils.py`) |
| 8 | Payments | `int(order amount)` could 500 on a None amount | ✅ Fixed (`or 0`, inside try) |
| 9 | Payments | Upgrade endpoint contract change breaks legacy clients | ⚠️ **Skipped (intentional)** — see Action Items |
| 10 | Payments | Razorpay verify logic duplicated from `VerifyPaymentView` | ✅ Fixed (shared helper) |
| 11 | Tests | No test for successful/mismatch/reused queue upgrade | ✅ Fixed (3 new tests) |
| 12 | Frontend | "Dr." removed in 2 spots only → inconsistent | ✅ Fixed (full sweep, see §2) |
| 13 | Config | `DEBUG` default flipped to False with no template | ✅ Fixed (`backend/.env.example`) |
| 14 | Tests | Shared LocMemCache without `cache.clear()` (flaky throttle) | ✅ Fixed |
| 15 | Cleanup | `_register_otp_failure` dead return value | ✅ Fixed |
| H1 | Access | `create-admin` used non-constant-time key compare + no throttle | ✅ Fixed (constant-time + `admin_setup` 10/hr throttle) |
| H2 | Access | Any hospital could edit/delete another hospital's doctor | ✅ Fixed (per-hospital object ownership) |

**Tests:** `python manage.py test tokenwalla.tests_security` → **21/21 pass**.
**Security posture:** ~**9/10** (see §4 for what's left).

### 2. "Dr." prefix removal — app-wide consistency

Doctor names now render **without** a hard-coded `Dr.` prefix everywhere the user
sees them (names may already include a title). Committed across
`d56d4f9`, `93aa415`, `ec6ed76`.

- **Patient UI:** Hero, AllDoctor, BookingToken, BookingQR, DoctorsDetails, Payment, MyBookings.
- **Staff UI:** hospital dashboard, QR scanner, admin doctor table + edit modal.
- **Prose/toasts/payment descriptions:** cancel & reschedule dialogs, Razorpay descriptions, share text, availability + delete toasts.
- **i18n demo card:** en / hi / kn / te.
- **Backend:** `Doctor.__str__`, admin force-delete action, `force_delete` API message, push-notification bodies; add-doctor placeholder `"Dr. John Smith"` → `"John Smith"`.
- **Left on purpose:** image `alt` text (non-visible), and announcement *example* placeholders (hospital-authored prose, e.g. "Dr. Ravi on leave Friday").

### 3. WhatsApp notifications

Backend already sends templates by name (see `backend/notifications/whatsapp.py`);
text lives in **Meta**, code only fills the `{{ }}` at send time. Doc of record:
`backend/notifications/WHATSAPP_TEMPLATES.md`.

| Template | Purpose | Meta status |
|----------|---------|-------------|
| `doctor_unavailable` | Patient: doctor unavailable, free reschedule | ✅ **Approved** |
| `hospital_new_booking` | Hospital team: new booking (now incl. patient **mobile**) | 🕒 Submitted (reworded to sentence form to pass review) |
| `booking_confirmation` | Patient: booking confirmed | ⬜ Not yet submitted (no body drafted yet) |
| `appointment_reminder` | Patient: ~2h reminder (cron) | ✅ **Approved + verified sending** (test `message_id` received 2026-07-26) |

- Added patient mobile as `{{3}}` in `hospital_new_booking` (`b5a7b27`).
- Reworded `hospital_new_booking` to sentence form — Meta's auto-review rejects
  variable-heavy `Label: {{n}}` bodies; the word "Token" trips the OTP classifier (`3f0610c`).
- Added `python manage.py send_test_whatsapp <mobile> [--template ...]` to verify
  credentials without a real booking (`77ca692`).
- Env: `WHATSAPP_PHONE_NUMBER_ID` + `WHATSAPP_ACCESS_TOKEN` reportedly set.

---

## 4. Action items / still pending

**WhatsApp go-live**
- [x] `WHATSAPP_ACCESS_TOKEN` + `WHATSAPP_PHONE_NUMBER_ID` set on the server; services redeployed.
- [x] Test send verified — `send_test_whatsapp ... --template appointment_reminder` returned a `message_id`.
- [x] `appointment_reminder` approved and sending.
- [x] Cron service Config File path fixed to `/backend/railway.cron.json` (Root Directory `backend`); deploy succeeds.
- [ ] Verify the token is a **permanent** System-User token (not the 24h temp one) so it doesn't expire.
- [ ] Confirm the cron actually fires: cron logs show `Reminder run complete`, and a real ~2h booking lands (WhatsAppLog `status=sent`).
- [ ] Get `hospital_new_booking` **approved** (submitted, sentence form).
- [ ] (Optional) Draft + submit `booking_confirmation`.

**Security follow-ups**
- [ ] **#9:** Update the out-of-repo **mobile app** to send `razorpay_order_id`/`razorpay_payment_id`/`razorpay_signature` to `/api/bookings/upgrade/` before deploying (old bare `payment_id` now returns 400).
- [ ] Toward 10/10: move cache to **Redis** (fully-atomic OTP counter), raise the 6-char password floor, add SMS-send abuse protection on `RequestOTP`.

---

## Commit log (this session, on top of `bb4eeb6`)

| Commit | When | Summary |
|--------|------|---------|
| `77ca692` | 2026-07-26 00:55 | Add `send_test_whatsapp` management command |
| `3f0610c` | 2026-07-26 00:44 | Reword `hospital_new_booking` to sentence form (Meta review) |
| `b5a7b27` | 2026-07-26 00:33 | Include patient mobile in `hospital_new_booking` |
| `ec6ed76` | 2026-07-26 00:31 | Drop "Dr." in add-doctor placeholder + backend renders |
| `93aa415` | 2026-07-26 00:26 | Sweep remaining "Dr." (prose, toasts, payment, i18n) |
| `d56d4f9` | 2026-07-26 00:15 | Drop "Dr." in staff dashboards |
| `558c77e` | 2026-07-26 00:10 | Security-review fixes (OTP, payments, access control) |

## How to verify

```bash
# Backend security regression suite
cd backend && python manage.py test tokenwalla.tests_security

# Django config / migration state
python manage.py check
python manage.py makemigrations --check --dry-run

# Fire a test WhatsApp (needs env vars set)
python manage.py send_test_whatsapp 9XXXXXXXXX --template doctor_unavailable
```
