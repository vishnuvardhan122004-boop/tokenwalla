# TokenWalla — Roadmap

**The single source of truth for what happens next.** `/start` reads the top of
**Now**. `/wrap` updates it. If work isn't written here, the next session won't
know about it.

Sessions are ~3 hours. Each item below is sized to fit one, and ordered so that
the things that can lose money or break a live booking come first.

- **Last updated:** 2026-12-05 (walk-in sign-in hint). **#434 (`252a44a`) merged: the desk's walk-in success box now tells staff the patient can sign in at tokenwalla.com with their mobile (OTP) to follow the queue and pay the ₹11. No API, money or login change; nothing for the app. Checked in code: a walk-in makes a password-less account, web sign-in is OTP-only, My Bookings shows the ₹11 card, and a walk-in never earns the staff incentive (`platform_fee > 0` rule). Not seen live.** Before that: 2026-12-05 (night wrap, docs only). **Nothing new in code: #431 (`ff88d2f`) merged and `/health/` reads `ff88d2f7`; both repos have 0 open PRs. A "Monday 7 Dec / tomorrow" checklist for Vishnu sits above the evening order block (backups first, then Daily Ops, `LIVE_QUEUE_PAID`, items 113 and 107, the app release).** Before that: 2026-12-05 (night). **Silent failures LIVE in one merge (#430 → `54b691c`, `/health/` `54b691c9` checked): Daily Ops now warns about refunds Razorpay refused that patients were promised, a stopped reminders cron and WhatsApp failing for everyone; "Paid, no token" lists the refunds owed with Mark refunded; admin Hospital Staff has a search box. The production Postgres has NO backups (re-read 16:44 UTC), which is Vishnu's to switch on, first.** Before that: 2026-12-05 (evening wrap). **Three more practical gaps found by surveying every panel, LIVE in one merge (#428 → `036f6be`, `/health/` checked): the hospital desk can Remove a mistaken walk-in (no No-show on the record), changing a doctor's slots or days tells the patients booked on what went and lets them move free, and the admin can cancel a booking from Reports (item 113, carrying 111 walk-ins in arrival order and 112 closed weekdays; #424 and #426 closed as superseded). App half: tokenwalla.app#171 merged 2026-12-05 16:45 UTC (`f6fc74e`), in no build, so it ships in January's first release.** Before that: 2026-12-05 (late wrap). **Walk-ins out of admin Reports and the desk's walk-in form asks no time (items 106, 107, #416 live; app #168 merged, no build).** Before that: 2026-12-05 (wrap). **App 1.16.0 (vc67) is LIVE on Play, December's 2nd and last release, with `APP_LATEST_VERSION=1.16.0` (read back). It ships the app half of item 104 (₹11 live-queue unlock, walk-in age, day number: app #164; TV screen, Send booking link, Profile's map-pin warning: app #165), the search and family-ticket work of 101/102 (#163) and the slot refresh (#161). No more store releases in December without Vishnu's go-ahead. `LIVE_QUEUE_PAID`'s value is still unrecorded.** Before that: 2026-12-02 (templates). **Vishnu set `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED` (item 94) and `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR` (item 96) on the Railway API and redeployed; he also changed the Fast2SMS key, so the leaked one is dead. Both templates seen Active at Meta; `SENTRY_DSN` and the staff weekly template found already on the crons.** Before that: 2026-12-02 (late wrap). **Three more "where do we get stuck" fixes, LIVE in one merge (#400 → `6e23702`, `/health/` and the live bundle checked): a patient at a hospital that recorded nobody that day is no longer WhatsApped "no-show, no refund" (100); paying twice for one slot is refused at create-order, a late-approved second payment is left uncaptured and a captured one refunded (101 #4); a family booking offers "Send ticket to <name>" and a no-show reads "Not checked in" (101 #5, #2); search takes "skin doctor", "kanti doctor", "కంటి డాక్టర్" without over-matching, and sign-up takes "K. Ramesh" and Telugu names (102). App half merged (app #163 → `3231b32`) for December's 2nd release. Nothing open in either repo.** Before that: 2026-12-02 (wrap). **More "paid, then refused" bugs hunted after 98: a paid reschedule fee is now refunded if the booking stopped being Confirmed while the patient paid, and a reschedule slot counts from when Pay was tapped (item 99, #396 → `87bafc6`, LIVE on `/health/`). Item 98 (#395 → `ced4ca7`) and 97 are live; vc66 (1.15.0) is live on Play. Nothing open in either repo besides this wrap. Top risk: whether Razorpay refunds work at all (Vishnu's own 98 test got the refund-FAILED message).** Before that: 2026-11-30 (evening wrap). **A new hospital hears back (item 94), merged: approving a sign-up WhatsApps the hospital (template `hospital_approved`, submitted to Meta, In review; sends nothing until Vishnu sets `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED` once it is Active), and Daily Ops lists sign-ups waiting (#386 → `1005225`). Six new slash commands: `/flag`, `/see-it`, `/red-check`, `/app-release`, `/fix` (#384 → `7abeaf9`) and `/vishnu` (#385 → `9b0c65c`). A 7-day log check (Vercel, Railway API, both crons) found nothing to fix.** Before that: 2026-11-30 (wrap). **Staff incentive pays named staff only (item 92), LIVE: the front-desk person boxes are gone from Payments on the website (#378) and in the app (#156, ships in 1.15.0), the payout cycle stays, and migration `hospitals/0023` copied each saved front-desk person into Staff (#379 → `2eb983f`, `/health/` → `2eb983ff`). The 1.15.0 preview APK was tested on Vishnu's phone (Oppo, over USB): patient and hospital screens fine. Three fixes from that check: app #157 (tab icons, merged) and web #380 (home doctor cards, footer badge, open). App `main` `2779390` passed every release check; vc66 is to be built on 1 December as December's 1st release.** Before that: 2026-11-28 (wrap). **A cleaner website (item 89): slice 1 LIVE (#366 → `f4d6fbe`, seen in the live bundle), slice 2 LIVE (#369 → `46085b9`: doctor page, checkout, token page; display only; seen in the live bundle 14:07 UTC); slices 3–5 written down, not started.** Also merged 28 Nov by another session: #367 (home hospital tiles open `/hospital/<id>`, 74c) and #368 (item 90; app #152, Expo SDK 55). App #150, #151, #152 merged, in no build. Nothing open in either repo. Before that: 2026-11-27 (later wrap). **Ponytail audit of both repos (item 88): the app cleanup is app #151, CI green, open for Vishnu (−1,170 lines; the hospital forgot-password screen now reuses the patient one); the web list (~300 lines, 3 packages) is written down, not started.** Before that: 2026-11-27 (wrap). **Influencers get a WhatsApp when admin marks them paid (item 81, #364 → `33824b7`, LIVE on `/health/`); template `influencer_payout_paid` submitted to Meta by a session, In review. Seen Active at Meta the same day: `staff_incentive_paid`, `staff_incentive_weekly`, `doctor_arrived`.** Before that: 2026-11-26 (wrap). **Priority seat: TokenWalla's 5% on top, paid by the patient, rounded to the rupee (item 86), LIVE: #356 → `deac158`, the old-price fallback removed in #359 → `9e8c654` (`/health/` checked); app form #149 merged in no build. The API had not deployed since 25 Nov 08:38: `WALK_IN_ENABLED=flase` failed every build; set to `false` (walk-ins OFF) on Vishnu's word, 13:49 UTC. GitHub billing fixed; both repos PUBLIC.** Before that: 2026-11-25 (audit wrap). **Audit before promotions found nothing broken; vc65 (1.14.0) built and UPLOADED to Play by Vishnu; web #352 and #353 live (`293a4fe`); nothing open in either repo.** Before that: 2026-11-25 (wrap of the 24 Nov night session). **CI is blocked in both repos by GitHub billing**: since ~10:40 UTC 24 Nov every job "fails" in 2–3 s with "The job was not started because recent account payments have failed…" (Vishnu's fix, GitHub Billing & plans; Railway holds API deploys until CI runs). Open, all passing locally: web #349 (another session's 85d wrap), #350 (named-only incentive banner), this wrap; app #144 (each doctor's own booking cutoff, invisible Today count) and #145 (banner, app half). Before that: 2026-11-24 (wrap). Everything built today is LIVE (web `main` `9d63911`): self check-in (switch `SELF_CHECKIN`, still `off`), Share my queue (own and family tokens), web reward card, empty hospitals hidden, promo codes ×5 with uses left, a push per self check-in, Google's shop wording. Google "asked again" is closed. App `main` `bb44934` carries #136–#142, all waiting for **vc65** (not built; it would be November's 5th upload, approved by Vishnu). Nothing open in either repo. **Top risk unchanged: Razorpay's refund block** (see Now). Before that: 2026-11-22 (wrap). **Item 14b DONE ten days early:** the three Railway config files are deleted (#329) and the API, reminders cron and payouts cron run from dashboard settings, each proven in its log. Found and closed on the way: an old dashboard pre-deploy that reset user `9999999999`'s password (replaced; the user doesn't exist), and `STAFF_INCENTIVE_ENABLED` missing on both crons (added as a reference to the API's value; nobody owed). **App 1.13.0 (vc64) is live on Play**, with `APP_LATEST_VERSION=1.13.0`. Web `main` `570ec0d`, app `main` `6a73931`; nothing open in either repo. **Top risk now: whether Razorpay's refund block is lifted is unknown** (see Now).
- **Before that:** 2026-11-21 (wrap). **Web + app cross-check: 4 bugs fixed (refund wording on both, the app's early "Head to the clinic", fake admin support numbers), dead code removed. Web LIVE (`/health/` → `0b8780a3`), app #134 merged in no build.** Nothing open in either repo. **Top risk is Vishnu's: item 14b, Railway's 2026-12-01 deadline (10 days).** Before that: 2026-11-20 (wrap). **Front-desk walk-ins are back and ON: `WALK_IN_ENABLED=True` (Vishnu, Railway), Add walk-in seen on a live hospital dashboard. The cancel toast now says the real refund. All live (`/health/` → `a6286ee4`).** Merged today: #314 (money-path walk + toast fix, items 83/84), #315 (walk-in flag, item 50), #316 (WORKLOG). Open: web #311 (unused code, CI green, waits on Vishnu), app #131 (RELEASING tally). **Next is a field step, not code: one full day at Sri Sarwodhaya with every patient on a TokenWalla token.**
- **Before that:** 2026-11-17 (later). **Item 75 is live: the unrequested OTPs to Vishnu's brother came from Google Play's test robots using his number as the App access login. #284 merged and `OTP_NO_SMS_NUMBERS` set by Vishnu; Play Console App access not changed yet; one log line still to see.**
- **Before that:** 2026-11-17. **Item 74 (search discoverability) is LIVE (#279 → `7dcd6ad`); four steps are Vishnu's.**
- **Before that:** 2026-11-16 (end of day). **Medical stores are live (item 72d, web #274 → `6650f03`); nothing is open in either repo.** **App vc60 / 1.11.0 is built (2026-11-16, November's 3rd release on Vishnu's go-ahead) and waits for his Play upload:** it carries app #110–#114, including the shop link (#113). Item 73 (#275, another session) also merged today. **Top risk is unchanged: the Railway 2026-12-01 deadline (item 14b, Vishnu's).**
- **Before that:** 2026-11-14 (end of day). **Open: web #270 (docs, CI green), app #111 (axios) and app #112 (text overflow on phones), all waiting on Vishnu.** Web #269 (UI audit + security) is merged and live (`5dec7e7`). See the top of Now.
- **Previously:** 2026-11-08 (end of day). **Everything open is merged; nothing is open in either repo.** Today after the security review:
  web #226 (doctor photo viewer, hospital number on the token), #220, #236 (staff incentive never paid for the flag-off window), #237 (ROADMAP 67:
  inactive accounts can't log in), #238 (item 60's stranded follow-up: payout cycle, staff phone, dashboard, paid WhatsApp; `hospitals.0019`),
  #239 and app #83 (staff-incentive copy), #240 (docs). Vishnu deleted `ADMIN_SETUP_KEY`. Counts on `main` `3a7f3c9`: backend **1131** (3 skipped),
  web **428**, app jest **662**. **Top of Now is still item 57 (rotations, Vishnu's).**
- **Previously:** 2026-10-29 (end of day). **The clinic QR poster (item 58) is LIVE and the app mirror of book-ahead
  (item 53 slice 8) is built.** Web **#209** (`655c96d`: the Railway notice, the misuse checks, the specs for items 58 and 59) and **#210**
  (`6f90f65`: `/poster/doctor/:id` and `/poster/scan/:id`) merged on 2026-10-29 (09:43 and 09:58 UTC). The live API's `/health/` says
  `6f90f65d`, and `https://www.tokenwalla.com/poster/doctor/12` renders the poster on the real site. App **#76** (`45288c1`, the Poster
  screen) merged 10:06 UTC and is in no build; app **#77** (`0f30760`: a *Book ahead* choice on the doctor form and the test editor, and date
  strips that stop at the provider's window) **merged later the same day and is in no build either**, and web **#211** (`d02822e`, the first
  wrap of the day) merged 10:34 UTC (live API `/health/` → `d02822ea`). **Nothing is open in either repo.** No backend change, no migration,
  nothing on `/api/payment/*`. Counts, **measured on the merged `main` of each repo 2026-10-29:** backend **880** (2 skipped), web **353**
  (57 suites); app jest **634** in **65 suites** with `tsc` clean (613 in 61 before #77). **Found today:** the patient doctor page already had a share menu, on the web and in
  the app, so item 58's spec was wrong to ask for one; Railway emailed us on 2026-10-22 to rotate everything and nothing is logged as rotated;
  Razorpay, GitHub and Meta show nothing odd in the 20 to 22 Oct window (2factor and Cloudinary left unread on Vishnu's say-so); the Gmail
  connector's login has expired. **Not seen:** a poster printed on paper and scanned by a phone, the app's poster or date strips on a device,
  the hi/te/kn wording by a native reader.
- **Previously:** 2026-10-28 (docs only). **Railway's October security incident is now item 57,
  first in Now.** Railway's status page (2026-10-27) and its preliminary report say an attacker was
  inside its systems from 2026-10-20 13:58 UTC to 2026-10-22 03:32 UTC and pulled environment
  variables from about 1.85% of workspaces, decrypting a subset. **Whether TokenWalla's workspace is
  one of them is not known:** nobody has looked for a notice from Railway, and nothing was read from
  Railway. Railway's advice is to rotate every sensitive variable; item 57 is that checklist, written
  from the names the backend reads (Razorpay, the database, `SECRET_KEY` which also signs the JWTs,
  `ADMIN_SETUP_KEY`, Cloudinary, WhatsApp, 2factor). No code changed; counts stand (backend **880**,
  web **342**).
- **Previously:** 2026-10-27 (end of day). **The free reschedule now obeys the cutoff and
  the booking window: web #205 → `3fce885`, merged 14:00 UTC and LIVE** (`/health/` →
  `3fce885a` about two minutes later; 4 of 4 PR checks green). `PATCH
  /api/bookings/reschedule/<id>/` (the free move for a booking flagged when a doctor went
  unavailable) checked neither the start-time cutoff nor `max_days_ahead`: a patient could be
  moved into the past, into a slot starting in minutes, or past a doctor's window, and a
  malformed `date` raised an unhandled error (a 500). The two rules now live in
  `check_slot_timing` (`bookings/capacity.py`), which `check_slot_available` also calls, so
  there is one definition; a refusal is a 400 `{message}` before anything is written, so the
  one-time waiver survives. No migration, `/api/payment/*` untouched, and the app needs no
  change (`RescheduleModal.tsx` shows the message and returns to slot choice). Backend **880**
  (2 skipped; +7 in `bookings/tests_free_reschedule.py`, 5 of them red on the old source), web
  **342** (55 suites). **Also done today by Vishnu:** `APP_LATEST_VERSION` is `1.7.0` on
  Railway (`/api/app-version/` read 2026-10-27, `min_version` still empty) and app #71 is
  merged; **nothing is open in either repo.** **Found:** GitHub's API answers 403 "Upgrade to
  GitHub Pro or make this repository public" for branch protection on the app repo, so "mark
  the app's CI check required" may not be possible on this plan. **Not seen:** the free move
  against a real flagged booking or on a device; the book-ahead picker and date strip in a
  browser. **Then checked read-only in Vishnu's Chrome (2026-10-27):** both item-49 WhatsApp
  templates are **Active** (Utility) on the Tokenwalla account, so the Railway switch-on is
  unblocked; and Google now lists `/doctors/hindupur` and the doctor pages (TokenWalla at #9 and
  #6 on the two Hindupur searches, was not on page 1). Still open: the apex is a 307, and the
  Business Profile phone and SMS-chat edits are still pending. See Now items 2 and 3.
- **Previously:** 2026-10-27 (earlier). **Slice 4 (book-ahead), the "Add walk-in" removal and the
  city question are merged and LIVE on the website; the app halves are merged and in no
  build yet.** After the last wrap (#199), four more PRs merged on 2026-10-26: web **#200**
  → `eb11985` (09:28 UTC, slice 4), #201 → `f5aace8` (docs), **#202** → `8a0e04f` (13:10,
  walk-in button removed) and **#203** → `14baacc` (13:42, the city question); app **#74** →
  `3d3b20f` (13:13) and **#75** → `76ad63e` (13:42). **Checked live 2026-10-27 (read-only):**
  `/health/` → `14baaccd`; the public `/api/doctors/` returns `max_days_ahead` (null), so
  migration doctors `0020` has run (scans `0005` not checked); the site serves
  `main.8296ce4e.js`, which has the city question ("looking for in") and no "Add walk-in".
  `/api/app-version/` still says `1.6.1`. Counts: backend **873** (2 skipped), web **342** on
  `main` (CLAUDE.md; #202 −5, #203 +6), app jest **598** (58 suites) from #75's PR body, not
  re-run here. **Not seen:** the book-ahead picker and date strip in a browser (only jsdom
  tests), the live city question on a phone, its hi/te/kn wording, any app half on a device.
  The only open PR in either repo is app #71. This wrap is docs only.
- **Previously:** 2026-10-26 (before slice 4 and the evening PRs). **The home page, a visible city button and a
  sign-up popup (item 56): all merged, and the website half is LIVE.** Web **#196** →
  `928edb6`, **#197** → `712cf15` (the popup) and #198 → `d8df857` (the first wrap),
  merged 08:46, 08:55 and 08:56 UTC, then #199 → `586b75c` (the second wrap, 09:21); CI green on each push; `/health/` → `d8df8573` (no
  backend changed). The production site serves `main.1d769da6.js`: "Choose your city"
  is in it, "2,400+" and "thousands of patients" are not, and its lazy chunk
  `100.6b6296d3` carries the popup ("Wrong number? Change it"). **The app's home (#72 →
  `bf45d49`) and sign-up sheet (#73 → `7346e05`) are merged and in no build yet.** The
  home page no longer says "2,400+ tokens", "94% on-time", "4.8 rating" or "thousands of
  patients" (none was true), and opens on a **Choose your city** button, then hospitals
  and doctors. Web **327** (52 suites) on `main`; app **592** (58 suites) on `main`, the
  first run of #72 and #73 together: `tsc` clean, `expo lint .` 0 errors. **Not seen:**
  the live site on a phone or with real photos, and the popup's journey on the live site
  (it has only run against a stub API; a real run sends an SMS and makes an account).
  Slice 4 (book-ahead) is PR #200: through `/ship`, CI green; Vishnu keeps the 6-day cap and will look at the form once, then merge it; see Now item 3.
- **Previously:** 2026-10-25 (evening). **Showing up in Google (item
  55): web #193 and #194 are live** (`c8a05f6`, `9fb3c5e`; `/health/` →
  `9fb3c5ea`). A share image that exists, a square favicon, honest structured
  data, a canonical per page, `/doctors/hindupur`, and a sitemap of 35 URLs
  (every doctor). Search Console is clean (sitemap resubmitted, indexing
  requested for four pages) and the Business Profile is tidied (duplicate
  removed; description, services, booking link, photos, a post and four review
  replies submitted, **all pending Google's review**). Web 304. **What is not
  known yet:** whether Google lists the new pages; TokenWalla is not on page 1
  for "doctor appointment hindupur" today. Slice 4 (book-ahead) is committed
  locally as `b31c4c3`, **not pushed**.
- **Earlier today:** 2026-10-25. **App 1.7.0 / vc53 is built and out; the
  app is level with the website.** Built 2026-10-24 23:54 IST from app `main`
  `8dc364e` (EAS `386604c3`, same keystore as vc44 to vc52; `.aab` SHA-256
  `3410d10f…d594`). Vishnu updated to it and checked it (what he tried is not
  recorded). It carries app #67 (Services → Tests freeze fix), **#68** (test
  search, tests-first browse results, instructions on the token, select mode
  with bulk edit and delete, CSV import, name/type suggestions, GST receipt),
  #60, #61, #63, #64, #65 and #66. October is at **6 production builds**
  (vc44, 45, 50, 51, 52, 53), the 6th on his explicit request. The app repo now
  has CI (#69). **Still open: `APP_LATEST_VERSION` is `1.6.1` on Railway**
  (`/api/app-version/`, checked 2026-10-25); set it to `1.7.0`. Web #189 and
  #191 are merged (`28481d7`, `2af16c9`).
- **Previously:** 2026-10-24 (web, before the app release). **Select mode on a centre's tests list is
  LIVE: web #188 → `1b506c5`**, merged 12:22 UTC with all 4 PR checks green;
  `/health/` → `1b506c58` (the Vercel production site not checked). On *Your
  tests*, **Select** → tick, **Select all**, then **Edit** (price, listed/hidden,
  days, time slots, prep note) or **Delete** (a test with bookings is set to
  Hidden instead). Two additive endpoints, no migration. Backend 847 / web 286.
  Web #189 (the refund for a payment captured on a test or doctor deleted
  mid-checkout) and #191 (selections over 300) have since merged. **"Hidden" does
  not hide a test from patients** (item 54). The app got all of this in 1.7.0.
- **Previously:** 2026-10-24 (latest, before #188). **Item 53 slice 3 is LIVE: web #186 → `69e868e`**, merged 09:38 UTC with CI green on the PR first; `/health/` → `69e868e0`, all 24 live doctors return the new `instructions` key (migration `0019` ran), and the live bundle carries "Instructions for patients" and "Before you come". A doctor can write instructions for patients (dashboard doctor form); the token page shows them, and a test's existing prep, in a **Before you come** box. Additive: one column, one new `instructions` key on the `/verify/` booking object and `/bookings/my/`. Backend 831 / web 271. **Slice 4 (book-ahead window) is next.** App #66 and web #176 are both merged. Not yet seen in a browser: the doctor form's new field.
- **Previously:** 2026-10-24 (later). **Item 53 slices 2a and 2b were LIVE:
  web #183 → `82307cd` and #184 → `0d65012`**, merged 07:11 and 07:21 UTC;
  `/health/` → `0d650129`, and the live website bundle carries the new
  strings. A centre's test menu past 5 tests gets a search box (the patient
  page and the dashboard's "Your tests"); the test form gets a **Search
  words** field (`Scan.keywords`, which the form never sent before); and the
  Scan Centres / Blood Tests browse tabs list matching **tests** first,
  cheapest first, each opening on the centre page via `?scan=ID`. Website
  only, no API change, no migration; web 264 / backend 822. **Slice 3 (token
  instructions) is next.** The app mirror of 2a / 2b does not exist yet
  (slice 8).
- **Previously:** 2026-10-24 (earlier). **Item 53 slice 1 is LIVE: web #181 →
  `3f867cc`**, merged 2026-10-24 06:35 UTC; `/health/` → `3f867cc9` (Vercel
  not checked). All days + quick-hours buttons on the doctor and test forms and
  a tighter hospital queue; website only, no API change, no migration; web 245 /
  backend 822. **App mirror open: tokenwalla.app #66** (queue, quick hours,
  All days; jest 408, no build made), rides November's builds. Item 53 records
  Vishnu's whole batch of eight asks as eight slices.
- **Previously:** 2026-10-16 (**seventeenth session**). **Website + API
  live at `main` `785101e`** (`/health/` → `785101e4`; CI green 14:48:43 UTC;
  the switch's `tw_scan_auto_confirm` is in live chunk `655`). Merged today:
  web **#167** → `c1039b6` and **#168** → `785101e` (item 51: a correct QR
  scan marks the patient In Consultation by itself; per-device switch,
  default ON); app **#61** → `71da461`, rides November's first build. #168
  carries a commit stranded on #167's branch by a merge mid-push.
- **Previously:** 2026-10-16 (**sixteenth session**). **Website + API live
  at `main` `fae1f18`** (`/health/` → `fae1f188`; CI green 10:52 UTC; walk-in
  form in live chunk `655.bd8d1d45.chunk.js`). Merged today: web **#164**
  (item 49: priority WhatsApp confirmation + "Book again" link, **inert**
  until Meta approves) → `d8e4505`; web **#165** (item 50: front-desk walk-in
  token) → `fae1f18`; app **#60** (the walk-in form) → rides November's
  first build. Two templates submitted to Meta from Vishnu's Chrome, **In
  review**.
- **Previously:** 2026-10-16 (**release session**). **App vc52 / 1.6.1
  LIVE on Play** (later the same day; `APP_LATEST_VERSION=1.6.1` verified,
  app #57 merged). Built (EAS `78433737`, FINISHED) from app `main` `6a932e6` (#59): it
  carries #58, the hospital list. October's **5th** production release, on
  Vishnu's go-ahead in session. **Store upload is his, pending.** vc51 was
  uploaded 2026-10-15 (his word), so item 36 is closed. Website untouched:
  still `fc33fbd`.

- **Previously:** 2026-10-15 (**fourteenth session**). **Website live
  at `main` `c9751da`** (site `main.2815dfcf.js` → `main.0a84b22a.js`); the
  API didn't redeploy (both merges website-only; `/health/` still
  `7ab67b61`). Merged today: web **#158** (hospital dashboard on phones),
  web **#159** (every other page on phones; fixes an invisible menu button,
  a phone-unusable admin panel and a cut-off doctor booking section) and
  app **#58** (Home "Hospitals" stat → hospital list → hospital page with
  its doctors; rides the build after vc51). Items **47** and **48**.
  **Later the same day:** web **#153** (item 44) → `c585666` and **#150**
  (`create_admin_user`) → `fc33fbd` merged; **`/health/` → `fc33fbd0`
  while #150's CI run was still `in_progress`, the sixth time** Railway
  went live ahead of CI (Now #1). That CI run went green at 15:08:44 UTC.
  No web PRs open; app **#57** (docs: the vc51 record) is.

- **Previously:** 2026-10-14 (**thirteenth session**). **Live was still
  `main` `7ab67b6`; nothing merged that day.** PR **#153** (item 44: a block
  from the Django admin signs the user out) has `main` merged in, its
  conflict with #105 resolved onto one helper, and is through `/ship`:
  717 backend (2 skipped) / 191 web. **It waits on Vishnu's merge.**

- **Previously:** 2026-10-13 (**twelfth session**). **Live is `main`
  `7ab67b6`** (web #156, merged 2026-10-12 19:55 UTC; `/health/` →
  `7ab67b61`; site `main.2815dfcf.js`): **priority booking** (item 46). A
  hospital can sell a few "called first in your slot" seats per doctor; it's
  off everywhere until one switches it on. **The queue now orders by slot
  time → priority → booking time for every patient.** App #55 merged
  (`de0edd0`), rides vc51. Railway went live before `main`'s CI finished
  for the **fifth** time (Now #1).

- **Previously:** 2026-10-12 (**tenth session**). **Live was `main`
  `51c7528`** (web #151, merged 09:56 UTC; `/health/` → `51c75280` by
  09:58): **blocking a hospital account now signs its devices out and stops
  their pushes** (item 43). **Railway went live while `main`'s CI was still
  running, the third time** after #143 and #146 (Now #1).
  - **#148 is live** (item 38, doctor page in hi / te / kn): the site bundle
    went `main.b6ef3195.js` → `main.10043d2b.js`. Pass `enabled: true`,
    `num_proxies: 2`.
  - **Found and handed off:** the Django admin's User form can set `status`
    to blocked and skips both the token blacklist and the device sign-out
    (item 44). A separate session is fixing it; its PR isn't recorded here.
  - **#105 now conflicts with `main`** in `BlockUserView.patch`. The
    resolution is in item 43.

- **Previously:** 2026-10-12 (**ninth session**). **Live was `main`
  `f3dd333`** (web #146): **hospitals can see and sign out their signed-in
  devices** (item 42), on web now and in the app from vc51 (app #54, merged).
  - Verified live: `/health/` → `f3dd3330`; unauthenticated
    `/api/auth/sessions/` → 401 (deployed, not 404); site bundle
    `main.b6ef3195.js` with the card in chunk `258.b070f826`; pass `enabled:
    true`; `num_proxies: 2`.
  - **Not provable from outside:** that migrations `users/0004` and
    `notifications/0015` ran. One real hospital login proves it (Now #1).
  - **Deliberate side effect:** every hospital device is sent to login once,
    within a day of the deploy (2026-10-11 20:38 UTC).
  - **Railway again deployed before `main`'s CI finished** (second time,
    after #143).

- **Previously:** 2026-10-10 (**eighth session, second half**). Live was
  `main` `48a8945`, with nothing open from that session.
  - **Web #143** (item 39, `NUM_PROXIES` default 2) is merged and deployed:
    `/health/` → `b8d72432`, `num_proxies: 2`. #111 is closed.
  - **Web #144** (item 38: the scan-centre page and its About panel in hi /
    te / kn) is merged and **live**. The site serves `main.24992fc9.js`,
    which carries the review-fixed strings in all three languages.
  - **#144 was reviewed by four agents** (one per language, plus one for
    completeness). All three language reviewers confirmed the money lines.
  - **Still worth doing:** a native speaker skimming the Telugu.
  - **Side effect:** the doctor page's About panel is now translated too,
    because the doctor page shares it. The rest of that page is still English
    (item 38's next bullet).

- **Earlier the same session** (eighth, first half): live was `7041ea4`. One
  fix shipped to a PR, web #143. 664 backend / 164 web.

  **The rest of the session was a pending-work inventory.** Four read-only
  agents checked every status line in this file against git, gh and the code.
  About a third of the "open" lines were already done. What they found that
  matters: **`feat/booking-chat`**, a 3,566-line feature with no PR and no
  trace on `main` (item 40); **the 14b runbook would have dropped two of the
  four reminder-cron commands** and never covered the API service's
  `railway.json` (fixed in 14b, deadline 2026-12-01); and **October already
  has 2 of 2 app releases**, so vc51 this month needs Vishnu's go-ahead (item
  36). Items 31–41 now sit under **Now**, where the banner already treated
  them. The drift the wrap didn't fix is listed in item 41.

  **The lesson: a status line is a claim, not a fact.** The banner's own merge
  list, three item headers and ten backlog bullets were wrong by the time this
  session read them. Check `gh`, and `git merge-base --is-ancestor <sha>
  14d888a` for "is it in a build", before planning off them.

- **Previously:** 2026-10-10 (**seventh session, continuing the sixth**).
  **Item 29's server gate went LIVE** (`/health/` → `4d34d8b6`). The rest of
  Now was fixed in 9 web PRs (#131–#139), **all since merged and live** (see
  Done, 2026-10-10), and the 4 app PRs (#49–#52) were merged on request.

  **The two never-audited dimensions finally ran** (`Hdashboard.js` and the
  scans feature): 10 findings, 6 adversarially verified by a second agent, 4
  verified by hand after that verifier hit the session limit. **One was
  high:** the hospital's own *Delete doctor* button wiped every Payment, Refund,
  PayoutBatch, DoctorLedger row **and every prescription shared with a
  patient** for that doctor, behind a 204. That's the fifth unguarded path to
  `financial_rows_for` (web #135). All ten are fixed. SCAN-2 was a money-policy
  decision: Vishnu chose "the provider keeps it" (item 35, #139).

  **The lesson, again: a check is worth what it actually runs.** `/ship`'s
  secrets grep read the *staged* diff, empty by the time it runs, so it had
  been printing "clean" over nothing (#138). And the app's `nameOf()` briefly
  called itself after a bulk replace: a stack overflow on first render that
  jest and lint passed and only `tsc` caught. That's why app #52's test
  renders the real screen.

- **Previously:** 2026-10-09 (**sixth session**). **Three security fixes,
  one PR each, all CI-green and NOT merged: nothing from today is live.** Web
  **#130** is item 29's server gate (a hospital can no longer place an order),
  web **#131** is item 31 (app logout now actually revokes), app **#49** is
  item 32 (concurrent 401s no longer log the user out). Item 28 claim 2 is
  **decided**: 404 it, client-first, now item 33.

  **Two things worth carrying forward.** First, the app's request interceptor
  re-reads `access` from storage on every send, *including a 401 retry*, so
  a retry never used the token its own refresh returned. That would have kept
  the logout-DELETE leak alive inside the "fix", and only a test asserting
  *which* token each retry carried caught it. Second, the production guard
  blocks `/ship`'s own secrets grep (item 34).

- **Previously:** 2026-10-04 (**fourth session**) — **nine more audit
  findings fixed and all three PRs MERGED the same evening.** Web **#126** is
  **live and verified** (`/health/` → `399c74ab` = `origin/main`, pass still
  `enabled: true`, 22 doctors / 18 hospitals unchanged, Redis ok,
  `num_proxies: 2`). App **#39** and **#40** are on `main` and **in no build**
  — item 26 now needs a vc48 carrying **four** app PRs, not one.

  **Item 28's queue is 10 of 16 verified, 9 fixed, 1 handed back.** Six left:
  claim 2 (a decision for Vishnu, below), claims 4–7 (WhatsApp) and 15–16
  (i18n, and **15 is the website, not the app**).

  **The two that mattered most.** `also_offers` ticked at hospital
  registration went **ACTIVE and unreviewed** — the comment justifying it
  claimed the approving admin saw the full registration, and the approval card
  rendered no capabilities at all, so it appeared in neither the card nor the
  PENDING queue beside it. And on the app, **"Pick another slot — you will not
  be charged again" was hard-coded English**: a patient who has just been
  charged and been told the slot failed pays twice out of fear if they cannot
  read it. Telugu is the pilot language.

  **⚠️ One behaviour change is now LIVE on production.** A hospital ticking
  "we also do scans" at registration is no longer in the Scans tab until an
  admin approves it. Agreed in-session, and the admin screen already had the
  queue to drain it — but it is new behaviour for every registration from
  tonight, and two tests that pinned the old result were rewritten.

  **Three guards that existed and did not fire, which is this week's actual
  pattern.** `financial_rows_for` already protected the API and User admin but
  was never wired to the two provider admins (2026-10-04, earlier). The admin
  approval card was *assumed* by a code comment to show capabilities and never
  did. And `i18n.keys.test.ts` checks that every key exists in four languages —
  **a hard-coded literal is not a missing key**, so it is invisible to that
  test, to `tsc` and to review. A guard is only worth what it actually
  asserts; `services/i18n.hardcoded.test.ts` now asserts the literals.

  **⚠️ Item 14's stale text is STILL the lesson of the week, now four
  sessions running.** It says the pass is "SERVICE_ONLY doctors only"; false
  since 2026-09-07. The same shape turned up twice more today — the
  registration-capabilities comment and the detail-endpoint comment, both
  arguing from premises that died on 2026-09-06. Prose that reads as current
  is how this codebase actually breaks.

- **Previously:** 2026-10-04 (**third-and-a-half session**) — **the
  coverage-gap audit ran, and five more defects are fixed and merged.** All of
  them landed: web #121, #122, #123 and #124 are **live and verified** (`/health/` → `21674cff`, pass still
  `enabled: true`); app #37 (`aa40864`) and #38 (`6eed727`) are on `main` and
  **not in any build — see item 26, which now says cut a vc48**. The worst of
  them: **the hospital and doctor admin
  delete destroyed every Payment, Refund and PayoutBatch row for that
  provider** behind a green success banner, using a guard that already existed
  and was simply never wired to those two paths. Full detail in **item 28**.

  **16 findings are left and are written into item 28 as tomorrow's queue, all
  UNVERIFIED** — the second workflow lost every one of its 14 verifiers to the
  subagent limit, and today proved a finder's claim is right about four times
  in five. Verify before fixing. Two dimensions never ran at all:
  `src/hospital/Hdashboard.js` and the scans app, so those are unexamined
  rather than clean.

  **⚠️ Item 14's stale text is still the lesson of the week.** It says the pass
  is "SERVICE_ONLY doctors only"; that has been false since 2026-09-07, the app
  believed it for a month, and the same shape turned up again today in the
  WhatsApp template comments (item 28, claim 5). Prose that reads as current is
  how this codebase actually breaks.

- **Previously:** 2026-10-03 (**third session — an audit of all three
  codebases**) — **ten findings, all ten fixed and merged the same session.**
  Web #119 (`905cbb19`) and #120 (`56f66fb0`) are **live and verified** against
  the deployment; app #36 (`3c047551`) is on `main` and **rides the next build
  — note it is NOT in vc47**, see item 26. Full detail in **item 28**.

  **The three that mattered:** the **app was still on the v1 pass rule** and
  hid the Appointment Pass at a FULL doctor, so a credit-holder in the app paid
  the service fee twice while the same patient on the website spent the credit
  (invisible only because no real doctor is on `FULL` yet); **every browse list
  silently stopped at 50 rows** because no viewset overrode the global
  `PAGE_SIZE` and **neither client reads `next`**, so doctor 51 did not exist
  to a patient; and **`PASS_ENABLED` defaulted to True**, a kill switch failing
  open. That last one was the only real risk in the change — flipping it would
  have taken the pass off sale if Railway relied on the default — and the live
  `GET /api/payment/pass/` came back **`enabled: true` after merge**, so the
  variable is explicitly set and the default is never read.

  **⚠️ Item 14's text is now stale** where it says the pass is "v1 SERVICE_ONLY
  doctors only, for both buying and redeeming". That has been false since
  2026-09-07, and believing it is how the app's gap survived a month. CLAUDE.md
  has the current rule.

  **The process lesson, and it cost more than the bugs:** the 13-agent audit
  fan-out **died with every agent reporting `You've hit your session limit`**
  after ~1.1M subagent tokens, returning nothing. The work was redone inline by
  one reader — so the coverage gap in item 28 is real, and re-running the
  workflow over the files it never reached is the honest follow-up, not a
  formality.

- **Previously:** 2026-10-03 (**second session — a live OTP-flood report**) —
  **a real patient-facing complaint, diagnosed from production logs, fixed in
  both repos, and the website is LIVE.** Reported as "my brother is getting
  five to seven OTPs every minute without doing anything." **Every backend cap
  held.** The real rate was **5 SMS in 4 minutes — one per minute — with 13
  requests 429'd in between**, taps arriving every 6-8 seconds. web **#118**
  (`22e9736`) is merged and **verified in the deployed bundles**: 6 of 31 live
  JS chunks on `www.tokenwalla.com` now carry the countdown label, one per
  screen changed. App **#35** (`2e2a2e9`) is merged and **in build 47**.
  **The cause was invisible, not absent.** `RequestOTPView` enforces a 60s
  per-number cooldown and a hard 10/day ceiling; both worked. But every OTP
  button in both repos was `disabled={otpLoading}` only — true for about
  200ms — so the 429 rendered as an ordinary transient error and the button
  came back live immediately. Each tap that landed the instant a cooldown
  lapsed sent a real SMS. One text per minute, for as long as someone kept
  tapping. `useOtpCooldown` now counts down from 60 in the UI, **and starts on
  a 429 as well as on a success** — that second branch is what actually breaks
  the loop, because a 429 means the next tap can only produce another one.
  **Web 6 send sites, app 9** — three more, and two of the app's had no
  `disabled` prop at all (`(hospital)/profile.tsx` and
  `(patient)/edit-profile.tsx` "Resend OTP"). `Hforgotpassword` has two senders
  against one number, so they share a countdown.
  **WARNING: build 47 SUPERSEDES build 46 — item 26 is rewritten for it.** vc46
  does not contain this fix, and Play refuses a duplicate versionCode, so
  uploading 46 would both ship without the fix and burn the lower code.
  **The first answer this session gave was wrong, and the logs are what
  corrected it.** "Five to seven per minute" was read as a sustained rate; the
  10/day cap makes that impossible, so the conclusion was "not this codebase"
  — plausible, and wrong. The actual shape was 5-7 *total* at ~1/minute, which
  the code does by design. **The lesson: get the rate and the sender IDs before
  reasoning from the caps.** `railway logs --service tokenwalla` prints `OTP
  sent via SMS to mobile ...NNNN` per send and `OTP daily send cap reached`
  when the ceiling fires, so the three cases — client retry, SMS-bomber
  service, real incident — are separable from logs alone. Many different sender
  brands means a bomber and nothing here to fix; ~1/minute from our sender
  means the cooldown UI; hundreds/hour from our sender is a real incident.
  **`eas submit` is still blocked, and now confirmed harder than item 26 knew:**
  the Play service-account key is not merely missing from the app root, it is
  **nowhere on this Mac**. A filename sweep of `~` found no `api-*.json` or
  `pc-api-*.json`; the only JSON keys present are three `google-services.json`
  (Firebase/FCM), which the release checklist explicitly says will not work.
  The interactive submit prompts for a path and fails. Manual upload stands.
  **Three production-guard false positives worth recognising.** The hook matches
  command *text*, not intent, so it blocked a `grep` of the hook file for one
  of its own blocked subcommand names, a read-only `gh api` call because the
  deploy platform's name sat in an `echo`, and then **this very ROADMAP edit**,
  because the paragraph you are reading quoted one of those names. Reworded
  rather than bypassed. All surfaced, none worked around.
- **Also 2026-10-03** (**app-config session**) — **Play Console's four
  recommendations on 1.5.1, answered: two fixed, two parked, and one fix BACKED
  OUT after a device test caught it breaking every image in the app.** App repo
  only — nothing in this repo changed. `tokenwalla.app` `main` is **`c038bf8`**
  (PRs #32 + #34) and the **production AAB 1.5.2 / versionCode 46 is built and
  verified**. **The Play upload is Vishnu's — item 26.**
  **What shipped:** `android:screenOrientation` is stripped from MainActivity by
  a new `plugins/withPlayFixes.js` config plugin — Android only, iOS stays
  portrait off app.json's `orientation` — and the two `StatusBar
  backgroundColor` props that called the deprecated `setStatusBarColor` are
  gone. Edge-to-edge already ignored them, so the removal is invisible.
  **The trap, which is why this session was worth a device:** "Optimisation
  isn't enabled" is a real finding — the Expo template passes
  `proguard-android.txt`, which contains `-dontoptimize`, so R8 shrinks and
  obfuscates but never optimises. Swapping in `proguard-android-optimize.txt`
  (#32) does enable it **and breaks expo-image**: `Cannot cast 'DynamicFromMap'
  to 'Either<List<SourceMap>, …>'`, because expo-modules-core resolves view
  props through Kotlin type reflection. Every remote image renders as an empty
  box — **no crash, no stack trace, nothing a code review or the test suite
  would catch.** Backed out in #34. Measured rather than assumed: the optimised
  APK is one 8.41 MB dex, the reverted one is two dex files totalling 12.35 MB.
  **There was no Android SDK on this Mac** — installed one, booted an Android 16
  Pixel 7 AVD, drove the APK over adb, and that is how the image bug surfaced.
  Torn down afterwards at Vishnu's request; the recipe lives in session memory,
  including the one trap that costs a cycle: this Mac's resolver is IPv6-only,
  which the emulator's NAT cannot forward, so without `-dns-server 8.8.8.8`
  every lookup dies and a perfectly good build reads as broken.
  **Then verified on Vishnu's own handset, not only the emulator:** images load,
  the hospital dashboard's doctor WhatsApp field works, rotation is clean.
  **A stale line corrected:** WORKLOG said the store was on 1.5.0 / versionCode
  41. Play has **1.5.1 / versionCode 45** — that is the release its own
  recommendations are addressed to. `APP_LATEST_VERSION` on Railway is still
  `1.5.0` though, confirmed by curl today, so the in-app nag points two
  releases back. Item 26 step 3.
- **Previously:** 2026-10-02 (**feature session**) — **doctors now get
  WhatsApped when a patient books them, and the running-late control goes to
  1 hour.** **Both halves are MERGED**: website+backend #112 (`40635f8`, live on
  Railway + Vercel) and app #30 (`f72c474`, on `main` — **not in a build**, so
  it rides the next EAS release). Full detail in **item 25**.
  **Verified against the live deployment, not assumed:** `GET /api/doctors/`
  returns 200 with 22 rows, so migration `doctors/0016` ran (a missing column
  would 500), and `whatsapp_number` is **absent** for an anonymous caller while
  `mobile` is still served — the owner-gate holds in production and the strip is
  targeted. That is the same one-curl discipline item 17 used for
  `APP_LATEST_VERSION`, and it is available here for the same reason: the
  doctor list is public and read-only.
  **The decision that bought a week: no new Meta template.** The doctor alert
  reuses the already-approved `hospital_new_booking` body, so it ships
  delivering instead of joining the three templates still in review. Only
  legitimate because all seven params mean the same thing to a doctor as to the
  hospital team — `WHATSAPP_TEMPLATES.md` §17 records the two costs and carries
  a doctor-worded replacement that is one env var away.
  **Two bugs found that nobody reported.** (1) The 1-hour button would have
  shipped silent: the delay sender suppresses a second text inside 15 minutes,
  so 30 → 60 would have left every patient believing 30. A growing delay now
  bypasses the guard. (2) `replace(/\D/, "")` with no `g` flag kept only the
  FIRST non-digit, so a pasted `"+91 98765 43210"` became `"91 98765 4"` in the
  Mobile box this feature copied from. **Adding the `g` alone would have been
  worse** — the paste then lands as a plausible-but-wrong `"9198765432"` that
  passes validation, and this field never logs in, so nothing would ever have
  errored and the doctor would simply never hear anything.
  **The process lesson:** jsdom cannot show you a paste. Seventy-four passing
  web tests did not find it; opening the form in a browser found it in two
  minutes. A test that simulates an interaction is not the interaction.
  **Also corrected:** `WHATSAPP_TEMPLATES.md` §16 claimed `doctor_running_late`
  was unsubmitted when item 22 has it Active and proven on a handset since
  2026-09-09 — wrong in exactly the file you read to decide what can be sent.
  Four more headers are wrong the same way; spun out to its own session. The
  test baselines in `/ship` (574/61) and `CLAUDE.md` (495/47) were both stale
  *before* this branch; now **600 backend / 74 web** (app 196).
  **The spun-out template-headers session finished and merged first, as #113**
  (`f58e5c7`, §11–§15 reconciled — it left §16 to this branch, correctly).
  `origin/main` was merged into #112 and the two sets of header edits now
  coexist; suites re-run green after it (600 / 74). **So the merge-order
  warning this bullet originally carried is spent** — recorded because the
  near-miss is the point: two sessions editing the same file is the normal
  case now, and `git fetch` before writing a merge-order note is what caught it.
  **⚠️ Still live: this bullet edits the top of ROADMAP**, which is the
  conflict the **Next** section warns about — #103, #85 and #83 all do too.
  Whichever lands first, take #112's **item 25** and keep both dated bullets.
- **Previously:** 2026-10-02 — **the 2026-09-17 release sequence is
  finished.** App 1.5.0 is live on the Play Store (versionCode 41) and
  `APP_LATEST_VERSION=1.5.0` is set on Railway by Vishnu and **verified against
  the live deployment**, not assumed: `GET /api/app-version/` returns
  `latest_version: "1.5.0"` with `min_version` still `""`, so the nag points
  forward again and the hard block stays off. That endpoint is public and
  read-only (`urls.py:95`), so unlike `PASS_ENABLED` this flag can be proven
  from a one-line curl instead of a human opening a checkout.
  **Item 17 is unblocked but NOT closeable, and today is the start of the
  clock, not the end of it.** The `otp_token_missing:<date>` tally
  (`users/auth_views.py:136`, readable at `/admin` → Rate counters) only begins
  reflecting a 1.5.0 world as installs update, and `APP_LATEST_VERSION` is a
  *dismissible* nag — a 1.4.0 user can decline it indefinitely. Retire the
  `otp_verified` fallback when that counter reads zero across a real stretch of
  days, or accept the cost of setting `APP_MIN_VERSION` deliberately. Do not
  retire it on "1.5.0 has been out a while".
  Shipped alongside: the facility photo viewer on both repos — website #106/#107
  (live), app #29 (on `main`, **not** in the 1.5.0 build, so it rides the next
  one). No `/api/*` change in either.
  **One process lesson, written up in WORKLOG and worth more than the feature:**
  `git log origin/main..HEAD` cannot tell you whether work has landed in a repo
  that squash-merges — the squashed commit has a different SHA, so the branch
  commit reads as unmerged forever. This session trusted it, reported an
  already-live feature as unmerged, and opened a redundant PR that merged as an
  empty commit. Ask `gh pr list --state merged --head <branch>` instead, and
  never sweep with `--state open` alone.
- **Previously:** 2026-10-02 — **both repos shipped, and the app
  registration bug was never the backend.** Website PR #104 merged
  (`720e87d`, live on Vercel); app PR #28 merged (`9d733bf`).
  **Website:** `ScrollManager` in `src/Router/Routing.js` — scroll to top on a
  forward route change, restore the saved offset on back. Before it, tapping a
  doctor partway down `/alldoctor` opened that doctor's page *already scrolled
  partway down*; measured at 375x812, list at 1800 → landed at 1514 of a
  2545px page.
  **Two traps that cost more than the fix.** (1) Bootstrap's reboot ships
  `:root { scroll-behavior: smooth }`, and under it **both**
  `window.scrollTo(0, 0)` and `documentElement.scrollTop = 0` are *silently
  ignored* — sampled for 2s, zero movement. Only `behavior: 'instant'` works;
  the first version of ScrollManager read as obviously correct and did
  nothing. (2) **A programmatic `scrollTo` fires no scroll events in the
  browser-automation harness**, so the saved-position map read empty and the
  back-restore looked broken when it was fine — a real wheel scroll fired
  events and it worked first try. Never conclude from a scripted scroll test
  alone here.
  **The app registration failure: the app was hiding the server's reason.**
  `/auth/register/` is the one auth endpoint that rejects through a
  *serializer*, so it answers `{"mobile":[...]}` / `{"password":[...]}` with
  **no `message` key**; the app read only `message` and fell through to
  "Registration failed. Try again." Compounding it, the app validated
  `length >= 6` only, while the server also refuses all-numeric, common and
  mobile-similar passwords — so `123456` passed locally and died server-side
  with the reason hidden. The website filters client-side, which is why
  **"the website works fine" was the clue, not a counter-example.** Fixed
  app-side: `apiMessage()` (`services/api.ts`) reads message → detail → first
  field key; `passwordComplaint()` (`utils/password.ts`) mirrors
  `profilecreate.js`'s rule across register *and* password reset. 185 tests.
  **PR #27 landed the same core fix inline in `register.tsx` independently**
  while #28 was open; the conflict was resolved in favour of the shared
  helpers, which also cover login and reset.
  **Build queued, NOT submitted:** `ae69a04b-7b7e-43ba-9d10-77f93f0e650b`,
  **v1.5.0 / versionCode 44**, commit `9d733bf`. There are now **two
  artifacts named 1.5.0** — vc 43 (2026-09-18) and vc 44 (today, carrying all
  of the above). **Submit vc 44.** `eas submit` is still blocked on the same
  missing `play-service-account.json`.
  **New, unfixed, and live:** prod `/health/` reports `num_proxies: 2` while
  `settings.py:237` documents 1 as correct for Railway — see the new item at
  the top of **Next**.
  **Also found:** the docs-wrap PRs have been piling up unmerged — #83 and
  #85 (2026-09-10) and #103 (2026-09-18, now carrying this entry too). ROADMAP
  on `main` is ~2 weeks stale until those land.
- **Previously:** 2026-09-18 (second session) — **the v1.5.0 production
  Android build exists now; it is NOT on the Play Store.** Ran
  `eas build --profile production --platform android --non-interactive`
  from `~/Desktop/app/Tokenwalla` (`main`, clean, already at version
  `1.5.0` in both `app.json`/`package.json` from a prior session) — built
  clean, no errors. **Corrects a stale build-history claim while it's live:**
  versionCode incremented **42 → 43**, not the 40 → 41 the previous note
  assumed — meaning builds happened between the last one this file recorded
  (40, 2026-08-29) and today that nobody wrote up. Don't trust a versionCode
  number in this file without re-checking; nothing here re-derives it from
  EAS automatically. Artifact:
  `https://expo.dev/artifacts/eas/iElj3wPkNKDto3_5sjYpnIHkY2BvdO5Cpl35JlkH9w0.aab`;
  build record (the durable link, unlike the artifact one):
  `https://expo.dev/accounts/vishnu2004/projects/tokenwalla/builds/6b0510bb-71ac-479e-93eb-1df42f4e0e06`.
  **Confirmed live, not assumed: the Play Store is still serving 1.4.0**
  (`GET /api/app-version/` on `tokenwalla-production.up.railway.app` →
  `latest_version: "1.4.0"`, checked this session).
  **`eas submit` is still blocked, same reason as 2026-09-17 flagged it
  could be:** `play-service-account.json` is not present in the mobile repo
  (correctly gitignored, machine-local only) and a bounded search of
  `~/Desktop` and `~/Downloads` didn't turn it up either. Needs a fresh key
  from Google Play Console → API access → service accounts, placed at
  `~/Desktop/app/Tokenwalla/play-service-account.json`, before submit can
  run — that part is Vishnu's.
  **One thing worth being precise about: `APP_LATEST_VERSION` is NOT in
  CLAUDE.md's feature-flag carve-out table — only `PASS_ENABLED` is.** The
  2026-09-17 note that called the next version bump "one Railway variable,
  same place as today" was describing *what* changes, not *who's allowed to
  change it* — CLAUDE.md is explicit that a session may touch only the
  variables the table lists, and that adding a row is "a deliberate edit to
  this file, as its own commit — never something a session decides mid-task."
  So once 1.5.0 is actually live on Play, setting
  `APP_LATEST_VERSION=1.5.0` is Vishnu's to do directly, not a session's,
  unless that table gets a deliberate row added first.
- **Previously:** 2026-09-18 — **`main` had zero branch protection; fixed,
  and three PRs are now sitting open waiting on a merge, not on any more
  session work.** Picked up the "CI does not always run on a PR" note from
  the top of **Next** and root-caused it instead of re-guessing: PR #96's
  first commit had **zero** GitHub Actions runs against it, ever (confirmed
  via the Actions API) — not a draft PR, not disabled Actions, not a
  `deploy.yml` config gap, so it reads as a one-off GitHub delivery miss this
  repo's config can't fix. **What was actually fixable and mattered more:**
  `GET .../branches/main/protection` returned `404` — nothing on GitHub's
  side has ever gated a merge here, regardless of whether any one run fires.
  Closed with `gh api PUT .../branches/main/protection`: required checks
  `Backend tests` + `Website tests & build`, `strict: false`,
  **`enforce_admins: true`** on Vishnu's explicit call (he merges everything
  himself, so an admin-exempt rule gates nothing real). Verified live, not
  just by reading the setting back: opened **PR #103** for this doc update
  and watched its own `mergeStateStatus` go `BLOCKED` → `CLEAN` as
  `Backend tests` and `Website tests & build` finished — the gate holds and
  unblocks correctly. Full detail in the **Next** section (now closed there)
  and in WORKLOG.
  **Found along the way, not this session's to fix: #102's session
  (`feat/patient-receipt-view` — wires `GET /api/payment/receipt/<pk>/` into
  My Bookings, 67 frontend tests, verified live) shipped a complete PR and
  never ran `/wrap`**, so neither this file nor WORKLOG recorded it until
  today. **Three PRs are open right now, all green, all just waiting on a
  merge:** #100 (item 17's otp_token adoption metric), #102 (the receipt
  view), #103 (this branch-protection fix). None of them are a session's to
  merge. **Nothing in `## Now` is session-actionable** — every numbered item
  is closed, waiting on Meta/an app release, or explicitly Vishnu-only (4c's
  live key, 14b's Railway dashboard step). **Tomorrow's first move is the top
  of `## Next`:** `/ship`'s own secret-scan step trips `guard-production.py`
  on the live Razorpay key prefix in the scan command's own text — described
  as a one-line regex fix three separate times now (2026-08-19, 2026-09-07,
  2026-09-17) and still nobody has landed it as its own commit. Confirmed
  still present today: `guard-production.py:74` still has the bare
  `r"rzp_live_"` pattern with no exemption for the scan step itself.
- **Previously:** 2026-09-17 (second session) — **item 17's real next step
  (instrument the six consumers for otp_token adoption) is written, tested,
  and open as PR #100 — not merged.** `check_otp_proof()`
  (`backend/users/auth_views.py`) is the one chokepoint all 6 consumers
  already share, so this stayed a single-function change: on every fallback
  call (no `otp_token` sent) it now bumps a per-day `RateCounter` row
  (`otp_token_missing:<date>`), giving a real, measured answer to "is anyone
  still on the old path" instead of inferring it from a store release date —
  exactly what this morning's Codex-P1 correction said was missing. A 90-day
  window keeps a day's tally alive past `run_daily_payouts`' own
  `RateCounter.purge_expired()` sweep, long enough to actually read a trend.
  Added a **read-only** `RateCounter` admin alongside it (add/change/delete
  all blocked — this table also backs the OTP-attempt and `ADMIN_SETUP_KEY`
  brute-force caps, so an editable version would let anyone with admin access
  quietly zero out a live rate limit) so the tally can be checked without a
  shell — nothing on this table had one before. 577 backend tests (2 skipped,
  was 574), 3 new; 63 frontend untouched; `makemigrations --check` clean, no
  migration, no `/api/*` contract change. **Verified PR #100's CI actually ran
  real checks before calling it gated** — `Backend tests` and `Website tests &
  build` both real GitHub Actions runs, not just Vercel's preview — the exact
  failure mode this morning's top-of-**Next** entry flagged, applied rather
  than just noted. `/ship`'s own secret-scan step tripped the documented
  `guard-production.py` false positive on the live-key prefix (see **Next**);
  worked around it by writing the staged diff to a scratch file and reading it
  directly, instead of retyping the trigger string or fighting the hook.
  **Does not close item 17** — stays 🟢: the fallback still can't be retired
  until (a) PR #100 merges and deploys, and (b) the next app build ships and
  the new counter reads zero across a real window. **Tomorrow's first move is
  unchanged by this session and still the EAS build** (separate app repo,
  Vishnu's) — this session did not touch it. See the entry below for the full
  sequence.
- **Previously:** 2026-09-17 (session close) — **tomorrow's first move is the
  EAS build, and three things about it were wrong or missing here.** (1) **`eas
  submit` IS configured** — `eas.json` carries a real production submit block
  (`track: production`, `releaseStatus: completed`,
  `serviceAccountKeyPath: ./play-service-account.json`), so the next release
  needs no manual Play Console upload; this file claimed the opposite in four
  places. **Precondition:** `play-service-account.json` is gitignored
  (`.gitignore:61`) and lives only on the build machine — confirm it is there
  *before* starting a build, not after. (2) **The app is already at 1.5.0** in
  both `app.json` and `package.json` (store has 1.4.0), and
  `appVersionSource: remote` + `autoIncrement` moves versionCode 40 → 41 by
  itself, so nothing needs editing first. (3) **`APP_LATEST_VERSION` will need
  updating again the moment 1.5.0 is live** — it was set to `1.4.0` today, which
  is correct for what is on the store right now and becomes stale the instant
  1.5.0 ships, leaving the update prompt pointing everyone at the version they
  already have. One Railway variable, same place as today.
  **The sequence, in order:** build 1.5.0 → submit → confirm live on Play →
  set `APP_LATEST_VERSION=1.5.0`. **Then stop.** Retiring the OTP bearer-flag
  fallback is NOT the next step, and an earlier draft of this note wrongly
  implied it was — caught by a Codex P1 review on PR #98 before it merged.
  **`APP_LATEST_VERSION` is a dismissible nag, not a gate.** `settings.py`
  says so in as many words ("below this, the app shows a *dismissible* update
  available"), the app's own `UpdateAction` is `'block' | 'nag' | 'none'` and
  `latest_version` only ever yields `nag`, and item 13 already records that
  "Not now" survives a background/reopen. `APP_MIN_VERSION` is the only hard
  block and it is deliberately empty. So a 1.4.0 user can dismiss the prompt
  forever and keep using the app, and **"let it roll out" establishes
  nothing** — dropping the fallback on that basis locks those still-active
  installs out of register, password reset and the mobile change.
  **What would actually establish it, and it is better than any store
  statistic:** instrument the six consumers to count calls arriving WITHOUT an
  `otp_token`, since that is the direct measure of who is still on the old
  path — a store version histogram only tells you what is installed, not what
  is calling. Retire the fallback when that count has been zero across a
  meaningful window, or accept the cost of setting `APP_MIN_VERSION`
  deliberately. That instrumentation is a real code task and item 17's actual
  next step. Docs-only change.
- **Previously:** 2026-09-17 — **items 16 and 13 both CLOSED by two Railway
  variables Vishnu set, each verified against the live deployment rather than
  assumed.** **Item 16 (🔴, the security one):** `NUM_PROXIES=2` is set, and
  `/health/` now returns `num_proxies: 2` with `resolved_ident` equal to the
  caller's **own Jio mobile IP, identical across three consecutive reloads** —
  the exact success condition `_proxy_probe`'s docstring defines, and the direct
  inverse of the 2026-09-09 failure (three *different* idents in an unrelated
  Singapore hosting ASN). Every per-IP control now keys on the real caller
  again: `AnonRateThrottle`, the OTP send burst guard, the 10/hour
  `ADMIN_SETUP_KEY` brute-force guard and the 2000/day paid-SMS ceiling.
  **Item 13:** `APP_LATEST_VERSION=1.4.0` is set and `GET /api/app-version/`
  serves `latest_version: "1.4.0"` where it served `""` since 2026-08-17, so
  1.3.x installs will now see the update prompt; `min_version` stays blank
  deliberately (a hard gate, not a nag). **The distinction worth keeping:**
  `num_proxies: 2` echoed back proves only that the variable took — it does not
  prove 2 is the *right* number, since that depends on the real proxy topology
  and cannot be derived from code. `resolved_ident` is the only thing that
  settles it; re-run the three-reload check if Railway ever changes its edge.
  Also landed today: **PR #86**, correcting the hospital dashboard's "Pending
  Payout" caption (and a second inaccuracy the fix itself introduced — see
  below). Docs-only change; no code touched.
- **Previously:** 2026-09-17 — **item 17 was far more done than this file
  said: the OTP nonce is live on the backend, the website AND the app's source;
  only an app release is left.** A `/start` pass walked `## Now` top to bottom,
  found everything above 17 either closed or explicitly Vishnu-only (4c, 6, 7,
  9, 13, 14/14b/14c, 16 each say so in their own text), and picked 17 — whose
  text still described the fix as unstarted and "breaking." It isn't: **PR #84**
  (`58b2847`, 2026-09-10) shipped it as an **optional** `otp_token` nonce from
  `/auth/otp/verify/`, so it needed no endpoint version and no flag day —
  senders get the race closed, non-senders fall back to the old phone-keyed flag
  exactly as before. Read the code in **both** repos rather than trusting this
  file: the website sends it on all four of its consumers, and **the app's
  `main` already sends it on all six** (`register.tsx`,
  `forgot-password.tsx`, `edit-profile.tsx`, `Huser.tsx`, `Hforgotpassword.tsx`,
  `(hospital)/profile.tsx`). **What's genuinely left is a release, not code:**
  the last store build is v1.4.0 / versionCode 40 (2026-08-29), which predates
  the app-side change, so no installed phone runs it and every live app call
  still rides the fallback. Also corrected the same stale claim where it does
  real damage — the comment block in `users/auth_views.py` telling a future
  reader the app "can't send the token until an app release adopts it." **Do not
  retire the fallback until adoption is measured** — see the correction in the
  entry above and in item 17: shipping a build and switching on the update
  prompt does not establish that legacy installs are gone, because the prompt
  is dismissible. Docs + comment only, zero logic touched.
- **Previously:** 2026-09-16 — **item 23 CLOSED — merged as PR #92 + PR
  #93, both live on `main` (`7bffcc4`).** Admin bookings-by-location report
  + hospital auto-close-stale-bookings.
  `AdminReportsView` gains an additive `by_location` breakdown (bookings
  ranked by city). The stale-booking sweep is **two separate commands on two
  separate schedules**, split mid-session on Vishnu's correction:
  `close_stale_bookings` (every ~10 min, riding the existing reminders cron)
  auto-completes a called-in booking 2h after it was called;
  `mark_daily_no_shows` (same cron, but its own `date__lt=today` filter
  makes it act once-daily regardless) auto-no-shows a `CONFIRMED` booking
  never called once its whole day has ended — not a rolling 2h clock during
  the day, since a delayed doctor can leave someone genuinely still waiting
  near 2h with nobody at fault. Design decisions confirmed with Vishnu
  before and during the session, since this touches the exact statuses
  `run_daily_payouts` watches. 574 backend tests (2 skipped, was 556), 61
  frontend unchanged. Full detail in item 23. **Follow-up PR #93, merged,
  closed the cron gap with ZERO Railway dashboard step.** A bot review
  found neither new command had any cron wiring in the repo; the first fix
  (two new `railway.*.cron.json` files, each meant for its own new service)
  was itself wrong — a *second* bot pass on #93 caught it, citing this
  repo's own `send_pass_expiry_reminders.py`: Railway closed Config-as-Code
  to new services on 2026-08-28, so a freshly-created service can never be
  pointed at a config file at all. Corrected by riding both commands on the
  **existing** `railway.cron.json` reminders cron instead (same precedent
  `send_pass_expiry_reminders` already set) — `close_stale_bookings` and
  `mark_daily_no_shows` were already running in production the moment #93
  merged and deployed; nothing left for Vishnu to configure. **Also a
  process note:** #92 squash-merged seconds before the first fix could push,
  orphaning that commit; restarted the branch per this file's own
  merged-PR procedure, and when the production guard correctly blocked
  force-pushing the rebuilt branch back under its old name, the single
  carried-forward commit went to a new branch
  (`claude/railway-cron-config-followup`) instead — a plain push, nothing
  forced, nothing lost. Also worth knowing: three small
  unrelated fixes landed on `main` on
  2026-09-11 (`#89`/`#90`/`#91` — scan fee labelling, dev-server Cloudinary/
  WhatsApp safety, orphaned hospital image cleanup) that never got written up
  here; not this session's work, flagged so nobody assumes `main` stood
  still since item 20.
- **Previously:** 2026-09-09 — **item 20 closed: `MyBookingsView`
  pagination shipped opt-in, so the app needs zero changes.** New
  `OptionalPagination` only activates when a caller sends `?page=`; grepped
  both this repo and `tokenwalla.app` and confirmed every existing caller —
  website and every shipped/in-flight app screen — reads the response as a
  bare array and never sends that param, so nothing changes for anyone until
  a future client opts in. Flagged as premature at today's traffic before
  building it (see item 7); built anyway as cheap, genuinely additive prep,
  Vishnu's explicit call. 5 new tests, 540 backend (2 skipped), 61 frontend
  unchanged. Merged as **PR #82**. Full detail in item 20's own section.
- **Previously:** 2026-09-09 — **item 18 closed: the production guard's
  push-to-`main` regex stopped false-positiving on an unrelated command later
  in the same chain.** `\bgit\s+push\b.*\b(origin\s+)?(main|develop)\b`'s
  unbounded `.*` crossed shell separators, so `git push origin <branch> &&
  git log --oneline main..HEAD` got blocked by the `main` in the *log* call,
  not the push. Narrowed the gap to `[^;&|]*` so only the actual push target
  trips it. New `.claude/hooks/test_guard_production.py` — a standalone
  self-check (no framework) driving the real hook via stdin/exit-code: 5
  cases that must still block, 3 that must now be allowed. Verified live too,
  not just via the test: `git add -A && git status --short && git log
  --oneline main..HEAD` — the exact false-positive shape — ran clean on this
  branch. Tooling-only change, zero app/API code touched; `/ship` baselines
  unchanged (535 backend / 2 skipped, 61 frontend). Merged as **PR #81**.
- **Previously:** 2026-09-09 — **item 15 closed: the app stops double-
  charging on a refused reschedule, both parts shipped in one sitting.**
  `create-order` now sends `booking_id`/`date`/`slot` so a full slot is
  refused before the ₹5 fee is taken (the common case); a `409 retryable`
  now retries the same paid order on a new slot instead of minting a second
  one (the rare race). Merged as **app PR #21**, `tokenwalla.app` repo.
  Verification split honestly by what was reachable: part 1 was clicked
  through live against the real backend with a distinguishing test (flipped
  the booking to `CANCELLED` mid-flow, confirmed a clean `400` instead of a
  payment attempt); part 2 can't be driven through a real Razorpay WebView
  round-trip in this sandbox, so it's verified against the backend's own
  existing test for that exact contract instead. Full detail in item 15's
  own section.
- **Previously:** 2026-09-09 — **item 22 closed for real, and two more
  Meta findings landed the same day.** Item 22 (Doctor Running Late) was
  independently closed by a second session running on this same checkout —
  web + app both merged, `doctor_running_late` confirmed **Active** in
  WhatsApp Manager and delivery proven on a real phone; see item 22's own
  section, now struck through. Separately: three centre-shaped templates
  (`centre_payout`, `centre_new_booking`, `appointment_prep`) were submitted
  to Meta via Chrome browser automation, Vishnu's explicit go-ahead — found
  and worked around the likely cause of a past automation failure (the body
  field auto-closes `{{`, so a literal `{{1}}` corrupts to `{{1}}1}}`; the
  fix is typing bare `{{` and letting it auto-number). All three confirmed
  **In review** by their row in the Manage Templates list, not the toast
  alone. Same pass: `pass_expiring` confirmed **Active** (approved,
  previously PENDING REVIEW) — **item 14c stays 🔴**, because a manual test
  send proves delivery but doesn't write the `WhatsAppLog` row the item is
  actually waiting on; only the real cron-triggered wrapper does that.
  Docs-only, merged as **PR #78** (`82af27b`).
- **Previously:** 2026-09-09 (seventh session) — **item 16 confirmed broken,
  not just unverified: `NUM_PROXIES=1` binds every per-IP throttle to a
  rotating internal Railway edge IP, not the real caller.** Three calls to
  `/health/` from one stable client (a Jio mobile IP, confirmed independently
  via `ipify.org`, unchanged all three times) returned three different
  `resolved_ident` values, all in a Singapore hosting ASN unrelated to the
  caller — `chain_length` is `2`, meaning there's an extra hop `NUM_PROXIES`
  doesn't account for. This affects `AnonRateThrottle`, the OTP send burst
  guard, the 10/hour `ADMIN_SETUP_KEY` brute-force guard, and the 2000/day
  SMS ceiling. **The fix is `NUM_PROXIES=2` on Railway — outside a session's
  reach (only `PASS_ENABLED` is in the carve-out), Vishnu's to set.** Merged
  as PR #77. Docs-only change, no app code touched.
- **Previously:** 2026-09-09 (seventh session) — **14b's Railway migration
  assumption was wrong; corrected, with a cutover runbook.** Item 14b (found
  2026-09-02) assumed both cron services could move to Railway's new
  Infrastructure-as-Code (`.railway/railway.ts`) — checked Railway's own live
  docs instead of assuming, and they can't: the IaC reference has no
  cron/schedule field at all, only `source`/`build`/`start`/`healthcheck`/
  `preDeploy`/`replicas`/`env`/`domains`/`volumeMounts`. `cronSchedule` only
  ever existed as a legacy Config-as-Code field, silently overriding each
  service's own (stale) dashboard copy the whole time. Rewrote 14b with the
  one safe order — dashboard settings first, verify, then delete
  `backend/railway.cron.json` / `backend/railway.payouts.cron.json` — plus an
  exact 6-step runbook. **Docs-only, zero app code touched.** Pushed as
  `docs/14b-railway-cron-runbook` @ `51c5a31`, opened as **PR #76**.
  **`gh auth status` came back logged in this session** — the recurring
  "no PR can be opened from a session" gap (item 1, 14d, 22) may be resolved;
  see the **Next** note below before assuming it holds permanently. **14b
  stays 🟡** — the dashboard half is entirely Vishnu's, a session has no
  Railway access beyond the `PASS_ENABLED` carve-out.
- **Previously:** 2026-09-07 (fourth session) — **new item 22: Doctor
  Running Late broadcast, backend slice shipped, not merged.** Requested as a
  full 5-phase feature (backend + hospital dashboard + patient banner +
  tracker); scoped down to backend-only for this session on the
  one-slice-per-session rule. `POST /api/doctors/<id>/set-delay/` (owning
  hospital/admin only) sets `Doctor.running_delay_minutes` and broadcasts
  push + WhatsApp, off-thread, to today's `CONFIRMED` bookings for that
  doctor — 15-minute per-booking idempotency guard, reset rides the existing
  `run_daily_payouts` cron. Template `doctor_running_late` documented in
  `WHATSAPP_TEMPLATES.md` §16 but **not yet submitted to Meta**. 525 backend
  tests (2 skipped, was 503) · 52 web (untouched). On
  `feature/doctor-running-late`, pushed to origin @ `0fdc9f3`, **PR not opened
  yet** — `gh` has no auth in a session (same recurring gap noted for
  `fix/otp-6-digit-input`); compare link is in WORKLOG. Two judgment calls
  made without confirming first — see item 22's own section. **Does not touch
  14/14c/21/22-adjacent work** — 14c is still 🔴 and still Vishnu's.
- **Previously:** 2026-09-07 (third session) — **14c: `pass_expiring`
  submitted to Meta, PENDING REVIEW.** A read-only audit of the pass's
  mechanics, cron, and WhatsApp contract confirmed the code and the §15 spec
  already matched — nothing to fix. Same day, Vishnu (1) confirmed via a
  Railway log check that the cron chain runs both commands end to end
  (**wiring now proven**), and (2) submitted the `pass_expiring` template to
  Meta. **14c stays 🔴, deliberately** — a submission is not a `sent` row, and
  it was explicitly kept open until one exists. Docs-only, no code changed;
  full detail in 14c's own section and in WORKLOG.
- 2026-09-07 (second session) — **patient web registration
  was completely broken, unrelated to the pass work — found and fixed.** The
  sign-up OTP field has been capped at 4 digits since the file's first commit
  (5+ months) while the backend has always issued 6; no web self-registration
  could ever complete. Fixed in `profilecreate.js` + `ForgotPassword.js`, zero
  backend/API change, `/ship` clean (503 backend / 52 frontend, was 51).
  `dd2a24c` + `a205d72` on `fix/otp-6-digit-input`, pushed, **not yet merged**
  (compare link in WORKLOG). See **Done** for the full writeup and **Next** for
  two things found but not fixed (a recurring `/ship` guard false-positive, and
  an invalid local OTP key). **Does not touch 14/14c/14d or reorder Now** — see
  the line below for that thread.
- 2026-09-07 — **14d fixed and pushed, not yet merged.** The
  pass offer was invisible on `MyBookings.js` for non-holders, and the Pay
  button could fire a full charge in the gap before `/payment/pass/` resolved,
  overcharging a pass holder. Both closed in `57fe00b` on
  `fix/pass-web-visibility`; `/ship` ran clean (503 backend / 51 frontend, was
  49). **No PR yet — `gh` has no auth in a session, same gap as last time; the
  compare link is in 14d.** This did not touch 14c, which is still 🔴 and still
  entirely Vishnu's (Meta template + a Railway log check).
- 2026-09-06 — **the ₹35 Appointment Pass is BACK ON SALE.**
  Vishnu set `PASS_ENABLED=True` in the Railway dashboard at ~01:10 IST, with
  the **−₹11.84 budget question still open** and named out loud before the flip.
  Real patients can buy a pass from now on, which promotes **14c** — the expiry
  nudge has never been observed running — from a wiring curiosity to a live
  obligation: someone can now hold a pass that quietly lapses unwarned, and the
  +₹8.16 we keep on an unused pass is exactly what makes an unsent nudge look
  like revenue. **That is the top of Now.** Also landed: the 2026-09-04/05 audit
  branch merged (**#53**), and CLAUDE.md gained a **feature-flag carve-out**
  (**#54**) so a session may set one named flag when Vishnu says so — the
  `settings.json` deny rule still blocks it, which is deliberate and unresolved.
  `/ship` then caught a regression on the way out and found **21** 🔴: pending
  and rejected facilities still have **every one of their doctors and scans in
  the public browse lists, bookable** — the facility is hidden, the provider is
  not. Web `origin/main` `30d54c0` (#54, then #55 re-merging the already-landed
  `d8749c6` — a no-op, the trees are identical), plus `9f48104` and `994567f`
  pushed on `docs/prod-flag-carve-out` **and still needing a PR**. 477 backend tests
  (2 skipped) · 47 web. **The app is still `0dbe505` and still unbuilt**, so no
  phone has the pass at all — every pass sold from here is bought on the web.
  **Before 2026-09-06:** see the 2026-09-01/02 note at the end of this
  block for the Appointment Pass. Before that: **two feature sessions and a short evening one
  landed since the last update; the features are live on the web and none of it
  is on a phone.** 2026-08-26 (**item 10**):
  blood centres as a second diagnostic-centre kind, and `svc_*` capabilities so
  one account can sell consultations, scans and blood tests without registering
  three times. 2026-08-28 into 08-29 (**item 11**): documents from any provider
  plus a patient `/my-documents` page, a per-doctor / per-service booking
  notice, centre pages at parity with the doctor page, and one shared "Dr." rule
  across both products. The evening session then shipped four commits: the
  Razorpay live-key guard (**4c**), eslint re-enabled in the web build plus the
  six errors that exposed, and three centre-shaped WhatsApp templates
  (**item 9**). Web/backend `main` is `371220e`, **pushed and verified live** —
  `/health/` reports `371220ef` and Vercel is READY for the same SHA; the app is
  `2e9e716` (**v1.4.0, pushed and NOT built**). 387 backend tests, 30 frontend,
  `makemigrations --check` clean.
  **THE OLDEST OPEN ITEM IS CLOSED: v1.4.0 IS ON THE PLAY STORE** (build
  `7c4a4644`, versionCode 40, listing updated 29 Aug 2026). Three weeks of
  merged-but-unbuilt work — 1.3.1, 1.3.2 and 1.4.0 — reached phones in one
  release. Items 5 and 5b are struck through; **13** is what it makes newly
  worth doing (the update prompt is still blanked).
  **4c** is now **guarded in code** — a DEBUG machine refuses to build a live
  Razorpay client — but the live pair is still in the file, so it is amber, not
  closed. **9** is four templates now, not one: `scan_report_ready` (submitted
  08-27, last seen "In review") plus `centre_payout`, `centre_new_booking` and
  `appointment_prep`, written 08-29 and **not submitted**. All four are a form,
  not code. **12** is new and small: the website has no WhatsApp opt-out
  control, and the app has one.
  **2026-09-01 → 09-02: item 14, the ₹35 Appointment Pass — planned, built,
  reviewed, shipped and switched off.** Five web PRs (**#47–#50**) plus app
  **#17**, all merged. Web `main` `386538a`, app `main` `0dbe505`, production
  served `12359b04`, three additive migrations applied. **The promotion is OFF**
  (`PASS_ENABLED=False` on Railway) and sold nothing in the ~20 minutes it was
  live. The day's real find was a **refund hole** — buy, redeem the free visit,
  cancel the paid one, keep both the money and the visit — closed in #48 along
  with three UX holes in what the patient is told. **Item 14 is at the BOTTOM of
  Now**, with **14b** (config-as-code dies 2026-12-01, takes both crons with it)
  and **14c** (the expiry nudge has never been seen to run) as what's left.
  Still open for Vishnu: the −₹11.84 promo budget and the CA's GST answer.
  **The app half is merged but NOT built**, so no patient on a phone has any of
  this.
- **Phase:** pre-promotion hardening (live, promotion starting — traffic expected)
- **Rule of thumb:** correctness → safety → capacity → features

---

## Now

> ✅ **2026-12-05: item 114, silent failures nobody was told about. LIVE: web #430 → `54b691c`, `/health/` `54b691c9` (read 16:44 UTC, a minute after the merge).** (`fix/refunds-owed`; Vishnu in session: "any gaps which affect me a lot, without knowing ... plan and fix it"). Not yet seen on the live admin page: Vishnu reads Daily Ops after this deploy and says whether `refunds_owed`, `reminders_not_running` or `whatsapp_failing` shows.
> - 🔴 **Vishnu's, not code: the production database has NO backups. STILL OPEN at 16:44 UTC on 2026-12-05 (re-read: `backups: []`, `schedules: []`).** Read-only via the Railway connector on 2026-12-05: Postgres service `0f392e73…`, `backups: []`, `schedules: []`. Every booking, payment, ledger and payout row sits on one volume with no copy. Railway → `tokenwalla-backend` → **Postgres** → **Backups** → add a daily schedule (and a weekly one). This answers item 70.1, open since 2026-11-08 ("a session can't look": it can now, read-only). A session may not change it (outside the flag table).
> - **1. Refunds we owe.** When a Razorpay refund fails on any "paid but can't book" path (slot gone, cutoff, paid twice, reschedule, the ₹11 live view), the patient is told "our team has been alerted and will refund you within 24 hours", but the only alert was a log line and the "Paid, no token" page counted the payment as handled. With Razorpay refusing refunds since 21 Nov, those patients were owed money nobody tracked. Now Daily Ops' first warning is `refunds_owed` (count, total, oldest), and the "Paid, no token" page has **Refunds we owe** (patient, number, ₹, why, when) with **Mark refunded**: it takes Razorpay's own refund id if Razorpay holds one, else needs a UTR or note and stores `manual:<note>`. It never moves money. A marked claim makes a later verify or webhook retry answer "already refunded", so a hand refund is never paid twice. New admin-only `GET /api/payment/refunds-owed/` and `POST /api/payment/refunds-owed/done/`.
> - **2. The reminders cron stopping.** `send_appointment_reminders` (every 10 min) also runs the no-show sweep. If it stops, no reminders and nobody knows. Daily Ops now warns `reminders_not_running` when bookings the sweep should have marked are still Confirmed (cutoff one hour past midnight). The sweep's selection is one shared function, `bookings.utils.unswept_no_show_bookings`.
> - **3. WhatsApp failing for everyone.** An expired Meta token or a wrong template name made every confirmation fail silently. Daily Ops now warns `whatsapp_failing` when, in the last 24 hours, 3+ sends failed and they are at least half of all sends, with the latest error.
> - **Contract:** admin-only endpoints added; nothing the app calls changed. No migration.
> - **4. Admin Hospital Staff has a search box** (Vishnu in session: "add a search button so I can find easily"). Search by hospital, staff name, UPI or phone (a typed +91 or leading 0 is ignored). A hospital match shows its whole card; a staff match shows only that person, still at their real rank. Searches what's already loaded, no API change.
> - **Left out:** a Retry refund button (refunds still fail at Razorpay; refund in its dashboard, then Mark refunded); alerts by WhatsApp or push to Vishnu (needs a Meta template); per-template WhatsApp counts.

> ✅ **2026-12-05: item 113, three practical gaps from a panel-by-panel survey. LIVE: web #428 → `036f6be`, `/health/` `036f6be4` (read 14:55 UTC).** (`fix/practical-gaps`; Vishnu in session: "find gap which need a practical need things", then "fix everything"). #428 also carried #424 (item 111) and #426 (item 112), both closed as superseded, so one merge shipped all five. **App half: tokenwalla.app#171 (the Remove button), merged 2026-12-05 16:45 UTC (`f6fc74e`), in no build, ships in January's first release.**
> - **1. A hospital can take a wrong walk-in off the queue.** A walk-in or self check-in typed by mistake could only be marked No-show, which counts against the patient's record and the doctor's day. New `PATCH /api/bookings/remove/<id>/` (the hospital's own desk, never an online booking): a token waiting, in progress or on hold becomes cancelled, with no message to anyone. It refuses a token with money on it (a payment, a pass, the ₹11 live view, a paid move) and says to use No-show. The queue sends `can_remove` per token (desk only); the website popup has **Remove** beside No-show; the app has the same button (app repo, `feat/desk-remove-token`). The appointment reminder no longer picks up walk-ins.
> - **2. Changing a doctor's timings tells the patients it hurts.** A hospital (or the admin) removing a slot or a working day left every patient booked on it with a token for a time that no longer exists, and nobody told. Now each future CONFIRMED or ON_HOLD booking on a removed slot or day gets the existing "doctor unavailable" push and WhatsApp (reason "Timings changed") and may move free. The doctor PATCH answers with `patients_told`, and the website toast says how many. Garbled slot or day text from the form is now refused (400) instead of silently saving an empty list, which used to wipe the timings.
> - **3. The admin can cancel a booking from Reports.** `/api/bookings/cancel/<id>/` now accepts the admin role (same refund tiers, pass credit and race guard as a patient's cancel). Reports has **Cancel booking** on CONFIRMED rows, with a confirm that warns when the booking bought the patient's Appointment Pass (cancelling ends the pass; only the unused part is refunded) or redeemed one.
> - **Contract:** additive only: `can_remove`, `patients_told`, the new `/bookings/remove/` and the admin role on `/bookings/cancel/`. No migration, no new money rule.
> - **Left out on purpose:** scan centres' timing changes; a stored `cancelled_by` (the admin cancel is a log line only); the hospital's push on an admin cancel still reads as if the patient cancelled; the app's doctor form doesn't show `patients_told`. App PR joins January's release (December's two are used).

> ✅ **2026-12-05: item 111, walk-ins queue at the time they arrived. LIVE in #428 `036f6be`** (#424 closed, superseded; `fix/walkin-queue-arrival-order`; Vishnu in session: "Yes, fix it"). **Reverses item 107's "own line after the timed online bookings".** A `Walk-in` slot doesn't read as a clock time, so `queue_sort_key` put every walk-in behind the day's last online booking. A 9:30 walk-in with nobody waiting was told it was 13th, the TV's Next listed 7 PM online tokens who weren't in the building, and the 7 PM patient was told they were next. Now a walk-in takes the minute it was added (+½, so one added at 9:00 waits after the 9:00 slot's patients). Walk-ins added in the same minute still go by day number. One function, so My Bookings' position, the hospital queue, the TV, Share my queue and "you're next" all follow it. No migration, no money, no API shape change (installed apps get the new order from the server).
> - **Left out:** the booking-history register (item 105) still lists walk-ins after the timed slots. It's a report, not the queue. A desk that types paper numbers out of order now gets arrival order across minutes, not number order.

> ✅ **2026-12-05: item 112, a provider's working days are a server rule. LIVE in #428 `036f6be`** (#426 closed, superseded; `fix/closed-weekday-bookings`; found by a gap hunt, Vishnu in session: "find another gap like this and all this"). Only the screens kept a patient off a doctor's closed weekday. The app greyed it out, but the website's date strip offered all 7 days and its reschedule box is a free date field. `check_slot_timing` (create-order, verify, both reschedules, the shop) checked leave, cutoff and the book-ahead window but never `days`, so a patient could pay for a Sunday the clinic is shut. Seven live doctors work 6 days (read from the public doctor list 2026-12-05). **Now:** `tokenwalla.utils.open_on_day` (empty `days` = open every day, as self check-in and the app already read it). `check_slot_timing` refuses with "Closed on that day. Please pick another date." (`closed_day`), so checkout refuses before money and verify refunds. Both slot-availability endpoints (doctor and scan) add `closed_day` and fold it into `full`, so installed apps grey it out too. The website's date strip greys the day out and shows "Closed on this day". Additive contract (one new key), no migration.
> - **Left out:** existing bookings already on a closed day are untouched (production data, can't be read from a session). The website's reschedule box stays a free date field; the server's words now refuse a closed day. The hi/te/kn "Closed on this day" lines need a native reader.

> 🟢 **2026-12-05: a name must be letters on the server too (`fix/name-rule-server`).** Someone signed up with a number as their name: only the
> website checked names (`personName.js`); the app checks 2+ characters and the server nothing. `/auth/register/` and Profile's name change now refuse
> it in plain words (`tokenwalla.utils.name_problem`, the website's rule); the app already shows that field error. Left out on purpose: walk-in, self
> check-in, booking for someone else and shop names (typed by staff or for others), and names already saved (fix in the admin).

> 🟢 **2026-12-05: Continue with Google is back on the patient Login and Sign-up pages (`fix/patient-google-back`).** Vishnu: keep it as it was.
> Reverses only the Google part of #407 (2026-12-03); login stays OTP only (no password box, no Forgot Password). No API or app change.

> 🟡 **2026-12-05: item 108, walk-in WhatsApp token in the hospital's language** (`feat/walkin-telugu-message`; decided by Vishnu in session, "build it"). **Landed in code, not live.** New `Hospital.message_language` (`en` default, `te`, `hi`, `kn`; migration `hospitals/0025`, additive, `db_default='en'`). A **desk walk-in or self check-in** (`booked_via` `desk`/`self`) WhatsApp confirmation sends the template in that language (`send_template(lang=)`); online bookings stay English. A failed non-English send is retried once in English, so the patient never gets nothing. Set per hospital in **Django admin** (no Profile picker yet). No new flag: the default `en` is today's behaviour. **Contract:** none (`/api/payment/*`, `/api/bookings/*` unchanged); **web + app:** no change. Tests: `notifications/tests_message_language.py` (+7, backend 1804 to 1811).
> - **Vishnu's, before it does anything:** add the `te` translation to `booking_confirmation` at Meta (and `booking_confirmation_qr` if that is on); a native reader checks the wording. Until it is Active every Telugu send fails and falls back to English, then set a pilot hospital's language in admin. Walk-ins also need `WALK_IN_ENABLED` on (off since 26 Nov unless he changed it).
> - **Left out:** Profile picker on web and app (December's app releases are used up), cancel / call / reminder templates, per-patient language. Cost: a walk-in is ₹0 revenue and each message is a Meta fee, language doesn't change it.

> ✅ **2026-12-05: item 107, walk-in without a time, optional token number. LIVE: web #416 `017a7cf` (with 106), `/health/` `017a7cf4`; app #168 `12ff3db` merged, in NO build yet (December 2 of 2 used).** **Landed:** `/api/bookings/walk-in/` with no `slot` uses the Walk-in line (never full), new optional `day_number` (400 `number_taken`), `queue_sort_key` orders by day number; website form and app PR done. Decided by Vishnu in session:
> - The desk's Add walk-in form asks **no time**. Blank slot from the client = the walk-in goes in the `Walk-in` slot (`WALK_IN_SLOT`), its own line after the timed online bookings, **ordered by day number** (`queue_sort_key` breaks ties on `day_number` before `created`). Walk-ins never use up online seats and are **never refused as full**.
> - **Optional token number** box (1–`DAY_NUMBER_MAX` 500, per doctor, resets daily). Typed and already given today for that doctor = 400 `number_taken`, plain words ("Token 15 is already given today. Leave it blank for the next number."). Blank = `next_day_number` (highest + 1), so after a typed 15 the next blank gets 16. Checked under the doctor-row lock the endpoint already takes.
> - **Contract:** additive. An installed app that still sends `slot` keeps today's behaviour exactly (slot check, 409 `slot_full`, `override_full`). New optional request field `day_number`.
> - **App too** (Vishnu: "App too, now"): `components/WalkInForm.tsx` drops the slot picker and adds the number box, app PR after the server lands. The production store build is December's **3rd** release: needs Vishnu's explicit go-ahead at `/app-release` time.
> - Left out: self check-in keeps its slots; no change to the TV beyond the number it already shows.

> ✅ **2026-12-05: item 106, admin Reports walk-ins. LIVE in #416 `017a7cf`** (#415 closed, superseded). Front-desk walk-ins and self check-ins (`booked_via` `desk`/`self`) are out of Reports' list and cards (Total / Completed / Waiting / by location). A **Walk-ins** button shows only them (`?kind=walkin`): the count, completed and waiting, a count per hospital, and who (name, age, day number, Walk-in or Self check-in), and the day buttons narrow the counts too. Admin-only endpoint, so the app is not affected. Left out: per-doctor counts, a CSV.

> 🔵 **Monday 7 Dec (or tomorrow, Sun 6 Dec): Vishnu's checklist, none of it code (2026-12-05 night wrap).** Everything open after #430 and #431 is his to do or
> read; a session starts no new slice until he answers. In this order:
> 1. **Tomorrow, 2 minutes: switch on Postgres backups.** Railway → `tokenwalla-backend` → Postgres → Backups → add a daily schedule. Tell the session "done"; it re-reads
>    `list-service-backups` (read-only) and records the first backup in WORKLOG. Until then a bad migration or a dropped table has no way back.
> 2. **Tomorrow: open the admin Overview → Daily Ops and say which of `refunds_owed`, `reminders_not_running`, `whatsapp_failing` show** (none is the good answer).
>    If `refunds_owed` shows, refund each patient in the Razorpay dashboard, then press **Mark refunded** on "Paid, no token" (a UTR or short note is needed).
> 3. **Monday: `LIVE_QUEUE_PAID`.** A session reads its value back with `/flag` and records it; if it is on and the CA has not answered the GST question on the
>    hospital's ₹5 (item 104), he decides: off, or keep selling.
> 4. **Monday: try items 113 and 107 on the live site** with a real hospital and the admin login (Remove on a mistaken walk-in, the slot-removal toast, admin Cancel
>    booking, Add walk-in with no time). Never press Call / Hold / No-show / Get OTP on a local backend.
> 5. **Monday: decide the app release.** #168, #169/#170 and #171 are in no build; December's 2 of 2 are used, so they wait for January's first unless he says
>    otherwise in the session.
> Then, only if he wants one, a small slice from the evening block's (4): Retry refund button, WhatsApp or push to Vishnu when a refund is owed (needs a Meta template),
> scan-centre timing changes, stored `cancelled_by`, `patients_told` in the app's doctor form.

> 🔵 **Order for the next session (2026-12-05 evening wrap).** Web `main` `54b691c` (#430: item 114, after #429 `ae03250` and #428 `036f6be`:
> items 111, 112, 113), live on `/health/` (`54b691c9`, read 16:44 UTC; it also carries #416 items 106 + 107, #427 the name rule, #425 Google back). App `main` `f6fc74e` (#171 Remove,
> merged 16:45 UTC, after #170 and #169 insurance and #168 walk-in form without a time: **all four in no build**); vc67 / 1.16.0 live on Play. **December releases: 2 of 2 used**; a 3rd needs Vishnu's
> explicit go-ahead in the session. Open: nothing in either repo but this docs PR. #424 and #426 closed as superseded by #428, #417 closed as contained in #429.
> Run `gh pr list` in both repos before assuming anything.
> (0) **Postgres backups, Vishnu's, FIRST (item 114):** the production database has none (`backups: []`, `schedules: []`, read 2026-12-05).
> Railway → Postgres → Backups → add a daily schedule. Item 114 is merged: look at Daily Ops on the admin Overview. If `refunds_owed` shows, those
> patients were already promised a refund; refund each in the Razorpay dashboard and press Mark refunded (a UTR or note is needed if paid outside Razorpay).
> (1) **`LIVE_QUEUE_PAID`: read its value and record it** (unchanged since the morning wrap). If it is on and the CA has not
> answered the GST question on the hospital's ₹5 (item 104 open risks), that is Vishnu's call: `/flag LIVE_QUEUE_PAID` off, or keep selling.
> (2) **Item 113 on the live site, by Vishnu on a real hospital and the admin login** (sessions can't: no prod, and the local backend has live
> WhatsApp creds). Hospital queue: a mistaken walk-in's popup shows **Remove** and a token with a payment doesn't; doctor form: remove a slot
> that has a booking and the toast says how many patients were told. Admin Reports: **Cancel booking** on a Confirmed row (a pass purchase warns).
> Same for item 107: Add walk-in shows no time, a blank token number gets the next one, a taken one is refused.
> (3) **App releases (Vishnu):** #168 (walk-in form, no time), #169/#170 (insurance) and #171 (Remove, merged) are in no build. Installed apps keep working
> (the server still accepts a slot; Remove only shows when the server sends `can_remove`), so both can wait for January's first release.
> (4) Item 113 left out on purpose, each a small next slice if Vishnu wants it: scan centres' timing changes; a stored `cancelled_by` for an
> admin cancel; the hospital push on an admin cancel still reads as if the patient cancelled; the app's doctor form doesn't show `patients_told`.
> (5) Carried over: Razorpay refunds (block below); vc67 never tried on a phone; real ₹11 payment; hi/te/kn lines unread by a native
> speaker; the 2 Dec late-wrap items ((3) Vishnu's two decisions, Railway "Wait for CI", doctor 33).

> 🟡 **2026-12-03: patient login on the website is OTP only (`fix/otp-only-patient-login`).** Vishnu's calls: no password box, no Forgot
> Password link, and the Google button is gone from the patient Login and Sign-up pages (it rendered fine on the live site, so there was no
> bug to fix; hospital Google sign-in in Profile is untouched). The OTP still goes in `password` of `POST /auth/login/`, so **no contract
> change and no app change**: installed apps keep working with passwords. Sign-up still sets a password (the register endpoint needs one).
> Left for later: the server still accepts patient passwords; refusing them needs an app release first. **Vishnu's, not code:** the wrong
> midnight / ₹0 doctor slots are production data, so clean them in the admin panel himself.

> 🟢 **2026-12-02 (after the late wrap), Vishnu's Railway changes, recorded.** On the `tokenwalla` API service he set
> `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED=hospital_approved` (item 94) and `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR=booking_confirmation_qr`
> (item 96), and redeployed. A first try named the variables `hospital_approved` / `booking_confirmation_qr` with True/False values,
> which the code never reads; corrected the same day. Variable names read back by the session (values redacted), `/health/` ok on
> `cb5df35a`. Not seen yet: a `sent` `WhatsAppLog` row for `hospital_approved` (next approval) or a confirmation with the QR picture
> (next booking). The value is the Meta template name, never True/False: a wrong name fails every send (the QR one falls back to the
> plain confirmation). **Fast2SMS key changed by Vishnu**, so the key leaked in git history is dead; nothing in the code uses Fast2SMS
> (SMS is 2Factor). **Checked later the same day (Chrome + Railway connector, read-only):** both templates **Active** in WhatsApp Manager
> (Tokenwalla account); the two Railway values read `hospital_approved` and `booking_confirmation_qr`, matching Meta. **Done, found
> already set:** `SENTRY_DSN` on both crons, `WHATSAPP_TEMPLATE_STAFF_WEEKLY` on `payouts.cron` (the only cron that sends it).
> Still open: Razorpay refunds, December's 2nd app release, the two decisions, Railway "Wait for CI" (API `checkSuites: false`,
> re-read 2 Dec), doctor 33. Optional: `ADMIN_SETUP_KEY` is still on both crons (deleted from the API 8 Nov; the crons don't use it).

> 🔵 **Order for the next session (2026-12-02 late wrap).** Web `main` `6e23702` (#400), live on `/health/` (`6e237027`), CI green on
> `main`. App `main` `3231b32` (#163, in no build; with #161). **Open:** only this wrap, in either repo. December releases: 1 of 2 used.
> (1) **Razorpay refunds, Vishnu's, still first** (block below): items 99, 101 #4 (a captured second payment) and every slot-gone or
> cancellation path end in a refund. One ₹1 refund in the dashboard answers it.
> (2) **December's 2nd app release** carries app #161 (slot refresh) and #163 (search, leading 0, Send ticket to family, Not checked in).
> Before building: run the app once on a phone (neither has been), and have a native reader check the new hi/te/kn lines
> (`status_not_checked_in`, `send_ticket_to`, `send_ticket_hint`). Count December's releases in `RELEASING.md` first.
> (3) **Vishnu's two decisions:** whether the staff ₹7 / influencer ₹5 should count visits the desk never recorded (session's view: no,
> the ₹7 rewards using the queue), and whether to reword the `booking_no_show` template (needs Meta), since a desk that uses the queue
> only partly still triggers it for patients it waved in (item 100's known gap).
> (4) Carried over, unchanged: the 2 Dec block below.


> 🔵 **Order for the next session (2026-12-02 wrap).** Web `main` `87bafc6` (#396), live on `/health/`. App `main` `2a08751` (#162; vc66
> 1.15.0 live on Play, `APP_LATEST_VERSION=1.15.0`; app #161, the slot picker refresh, merged after the build, ships in December's 2nd
> release). **Open:** only this wrap. December releases: 1 of 2 used.
> (1) **Razorpay refunds, Vishnu's, first:** the "our team will refund you within 24 hours" text Vishnu saw in his own 98 test on 1 Dec is
> the refund-FAILED branch (`oversold_refund FAILED` in the logs). Since 21 Nov refunds have answered "Access is forbidden". In the Razorpay
> dashboard (Live), open that 1 Dec test payment and press Refund. If it works, the block is gone; if "Access is forbidden", raise it with
> Razorpay support. Until then every slot-gone, cancellation and item-99 refund fails and is a hand refund.
> (2) Carried over, Vishnu's: Meta `hospital_approved` and `booking_confirmation_qr` (set the Railway variable once each is Active),
> Railway "Wait for CI" OFF, `SENTRY_DSN` + `WHATSAPP_TEMPLATE_STAFF_WEEKLY` on the crons, revoke the Fast2SMS key, doctor 33's payout details.
> (3) Code: nothing money-critical left from the hunt. Item 7 (demand, field work) outranks any feature.

> 🔵 **Order for the next session (2026-11-30 evening wrap).** Web `main` `9b0c65c` (#385). App `main` `2779390`. **Open, web:** #388 (this
> wrap + the template note, docs only), #387 (another session: admin Reports by day, ROADMAP 95). **Open, app:** nothing.
> (1) **Build vc66 (1.15.0) on 1 December, December's 1st of 2:** unchanged from the block below. Run `/app-release`: it says the
> month's count (December 0), re-checks app `main` (`git log -1` must still be `2779390`; anything newer means re-run the audit), builds
> from the main app checkout and logs the row in `RELEASING.md`.
> (2) **Item 94, Vishnu's:** when WhatsApp Manager shows `hospital_approved` **Active**, set `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED=hospital_approved`
> on the Railway `tokenwalla` service (not a flag-table row, so not a session's). Then the next approval should write a `sent`
> `WhatsAppLog` row, `event_type='hospital_approved'`.
> (3) **Doctor 33** was refused twice on 27 Nov switching priority on without payout details (the check working). The hospital may need
> a nudge to add UPI/bank in Payments, or to pay that doctor into the hospital account. Vishnu's call, no code.
> (4) Carried over, all Vishnu's: Railway "Wait for CI" OFF, `WHATSAPP_TEMPLATE_STAFF_WEEKLY` and `SENTRY_DSN` on the crons, Razorpay refunds,
> the Fast2SMS key.

> 🔵 **Order for the next session (2026-11-30 wrap).** Web `main` `b3ca697` (#376). App `main`
> `2779390` (#157). **Merged 30 Nov, web:** #374 slice 3 → `cc16a3b`, #375 slice 4a → `c0bbbe7`, #381 this wrap → `140cbe2`, #380 phone
> fixes (ROADMAP 93) → `eb4b0b1`, #382 → `68351a9`, #377 slice 4b → `8296241`, #376 slice 5 → `b3ca697`; #370 (28 Nov wrap) closed, #381
> carried it. **Open, web:** nothing. **Open, app:** nothing.
> (1) **Build vc66 (1.15.0) on 1 December, December's 1st of 2** (Vishnu's call, 30 Nov: "Tomorrow (Dec 1st)", with #157 in). It was
> audited on 30 Nov from app `main` `2779390`: jest 877, `tsc`, `expo lint .`, `expo export --platform android`, expo-doctor 20/20, no
> localhost/LAN URLs, `app.json` = Railway API + the publishable live payment key + Sentry, remote versionCode 65, the new endpoint
> `PATCH /bookings/staff-reschedule/<id>/` answers 401 live. Version stays 1.15.0 (never on Play). Steps: memory `app-release-aab-steps`
> (re-check `git status` and `git log -1` on app `main` first; if anything merged since, re-run the checks), then the tally row in
> `RELEASING.md`. Then Vishnu uploads to Play and, once live, sets `APP_LATEST_VERSION=1.15.0`.
> (2) **Item 92, read-only:** admin → Hospital Staff should list each hospital's old front-desk person as a staff member now (migration
> `hospitals/0023`, run by the #379 deploy). A session can't read prod: Vishnu looks. A copied person has a random PIN: the hospital taps
> Reset PIN if they want My earnings, and is asked for a phone on first edit if theirs was blank.
> (3) Carried over, all Vishnu's: Railway "Wait for CI" is OFF (merges deploy before CI finishes: run both suites locally before any
> hand-over), `WHATSAPP_TEMPLATE_STAFF_WEEKLY` on `payouts.cron`, `SENTRY_DSN` on the crons, Razorpay refunds, the Fast2SMS key.

> 🔵 **Order for the next session (2026-11-28 wrap; superseded by the 30 Nov block above, its items carried over).** Web `main` `46085b9` (#369, merged 14:05 UTC, live in the bundle at 14:07;
> Website CI green, Backend CI still running at wrap). App `main` `76194d8` (#150 Dr. prefix, #151 unused code, #152 Expo SDK 55: all merged 28 Nov, **in no
> build**). Nothing open in either repo. (1) **Item 89 slice 3, hospital queue + scanner** (list under item 89). It is the hospital
> side, not the patient side: ask Vishnu first whether it beats field work this week (item 7; it keeps desks using the queue, gets no
> new hospital). (2) **Monday 30 Nov, read-only:** the payouts cron log should show the weekly staff summary sent, if Vishnu added
> `WHATSAPP_TEMPLATE_STAFF_WEEKLY` to `payouts.cron` (27 Nov item 1; not confirmed). (3) **App:** December's first production release
> must start with an EAS **`preview`** build that opens on a phone (SDK 55, and #151 removed two native modules); count December's
> releases in `RELEASING.md` first. **Update, later 28 Nov:** that preview build is DONE and was run on Vishnu's phone over USB (home,
> doctors, bookings, profile, location prompt, ticket share sheet: all fine, no crash; not tried: camera/QR, photo and file pick,
> push). The release PR **app #153 is merged** (`4b3f9de`: 1.14.0 → 1.15.0, `RELEASING.md` SDK 55 note); remote versionCode is 65,
> so the build is **vc66 / 1.15.0, December's 1st, NOT before 2026-12-01** (November already has 5). Then: build from the app
> `main` checkout (steps in the `app-release-aab-steps` memory), verify the file, tally PR, Vishnu uploads and sets
> `APP_LATEST_VERSION=1.15.0`. (4) Still Vishnu's, unchanged: Railway Wait for CI, `SENTRY_DSN` on the crons, Razorpay refunds,
> revoke the Fast2SMS key, `influencer_payout_paid` at Meta, Play trader status by 1 Feb 2027.

> 🔵 **Order for the next session (2026-11-27 wrap; superseded by the 28 Nov block above, its open items carried over).** Web `main` `33824b7` (#364) is LIVE (`/health/` → `33824b71`, deployed while
> `main`'s CI was still running: Wait for CI is still OFF). App `main` `92dd394`; **open: app #150** (the Dr.-prefix fix's app half, from
> the 26 Nov night session). (1) **Weekly staff summary can go live now:** `staff_incentive_weekly` is **Active** at Meta (seen 27 Nov),
> so the only thing missing is Vishnu's `payouts.cron` reference `WHATSAPP_TEMPLATE_STAFF_WEEKLY=${{tokenwalla.WHATSAPP_TEMPLATE_STAFF_WEEKLY}}`
> (step 2 of the 25 Nov list below); then Monday 30 Nov's payouts log should show it sent (read-only check). (2) **Wait for CI**, `SENTRY_DSN`
> on the crons, Razorpay refunds, the Fast2SMS key: all still Vishnu's, unchanged (blocks below). (3) **`influencer_payout_paid`:** read its
> row in WhatsApp Manager (deep link in memory). Active = nothing to set (the code's default name matches); the first real Mark paid
> should then write a `sent` `WhatsAppLog` row, `event_type='influencer_payout'`. Rejected = bring Meta's reason to a session.
> (4) **App #151** (unused-code cleanup, item 88, CI green): Vishnu merges (no build). Before December's first production
> release, an EAS **`preview`** build must open the app, because two native modules (`expo-haptics`, `expo-symbols`) are gone.
> Then `git worktree remove ~/Desktop/app/tw-cleanup`. The web half of item 88 waits: it gains no hospital or booking.

> 🔵 **Order for the next session (2026-11-26 wrap; superseded by the 27 Nov block above, its items carried over).** Web `main` `9e8c654` is live (`/health/` → `9e8c6541`); app `main` `92dd394`.
> Nothing open in either repo. **Both repos stay PUBLIC** (Vishnu, 2026-11-26); #355 ("private again") closed unmerged.
> (1) **Railway's "Wait for CI" is OFF** on the `tokenwalla` service: its config reads `checkSuites: false` (read-only connector check,
> 26 Nov), which is why `/health/` showed `9e8c654` while `main`'s run was still going (and on 25 Nov). CLAUDE.md says Railway holds a
> deploy on a red run: not true today. **Vishnu:** Railway → `tokenwalla` service → Settings → Source → turn on "Wait for CI" (a session
> can't change service config); check the two crons too. Until then, a merge is live before CI finishes: run both full suites locally
> before handing over any PR. (2) **Vishnu's Railway steps**
> below (staff weekly template + `SENTRY_DSN` on the crons), then a read-only check: Monday 30 Nov's payouts log shows the weekly
> summary sent. (3) Refunds and Fast2SMS, below. Done since 25 Nov: `APP_LATEST_VERSION=1.14.0` (live `/api/app-version/`).
> **Walk-ins are OFF** since 26 Nov 13:49 UTC (`WALK_IN_ENABLED=false`); they had stayed ON since 20 Nov only because the 25 Nov typo
> blocked every deploy. If Vishnu wants them back, it's a flag-table change (`True`).
> **Priority (item 86):** nothing to do until a hospital switches priority on (0 of 26 doctors today); on the first priority booking,
> read its Payment row: `doctor_fee` = the seat fee, `platform_fee` = 20.53 + our 5%. App #149 ships with December's first store build.

> 🟢 **2026-11-25 (audit before promotions): nothing broken found; vc65 (1.14.0) BUILT and UPLOADED to Play (Vishnu, reported 2026-11-25)** (from app `main` `b567ff1`, EAS `945f4525`, `~/Desktop/app/releases/tokenwalla-1.14.0-vc65.aab`; November's 5th, his go-ahead; tally app #147). Checked every PR since
> 17 Nov in both repos: backend **1564** (3 skipped, on #352's branch, zero `graph.facebook.com`), web **740**, app **870**, `tsc` and
> `expo lint .` clean; every field and endpoint vc65 reads is on the live API (`614d5b61`, all 401 not 404); tokenwalla.com read-only
> (home, Hindupur, a doctor page, a bad `/q/` link, `/partner`). **Fixed:** app #146 (`b567ff1`): no microphone permission (expo-camera's
> own library manifest declares `RECORD_AUDIO`, so its plugin option can't drop it; `android.blockedPermissions` strips it; the app never
> records sound), version 1.14.0. Web #353 (`293a4fe`, LIVE, seen on tokenwalla.com): the doctor page said "Available Today" above a day of Closed slots
> (24h-cutoff doctors); now "Available", like the app. **Vishnu's (a session can't do these):**
> 1. **Razorpay refunds:** still unconfirmed since the 21 Nov "Access is forbidden" block. Top risk before promotions bring cancellations.
> 2. **`payouts.cron`: add `WHATSAPP_TEMPLATE_STAFF_WEEKLY=${{tokenwalla.WHATSAPP_TEMPLATE_STAFF_WEEKLY}}`.** It is set only on the API,
>    but the Monday summary runs inside `run_daily_payouts`, so it has never sent (Railway variable names read 2026-11-25, values redacted).
>    Optional: `INFLUENCER_CODE_USES` as a reference too (5 on the API, the cron's default is 5, so nothing differs today).
> 3. **`SENTRY_DSN` on both crons** (`${{tokenwalla.SENTRY_DSN}}`): a crashed payouts run emails nobody; only Daily Ops shows it.
> 4. **Revoke the Fast2SMS key** (committed in `src/.env` on 2026-03-21, readable while the repos are public; never revoked), then switch
>    both repos back to private once #352's CI and its `main` run are green.
> 5. ~~Upload vc65 to Play~~ ✅ uploaded 2026-11-25 (Vishnu). Once Play shows it live: `APP_LATEST_VERSION=1.14.0`.
> 6. Standing: Postgres backups (70.1), Play App access (75), tell hospitals with no staff the ₹7 stopped, native hi/te/kn read,
>    submit the refund WhatsApp template (§23).

> 🔵 **Order for the next session (2026-11-25 day wrap; superseded: #352 merged as `7782971`, vc65 built, see the block above).** (0) **Both repos are PUBLIC** (`tokenwalla`, `tokenwalla.app`), made so by
> Vishnu on 25 Nov to get CI past the unpaid GitHub bill. Once #352's CI and its `main` run after merge are green, Vishnu switches both back
> to **private**, then fixes Billing & plans (until then, private = no CI = Railway holds every deploy). (1) **Merge web #352** (influencers
> change their own code; additive migration `0002`). (2) **vc65** (5th November upload, needs Vishnu's "build"; or wait for 1 Dec): carries
> app #136–#145. (3) Read-only 85d check after the 20:30 IST run; Vishnu's checks below.

> 🟢 **2026-11-27: influencers get a WhatsApp when admin marks them paid (item 81, #364 merged by Vishnu → `33824b7`, LIVE).** Vishnu's calls:
> the Paid message only (no approved / rejected / ready-to-be-paid messages); it shows the amount, visits, code, where it was sent (UPI, or
> the bank account's last 4) and the UTR; it ignores the patient opt-in; it tries to send from day one. **Template submitted
> 27 Nov** (a session, on Vishnu's go-ahead) exactly as `WHATSAPP_TEMPLATES.md` §24: the Tokenwalla account's list shows
> `influencer_payout_paid | Utility | English | In review`. Until it is Active each payout logs a `failed` row and nothing else
> changes. Seen in the same list: `staff_incentive_paid`, `staff_incentive_weekly` and `doctor_arrived` are all **Active**. Migration `notifications.0018` only adds the log's event choice (no SQL). **App:** no change (influencers use
> the web `/partner` page; the mark-paid response is unchanged).

> 🟡 **2026-11-25: influencers can change their own promo code (item 81, web #352, open).** Vishnu's calls: any time,
> live at once, pending and approved influencers (not rejected), no admin approval. Rules: 4–12 letters and numbers, not anyone's code
> now or before, no TOKENWALLA / ADMIN / FREE / DOCTOR / HOSPITAL / SUPPORT / OFFICIAL / RAZORPAY. **The old code keeps working** for the same
> influencer (old posts don't break) and is never given to anyone else (`InfluencerOldCode`, additive migration `0002`). Uses, commissions
> and order tags follow the influencer's id, not the code text, so a change resets nothing. `POST /api/influencers/me/code/`; `me/` and the
> admin list gain `old_codes` (additive). A pending influencer now sees their code ("works once you are approved"). **App:** no change (it
> only types codes at checkout, and the server returns the current code).

> 🔵 **Order for the next session (2026-11-25 wrap).** (0) **CI is blocked by GitHub billing** (both repos, since ~10:40 UTC 24 Nov; jobs
> "fail" in 2–3 s with no steps; `gh run view <id>` shows the billing note). Vishnu fixes it in GitHub → Settings → Billing & plans; then
> `gh run rerun` the failed runs on web #349 and #350 and app #144 and #145, and read them green. (1) **Merge order** (Vishnu): web #349, then
> #350 (`named_only` on `/hospitals/<pk>/incentive/`, additive), then this wrap; app #144 and #145 (app #145 needs #350 live to show
> anything new, and is harmless before). (2) **vc65** now also carries app #144 and #145.
>
> Earlier order (2026-11-24 wrap), still standing: (1) **App vc65**: everything merged in the app today (#136 OTP wait, #137 promo box,
> #138 reward card, #140 no main desk, #141 self check-in tag/switch + Share + pass Cancel line, #142 family Share wording, #143 earnings
> "update at once" wording) reaches phones only
> through it, and installed apps still offer "main desk" while `STAFF_NAMED_ONLY` is on. November's 5th upload: Vishnu approved it in session
> 2026-11-24 but has not yet said "build". Ask once, then follow `RELEASING.md`. (2) Vishnu's checks: Razorpay refund "Created on" for
> `TW-143124-F7B4B3`; tell hospitals with no staff the ₹7 stopped; a native read of today's hi/te/kn lines; `SELF_CHECKIN` when he wants it.
> (3) **Staff rewards (85d) on real data**, after the 20:30 IST run: admin Daily Ops clear of `staff_rewards_not_recorded`, admin
> Hospital Staff matching each hospital's own Payments tab. Nobody has seen 85d with real bookings yet; read-only, two screens.

> 🟡 **2026-11-24 (night): app screen check, 3 fixes OPEN (web #350, app #144, #145), CI blocked by billing.** Checked every patient
> and hospital screen built 20–24 Nov on Expo web (local API, all flags on, WhatsApp/SMS blanked). Working: My Bookings, Share my queue
> (own and family), pass line on Cancel, checkout (offer price, pass, promo refused / ₹21 / "4 more bookings", no promo with a pass),
> hospital queue, Payments, Analytics, self check-in switch, signed-in devices. **Fixed:** (1) app #144: the app used a fixed 2h cutoff
> for every doctor, but 6 of 26 live doctors use 1h (the app blocked slots 1–2h out that the website sells) and 2 use 24h (labelled "Full");
> now `isSlotClosed()` follows the server's `too_soon`, and closed slots say "Closed" like the website. (2) app #144: the selected
> Today / Tomorrow / All pill's count was white on a pale badge since July. (3) web #350 + app #145: with `STAFF_NAMED_ONLY` on, the
> incentive card and Payments still said "Add a UPI so we can pay it"; now figures when staff are added, "add your staff" when nobody is.

> 🟢 **2026-11-24: three gaps closed after a real-user check, LIVE (web #346 `9d63911`, app #142 `bb44934`; Vishnu's calls).** (1) Share my queue now works
> on a token booked for family: the message names who it's for ("Token for Amma at …"), the public page still shows no names. (2) The
> promo check says how many more bookings the code covers ("You can use it on 2 more bookings after this one", `uses_left`, additive;
> installed apps show the server's message). (3) Each self check-in pushes the hospital's devices ("🔔 Self check-in"). App half (the
> family message) is app #142, merged, rides vc65.

> 🟢 **2026-11-24 (wrap): everything built today is LIVE (API `886a112`).** #341 (self check-in behind `SELF_CHECKIN`, still `off`;
> Share my queue; web reward card; empty hospitals hidden; cron docs current) and #342 (promo codes ×5, which #341's merge had missed;
> Google sign-in tells a shop's number it is a shop account). App #141 and #136 are merged; they ship in **vc65**, not built yet (it would be
> November's 5th upload, approved by Vishnu earlier today). **Vishnu's updates today:** the field day at Sri Sarwodhaya is dropped (self
> check-in is off, so not needed); Meta `staff_incentive_weekly` is **live** (Active). **Google "asked again" report:** the link works,
> a patient account was linked today at 13:05 IST (`/admin/users/googleidentity/` row 24), and signing in again with that Gmail went
> **straight in** (Vishnu). **Closed.** Still Vishnu's: Razorpay
> refund "Created on" check, `SELF_CHECKIN` when wanted, telling hospitals with no staff that the ₹7 stopped, a native read of hi/te/kn.

> 🟡 **2026-11-24: promo codes work on up to 5 bookings per patient per code (`feat/nov24-batch`, item 81).** Vishnu's calls: 5 per
> patient per code, any time (another influencer's code has its own 5), the influencer earns ₹5 on each completed visit (up to 5 per
> patient), the number is the Railway variable `INFLUENCER_CODE_USES` (default 5; 1 = the old first-booking rule). A cancelled booking
> gives the use back. Cost per discounted booking: ₹5 off + ₹5 commission out of the ₹20.53 platform fee (about ₹4 left if the ₹7 staff
> reward also applies). No app change: the app shows the server's message.

> 🟡 **2026-11-24: everything pending built on `feat/nov24-batch` (Vishnu: "complete all features now").** Self check-in (item 59, behind
> the Railway switch `SELF_CHECKIN`, default off), Share my queue (item 84), the web reward card (85a), "which slots earn" closed (85c: paid tokens, every slot),
> empty hospitals hidden from the public list (the second Sri Venkateshwara, and Dr Mansoor Orthopedic with no doctors), "1 city", the dead
> Create Admin tab gone, cron docs current. Backend 1507, web 719. **App half** (tag, switch, Share button, pass Cancel line) on its own
> branch; Vishnu asked for a production build today after testing, November's 5th release, on his explicit go-ahead.

> 🟡 **2026-11-23: ROADMAP 85b built behind `STAFF_NAMED_ONLY` (default OFF), `feat/staff-named-only` + app `feat/staff-named-only`.**
> **ON since 2026-11-24 05:09 UTC (API, by Vishnu).** `payouts.cron` has it too (`${{tokenwalla.STAFF_NAMED_ONLY}}`, 05:12 UTC), so the nightly run holds unnamed visits.
> Vishnu's calls: a reward with no named staff is HELD until someone is named, 30 days, then dropped at ₹0; behind a Railway switch.
> Off = exactly today. On = no "main desk" in the picker, a "N rewards need a name" card on the queue (web + app), "Front-desk staff"
> is "Staff". **Before Vishnu turns it on:** tell the hospitals that have no staff added (their ₹7 to their own UPI stops), and the
> app half must be in a store build or old installs still offer "main desk" (that pick is held, and named on the website's card).

> 🟡 **2026-11-23: the checkout promo box hides while promo codes are off, `feat/hide-promo-when-off`.** Asked by Vishnu after a check
> found the code works (50 backend + 18 web tests) but `INFLUENCER_CODES_ENABLED` was never set on Railway, so every code typed on the
> live site is refused. `/payment/pass/` (already called by checkout) adds `promo_codes_enabled` (additive); the website shows the box
> only when it is true. **App:** tokenwalla.app#137 does the same (`utils/payment.promoOffered`); JS only, next production build.

> 🟡 **2026-11-23: OTP Resend waits 10s, 15s, 30s, then 60s (was a flat 60s), `feat/otp-cooldown-ladder`.** Asked by Vishnu while
> testing. Per number; a correct code or an hour with no OTP starts it over; the 10-a-day SMS cap is unchanged. The server now says the
> wait as `retry_after` (additive, on the send and the 429) and every website OTP button counts it down. **App:** tokenwalla.app#136
> reads `retry_after` on all 10 OTP screens (60s if the server doesn't say); JS only, rides the next production build.
> **Also reported, not fixed: Google sign-in asked a returning patient for the mobile + OTP again** (live website and installed app,
> after a first sign-in that finished). The code signs a linked Google account straight in and only a password reset (hospital) or
> an account delete removes a link, so the cause is in the data: Vishnu to check `/admin/users/googleidentity/` for his Google email.

> 🟢 **2026-11-22 (wrap): the Railway cutoff is behind us; refunds are the open question.**
> 1. **Razorpay refund block, status unknown (Vishnu).** Refunds failed with "Access is forbidden" on 2026-11-21 at 14:12 IST (booking 47).
>    Booking 47 was COMPLETED on 2026-11-22, so it no longer needs a refund. Vishnu received a refund for `TW-143124-F7B4B3` on the morning of
>    2026-11-22, but no cancel or refund went through our server between the block and 07:30 IST on the 22nd, so it was most likely created
>    before the block (or from the dashboard). **Check:** Razorpay Dashboard → Refunds → that refund's "Created on". Otherwise the next real cancel
>    is the test: a failed refund answers 502, and Sentry's 5xx alert emails Vishnu within a minute. Keep the support ticket open until then.
> 2. ~~**Vishnu (field):** one full day at Sri Sarwodhaya with every walk-in on a TokenWalla token.~~ Dropped 2026-11-24 (Vishnu: not needed while self check-in is off).
> 3. **Switched off and waiting on Vishnu:** `INFLUENCER_CODES_ENABLED` (item 81, built), the item-49 WhatsApp templates (Active at Meta).
>    Checks only he can do: Railway Postgres backups (item 70.1), Play Console App access (item 75). (Meta `staff_incentive_weekly`: live, per Vishnu 2026-11-24.)
> 4. **Small, for a session:** `backend/notifications/CRON_SETUP.md`, `CAPACITY.md` (lines 69, 152, 190) and the docstrings of
>    `send_pass_expiry_reminders`, `close_stale_bookings` and `mark_daily_no_shows` still describe the deleted Railway files.
> **Lesson from 14b:** each cron service has its own variables. A flag the cron code reads (today `STAFF_INCENTIVE_ENABLED`) must exist there
> too, as `${{tokenwalla.NAME}}`, or the cron silently reads the default.

> 🟢 **2026-11-21 (evening): item 14b is DONE, ten days before the Railway cutoff.** The three config files are deleted (#329) and all
> three services run from dashboard settings: API deploy proven (`/health/` → `4facda69`, migrations ran), reminders cron firing every 10 minutes,
> payouts cron ran at 15:00 UTC. User `9999999999` (the old pre-deploy's password reset) doesn't exist (0 users), and no booking is owed
> the ₹7 incentive. Still open from this morning: Razorpay's refund block.

> 🟢 **2026-11-21 (wrap): web + app cross-check — 4 bugs fixed, web LIVE (`/health/` → `0b8780a3`), app merged in no build.**
> Web #321 → `0b8780a`; app #134 → `0d17fec`. Fixed: (1) the app said "You're next! Head to the clinic" hours before the slot
> (web had it fixed in #320, the app was missed; now "You're first in line. Your slot is at …" until the last 30 minutes); (2) Cancel
> said "Refund in 5–7 days" on web and app (and the app's confirm "Refunds are processed within 5–7 business days"), even under 2 hours
> where nothing is refunded; now "Part refund if 2+ hrs before slot"; (3) the web doctor page said "Refundable if cancelled 2hrs before
> slot" (the app already said "Part refund"); (4) the admin Support page showed made-up numbers (+91-9000000001…); now +91-7286995933.
> Dead code removed: web `IsOwnerOrAdmin`; app `getStoredNotifications`, `_resetUpdatePromptForTests`, `CenterKind`. Live check: the
> new strings are in the live bundle and lazy chunks, the old ones and the fake numbers are gone. **Not seen:** the live pages in a
> browser; the app change on a phone (JS only, first December build).
> 1. ~~**Vishnu, top risk: item 14b, the 2026-12-01 Railway deadline — 10 days.**~~ ✅ done 2026-11-21 evening. Nothing records it as done. Without it, crons
>    (reminders, no-shows, nightly payout ledger) and pre-deploy migrations stop silently.
> 2. **Vishnu (field), unchanged from 2026-11-20:** one full day at Sri Sarwodhaya with every walk-in on a TokenWalla token.
> 3. **Small, open:** a native reader checks the new hi/te/kn lines (web `refundNote`; app `mb_queue_first`, `refund_in_days`,
>    `mb_refund_note`); the app's Cancel line doesn't special-case pass bookings the way the web's does ("the visit goes back on your
>    pass" / "this ends your pass"); "8 doctors across 1 cities"; the dead Create Admin tab at `/2004` (`src/ADMIN/Admin.js`,
>    `ADMIN_SETUP_KEY` deleted so it answers 503); Sri Venkateshwara clinic listed twice (data).

> 🟢 **2026-11-20 (wrap): walk-ins can get a TokenWalla token again — the pilot step is Vishnu's.** Today a money-path walk as a
> patient (Razorpay test mode) found one bug, the cancel toast promising a refund that wasn't coming (fixed, #314, item 83). The
> growth question became: no Hindupur desk runs its whole queue through TokenWalla ("No, paper tokens"), so Share my queue (item 84)
> is specced and **parked**. The *Add walk-in* button came back behind `WALK_IN_ENABLED` (#315, item 50), and Vishnu switched it ON
> and saw it live. It is ONE switch for every hospital, not per hospital.
> 1. **Vishnu (field):** at Sri Sarwodhaya (Jathin as backup), have the desk give every walk-in a TokenWalla token for one full day.
>    This is what unparks item 84 and is the actual demand lever.
> 2. **Session:** after that day, read the queue it produced (completed count, walk-in vs online) from the hospital's live dashboard
>    with Vishnu, before building anything. If the desk used it all day → build item 84's slice as specced.
> 3. **Not done today:** priority, shop, scan and paid-reschedule checkouts were not walked in a browser (tests cover them); the app's
>    Add walk-in button is built behind the same flag (app #133, waiting for merge; ships in December's first release); the
>    Hindupur CRM sheet still says all 9 are "Pending"; Sri Venkateshwara clinic is listed twice on the live site (one empty).
> 4. ~~Open question for Vishnu (item 83): should "You're next! Head to the clinic" wait until near the slot time?~~ Answered yes; web LIVE (#320), app merged (#134), 2026-11-21.

> 🟡 **2026-11-20: influencer promo codes, ALL 3 slices built (item 81; PRs stacked `feat/influencer-codes` → `feat/influencer-onboarding` → `feat/influencer-admin`, NOT merged; merge in that order).** Slice 2: the private `/partner` page (sign up with OTP, log in, apply from an existing patient account, dashboard with code, uses, bookings, earned, payout details). Slice 3: admin Influencers page (Pending / Active / Rejected with Instagram link, stats, Approve / Reject) and a Payouts tab with Mark paid (UTR, minimum ₹100). Link-click counts were NOT built (code-only, no link). Slice 1 notes follow. A patient's first booking
> with an approved influencer's code is ₹5.00 off (₹25.37 → ₹20.37, from our platform fee only) and the influencer earns ₹5 once the visit is
> COMPLETED. Built: the `influencers` app, `fees.py` flag, create-order `promoCode` + verify rebuild, `Payment.influencer(_discount)` (migration
> `payments.0022`, additive), nightly commission step, `POST /api/influencers/check-code/`, the promo box on `Payment.js`. Ships **dark**:
> `INFLUENCER_CODES_ENABLED` is unset on Railway, so nothing changes until Vishnu sets it. **Next slices:** (2) a private registration page
> (one link for everyone, not in the menu or sitemap, noindex), the influencer's own dashboard (uses, bookings, earned) and link-visit counts if
> wanted; (3) the admin Influencers page (approve or reject, Instagram ID, stats) and Mark paid with a UTR, minimum ₹100. **Until slice 2 there is
> no way to create an influencer except the Django admin.** Decisions (Vishnu, in session): flat ₹5 each; first booking only; same private link for
> everyone with admin approval; manual UPI or bank payouts; block repeat use on the same account or mobile; no QR. **Open:** the staff incentive
> (₹7, when on) stacks, leaving about ₹3.76 of the ₹15.76 platform fee on a first booking at such a hospital.

> 🟡 **2026-11-18: full test sweep + Vishnu's answers.** Both suites green on `main` `2a4fee9` (backend 1334, 3 skipped; web 596),
> `makemigrations --check` clean, every `/api/` endpoint has a test, and every public, patient, hospital, admin and shop screen loaded locally
> with no console errors. **Two patient-facing bugs found and fixed as item 79 (LIVE, web #295; app #124 merged, in no build):** the My Bookings queue panel says "You're next! Head to the
> clinic." on a FUTURE booking that is first in its slot (no date check, web and app), and a shop-booked token shows the customer "Cancel →
> Refund in 5–7 days" that the server then refuses. **Vishnu's answers:** item 57 rotations all done (closed below); password floor stays 6;
> item 59 not now; item 76's "verify never arrives" backstop stays unbuilt (watch the admin Paid, no token card); PR #292 merged (`92e8c32`, item 60x). **Still Vishnu's, and the top one: item 14b, the 2026-12-01 Railway deadline (13 days), NOT done.** Without it
> the crons stop, past bookings stay Confirmed with Cancel showing, and the nightly payout ledger stops.
> **Small polish found, not scheduled:** the doctor page says "Refundable if cancelled 2hrs before slot" while checkout says 70/60/50%;
> "8 doctors across 1 cities"; the admin Support page has a made-up phone (`src/ADMIN/Support.js:5`); `/2004` still shows a dead Create Admin tab.

> 🟢 **2026-11-17: ChatGPT / Bing / Google discoverability is LIVE (item 74, web #279 → `7dcd6ad`).** Every doctor, the
> city, 8 specialty pages, 19 hospital pages, the scan centre and the static pages now serve their own title, canonical,
> text and JSON-LD to crawlers that run no JavaScript. `/doctors-in-hindupur` and the other asked-for URLs 308 to them.
> **Vishnu, in order (item 74 has the detail):** Search Console URL inspection + Request indexing on three pages; Bing
> Webmaster Tools → verified. (All done: IndexNow sent, 202; Google sitemap reads 64; six pages indexed; apex 308; Bing verified, sitemap submitted.) Then look at
> Search Console → Pages in 2–4 weeks. **Open follow-ups:** `providerLabel` "Dr. Dr.Keerthi" (web + app, a proposed
> session); a native reader for the new hi/te/kn `cityDoctors` lines.

> 🟢 **2026-11-16: medical stores join the shop login (item 72d). Web #274 is merged and live (`6650f03`); app #113 is merged (`af50759`), in no build.**
> A shop picks Stationery / Xerox or Medical store when it signs up; same ₹5 deal, same flag, doctor tokens only. No money path changed;
> `shops.0003` adds `shop_type` (`db_default='stationery'`). **Live check:** `/health/` → `6650f037`; the "Type of shop" sign-up is in the live
> bundle (lazy chunk 176). **Not seen:** a real shop's dashboard on live, a real medical store signing up.
> **App #113** ("Stationery or medical shop? Register here →" on the login screen, opens the website) ~~waits for the first December build~~
> **ships in vc60 / 1.11.0**, built later the same day as November's **3rd** release on Vishnu's explicit go-ahead (vc59 was uploaded, the 2nd).
> vc60 = app `main` `32e80df`, EAS build `7ebf2999`, file `~/Desktop/app/releases/tokenwalla-1.11.0-vc60.aab` (checked: 1.11.0, Railway API,
> publishable live key, same signing cert). Also in it: #110 (ranking), #111 (axios), #112 (text overflow), #114 (password eye inside the field
> beside Get OTP, patient + hospital login). **Vishnu's:** upload to Play; after it's live set `APP_LATEST_VERSION=1.11.0`; merge app #116 (tally).
> **Still open:** a native reader checks the hi/te/kn `shop_register_link` lines (the session wrote them); on a phone, the Telugu Payment screen
> and Doctors list (#112). No device run of vc60. November is now **3 of 2**: the next production build waits for December.
> **Also merged today, by another session:** #275 (item 73, admin Hospital Staff page, `d166b0c`). Not checked by this session.
> **Still true, from the 2026-11-14 blocks below:** the Railway deadline (item 14b) is now **15 days** away and is still Vishnu's.

> 🟢 **2026-11-14: UI audit + security check. Web #269 is merged and live (`5dec7e7`); app #111 and #112 are open.** #269 (one commit per fix): slots in clock order, the Django admin login under the five-try cap, one counted tap per IP per hour (the ranking can't be scripted), readable My Bookings badges, a contrast pass, the payments example, "Closed" for passed slots, page `h1`s, "1 doctor", and "Andhra Pradesh" instead of "AP & Telangana". No migration, nothing on `/api/payment/*` or `/api/bookings/*`. App #111: axios 1.21.0 (December build). Counts: backend **1245** (3 skipped), web **491**.
> **Live check after the merge (read-only):** the API `/health/` reports `5dec7e79`; all 22 doctors with 2+ slots come back in clock order; the site's HTML and JS say Andhra Pradesh only, and the live CSS has the new grey and the `.badge.badge-*` rule. The admin login cap and the tap limit were not exercised live on purpose (it would lock the real admin out / inflate real taps).
> **App #112 (open): text no longer runs out of buttons on phones** (Vishnu saw it). On a device a label beside an icon or an amount keeps its full width and runs past the edge; Expo web wraps it, so it never showed there. Worst: the Telugu Pay button label (13pt past the button at normal size) and the doctor card's walk-in footer pushing "Book now" 44pt off the card; also My Bookings' call line, the Contact email, and more at a large system font. Plus "Andhra Pradesh" in the app's four languages. App jest **756**. Ships with the next store build (December); **then look at the Telugu Payment screen and Doctors list on a phone.**
> ~~**Open, waiting on Vishnu (2026-11-14 wrap):** merge web #270 (docs, CI green) and app #112, then app #111.~~ ✅ all three merged (checked 2026-11-16). App merges don't release anything; both ship in the first December build.
> **App hospital dashboard, left unchecked (Vishnu: "no need", 2026-11-14):** the queue's Today/Tomorrow views, Services → Doctors, Payments, Profile, Users and Analytics were checked (only Poster/Edit overflowed, fixed in #112). Not checked: the All filter, Services → Scans, and the pop-ups (Add/Edit doctor, On leave, Share, desk staff, Poster, scan editor, bulk edit, import). If he reports overflow there, the method is in memory `ui-audit-recipe` (Expo web + phone text layout emulated).
> **Vishnu, 2026-11-14:** deleted `ADMIN_SETUP_KEY` on Railway; read back live (`/api/auth/create-admin/` → 503 "not enabled").
> **Small follow-ups, none urgent:** the scan page titles a passed slot "fully booked"; borderline contrast (date strip 4.4:1, home "Booking Fee" 4.2:1); app tokens could move to SecureStore with a native build; refresh the local `backend/venv` from `requirements.txt` (Vishnu's machine). **The biggest security gap is still item 57's rotations** (open since 2026-10-22), then the 2026-12-01 Railway deadline (14b).

> 🔴 **2026-11-14: DEADLINE 2026-12-01 (17 days): Railway stops reading `railway.json`, `railway.cron.json` and `railway.payouts.cron.json`.** Without the dashboard fields filled first, migrations stop running before deploys and both crons (reminders, no-shows, nightly payout ledger) go dark with no error. **Vishnu's, ~30 minutes, one sheet: item 14b, "THE SINGLE SHEET".** Docs-only change this session; nothing in Railway was touched. Item 57's rotations are still open beside it.

> 🟢 **2026-11-13: doctor ranking fixed and merged (web #266 `1ea6415`, app #110).** The list ordered by raw experience + slots, so a newly added doctor out-ranked one patients had opened. Now: availability 100 + city 50 + experience (max 10) + slots (max 5 x 2) + taps (max 30) + completed bookings (max 40), log-scaled; one shared `src/services/doctorRank.js` used by `/alldoctor`, the home page and `/doctors/:city`; the admin doctors table shows Taps and Done; additive read-only `booking_count` on `/api/doctors/`. No migration, nothing on `/api/payment/*`. Counts on the PR branch: backend **1233** (3 skipped), web **483**, app jest **748**.
> **Not done / not seen:** the live site after deploy (admin Taps/Done columns, `/alldoctor` order, `booking_count` in the live `/api/doctors/`); the app change is JS-only and ships with the next production build (**November: 2 of 2 used, so it waits for December**). Weights are a guess: with 4 lifetime bookings the booking term is ~0 today, so revisit once there are real bookings.
> **Everything in the 2026-11-11 block below still stands** (Vishnu's list: item 57 rotations, region compare, Meta `staff_incentive_weekly`).

> 🟢 **2026-11-11 (end of day): capacity measured, three small PRs merged, vc56 live. What is left is Vishnu's, then a post-deploy look.**
> Merged and live today: #254 (CAPACITY.md), #255 (`USER_RATE` env var, default unchanged), #256 (doctor list: leave days prefetched, was one query per doctor; ~67 to ~217 req/s locally on a local database).
> **Vishnu did today:** vc56 (1.9.0) uploaded to Play and `APP_LATEST_VERSION=1.9.0` set (read back from `/api/app-version/`: `latest_version 1.9.0`, `min_version` empty); `ANON_RATE` and `USER_RATE` set on Railway (both together, value his).
> **Meta:** `staff_incentive_paid` is **Active**. `staff_incentive_weekly` was **submitted by a session via Chrome 2026-11-11, status In review**.
> **Vishnu, in order:**
> 1. **`WHATSAPP_TEMPLATE_STAFF_WEEKLY=staff_incentive_weekly` is ALREADY SET on Railway (Vishnu, 2026-11-11), but Meta still shows the template *In review* (read 2026-11-11, after the set).** Until it is Active a Monday send fails with `132001` in `WhatsAppLog` (nobody is messaged; a re-run retries it). Check WhatsApp Manager first: Active = done; Rejected = bring the reason to a session, or clear the variable meanwhile.
> 2. **Railway: compare the API service region with the database region.** Live `/health/` takes ~0.6 s server-side (connect is 70 ms); locally it is 10 ms. `/api/doctors/` ~1.0 s total. A cross-region database would explain it. A session can't see this.
> 3. Railway → Metrics: memory and CPU after the 3×8 gunicorn and the throttle change. Then open the hospital dashboard signed in and watch it for 30 s (a session did not test logged-in pages).
> 4. Still open from 2026-11-08: item 57 rotations (Razorpay, DB password, `SECRET_KEY`), doctor fees below 0, confirm database backups (item 70.1), the apex redirect is 307 not 308 (Vercel domain setting).
> **Found today:** DRF's `UserRateThrottle` also charges anonymous requests by IP, so the anonymous ceiling is `min(ANON_RATE, USER_RATE)`; raise both together. `HospitalQueueView` is NOT unbounded (7 back / 30 ahead, 12 queries flat from 60 to 1000 rows, 29 to 98 ms, 49 to 445 KB), so item 70's old worry is closed. `/verify/` is still unmeasured (the script can't drive it), and `/create-order/` 502s in bursts (Razorpay's test API pushed back; one call at a time was clean).
> **For a session:** item 70.2 is done as far as it can be locally (reads + `--checkout`). A run against a real local database server needs Vishnu to start that server himself: the guard blocks starting one from a session, by design. Other `CAPACITY.md` figures ("cap is not enforced", the ~120-patient saturation point) still describe pre-hardening code. Item 59 still waits on Vishnu's four answers.

> 🟢 **2026-11-10 (end of day): web and app code are merged; what is left is Vishnu's.**
> Live: ₹12 reschedule + cap of 3 + 90-day My Bookings + photo cleanup (item 68), ₹7 staff incentive (60), several front-desk staff with PINs (69). App: #86, #87, release #88 merged; **vc56 (1.9.0) is built** (`~/Desktop/app/releases/tokenwalla-1.9.0-vc56.aab`, from `04e5ebe`) and **not uploaded**; November is 2 of 2 once it is.
> **Vishnu, in order:**
> 1. **Upload vc56 to Play** (release notes were drafted in chat), then set `APP_LATEST_VERSION=1.9.0` on Railway once Play shows it live (leave `APP_MIN_VERSION` empty). Install it on a phone first: the reschedule button and the "At the desk" picker were only tested in jest and on the website.
> 2. Merge app #89 (the vc56 tally row) if it is still open.
> 3. Still from 2026-11-08: item 57 rotations, doctor fees below 0, Meta approval of `staff_incentive_paid`.
> **For a session:** not yet proven on real services: a paid ₹12 checkout, the verify-side refund of a refused 4th reschedule, Cloudinary deletion, and a nightly run on live data writing per-person ₹7 rows. After the first live nightly run, check `/Adashboard/payouts` shows one row per person. Remove the ₹5 plan (item 68's checkbox) only after vc56 has rolled out.
> The 2026-11-08 block below still stands for items 57 and 59.

> 🟢 **2026-11-08 (end of day): nothing is open in either repo. What's left is Vishnu's, then item 59's questions.**
> Merged today after the security review: web #226, #220, #236, #237, #238, #239, #240 and app #83 (details: Done, 2026-11-08 end of day).
> Security self-rating given in-session: **about 7/10, 8.5 once item 57 is done** (code paths are solid; the unrotated secrets are the gap).
>
> **Vishnu, in order:**
> 1. **Item 57: rotate Razorpay keys → the database password → `SECRET_KEY` (50+ random characters; signs everyone out).** Open since 2026-10-22.
>    One variable per change, a WORKLOG line each.
> 2. **Django admin → Doctors → sort by fee; fix any below 0** (checkout refuses them since 65a).
> 3. **Meta: approve `staff_incentive_paid`** (WHATSAPP_TEMPLATES.md §18). Until then the "you've been paid" message logs `failed`; payments are unaffected.
> 4. **App production build** with app #80 (staff-incentive screen) and #83 (copy) when wanted: their API is live (#238). Count November in the app's
>    `RELEASING.md` first (cap two a month; November has none counted yet, vc54 / 1.8.0 was built 2026-10-29 and is pending upload).
> 5. **Optional:** Railway logs for `oversold_refund OK` before 2026-11-07 (the closed 64a window).
>
> **For a session:** item 59 (self check-in) once its four questions are answered; otherwise the "decided against" list in item 67, each only if
> Vishnu asks. The 2026-10-29 block below (posters, item 49, Google items, November app prep) still stands.

> ✅ **2026-11-08: the security review is fully shipped. Items 63–66 are merged and live** (web #224, #225, #227, #228, #229, #230, #231, #234).
> Every finding that was planned for building is fixed in code; what was deliberately not built is item 67. #232 and #233 were closed unmerged
> because #234 was stacked on them and its squash-merge carried their changes (lesson: **don't stack PRs** — merging the top one ships the stack).
> Counts on `main` `7551b97`: backend **1096** (3 skipped), web **411**. Backend `pip-audit`: **no known vulnerabilities** (211 at the start).
>
> **Still Vishnu's, in order (nothing here can be done by a session):**
> 1. ~~**Delete `ADMIN_SETUP_KEY` on Railway.**~~ ✅ **Done by Vishnu 2026-11-08** (reported in-session ~06:20 UTC; the session did not read or set it).
>    With it unset, `settings.ADMIN_SETUP_KEY` defaults to `''` and `/api/auth/create-admin/` answers 503 "not enabled".
> 2. **Item 57: rotate Razorpay keys, then the database password, then `SECRET_KEY`** (signs everyone out). Open since 2026-10-22. Make the new
>    `SECRET_KEY` 50+ random characters: it signs every login, and PyJWT 2.15 (66b) warns below 32 bytes.
> 3. **Django admin → Doctors → sort by fee; fix any below 0.** Checkout now refuses those doctors (65a), so a live one is silently unbookable.
> 4. **Optional:** search Railway logs for `oversold_refund OK` before 2026-11-07 and check whether any of those payment ids also has a booking
>    (the 64a double-payout window, now closed). Tell the next session if any match.
>
> **For a session, next:** ~~item 67's small PR~~ (done 2026-11-08), ~~then landing item 60's stranded branch~~ (landed 2026-11-08; app #80 is unblocked once it is live), then the 2026-10-29 list underneath (item 59's questions, November app build prep).

> ✅ **2026-11-08: PR #226 (`feat/doctor-photo-viewer`) MERGED (`1616250`).** (Was: open, brought up to date with `main`.) Doctor photo viewer, the mobile UI fixes,
> admin booking counts and Slot, the hospital's number on the booking token. Additive API fields only (`booking_count`, `hospital_mobile`), no migration.
> The privacy question is settled: `Hospital.mobile` was already public (`GET /api/hospitals/` and the doctor page show it), so the token adds no new
> exposure. Still open: a token reopened from My Bookings has no hospital number; the admin pages beyond Users/Reports/Overview are unaudited at 375px.
> Local recipe for the UI audit: `tokenwalla-api-e2e` + `tokenwalla-web-localapi`, test hospital mobile 9000000777 in the local sqlite DB (throwaway
> password; reseed if lost). Never press Call/Hold/No-show locally (live WhatsApp creds).

> 🔴 **2026-10-29 (end of day): item 57 (Railway) is still first and still all Vishnu's. Behind it: item 59's four questions. Nothing is open in either repo.**
> The QR poster (item 58) is **LIVE** (web #210 → `6f90f65`); the app halves, #76 and the book-ahead mirror #77 (`0f30760`), are both merged and
> in no build. No `/api/payment/*` change and no migration anywhere today.
>
> **What's left, in order:**
> 1. **Item 57, Vishnu: rotate.** Razorpay, then the database, then `SECRET_KEY` (signs everyone out: a quiet hour), then the rest, one variable
>    per change with a WORKLOG line each. Nothing is logged yet, and Railway's email is dated 2026-10-22. Two GitHub tidy-ups sit with it: confirm
>    the "sony laptop" token (20 Oct) is his, and remove the Render GitHub App (Render is gone). A session can only prepare these, never do them.
> 2. ~~**Merge app #77 (Vishnu).**~~ ✅ merged 2026-10-29 (`0f30760`). It, #76 and #72 to #75 ship with November's first store build, after a
>    `preview` build (the 2-a-month cap; October is at six).
> 3. **Item 59 (self check-in): Vishnu answers four questions, then a session builds it.** Default ON or OFF per hospital; geofence yes or no;
>    how a number with no account joins (the sign-up popup, or an OTP-only path that makes a password-less account); which Hindupur hospital
>    pilots it. The page it reuses is live. Spec: item 59 below.
> 4. **Put one poster on one wall (Vishnu).** Dashboard → *Poster* on a doctor card → Print, then scan it with a phone. This is what item 58 is
>    for, and it has never been done on paper. Demand (item 7) is still the real constraint.
> 5. **Item 49 switch-on and the Google items** are unchanged and Vishnu's (two `send_test_whatsapp` runs, then two Railway variables; the apex
>    308; Business Profile support; the 2026-11-01 Search Console look).
> 6. **For a session, when asked:** November app build prep (below), the small web fixes, the Footer check from the dropped booking chat
>    (item 40), slices 5 to 7 of item 53, and item 58's open points.
>
> **November app build prep (a session, one PR each, `preview` build first):** drop the unused microphone permission (`RECORD_AUDIO` comes from
> the `expo-camera` plugin's default: `recordAudioAndroid: false` in `app.json`); make `npm run lint` `expo lint .`; dependency drift (`expo`
> 54.0.37, `expo-constants` 18.0.14, `axios` 1.15 → 1.20, `nanoid`). **Say the month's number before cutting one:** the app's
> `RELEASING.md` heading line still reads "October 2026: 3 of 2 used (vc44, vc45, vc50)", but the paragraphs under it count to six (vc51, vc52 and
> 1.7.0 / vc53 are the 4th to 6th), so October is six and November starts at zero. Fix the heading when the November row goes in.
>
> **Why this order:** unchanged in kind (money and security first, then what stands between built work and patients, then the one feature
> waiting on answers rather than code). Today's change: slice 8 and the poster are built, so nothing is waiting on a session except what Vishnu
> decides, merges or puts on a wall.
>
> **Small things found today, none urgent:** `services/logout.cleanup.test.ts` in the app failed once under load ("logout's unregister joins a
> refresh already in flight", 2 calls where 1 was expected) and passed 3 of 3 alone and in two clean full runs; the app checkout carries a stale
> `.claude/worktrees/city-intent/` copy that `expo lint .` scans (17 warnings, none ours); the Gmail connector's login has expired (reconnect it in
> connector settings); the Razorpay dashboard is left in **Test mode** (as found), so the Live view needs the toggle.

> 🔴 **2026-10-28 (earlier; the order above supersedes it): Railway had a security incident (item 57). It outranks everything below, and every step of it is Vishnu's.**
> No code and no API changed. A session may set `PASS_ENABLED` on Railway and nothing else (`CLAUDE.md`), and rotating any of these
> restarts the service, so a session can only prepare, never do.
>
> **What's left, in order:**
> 1. ~~**Find out if we were hit.**~~ **Railway emailed Vishnu on 2026-10-22 and told us to rotate everything; no rotation is logged yet.** Found
>    2026-10-29 in Vishnu's Gmail, read in Chrome with nothing clicked: "Urgent: Railway Security Disclosure - Rotate Credentials" from
>    `support@railway.app`, Thu 22 Oct 05:48, six days before item 57 was written. It is a general disclosure ("may have accessed encrypted
>    environment variables and, for some of them, obtained the decrypted contents"; "immediately revoke and reissue all environment
>    variables"), not a statement about our workspace in particular, so whether we are among the 1.85% is still unknown; the advice is the same
>    either way. Railway posts a status update daily at about 16:00 UTC.
> 2. **Rotate, in item 57's order: Razorpay, then the database, then `SECRET_KEY`,** one variable per change, a WORKLOG line for each.
> 3. **Then the rest of Now below, unchanged,** ~~starting with item 53 slice 8~~ (built and merged 2026-10-29: app #77).
> 4. **Looked at 2026-10-29 in Vishnu's Chrome, read-only, nothing saved:** the city question opens on the live home page ("What are you looking
>    for in Hindupur?": Doctor / Scan or test / Hospital); a signed-in hospital's queue has no *Add walk-in* button; the doctor form has the
>    *Book ahead* picker (No limit, then Today and tomorrow only, then the next 2 to 6 days). **Not seen:** the picker on the test editor, the
>    patient date strip, a booking refused by it, or any of this on a phone.
> 5. **Misuse checks, 2026-10-29: GitHub, Meta and Razorpay read, nothing odd** (Meta: 5 sent and 0 delivered on 20 to 22 Oct; Razorpay: no
>    payment, refund or webhook in that window, one live key from 12 May that has never been rotated). **2factor and Cloudinary are still
>    unread:** that Chrome is not signed in to them. Two small things from GitHub are in item 57 (a "sony laptop" token to confirm, the Render
>    app to remove). **Nothing odd does not lower the rotation's priority:** a quiet window says nobody used the keys, not that nobody has them.
> 6. **Product direction, decided 2026-10-29 (Vishnu; nothing built):** specs for **item 58** (clinic QR poster and share link) and **item 59**
>    (self check-in QR) are written after item 57; build 58 first, web first, and the app mirror rides November's first build. **Item 40
>    (booking chat) is dropped.** Vishnu said to leave 2factor and Cloudinary unread. Both new items are ranked by one question, "does it
>    add bookings?", because item 7 (demand) is still the real constraint.

> 🟢 **2026-10-27 (end of day): the free reschedule is fixed and live (web #205 → `3fce885`); nothing is open in either repo; `APP_LATEST_VERSION` is 1.7.0.**
> No change on `/api/payment/*`. One new refusal on `PATCH /api/bookings/reschedule/<id>/`: a 400 `{message}`, which the app already shows.
>
> **What's left, in order:**
> 1. ~~**Item 53 slice 8**~~ ✅ **BUILT and MERGED 2026-10-29: app #77 (`0f30760`, in no build).** As written then: **the app mirror of slice 4 (a session; the app repo at `~/Desktop/app/Tokenwalla`, its own PR off app `main`).** The app
>    does not mention `max_days_ahead` anywhere, so this is a whole feature there. **Half 1, the hospital forms:** a `BookingWindowPicker.tsx`
>    that mirrors the website's `src/hospital/BookingWindowPicker.js` (blank = "No limit (next 7 days)", then 1 to 6 as "Today and tomorrow
>    only" / "Today and the next N days"; `MAX_DAYS_AHEAD = 6`), put into `app/(hospital)/(tabs)/dashboard.tsx` (the doctor form) and
>    `components/ScanEditorModal.tsx` (the test editor) and threaded exactly like `booking_cutoff_hours` is in each: type, blank default, load
>    from the record, payload (send the blank, so it clears to NULL). **Half 2, the patient date strips:** show `stripLength(provider)` days
>    (mirror `src/services/bookingWindow.js`) on the patient booking screens (`app/(patient)/doctor/[id].tsx` for a doctor; find the scan
>    one first). It rides November's first build, a `preview` build first (October is at 6 production builds; the cap is 2 a month).
> 2. **Item 49 switch-on (Vishnu): the templates are Active now, so this is unblocked.** Read 2026-10-27 in WhatsApp Manager on the
>    **Tokenwalla** account (`973395062366160`): `booking_confirmation_link` and `priority_booking_confirmation` are both **Active – Quality
>    pending** and both **Utility**, so the family sentence stays. Left, in the Railway shell and Variables (a session may not touch either):
>    `send_test_whatsapp <mobile> --template booking_confirmation_link`, then `--template priority_booking_confirmation`; then set
>    `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK=booking_confirmation_link` and `WHATSAPP_TEMPLATE_PRIORITY_CONFIRM=priority_booking_confirmation`.
>    Both default to empty (`settings.py`), and #164 does nothing until they are set.
> 3. **Google (Vishnu): a first look 2026-10-27, read-only, shows it is working; two things are still his.** *Seen:* `/doctors/hindupur` and
>    `/doctor/12` are indexed (URL inspection; the city page crawled 2026-10-25 22:58, found through the sitemap); Sitemaps reads **35**,
>    Success, last read 25 Oct; 7-day Performance 15 clicks, 83 impressions, position 6.4; the new Business Profile description is live and
>    the panel reads 5.0 from 4 reviews and 214 views (203 on 10-25); a signed-in Chrome search puts TokenWalla at **#9** for "doctor
>    appointment hindupur" and **#6** for "hindupur doctor appointments" (not on page 1 on 10-25; one signed-in reader, so encouraging, not
>    proof). *Still open:* the apex is still a **307** (`curl -I https://tokenwalla.com/`, Vercel → Domains → Edit → 308); the phone
>    (072869 95933) and the SMS chat link are still "pending, taking longer than expected" (**Contact support** is Vishnu's). The Pages
>    report said "last update 23 Oct" (13 indexed, 6 not), so the 2026-11-01 look still stands. *Unexplained:* Search Console's Review
>    snippets shows "1 valid item" on `/doctor/12`, yet the live HTML has no `aggregateRating` (`curl`, 2026-10-27); probably an old crawl, not checked.
> 4. **Vishnu's (carried):** look at the book-ahead picker and date strip, the live city question and the missing *Add walk-in* button
>    (items 1 and 4 of the block below).
> 5. **Vishnu's, small:** "mark the app's CI check required" probably cannot be done: GitHub's API refuses branch protection on the app repo
>    without Pro or a public repo. Look at Settings → Branches once, then upgrade, make the repo public, or drop the item.
> 6. **Then the rest of the blocks below,** unchanged: slices 5 to 7 (7 can be dropped), the hi/te/kn reader, "a few questions", the small
>    things, and the Google items still open in the evening block (hospital links, the 2026-11-01 look; the apex and the Business Profile
>    are item 3 above).

> 🟢 **2026-10-27 (earlier): slice 4, the walk-in removal and the city question are merged and live (web #200, #202, #203; app #74, #75); nothing is open on the website repo.**
> No payment or booking contract changed: slice 4 adds a nullable `max_days_ahead` and a `too_far` reason on responses that already
> exist, and #202 and #203 touch no API. The app halves ride November's first build.
>
> **What's left, in order:**
> 1. **Look at it (Vishnu).** The book-ahead picker on the doctor and test forms and the date strip (nobody has seen them in a browser);
>    on the home page, tap a city and read the question; the hospital queue has no *Add walk-in* button. Do not tap *Send OTP* in the
>    login popup.
> 2. ~~**Still open, Vishnu's:** `APP_LATEST_VERSION=1.7.0` on Railway; merge app #71~~ ✅ both done 2026-10-27 (`/api/app-version/` →
>    `1.7.0`; app #71 merged 13:38 UTC). What is left of it: mark the app's CI check required, which may not be possible (see the block above).
> 3. **For a session, in this order:** (a) ~~the free reschedule does not check `too_far` or `too_soon`~~ ✅ fixed 2026-10-27,
>    web #205 → `3fce885`; (b) ~~item 53 slice 8~~ ✅ built and merged 2026-10-29 (app #77), the app mirror of slice 4 (the two
>    hospital forms), which rides November's first build; (c) slices 5 to 7 when he wants them (7, home collection, can be dropped).
> 4. **Good to know:** installed apps (vc53 and earlier) still show *Add walk-in* until the November build carries app #74.
>    `POST /api/bookings/walk-in/` stays on purpose, so the button still works there.
> 5. **Then everything in the 2026-10-26 block below** that is not struck: the hi/te/kn reader, "a few questions", the small things, and
>    the evening block's apex 308, Business Profile, hospital links and the 2026-11-01 look.

> 🟢 **2026-10-26 (before slice 4 and the evening PRs): the home page, the city button and the sign-up popup are merged, and the website half is LIVE (item 56).**
> Web #196, #197 → `712cf15` and #198 → `d8df857` are on `main` and deployed (`/health/` → `d8df8573`); app #72 and #73 are on app `main`
> (`7346e05`) and ship with November's first store build. No API change and no migration anywhere. **Order:** the two merges drop off
> the top; looking at the live site stays first because nothing here has been seen on a real device, and slice 4 has already been
> through `/ship` (PR #200), so what is left on it is Vishnu's.
>
> **What's left, in order:**
> 1. **Look at the live site on a phone (Vishnu).** `https://www.tokenwalla.com/`: the home page with real photos and names (and in
>    Telugu), then Login → type a number that has **no** account → *Get OTP*. The popup opens and no SMS is sent; close it. **Do not
>    tap *Send OTP* in it unless you want a real SMS and a real account.** With a number that has an account, *Get OTP* sends a real SMS.
> 2. **Still open from the blocks below, both Vishnu's:** set `APP_LATEST_VERSION=1.7.0` on Railway (`/api/app-version/` still said
>    `1.6.1` on 2026-10-26, so nobody is nagged to update; a session cannot set it), and merge app #71 (the vc53 row, mergeable), then
>    mark the app's CI check required.
> 3. ~~**Slice 4, the book-ahead window (web): Vishnu looks at the form once, then merges PR #200.**~~ ✅ merged 2026-10-26 09:28 UTC as #200 → `eb11985`, live (see the 2026-10-27 block above); what is left of it is the form nobody has looked at, the free-reschedule gap and the app mirror. ("a doctor or test can limit how far
>    ahead patients may book", opened 2026-10-26 09:13 UTC.) The session that built it ran `/ship` on it and CI is green on tip
>    `43a73ee`, with `main` merged in through #198; the branch is still checked out in the main checkout. Two additive migrations
>    (doctors `0020`, scans `0005`: a nullable column with no default, so old rows mean "no limit" and old code never names it) and a
>    new `too_far` reason at `backend/bookings/capacity.py:129` on responses that already exist: no new status code or key, and the
>    installed app greys those days out as "Full". Backend 873, web 341. **Answered 2026-10-26: the cap stays at 6 days** (not the "30"
>    in item 53's defaults; every date strip is today + 6). **Still open:** nobody has looked at the new picker or the date strip in a
>    browser, only 14 jsdom tests; Vishnu said he will look once and merge it himself. **Then, for a session:** the app mirror (item 53,
>    slice 8: the two hospital forms, a separate app PR that rides November's first build). #200 touches neither `ROADMAP.md` nor
>    `WORKLOG.md`.
> 4. **A reader for the new Hindi / Telugu / Kannada strings.** The website's are LIVE in all four languages without one:
>    `hero.cityLabel`, `hospitalsHeading`, `forHospitals`, `doctorsCount_*`, `hospitalsCount_*`. App: six home keys (#72) and the 29
>    `rp_*` sheet keys (#73), merged, in no build yet. A session wrote them, not a native reader.
> 5. **Decide whether "a few questions" means more than it does.** The popup asks name, OTP and password, which is everything the
>    backend takes. Age, gender or city would need profile columns (an additive migration), an API change on `/auth/register/` and a
>    privacy-policy line. A separate slice if wanted.
> 6. **Small things the work found, none urgent:** the doctor list says "12 doctors across 1 cities" (`AllDoctor.js`, no plural
>    form); `src/App.css` has a stray global `aside { text-align: center }` and a red `aside button` rule; the app's register screen is
>    still English-only while the new sheet is translated; the name rule differs (web: letters only, app: two or more characters).
>    **From slice 4 (the free-reschedule half is FIXED, web #205, 2026-10-27):** the free reschedule (`PATCH /api/bookings/reschedule/<id>/`) checks the slot, its capacity and priority seats but
>    not `too_far` or `too_soon`, so a patient can move a booking past a doctor's window (a paid reschedule through `/verify/` is
>    checked); the "over 300" batch tests in `src/hospital/Hdashboard.bulkSelect.test.js` take about 2 s against jest's 5 s limit and
>    timed out in 3 of the session's 9 full web runs under load, on clean `main` too (if CI goes red on only those, re-run it; a longer
>    timeout on them is its own small change); `backend/test.db` is not gitignored, so `makemigrations --check` leaves an untracked
>    empty file.
> 7. **Then the rest of the evening block below** (apex 308, Business Profile, hospital links, the 2026-11-01 look).

> 🟢 **2026-10-25 (evening): the site is set up for Google (item 55); now it waits on Google, and slice 4 is the next code.**
> Web #193 and #194 are live (`9fb3c5e`; web 304). The Hindupur page and a sitemap of every doctor are out, Search Console is clean,
> and the Business Profile edits are submitted.
>
> **What's left, in order:**
> 1. ~~**Push slice 4, the book-ahead window (web).**~~ ✅ 2026-10-26: pushed and opened as **PR #200**. As written then: `feat/book-ahead-window` has one local commit, `b31c4c3` ("a doctor or test can
>    limit how far ahead patients may book"), **never pushed, no PR**, 3 commits behind `main`. **First move:** from that branch,
>    `git fetch && git merge origin/main` (merge, not rebase: the guard blocks a force-push), then the full backend suite
>    (`manage.py test -v 2`: zero `graph.facebook.com` lines; `makemigrations --check`) and the web suite, push, open the PR, and
>    call out the additive migrations (doctors `0020`, scans `0005`) and the `too_far` check in `check_slot_available`.
> 2. **Make the apex redirect permanent (Vishnu).** Vercel → tokenwalla → Domains → `tokenwalla.com` → Edit → 308. It is a 307
>    today, so Google keeps indexing `https://tokenwalla.com/` separately (19 of 146 clicks).
> 3. **Business Profile: clear the two stuck edits (Vishnu).** The phone (072869 95933) and "Offers online appointments" are
>    "taking longer than expected"; the yellow banner has a **Contact support** button. Then search *Tokenwalla* on Google in a few
>    hours and check the new description, the four services, the Book button, the post and the four replies are public; the
>    Manager says why if one was rejected. Nobody has seen any of it live yet.
> 4. **Ask the hospitals to set the Appointment link on their own Google profile** to their TokenWalla page
>    (`https://www.tokenwalla.com/doctors/hindupur` or `/doctor/<id>`). Their profiles are what Google already shows for
>    "hindupur doctor appointments"; ours is a software company with no address.
> 5. **About 2026-11-01, look.** Search Console → Pages: are `/doctors/hindupur` and the 24 `/doctor/<id>` URLs indexed? Does
>    Sitemaps still read 35? Search "doctor appointment hindupur" and "hindupur doctor appointments" again (today: not on page 1).
>    **Do not build specialty pages until the city page shows something.**
> 6. **Then the list below.**

> 🟢 **2026-10-25 (earlier): app 1.7.0 / vc53 is out; the app now has every website feature that has shipped.**
> App #67 and **#68** (the parity set), #64, #65, #69 (CI), #70 (version) are merged; the build is `386604c3` from `main` `8dc364e`.
>
> **What's left, in order:**
> 1. **Set `APP_LATEST_VERSION=1.7.0` on Railway (Vishnu).** `/api/app-version/` still says `latest_version: 1.6.1`, so nobody is nagged to update. Leave `APP_MIN_VERSION` empty (setting it blocks older versions). Then load `/api/app-version/` to confirm. A session cannot set it.
> 2. **Merge app #71** (docs: the vc53 row in `RELEASING.md`), then mark the app's CI check **required** in the repo's branch protection (Settings → Branches → "Typecheck, lint, tests"). Until then a red run does not block a merge.
> 3. **Say which on-device paths were checked.** Nobody has recorded trying the CSV file picker, the share sheets (template, receipt PNG), Android Back during Select (steps out of the delete prompt, then Select), or a long receipt saving in full on iOS.
> 4. ~~**Slice 4, book-ahead window (web).**~~ ✅ 2026-10-26: PR #200. As written then: coded and committed locally (`b31c4c3`, unpushed): see item 1 of the evening block above. (The old first move is item 2 of the "2026-10-24 (earlier)" block below.)
> 5. **Still Vishnu's:** what "Hidden" should mean (item 54; the app shows a hidden test with a disabled button too), and a reader for the new hi/te/kn strings (`mb_receipt`, `rc_*`).
> 6. **Next app build (November's first; at most 2 a month), one PR each with a `preview` build first:** (a) remove the unused microphone permission: `RECORD_AUDIO` comes from the `expo-camera` plugin's default, set `recordAudioAndroid: false` in `app.json`; (b) `npm run lint` is `expo lint`, which skips `utils/`, `services/`, `hooks/`, `constants/` (CI uses `expo lint .`; change the script too); (c) dependency drift: `expo` 54.0.37, `expo-constants` 18.0.14, and the `npm audit` list, where only axios 1.15 → 1.20 and `nanoid` ship in the app and the rest is build tooling.
> 7. **Then the list below.**

> 🟢 **2026-10-24 (web, before the app release): Select mode on a centre's tests list is live**
> (item 54, web #188 → `1b506c5`; `/health/` → `1b506c58`).
>
> **What's left, in order:**
> 1. ~~**Web #189, the refund for a payment captured on a deleted test or doctor**~~ ✅ merged 2026-10-24 (`28481d7`), as was #191 (`2af16c9`).
> 2. **Vishnu uses Select on the real dashboard.** It was only driven against a
>    throwaway mock API (desktop and 375 px). Try Select all, a 10% price rise,
>    and delete one booked and one never-booked test.
> 3. **Vishnu decides what "Hidden" should mean.** Today `available=False`
>    leaves the test visible on the patient pages with a disabled "Unavailable"
>    button. Truly hidden needs an `available` filter in
>    `ScanViewSet.get_queryset` that exempts the owner and admin, and it changes
>    what installed apps receive. Item 38 records the doctor side of the same gap.
> 4. ~~**App mirror of Select mode**~~ ✅ shipped in app 1.7.0 (app #68).
> 5. **Then the list below**, starting at slice 4 (book-ahead window).

> 🟢 **2026-10-24 (earlier): item 53 slices 1, 2a, 2b and 3 are live.** Web
> #181 → `3f867cc`, #183 → `82307cd`, #184 → `0d65012`, #186 → `69e868e`;
> `/health/` → `69e868e0`. Slice 3: a doctor's **Instructions for patients**
> (new optional field, migration `0019`, `db_default=''`) and a test's
> `prep_instructions` now show on the token page; one rule,
> `Booking.instructions`. Web #176 and app #66 are merged.
>
> **What's left, in order:**
> 1. **Vishnu looks at three screens.** (a) The queue on the reception PC and a
>    phone (slice 1 removed the four count tiles from *every* tab: say if they
>    should return on Doctors, Payments, Scanner). (b) **Your tests** on a
>    centre with more than 5 tests: the search box and the Search words field.
>    (c) **The doctor form's Instructions for patients**: add some, book that
>    doctor, open the token. (b) and (c) were covered by tests only and **never
>    seen in a browser**, because they need a hospital login.
> 2. **Slice 4, book-ahead window** (item 53 table). **First move:** add
>    `max_days_ahead = models.PositiveSmallIntegerField(null=True, blank=True)`
>    beside `booking_cutoff_hours` in `backend/doctors/models.py:63` and
>    `backend/scans/models.py:64`, `makemigrations` (doctors `0020`; check the
>    scans number), then a `too_far` raise after `too_soon` in
>    `check_slot_available` (`backend/bookings/capacity.py:113-121`), modelled on
>    `cutoff_hours_for` in `backend/tokenwalla/utils.py:42`. It is called from
>    create-order, verify and reschedule, so the reschedule path is covered by
>    the same function. Additive only; call it out in the PR.
> 3. **Slice 8, the app mirror**, when its turn comes: `matchTest.js`'s rule
>    exactly, `?scan=ID`, and slice 3's `instructions` key on the app's token
>    screen (the app ignores it today).
> 4. **Slice 3 follow-ups, not started:** a My Bookings card (the key is
>    already on `/bookings/my/`); a doctor's instructions by WhatsApp needs a
>    new Meta template; the token page is English-only.
> 5. **Railway "Wait for CI", one more data point.** For #186 the API still
>    reported the old commit while main's CI run was in progress, then the new
>    one after: not conclusive (a build takes minutes too), the opposite of
>    #183.
> 6. **Codex reviewed none of #183, #184, #186** ("usage limit reached").

> 🟢 **2026-10-16 (seventeenth session): a correct QR scan now marks the
> patient In Consultation by itself** (item 51, web #167 + #168 →
> `785101e`, live). Today's CONFIRMED / ON_HOLD booking at this hospital →
> no tap, green card, clears after 3 s. A per-device switch on the scanner
> screen turns it off; it starts **ON**. App #61 merged, rides November's
> first build.
>
> **What's left, in order:**
> 1. **Reception-scanning hospitals untick the switch (Vishnu).** Vishnu
>    said scanning is at the doctor's door at some hospitals and at
>    reception at others. At a reception desk every scan now marks an
>    arriving patient In Consultation and sends them the "you're next"
>    WhatsApp. Ask each active hospital where it scans. Reception ones
>    untick **"Auto-mark In Consultation when the booking is for today"**
>    once on every device that scans (website now; the app after November's
>    build).
> 2. **Item 49 switch-on (Vishnu).** Unchanged, see the sixteenth-session
>    list below.
> 3. **Walk-in token in front of one Hindupur pilot.** Unchanged. A
>    door-scan hospital now gets a one-step scan too.
> 4. **Railway "Wait for CI": two more today, and the lead looks wrong.**
>    #167 went live 14:34:55 UTC: Backend tests passed 14:34:46, the
>    website job 14:35:25 (fits "backend job only"). **#168 went live
>    14:48:23, 10 s *before* Backend tests passed (14:48:33).** So Railway
>    isn't waiting for even the backend job. Check whether "Wait for CI" is
>    on at all.
>
> Session note: #168 exists because #167 merged at 20:03 IST and the
> switch commit was pushed to its branch at 20:07, so the website ran
> auto-confirm with **no off switch for ~14 min** (Vercel 14:33:52 →
> 14:47:34 UTC). Caught by grepping the live chunk for the LAST commit's
> string. Gate every push to a PR branch on
> `[ "$(gh pr view N --json state -q .state)" = OPEN ]`.

> 🟢 **2026-10-16 (sixteenth session): front-desk walk-in token is LIVE on
> the website** (item 50, web #165 → `fae1f18`). A hospital taps **Add
> walk-in** above its queue, picks a doctor and slot, types name + mobile,
> and the patient joins today's queue (₹0, no checkout) with the WhatsApp
> confirmation if they agreed. App #60 merged too, but it reaches desks
> with **November's first build** (October is at 5 releases). Also live:
> #164 (item 49), which is **inert** until the step below.
>
> **What's left, in order:**
> 1. **Item 49 switch-on (Vishnu).** Both templates were submitted 2026-10-16
>    and are In review on the **Tokenwalla** WABA, *not* the default "Test
>    WhatsApp Business Account". Once each is Active:
>    `send_test_whatsapp <mobile> --template booking_confirmation_link` (and
>    `priority_booking_confirmation`) in the Railway shell. Then set
>    `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK` /
>    `WHATSAPP_TEMPLATE_PRIORITY_CONFIRM` on Railway to those names. If Meta
>    files either as Marketing, drop the family sentence and resubmit.
> 2. **Put the walk-in token in front of one Hindupur pilot** (Vishnu, in
>    person). Item 7: demand is the constraint, and this is the feature the
>    pitch promises. Sri Sarwodhaya is the TV-display angle; any of the five
>    can use the token today on the website, on a phone too.
> 3. Then the vc52 block below (done) and the 2026-10-15 list from its
>    item 1 (Railway "Wait for CI").
>
> ✅ **2026-10-16, later: vc52 / 1.6.1 is LIVE on Play** (Vishnu), and
> items 1–3 below are done: `/api/app-version/` → `latest_version: "1.6.1"`
> (checked), and app #57 merged (`e24bd63`: `.easignore` now keeps local
> notes out of EAS uploads; vc52's row reads uploaded). **Next is item 4.**
>
> 🟡 **2026-10-16 (release session): vc52 / 1.6.1 is built, not yet on
> Play.** App #59 (`6a932e6`) bumped 1.6.0 → 1.6.1 and logged vc51 + vc52 in
> `RELEASING.md`; EAS gave it **vc52** (`78433737`, FINISHED). It adds #58
> (Home "Hospitals" stat → list → hospital page). Checked first: 372 jest,
> `expo export` android. **October is now 5 production releases**: vc44,
> vc45, vc50, vc51, vc52. **No more in October.**
>
> **What's left, in order:**
> 1. **Upload vc52 to Play (Vishnu, by hand).** `.aab` from the EAS build
>    page. Release notes were drafted in-session: hospital list (new in
>    1.6.1) + 1.6.0's priority booking, signed-in devices and fixes, since
>    most installs jump from 1.5.x.
> 2. **Then set `APP_LATEST_VERSION=1.6.1` on Railway (Vishnu).** Not a
>    session's variable (not in CLAUDE.md's flag table).
> 3. **Merge app #57** (`.easignore` + docs, no code). `main` merged in today
>    and its `RELEASING.md` conflict resolved. **Why it matters:**
>    `.easignore` replaces `.gitignore` for EAS uploads, so until it lands
>    every build archive includes Vishnu's local `CLAUDE.md`, `TASKS.md`,
>    `memory/` and `dashboard.html`. vc52's did. Scanned: no credentials in
>    them, only notes.
> 4. Then the 2026-10-15 list below from its item 1 (Railway "Wait for CI").
>
> **Play's R8 nag came back** ("Optimisation isn't enabled" / optimised
> resource shrinking / AGP 9). Vishnu chose to leave it. It stays parked on
> the next Expo SDK upgrade (item 26's "Parked" note); none of it is fixable
> on SDK 54, and it's not worth a release.
>
> *Superseded below:* "App #58 is in no build … waits for November". It
> rides vc52.

> ✅ **2026-10-15 (fourteenth session): phone layout fixed across the
> website** (item 47, web #158 + #159, live) **and the app's hospital list
> is merged** (item 48, app #58, rides the next build). All three were
> Vishnu's in-session asks, not items on this list. CI green on both
> merge commits (`eb4cd94`, `c9751da`, 14:24 UTC).
>
> **Later the same day #153 → `c585666` and #150 → `fc33fbd` merged** (items
> 44 and 45's `create_admin_user`), so no web PR is open. App #57 is (below).
> **#150 went live (`/health/` → `fc33fbd0`) with its CI run still
> `in_progress`: the sixth time.** That run went green at 15:08:44 UTC.
>
> **What's left, in order:**
> 1. **Railway doesn't wait for CI (Vishnu, dashboard).** Six deploys now
>    went live before `main`'s CI finished (#143, #146, #151, #102, #156,
>    #150). Until "Wait for CI" is attached to the right check, a red `main`
>    still ships. **A lead from #150:** its **Backend tests** job passed at
>    15:07:27 UTC, `/health/` read `fc33fbd0` at 15:07:30, and **Website
>    tests & build** finished at 15:08:44. #143 looked the same (backend
>    passed, website still running). So it probably requires the backend
>    job only: check which checks it lists, and add the website job.
> 2. **Prove the migrations ran on prod (Vishnu, one hospital login):**
>    Profile → "Signed-in devices" shows "This device" (`users/0004`); the
>    Queue tab loads (`bookings/0015`). Unchanged.
> 3. **`/Adashboard/payouts` before paying anyone** (item 35), now readable
>    on a phone (below).
> 4. **Check one pre-split receipt (Vishnu, 2 min)** — unchanged.
> 5. **Priority booking, the business half** (item 46): a pilot doctor + the
>    CA question.
> 6. **Config-as-Code before 2026-12-01** (item 14b; dashboard steps are
>    Vishnu's).
> 7. **Item 41's drift fixes** (session, docs only, ~1h) — the first item a
>    session can do alone. Then item 40 (Vishnu decides), item 38's
>    remaining i18n (MyBookings, Payment, `ReceiptModal`), item 45 / 46 / 47 /
>    48 leftovers, then demand (item 7).
>
> Notes from today:
> - **Item 35 now has a phone view.** `/Adashboard/payouts` shows each payee
>   as a card on a phone. It was only seen with sample rows intercepted in
>   the browser (no real unpaid rows locally), so look at it on the phone
>   the first time there's something to pay.
> - **App #58 is in no build.** vc51 (1.6.0) was built 2026-10-15 by
>   another session from app `a415290`, before #58 merged (`1ece14f`).
>   **The store upload is unconfirmed:** app #57 (open) records the build
>   and says the manual upload is still pending. Vishnu: say which, then
>   merge #57 (docs + `.easignore`, no code).
>   October is now 4 releases (app `RELEASING.md`), so #58 waits for
>   November's first build.

> 🟡 **2026-10-14 (thirteenth session): #153 is ready to merge** (item 44).
> `main` merged in (`5c8718e`), `/ship` green. On CI, backend passed and
> the website job was still running at wrap time (no web code changed):
> check it's green before merging. Nothing is live
> from today. Yesterday's wrap (#157) carries today's wrap too.
>
> **What's left, in order** (the twelfth-session list below, renumbered):
> 1. **Railway doesn't wait for CI (Vishnu, dashboard).** Unchanged: five
>    deploys went live before `main`'s CI finished.
> 2. **Prove the migrations ran on prod (Vishnu, one hospital login).**
>    Unchanged, see the list below.
> 3. **`/Adashboard/payouts` before paying anyone** (item 35).
> 4. **Merge #153 (Vishnu).** Then check `/health/` shows the merge SHA.
>    No migration, no API change. Merging it lands both PRs' count lines.
> 5. **#150: merge `main` in, re-measure, `/ship`** (session, ~30 min). It
>    lives in `.claude/worktrees/friendly-sutherland-1b4f0c`. It conflicts
>    with `main` in the CLAUDE.md / `ship.md` count lines only. **If #153
>    merged first, merge `main` again** so the counts include its +1 test.
> 6. **Check one pre-split receipt (Vishnu)**, **vc51 decision** (item 36),
>    **priority booking's business half** (item 46), **Config-as-Code
>    before 2026-12-01** (item 14b), then item 40 / 41 / 38 / 45 / 46
>    leftovers and demand (item 7). Unchanged from the list below.

> ✅ **2026-10-13 (twelfth session): priority booking is live** (item 46).
> Web **#156** → `main` `7ab67b6` (API + website); app **#55** → app `main`
> `de0edd0`, in no build yet. Scoped with Vishnu, built, reviewed (3 lenses +
> adversarial verifier; 3 defects fixed before merge), `/ship`ped, merged by
> Vishnu. Done entry below. 716 backend (2 skipped) / 191 web / 370 app.
>
> **What's left, in order:**
> 1. **Railway doesn't wait for CI (Vishnu, dashboard). Fifth time:** #156
>    merged 19:55:23 UTC, `/health/` read `7ab67b61` while `main`'s CI run
>    was still `in_progress` (it went green at 19:57:53). Same as the four
>    before (#143, #146, #151, #102). Check what Railway's "Wait for CI" is
>    attached to; until then a red `main` still ships.
> 2. **Prove two sets of migrations ran on prod (Vishnu, 2 min, one login):**
>    sign in as a hospital at www.tokenwalla.com/Hlogin. (a) Profile →
>    "Signed-in devices" shows one row badged "This device" (item 42's
>    `users/0004`). (b) The Queue tab loads at all — it serialises the new
>    `Booking.is_priority`, so a missing `bookings/0015` would 500 it.
>    `doctors/0017` is proven already: the public `/api/doctors/` serves
>    `priority_fee`. `payments/0016` shows on the first priority booking.
> 3. **`/Adashboard/payouts` before paying anyone** (item 35). Still not
>    recorded as done.
> 4. **Item 44: review and merge #153** — unchanged from the list below:
>    merge `main` in first (conflicts in `BlockUserView`), keep #105's
>    `deleted` refusal + `_revoke_all_tokens` and #151's `revoke_sessions`.
> 5. **Review and merge #150** — merge `main` in, re-measure, `/ship`.
>    Both #153 and #150 live in other sessions' worktrees (see below).
> 6. **Check one pre-split receipt (Vishnu, 2 min)** — unchanged (below).
> 7. **vc51 needs a decision** (item 36). It now also carries app #55
>    (priority booking). October is 2 of 2.
> 8. **Priority booking, the business half (Vishnu):** switch it on for one
>    busy pilot doctor (Edit Doctor → Priority Fee; needs payout details),
>    and ask the CA about TokenWalla charging GST on a fee that goes to the
>    hospital (item 46). Nothing sells until a hospital turns it on.
> 9. **Config-as-Code before 2026-12-01** (item 14b).
> 10. **`feat/booking-chat`: revive or drop** (item 40), item 41's drift, the
>     rest of item 38's i18n, item 45's and item 46's leftovers, then demand
>     (item 7).

> ✅ **2026-10-12 (eleventh session): #105 and #102 are merged.** #105
> (admins can delete a patient account) → `main` `1a5278c`, live. #102 (GST
> receipt in My Bookings) → `f81d5ee`, live on both halves. Done entry
> below; what the reviews left open is item 45. #152 is closed: its content
> landed via #154. The list below is the order now.
>
> **#153 and #150 now conflict with `main`** (checked after #102 merged). Both
> branches are checked out in other sessions' worktrees
> (`.claude/worktrees/distracted-bell-*`, `friendly-sutherland-*`), so `git
> checkout` of them here fails. Work in that worktree, or have that session
> merge `main` in, and don't push over it.

> ✅ **2026-10-12 (tenth session): blocking a hospital signs its devices
> out** (item 43, web #151 → `main` `51c7528`, live). #148 (item 38) is
> live too.
>
> **What's left, in order:**
> 1. **Railway doesn't wait for CI (Vishnu, dashboard).** #151 was live by
>    09:58 UTC while `main`'s CI run was still `in_progress`, the third time
>    after #143 and #146. **A fourth:** #102 merged 10:43:58 UTC, and
>    `/health/` read `f81d5ee8` at 10:45:33 with `main`'s CI still
>    `in_progress`. CLAUDE.md says "Wait for CI" holds a red deploy;
>    on this evidence it doesn't. Check what that Railway setting is
>    attached to. Until then, a `main` that fails CI still ships.
> 2. **Prove the item-42 migrations ran on prod (Vishnu, 2 min):** sign in
>    as a hospital at www.tokenwalla.com/Hlogin → Profile → "Signed-in
>    devices" shows one row badged "This device". Still not done.
> 3. **`/Adashboard/payouts` before paying anyone** (item 35). Still not
>    recorded as done.
> 4. **Item 44: review and merge #153** (a block from the Django admin
>    signs the user out too). Same bug class as item 43, via the admin form.
>    **Merge `main` in first:** it conflicts in `users/auth_views.py`, where
>    #105 rewrote `BlockUserView`. The resolution must keep #105's
>    `status == 'deleted'` refusal and `_revoke_all_tokens(user)`, plus
>    #151's `revoke_sessions(user)`, whatever #153 moves into a helper. Then
>    re-measure the count lines and `/ship`.
> 5. **Review and merge #150.** `create_admin_user` called
>    `create_superuser(mobile=…)` without `username`, so it raised whenever
>    the `ADMIN_MOBILE` row was missing. It runs in Railway's pre-deploy
>    command, so that would hold every deploy. Found in #105's review (item
>    45). Conflicts with `main` too; the files say only in the CLAUDE.md /
>    `/ship` count lines. Merge `main` in, re-measure, `/ship`.
> 6. **Check one pre-split receipt (Vishnu, 2 min).** Sign in as a patient
>    whose booking predates the fee split (2026-07-28), open My Bookings →
>    Receipt. Expect "No itemised receipt is available for this booking.",
>    not a receipt showing GST ₹0.00. A session can't do this without a real
>    patient login on prod.
> 7. **vc51 needs a decision** (item 36). October is 2 of 2.
> 8. **Config-as-Code before 2026-12-01** (item 14b).
> 9. **`feat/booking-chat`: revive or drop** (item 40), **item 41's drift**,
>    the rest of item 38's i18n (MyBookings, Payment, and now #102's
>    `ReceiptModal`), item 45's leftovers, then demand (item 7).

> ✅ **2026-10-12 (ninth session): hospital signed-in devices are LIVE** (item
> 42). Web #146 → `main` `f3dd333`; app #54 merged (app `main` `b93e1fc`) and
> rides vc51.
>
> **What was left, in order** (superseded by the tenth-session list above;
> #3, merging #148, is done):
> 1. **Prove the item-42 migrations ran on prod (Vishnu, 2 min):** sign in
>    as a hospital at www.tokenwalla.com/Hlogin → Profile → "Signed-in
>    devices" shows one row badged "This device". Nothing public can prove
>    the `users_loginsession` table exists, and if it doesn't, every hospital
>    login 500s. A session must not check this against prod itself.
> 2. **`/Adashboard/payouts` before paying anyone** (item 35). It was due
>    2026-10-11 and isn't recorded as done.
> 3. **Merge web #148** (item 38: the doctor booking page in hi / te / kn).
>    `/ship` passed 2026-10-12 after merging `main` in: 682 backend / 184 web,
>    CI build clean, money lines checked in all four languages. Then confirm
>    the live bundle hash changes.
> 4. **vc51 needs a decision** (item 36). It now carries app #49–#54.
>    October is 2 of 2, so it's Vishnu's explicit go-ahead or November 1.
> 5. **Config-as-Code before 2026-12-01** (item 14b).
> 6. **`feat/booking-chat`: revive or drop** (item 40), **item 41's drift**,
>    the rest of item 38's i18n (MyBookings, Payment), then demand (item 7).
>
> **Expect:** hospitals reporting "it logged me out" up to ~2026-10-12 20:40
> UTC. That's item 42's one-time re-login, not a bug.

> ✅ **2026-10-09 — vc50 (1.5.2) is on the Play Store** — Vishnu uploaded it
> and reports it working. It is app `main` `14d888a` and carries everything the
> last two sessions fixed: the hospital booking gate (#44), the hospital's own
> **Dashboard | Scanner** bottom bar (#46, merged via #44), Alert on web (#45)
> and the **item-30 logout loop fix (#47 + #48)**. Items **26 and 30 are
> closed**; the website side of the hospital nav (#129) has been live since
> 2026-10-05. vc49 was never uploaded and never will be.
>
> 🟡 **2026-10-10 (eighth session): live is `main` `48a8945`.** Web
> #130–#144 are all merged and live: API `/health/` → `b8d72432`,
> `num_proxies: 2`; the website serves `main.24992fc9.js`. The seventh
> session's live checks are in the Done entry. **Today: #143 (item 39) and
> #144 (item 38, the scan-centre page in hi/te/kn), both live, plus a full
> pending-work inventory**, which found item 40 and the drift listed in
> item 41.
>
> **What was left, in order** (superseded by the 2026-10-12 list above):
> 1. **Tomorrow morning, before paying anyone: `/Adashboard/payouts`** (item
>    35). #139's first nightly run adds `CANCELLATION_RETAINED` rows for old
>    cancelled FULL bookings, possibly against August's `[TEST]` FULL
>    provider.
> 2. **vc51 needs a decision** (item 36). On repo evidence October has used
>    2 of 2 releases (vc45, vc50), so vc51 this month needs Vishnu's explicit
>    go-ahead; otherwise it waits for November 1. Until it ships, #134 shows
>    old installs "couldn't load" on a non-active centre (item 33), and
>    hospitals get logged out on a normal token expiry (item 32).
> 3. **Config-as-Code before 2026-12-01** (item 14b). The runbook table was
>    wrong (2 of 4 cron commands) and is fixed. The API service's
>    `railway.json`, which runs `migrate` before every deploy, was never in the
>    runbook. The dashboard steps are Vishnu's.
> 4. **`feat/booking-chat`: revive or drop** (item 40, Vishnu's call).
> 5. **Item 41's drift fixes** (docs, ~1h), then **item 38's next i18n
>    page** (DoctorsDetails, whose About panel #144 already translated, then
>    MyBookings and Payment), then demand (item 7), which is still the real
>    bottleneck.
>
> **Waiting on Meta:** `booking_confirmation_link` and
> `priority_booking_confirmation`, submitted 2026-10-16 and in review (item
> 49). `centre_cancellation` (item 37) is Active as of 2026-10-16.
>
> **After each web merge:** `/health/` shows the merge SHA, and `GET
> /api/payment/pass/` still says `enabled: true`, and `num_proxies` still
> reads `2`. For a website-only merge, the live `main.*.js` bundle hash
> changes. **Railway deployed #143 before `main`'s CI run had finished**
> (backend tests had passed; the website job was still running), which
> contradicts CLAUDE.md's "Wait for CI holds a deploy". Vishnu: check what
> Railway's setting actually waits on.
>
> **App:** `main` is `b93e1fc` (#49–#54 merged, in no build; #54 is item 42's
> devices card, merged 2026-10-11). The last build is vc50 = `14d888a`.
>
> **Vishnu-only:**
> - `APP_LATEST_VERSION=1.5.2` on Railway once the 1.5.2 rollout is
>   complete (last recorded `1.5.0`; check `/api/app-version/` first). Not a
>   carve-out flag; a session may not set it.
> - **Revoke the leaked Fast2SMS API key.** It's in git history and no
>   revocation is recorded anywhere (the code path is dead; OTP runs on
>   2Factor).
> - Swap the local live Razorpay pair for `rzp_test_` (item 4c).
> - **Play Data safety (item 42):** the server now stores IP + a device
>   label per hospital sign-in, and the app sends the phone's name
>   (`Constants.deviceName`). Does the form need a line?
> - Open money decisions: the pass budget (item 14, −₹11.84 per fully
>   redeemed pass, still unanswered while it's ON); the CA's GST answers on
>   a pass sold in advance (14c) and a FULL scan price (item 8).
>
> **Open web PRs:** #105 (patient delete; up to date with `main` as of
> `b125815`, see Now #5) and #102 (GST receipt view, up to date as of
> `2af6c00`), plus this wrap's own PR and item 44's when it opens.
> #148 and #151 merged 2026-10-12; #147 merged; #149 (the ninth session's
> closing wrap) closed, its content folded into this wrap. This banner does
> not update itself, so re-check them before trusting it.

### ~~0. RAILWAY IS NOT DEPLOYING — UNPAID BILL~~ ✅ 2026-08-16 — RESOLVED

**Deployed. Four sessions on the top line, closed today.** Vishnu paid the
Railway bill; paying alone did **not** redeploy (main hadn't changed, so
Railway's GitHub integration had no new event). Merging PR #25 (the session-3
wrap, docs-only) was the push-to-main that triggered the deploy of the whole
4-day backlog. Confirmed live by re-running the three probes:

| Probe | Before | After |
|---|---|---|
| `/api/app-version/` | 404 | **200** + real body |
| `/health/` cache | absent | **`"cache": {"backend": "redis", "ok": true}`** |
| `landline` in `/api/hospitals/` | 0 | **1** |
| `[TEST]` in `/api/doctors/` | present | **0** |
| Heyi (id 10, ₹388.37 `FULL`) | served | **absent** |

All five things this item predicted would land at once are live: `[TEST]`
filter, walk-in/landline, popularity endpoint, `/api/app-version/`, OTP ceiling.
Migrations applied cleanly (the `landline` column is present and serving).
**This also closes the server-side half of item 2b** — the API no longer serves
Heyi, so the defence-in-depth admin step is moot.

**The lesson worth keeping:** a restored billing account un-suspends the service
but does not re-run the last deploy — Railway deploys on a *push to main*. If
this recurs, the session-safe trigger is to land any pending PR to main, then
re-probe `/api/app-version/`.

**Not verifiable from a session:** the Railway build/migration *logs* themselves
(dashboard-only, no CLI). The API serving correctly covers it.

### ~~1. Merge what's left~~ ✅ 2026-08-14 — the queue is essentially empty

**This item dominated the plan for three days and is now done.** Nine PRs merged
on 2026-08-14 across both repos. What is left is one branch per repo, neither
urgent:

| Branch | Repo | PR | Deploys | Note |
|---|---|---|---|---|
| `feat/popular-doctors-first` (1) | app | #5 merged 2026-08-16 | store, via EAS | app half of the ranking; safe to ship before the backend deploys |
| ~~`perf/dashboard-visible-polling`~~ | web | — | — | **DEAD — corrected 2026-08-18** |

> ⚠️ **`perf/dashboard-visible-polling` was never unmerged.** This table called
> it "1 commit, none opened, oldest, lowest risk" for four days. Checked on
> 2026-08-18: **zero commits ahead of main, empty diff.** Its content had been
> absorbed long ago. A branch that still exists is not a branch that still holds
> work — `git rev-list --count origin/main..<branch>` is the only thing that
> settles it, and it takes a second.

**Branch sweep, 2026-08-18.** 14 dead remote branches deleted (every commit
already on main), plus their local copies. The remote went 22 → 11. Kept
`develop` (it deploys to staging — never delete it) and the four `railway/*`
bot branches. The full check, worth re-running before any future sweep:

```bash
for b in $(git branch -r | grep -v HEAD | grep -v 'origin/main$'); do
  echo "$(git rev-list --count origin/main..$b) $b"
done
```

**Still pushed with NO PR — 2026-08-18.** Both are green and both are one
commit; neither is merged, and neither will merge itself:

| Branch | What | Proof |
|---|---|---|
| `chore/password-validators` | 3 Django password validators (see **4d**) | 227 backend tests, migrations clean |
| `chore/eslint-dead-dep` | drops `DISABLE_ESLINT_PLUGIN=true` from the build | `CI=true npm run build` clean, 25 web tests |

*(2026-10-17: both have since landed. The validators went in through item 4d, and this branch's one change is already on `main`.)*

**Merged 2026-08-14 — web/backend:** `feat/app-version-gate` (**#22**, closing
item 2c), `feat/popular-doctors-first` (**#20**), `docs/wrap-2026-08-13-s3`
(**#21**), `docs/fix-item0-exposure` (**#23**).
**Merged 2026-08-14 — app:** `payments-server-priced-checkout` (**#6**),
`fix/map-load-timeout` (**#7**), `fix/app-detail-test-hospital` (**#8**).
**Merged 2026-08-13:** PRs #13–#19 (web/backend), #3–#4 (app).

> 🎉 **App `main` is 1.2.0 and finally shippable.** The structural blocker from
> item 5 — "no branch contains a shippable app" — is gone: `main` now carries the
> 1.2.0 bump, the checkout fix (`5b11bd7`), the location picker, the map-load
> timeout and the ₹15→₹20 price correction, all in one tree. **The next step is
> an EAS *preview* build, not production** — see item 5 for what still has never
> run on a device.

> ⚠️ **Pushed ≠ merged ≠ deployed.** Still true, and still worth checking: a
> session cannot open PRs (`gh` is unauthenticated here), so a pushed branch
> sits silently until someone clicks. Both remaining branches above are pushed;
> only one has a PR. Check with:
> `curl -s https://api.github.com/repos/<owner>/<repo>/pulls?state=all | head`

> 📄 **PR #21 now carries two days of docs.** Today's wrap was committed onto
> `docs/wrap-2026-08-13-s3` rather than a fresh branch, because that branch was
> still unmerged and `main`'s ROADMAP was a session behind. Writing today's wrap
> off `main` would have let PR #21 later overwrite it with stale content. If a
> wrap branch is ever still open at `/wrap` time, extend it instead of forking
> beside it.

Already merged 2026-08-11: `docs/wrap-2026-08-11`, `feat/hospital-location-picker`
(web, PR #12), `feat/hospital-location-picker` (app, PR #1),
`fix/eas-include-google-services` (app, PR #2).
**Already merged 2026-08-13:** `feat/walkin-doctors-landline` (web/backend
PR #13, app PR #3), `docs/wrap-2026-08-13` (PR #14),
`docs/fix-merge-state-2026-08-13` (PR #15) and `fix/hospital-dashboard-mobile`
(PR #16). 181 backend tests, 20 web tests, 104 app tests pass.

> ⛔ **NOTHING WEB OR BACKEND HAS DEPLOYED SINCE 2026-08-11.** See item 0.

> **`fix/hide-test-hospitals` and `docs/wrap-2026-08-11-s3` are both dead
> branches — every commit in them is on `main`.** They rode in inside PR #14 and
> should be deleted rather than merged again. ~~The `[TEST]` hospital fix
> (`3197377`) is live~~ — **wrong, corrected 2026-08-14.** It is merged, not
> deployed (item 0), and separately the patient-exposure claim it implied was
> overstated: both clients filter test hospitals themselves. See the exposure
> table in item 0.

**Two process rules this day earned, both worth keeping:**

1. **Fetch before branching.** The session started on `docs/wrap-2026-08-11-s3`,
   read the code there, then cut its working branch from a **stale local `main`**
   (33 commits behind). Files changed underneath mid-edit. Nothing was lost, but
   PR #13 came out based on the wrong tree and collided with
   `fix/hide-test-hospitals` — a two-line import clash in
   `backend/hospitals/views.py` (`is_valid_landline` vs `exclude_test_hospitals`).
   Always: `git fetch origin && git checkout -b <branch> origin/main`.
2. **A docs branch stays docs-only.** PR #14 was meant to be ROADMAP + WORKLOG
   and ended up carrying a patient-facing code fix, because resolving the
   conflict from rule 1 was easiest there. It worked and it is live and green —
   but a docs PR is reviewed like docs, and a security fix inside one does not
   get the reading it deserves. Resolve the conflict on the **code** branch next
   time, even when the docs branch is right there.

~~**The app pair (1 and 2) is the release blocker**~~ — **resolved 2026-08-14.**
App `main` is now **1.2.0**, with the checkout fix, the picker, the map-load
timeout and the ₹15→₹20 correction all in one tree. The structural problem
("no branch contains a shippable app") is gone. What remains is the *device*
gate in item 5, which merging cannot satisfy.

The backend half was never a gate either — `feat/app-version-gate` merged as
PR #22, so `/api/app-version/` exists in `main`. It is still not *deployed*
(item 0), and the app's update check handles a missing endpoint with
`catch { return }`, so this does not block a build.

**On the app branch (#5, merged 2026-08-16):** ordering against the backend does not
matter. It calls `API.post('/doctors/<id>/view/').catch(() => {})` and reads
`view_count?` with a `|| 0` fallback, so shipping it before Railway deploys just
scores every doctor's popularity at 0 and ranks on the existing weights.
Verified by reading the diff on 2026-08-14. **Same branch name in both repos** —
check which repo you are in before pushing.

> **PRs cannot be opened from a session.** `gh` is not authenticated on this
> machine (`gh auth status` → not logged into any host, no `GH_TOKEN`) and
> `gh auth login` needs an interactive terminal, which a session is not. Every
> branch above has to be turned into a PR by hand from its
> `.../pull/new/<branch>` link. This has now cost time in two sessions —
> running `gh auth login` once removes it permanently.
>
> **Corrected 2026-09-09 — this is no longer true, at least for this repo.**
> `gh auth status` came back logged in (account `vishnuvardhan122004-boop`,
> `repo` scope) and `gh pr create` opened PR #76 directly, no hand-off link
> needed. Not re-verified for the `tokenwalla.app` repo. Don't delete this
> block — if it regresses, knowing it worked once on 2026-09-09 narrows the
> debugging.

`docs/wrap-2026-08-10` was **never pushed** and is now folded into
`docs/wrap-2026-08-11`, so don't go looking for it separately.

### ~~2. Turn on Redis~~ ✅ 2026-08-11 — already done, verified serving

**Do not do this again.** Checked the Railway dashboard directly: the Redis
service is Online with a `redis-volume`, `REDIS_URL` and `USE_REDIS_CACHE` are
both on the backend service, and the project canvas draws a reference edge from
`tokenwalla` → `Redis` — so it is a `${{...}}` reference and not a pasted string.

**Proof it is actually the active cache rather than silently falling back:** the
Redis data browser holds live Django keys right now — `:1:throttle_user_…` and
`:1:throttle_anon_…`, ttl 41. The `:1:` prefix is Django's cache key version.
Nothing writes those unless the Redis backend is serving.

`CAPACITY.md`'s third and last fix is therefore in place: gunicorn 3×4, the
bounded queue, and the cache are all shipped.

**One consequence nobody predicted, and it is the origin of item 2b below.** The
throttle counters only became *accurate* with Redis. `DatabaseCache` inherits
`BaseCache.incr`, a read-modify-write, so concurrent requests under-counted and
every rate limit leaked. Redis counts correctly — meaning the cutover quietly
tightened limits that had never really bitten, days before a traffic spike.

### ~~2b. Two live production bugs~~ ✅ 2026-08-16 — DEPLOYED, both closed

**Closed when item 0 deployed.** Re-probed 2026-08-16: `/api/doctors/` returns
**0** `[TEST]` doctors and Heyi (id 10) is **absent**, and the raised `anon`
rate (300/min) is in the same deploy. The kept history below is why they
mattered.

**Corrected 2026-08-13 session 2. An earlier version of this line said "merged
and live" — that was wrong and it was the most dangerous wrong line in this
file.** `3197377` reached `main` inside PR #14, but Railway had not deployed
since 2026-08-11 (item 0), so the fix was not running — it closed only when
item 0 deployed on 2026-08-16.

**Corrected again 2026-08-14 — and the correction above was itself half wrong.**
"Still visible to patients" was the phrasing here, and it is not true: both the
website and shipped app 1.1.3 filter `[TEST]` hospitals **client-side**, so no
patient browsing either one can see or book Heyi. The API exposure is real; the
patient exposure is not. See the corrected exposure table in item 0. The
server-side fix still matters — a client-side filter is a courtesy, not a
control, and the app's *detail* screen does not have one — but this is not the
emergency two sessions running have described.

Session-3 history: the stale `.git/index.lock` was removed (0 bytes, no git
process running) and the work committed as `fix/hide-test-hospitals`. It had
been sitting uncommitted on `docs/wrap-2026-08-11`, a branch already merged, so
it was one `git checkout` away from being lost.

Both found on 2026-08-11 by probing the live API, both patient-facing, both
would be found within hours by a promotion.

**`[TEST] Demo Hospital` was publicly visible.** `/api/doctors/` returned its
doctor "Heyi" to anonymous callers next to the real ones; there was no
test-hospital filter anywhere in `doctors/views.py`. That doctor is the **only**
row in the system with `payment_collection_mode='FULL'`, so anything booking
straight against the API could be charged **₹388.37** for an appointment that
does not exist, and TokenWalla would then owe a payout against it.
(Originally written as "the single most dangerous thing in production" —
downgraded 2026-08-14 once the client-side filters were actually checked. It is
a real API hole, not a live patient-facing charge.)

Fixed with `TEST_HOSPITAL_PREFIX` + `exclude_test_hospitals()` +
`show_test_hospitals_to()` in `hospitals/models.py`, applied to the public
doctor and hospital lists; staff and admins still see them. A name convention
rather than an `is_test` column **on purpose** — a real flag would need
production rows edited to set it, which a session should not do.

9 tests, including the two easy misses: passing the demo hospital's id directly
as a `?hospital=` filter still returns nothing (the id is guessable, so hiding
it from the unfiltered list is not enough), and a real hospital merely
*containing* the word test is not swept up, because the marker is a prefix.

**`anon` throttle raised 60/min → 300/min**, env-overridable as `ANON_RATE`.
`AnonRateThrottle` keys on client IP, and carrier-grade NAT in India puts a
whole neighbourhood behind one address — four or five simultaneous visitors
exhausted the bucket and everyone behind that carrier got 429s. Under a campaign
that reads as "nobody is booking" rather than "we are turning them away", which
is the worst failure shape available: silent and self-confirming. The same
lesson has now been learned three times here (OTP verify, OTP send, and this).

Backend suite **167 tests** (158 + 9), 10 consecutive green runs,
`makemigrations --check` clean, no migration.

~~**Branch off `feat/app-version-gate`, not `main`**~~ — stale as of 2026-08-14.
Both are on `main` now; the collision was resolved inside PR #22.

### ~~2c. Review the OTP daily per-IP ceiling~~ ✅ 2026-08-14 — raised to 2000

Done, merged in PR #22. See Done for the reasoning and the number.

### ~~3. Prove the two Railway crons actually ran~~ ✅ 2026-08-11 — both confirmed

Read both service logs on the Railway dashboard. Neither is a zombie.

- **Payouts** — ran `2026-08-10 20:31:57`, 3s, succeeded, logging verbatim:
  `Ledgered 0 booking(s). Payouts are manual — see the admin payouts page.`
  Schedule reads "Runs at 03:00 pm (UTC)" = 20:30 IST. Correct — and if it ever
  looks wrong, do **not** rewrite it as `30 20` (`cfc751e` fixed that once).
- **Reminders** — firing every 10 minutes without a gap from 2026-08-10 13:00
  through 2026-08-11 14:50, each logging
  `Reminder run complete. Sent 0 reminder(s).` Real output, not bare
  `Starting Container`.

"Sent 0" and "Ledgered 0" are both correct at 4 lifetime bookings with no doctor
on `FULL`. The crons work; there is nothing for them to do yet.

### ~~4a. ROTATE THE WHATSAPP TOKEN~~ ✅ 2026-08-17 — ROTATED AND PROVEN

**Done, and proven by a real send.** Vishnu generated a new System-User token in
Meta and updated `WHATSAPP_ACCESS_TOKEN` on Railway; the service redeployed
clean (`/health/` → `1dd33e8a`, Redis ok, `/api/doctors/` serving). A booking was
then put through the app end-to-end and the WhatsApp arrived — which is the only
proof that matters here, because a bad paste is indistinguishable from a good one
until something actually sends.

The old token is dead. The exposure opened on 2026-08-16 is closed.

**The rule this earned, kept because it will recur:** a secret never needs to
travel to be used — it is already in the environment that needs it. Run the
command where the credential lives (the Railway container), never move the
credential to the command. The rotation itself was also done by hand for the
same reason: doing it through a session would have put the replacement token in
a transcript, which is exactly how the first one leaked.

**Original problem, kept for context:**

### ~~4a-history. The token was pasted into a chat~~ 🔴 → closed above

**Do this first tomorrow if it is not already done.** During the 2026-08-16
session the live `WHATSAPP_ACCESS_TOKEN` was pasted into the chat transcript
twice while debugging a failed `curl`. It was **never used** from there — the
submissions went through the browser instead — but a permanent System-User token
does not expire on its own, and anyone holding it can send WhatsApp messages **as
TokenWalla, to real patients**, until it is revoked.

1. Meta Business Settings → Users → **System Users** → generate a new token
   (same app, same permissions). Generating is what invalidates the old one.
2. Update `WHATSAPP_ACCESS_TOKEN` on the Railway backend service, redeploy.
3. Re-prove it, because item 4's evidence was against the *old* token:

```bash
python manage.py send_test_whatsapp <mobile> --template booking_confirmation
```

**Sends fail silently between steps 1 and 2** (`send_template` logs a warning and
returns), so do them close together and treat step 3 as the proof. Push is
unaffected throughout.

**The rule this earned:** a secret never needs to travel to be used — it is
already in the environment that needs it. Run the command where the credential
already lives (the Railway container) instead of moving the credential to the
command.

### 4c. A live-mode Razorpay key is sitting in local `backend/.env` 🟡 — de-fanged 2026-08-29, not closed

**Guarded in `dc865e9` (on `main`).** `payments.razorpay_utils.get_client()`
now raises `ImproperlyConfigured` when `DEBUG=True` and `RAZORPAY_KEY_ID` starts
`rzp_live_`, so a local checkout fails loudly instead of charging a real card.
It is the single chokepoint for order creation, confirmation and refunds alike.
`ALLOW_LIVE_RAZORPAY=1` overrides it; production is unaffected (`DEBUG` False).

**Still open, and still only Vishnu can do it:** the live pair is *in the file*.
Swap it for the `rzp_test_` pair from the Razorpay dashboard — the guard stops
an accident, it does not give the load test a key to use. Until then
`./stress_test.sh --checkout` still cannot run its happy path.

The original item follows.

### 4c-history. The item as first written 2026-08-18

**Found 2026-08-18 by the checkout load test refusing to run.** The local
`RAZORPAY_KEY_ID` is non-empty, begins `rzp_`, and is **not** the test prefix.
CLAUDE.md names this exact condition: a local checkout against it charges a real
card, and Razorpay has no sandbox for live credentials.

Nothing was charged — the harness fails closed on an allowlist (`rzp_test_*`
only) and never issued a request. But **any manual local checkout would**, and
that is the normal way this repo gets tested.

Swap both halves of the pair in `backend/.env` for the `rzp_test_` pair, then:

```bash
touch backend/tokenwalla/settings.py   # .env is not picked up by the reloader
```

**This also blocks the checkout load test** (see Later): the leg is written and
its guards are proven, but its happy path has never executed, because the only
key available refuses. Re-run it once the test key is in:

```bash
cd backend && ./stress_test.sh --checkout
```

**The value was never printed into this session** — only classified
(empty / prefix / length), which is enough to decide and does not put the
credential in a transcript. Same rule as the WhatsApp token in 4a.

### ~~4b. Verify templates 8–10 once Meta approves them~~ ✅ 2026-08-18 — CLOSED

**All three approved and delivered to a handset on 2026-08-18.** Vishnu ran the
three commands below against the live Railway service and every message arrived,
which is the same bar §1–7 meet. `WHATSAPP_TEMPLATES.md` now marks all ten
"approved & delivering (verified)" and no longer says "seven". No code change was
ever needed — the names already matched the `WHATSAPP_TEMPLATE_*` defaults and
the param order never moved. **This closes the "notify on both channels" goal.**

The original item follows, for the record.

`queue_advance`, `booking_on_hold` and `hospital_cancellation` were submitted
2026-08-16 and were **In review** (Utility). Approval is usually minutes to hours.
They are the WhatsApp half of the three push-only events, so **until they are
approved those events still send push only** — which is exactly today's
behaviour, so nothing is regressing while you wait.

**That is exactly why this item is still open.** Sections 1–7 of
`WHATSAPP_TEMPLATES.md` carry a *verified* date because each actually arrived on
a phone. These three have only Meta's approval, and approval is not proof the
params line up — a template that is approved and mis-parameterised fails at send
time, in production, to a real patient. Prove each:

```bash
python manage.py send_test_whatsapp <mobile> --template queue_advance
python manage.py send_test_whatsapp <mobile> --template booking_on_hold
python manage.py send_test_whatsapp <mobile> --template hospital_cancellation
```

Sample params for all three are built into the command. **This is what finally
closes the "notify on both channels" goal.** If one comes back rejected, the
reason is almost certainly in the two rules recorded in
`WHATSAPP_TEMPLATES.md` §8–10 (no leading/trailing variable; Utility not
Marketing).

**Correct WABA id: `973395062366160`.** Confirmed by finding the seven existing
approved templates on it. The id `1239349842587448` used earlier in the session
is **wrong** and returns "object does not exist" — worth pinning here because it
cost a debugging round.

### ~~4. Confirm the permanent WhatsApp token reached Railway~~ ✅ 2026-08-16

**Proven end to end on the live service.** `send_test_whatsapp … --template
booking_confirmation` run inside the Railway container returned a real Meta
`wamid` **and the message arrived on the handset**. The permanent System-User
token generated 2026-08-10 is live on Railway, and `booking_confirmation`
renders correctly with its 6 params.

Both halves mattered: `send_template` fails silently by design — it logs a
warning and returns, never raises — so a `message_id` alone is not proof of a
working token, and delivery to the phone is what closes it.

**How to re-run it** (no test booking, no money, touches no models — it only
calls the Meta Graph API, so it is safe against production):

```bash
# in the Railway container shell — service root is backend/, so /app IS backend/
python manage.py send_test_whatsapp <10-digit-mobile> --template booking_confirmation
```

Two path traps that cost time on 2026-08-16: `/app/backend/manage.py` does not
exist (the Railway service root is already `backend/`), and running it **locally
proves nothing** — it reads the local `.env` token, a different value from
Railway's. `railway run` needs `railway login` first.

**All seven templates verified the same day — the notification surface is fully
proven.** `booking_confirmation`, `doctor_unavailable`, `hospital_new_booking`,
`appointment_reminder`, `doctor_payout`, `booking_cancelled` and
`booking_no_show` were each sent against live Railway and **each arrived**. That
confirms approval state *and* param counts (4 to 7, differing per template)
match what `notifications/whatsapp.py` sends.

**Two stale claims corrected by this:** `WHATSAPP_TEMPLATES.md` still marked
four of them "← submit this", and the 2026-07-27 Done entry said "all 4
templates approved" — there are **seven**, because cancel/no-show/payout were
added 2026-08-06/07, after that date. The doc now records all seven as approved
so nobody submits a duplicate.

**No template was needed for registration, and that is the answer to "do we need
one".** A template only ever fires if a `send_*` function names it. Registration/
OTP goes over **2Factor SMS, not WhatsApp** — there is no registration sender at
all, so adding a template there would be a new feature (code + template +
consent), not a gap. Payouts are already covered by `doctor_payout`.

> **Superseded in part, same day.** "There are exactly seven senders" was true
> when written and stopped being true hours later: `feat/pair-push-with-whatsapp`
> adds **three more** (`queue_advance`, `booking_on_hold`,
> `hospital_cancellation`) to give the three push-only events a WhatsApp half.
> Those **do** need submitting in Meta — see `WHATSAPP_TEMPLATES.md` §8–10, which
> carries the body text and sample values. The rule above is unchanged: they were
> needed because new *senders* were written, not because a template was missing.
> The registration answer still stands.

### ~~4d. The password validators are decorative — nothing calls them~~ ✅ 2026-08-22 — CLOSED

**Fixed in `cfc630c`.** `tokenwalla.utils.check_password_strength` runs
`validate_password` and is called from all five client-facing password entry
points — patient signup, patient reset, admin bootstrap, hospital register and
hospital reset — each *before* any row is written, so a rejected password cannot
leave a half-created account behind. The three validators are enabled in
settings, with `last_name` dropped from the similarity tuple because in this
schema it holds a hospital id, not a name. Verified: a patient's own mobile is
now rejected on both the numeric and similarity rules; `secret123` and
`password123` are rejected as too common; `Test@1234` still passes. Five
regression tests in `tests_security.py`; 326 pass.

The two questions this item raised were settled as follows. (1) The reset view
keeps its own "at least 6 characters" check ahead of the validators — the two
rules agree, and the explicit one gives the friendlier message first.
(2) **`MinimumLengthValidator` is still 6, below Django's default of 8 — that
one is deliberately left open**, because raising it is a product call about how
much friction a clinic receptionist should hit, not a security fix.

Both duplicate branches (`chore/password-validators`, `harden-password-validators`)
were deleted 2026-08-22 — they only flipped the settings, which was the half
that did nothing.

The original item follows, for the record.

**Found 2026-08-18 while landing `harden-password-validators`.** The branch adds
`CommonPasswordValidator`, `NumericPasswordValidator` and
`UserAttributeSimilarityValidator`, and its comment says the third one stops a
patient using their own phone number as their password.

**It does not, because no code path runs the validators.** There is no
`validate_password` call anywhere in `backend/`. `AUTH_PASSWORD_VALIDATORS` is
consulted only by Django's admin forms, `createsuperuser` and `changepassword`.
Every real path sets the password directly, which bypasses validation entirely:

| Path | Where |
|---|---|
| patient signup | `users/serializers.py` — `RegisterSerializer.create` |
| OTP password reset | `users/auth_views.py` (~475) |
| hospital user create/update | `hospitals/views.py` (124, 222, 491) |
| admin bootstrap | `users/auth_views.py` (~640), `create_admin_user.py` |

So the merged change is **real hardening of the admin surface and nothing
else**. That is worth having and it is not a regression — but do not read the
setting and conclude patient passwords are validated. They are not.

**The fix, when someone wants it — and it is a behaviour change, not a chore.**
Wiring `validate_password` into `RegisterSerializer` and the reset view starts
**rejecting passwords that are accepted today**, on a live signup endpoint. Two
things to settle first:

1. The reset view enforces its own ad-hoc *"at least 6 characters"* check. Add
   the validators and there are two disagreeing rules on one field — decide
   which one owns the message the patient sees.
2. `MinimumLengthValidator` is already set to 6, which is **below** Django's
   default 8. Turning validation on without revisiting that ships a weaker rule
   with an official-looking name.

Existing passwords keep working either way — validators run on set, not on
login. Nobody is locked out by this.

### ~~5. Ship the mobile app~~ ✅ 2026-08-29 — **v1.4.0 IS ON THE PLAY STORE**

**Status end of 2026-08-14: findings 1 and 2 are CLOSED, 3 is half closed.**
A preview build was made, installed on a real device, and **push notifications
were confirmed arriving.** That is the first time any of this has been proven
outside a test runner.

**The production build was deliberately NOT run.** Two things should land first:

1. **Merge app PR #5** (`feat/popular-doctors-first`). The website ranks doctors
   by popularity as of today; without this the app orders them differently.
   Safe against the stale backend — it catches the view POST and falls back to
   `|| 0`.
2. **Finish the device checks.** Push passed. These never ran:
   - the **hospital location picker** — highest risk: Leaflet in a WebView modal
     (the half-grey-panel trap) plus the `expo-location` permission flow
   - a **walk-in (slotless) doctor** — must show hours, days and a call button
     and **no Book button**; a booking CTA there would take money for a slot
     that does not exist
   - **Android back** from doctor detail and payment
   - a real **₹25.37 booking** — the APK carries `rzp_live_`, so this charges a
     real card

Then:

```bash
cd "/Users/kvishnuvardhan/Desktop/app /Tokenwalla"   # note the space in "app /"
eas build --profile production --platform android
```

**Build facts, read from EAS on 2026-08-14** (`eas build:list`):

| Profile | Version | Code | Commit |
|---|---|---|---|
| preview | 1.2.0 | 36 | `79f22ee` — the APK that was installed and tested |
| production | 1.1.3 | 36 | `eddf5dd` — what is live on Play right now |

Production auto-increments to **37**, so Play will accept it as new. Note the
tested APK predates the Sentry merge (`fc8da3a`), so **Sentry has never actually
run on a device** — worth forcing one crash on a preview build before trusting
it in production.

`eas submit` is still unconfigured, so the AAB goes to Play Console **by hand**.

> ⚠️ **Corrected 2026-09-17 — `eas submit` IS configured now, and this line
> (plus the two later repeats of it in this item, and the bullet that was in
> "Next") is stale.** `eas.json` carries a real production submit block:
> `track: production`, `releaseStatus: completed`,
> `serviceAccountKeyPath: ./play-service-account.json`. So the next release
> does **not** need a manual Play Console upload — don't spend the time on one
> out of habit.
>
> **The catch, and it is the part that will bite:** `play-service-account.json`
> is gitignored (`.gitignore:61`) and is not in the repo, which is correct for
> a credential but means `eas submit` only works if that file is actually
> present on the build machine. Check for it **before** starting a build, not
> after — otherwise you discover it at the moment you wanted to ship, and fall
> back to the manual upload anyway.
>
> Unchanged and still true: there is no iOS build profile, so this is
> Android-only in practice.

The original gate run follows, with findings 1 and 2 struck.

> **Verdict on 2026-08-11 session 3: NOT ready to push to the Play Store.**
> Checked against the repo, not guessed. Three findings, in order of severity:
>
> 1. ~~**No branch contains a shippable app.**~~ **CLOSED 2026-08-14** — app PRs
>    #6, #7 and #8 merged, so `main` is 1.2.0 and carries the 13 release commits,
>    the picker, the map-timeout fix, the checkout fix (`5b11bd7`) and the
>    ₹15→₹20 correction together.
> 2. ~~**Push would have been dead in the build.**~~ **CLOSED 2026-08-14 —
>    proven on a real device.** A test push was sent through the Expo push API
>    and **arrived**. That single result confirms three things at once: the
>    `.easignore` mirror actually delivered `google-services.json` to the
>    builder (the failure `DONE-push-setup.md` step 6 warned about), the EAS FCM
>    credentials match the shipped config (no `MismatchSenderId`), and the
>    `appointments` channel and notification icon are correct — the icon is
>    baked in at build time and cannot be added later without another release.
> 3. **No crash reporting at all** — **half closed 2026-08-14.** `sentryDsn` is
>    now set (app PR #9), so crashes, counts, devices and screens will report.
>    **Sourcemaps still do not upload**: `SENTRY_DISABLE_AUTO_UPLOAD` stays
>    `"true"` on all three profiles because there is no `SENTRY_AUTH_TOKEN` in
>    EAS, so production stack traces arrive **minified**. Deliberate — visibility
>    now, symbolication when the token is set up.
>
> Checked and **fine**: the update gate handles a missing `/api/app-version/`
> with `catch { return }`; `appVersionSource: "remote"` + `autoIncrement`
> handles versionCode; `google-services.json` content is valid and the package
> matches. `eas submit` is still unconfigured, so the AAB goes to Play Console
> by hand.
>
> **Order: merge → preview build → install and actually use it → only then
> production.** The merges and the preview build are done as of 2026-08-14, and
> push is verified. The picker, the walk-in screen and the money path are still
> unchecked on a device; there is no simulator or Android SDK on this machine
> (Command Line Tools only, no Xcode), so that check cannot be done from a
> session.


**The store build is NOT stale, and that settles item 7 below.** Latest
production build is **1.1.3 (36)**, git ref `eddf5dd`, built 2026-08-08.
`git merge-base --is-ancestor cb3d29d eddf5dd` confirms the server-priced
Razorpay checkout **is** in it. The shipped app matches the backend's payment
contract. The funnel is empty, not broken.

**But a real price bug is live right now.** `PLATFORM_FEE` became ₹20.00 on
**2026-07-28** (`7b2a01c`). Build 36 still ships `₹15` in its i18n strings, so a
patient reads ₹15 and Razorpay asks for **₹25.37**. Two weeks live. The last
booking was 26 July — two days before the fee changed. Four bookings is far too
few to call that causation, but "advertised price does not match the charge" is
an ordinary reason to abandon a checkout, and it costs nothing to stop assuming
it is fine.

**And a gap nobody had noticed: EAS Submissions is completely empty.** Nothing
has ever been submitted to a store through EAS — so whatever is live on Play was
uploaded by hand from the `.aab`, and EAS cannot tell you which version that is.

- **Open Google Play Console and confirm the live versionCode.** This is now the
  only unknown left in the funnel; EAS cannot answer it.
- `5b11bd7` (the checkout fixes) is **not** in build 36 — it needs the next build.
- `eas submit` is still unconfigured, so the next release is another manual
  upload unless it gets set up.
- Android only. No iOS build has ever run.

Carries: the checkout fix, both navigation fixes, the launch-time update gate,
the ₹15→₹20 price correction, search typeahead, and the notification icon
(baked in at build time — it cannot be added later without another release).

**Also now riding along (2026-08-16 session 2,
`fix/doctor-detail-stale-flash`, 3 commits, unmerged):** the doctor-detail stale
flash Vishnu reported, the second-booking notification loss in `booking-token`,
the `edit-profile` OTP carry-over, and two stuck download spinners. All four are
the same root cause — **hidden patient screens are `Tabs.Screen`s, so one
instance serves the whole session.** See the 2026-08-16 session-2 WORKLOG entry.

### ~~5a. The release runbook~~ → **5b below.** Steps 1–3 closed 2026-08-17

**Everything that was code is done and merged.** Eight PRs landed across both
repos (web/backend #30–#34, app #10–#12), both mains are green, and the backend
deploy is **verified by SHA** rather than inferred. The remaining work is a
store release plus two credential-gated tasks — see 5b.

What closed here: the five open PRs (all merged), the preview-build gate (three
builds run, five bugs found and fixed on a real device), and the deploy
verification gap (`/health/` now reports `RAILWAY_GIT_COMMIT_SHA`).

### ~~5b. What is actually left~~ ✅ 2026-08-29 — SHIPPED TO THE STORE

> ✅ **CLOSED 2026-08-29, after three weeks as the oldest open item in this
> file.** EAS build `7c4a4644` (profile `production`, **v1.4.0 / versionCode
> 40**, commit `2e9e716`) finished at 01:16 and the Play listing now reads
> **1.4.0, updated 29 Aug 2026**. Verified two ways: `eas build:list` and the
> public store page, not by assuming the submit worked.
>
> Everything from items 10 and 11 — multi-capability providers, documents, the
> booking notice, centre parity, the "Dr." fix — **is finally on phones**, along
> with 1.3.1 and 1.3.2, which never shipped on their own.
>
> **One thing this makes newly worth doing:** `/api/app-version/` still serves
> blank `min_version` / `latest_version`. It was deliberately blanked on 08-17
> because pointing 1.1.3 installs at a store that only had 1.1.3 is a prompt
> nobody can satisfy. That reasoning has now expired — the store has something
> newer than what most installs are running, so setting `latest_version=1.4.0`
> would actually move people onto it. See item 13.
>
> The on-device pass below is still worth doing against the shipped build, but
> it is no longer a release blocker. The original item follows.

**Steps 0, 1 and 2 all closed 2026-08-17.** Nothing is wrong in production and
there is no outstanding security work. What remains is **one preview build and
the device pass it enables** — true for five days now, while the app repo has
accumulated three merged-but-unbuilt PRs (#13, #14, #15).

**~~0. Blank `APP_LATEST_VERSION`~~ ✅ 2026-08-17** — verified blank:

```bash
curl -s https://tokenwalla-production.up.railway.app/api/app-version/
# {"min_version": "", "latest_version": "", ...}
```

It had been set to `1.2.1` to prove the update prompt fires. It did — the nag
appeared, and "Not now" survived a background/reopen, which is the first time
that feature has been observed working. Then blanked, because pointing 1.1.3
installs at a store that only has 1.1.3 is a prompt nobody can satisfy.

**~~1. Verify patient WhatsApp~~ ✅ 2026-08-17.** `whatsapp_opt_in` ticked back
on for user 4 through the admin (which only became possible when #34 shipped —
the field was in no fieldset, column or filter before). A booking was then put
through end-to-end and the message arrived. **The last unproven path is proven.**

**~~2. Rotate the WhatsApp token~~ ✅ 2026-08-17.** See item 4a — rotated in
Meta, updated on Railway, redeploy clean, and confirmed by the same real booking
above. There is no outstanding credential exposure.

**3. Cut a PREVIEW build and do the device pass.** 🟠 **← START HERE. This is
the oldest open item in the file.**

Confirmed on-device 2026-08-17: push (incl. after an account switch), booking,
cancel, the doctor page, the update prompt, and WhatsApp.

**Both original device checks found real bugs, and both are now FIXED AND
MERGED but still UNBUILT** (app `main` `a20ad2e`):
  - the **hospital register screen had no map picker at all** — the component
    already existed and was used by the hospital *profile* screen and by the
    website; register simply never called it (app PR #13)
  - a **walk-in doctor** rendered "0 Daily Slots" / "10 Per Slot", and carried a
    "Queue View - Token + live queue position tracking" row two lines above a
    summary reading "Walk-in - no token" (app PRs #13, #14)

**Nothing merged into the app has ever run on a handset** — that now includes
all of slice 9 (scanning centres in the app). There is no simulator or Android
SDK on this machine, so a build is the only way to check any of it. What to
exercise once installed:
  - hospital register -> **Pin exact location on map**: does Leaflet render, or
    a half-grey panel? Does "use my location" prompt and fly? **Press Android
    back while the map modal is open** — it must close the modal, not throw you
    to hospital login and lose the whole form
  - a **walk-in doctor** — `Walk-in / Visit Type`, no plan row, no Book button,
    call button works
  - **Scan Centres tab** — with no centre registered it must read "No scanning
    centres yet", NOT list hospitals. That is `utils/scanCenters.ts` doing its
    job; hospitals appearing there means the client-side `kind` filter broke
  - **Android back** from doctor detail and payment
  - a real **Rs 25.37 booking** — the APK carries a live-mode gateway key, so
    this charges a real card

**4. Production build**, only after 3:

```bash
cd "/Users/kvishnuvardhan/Desktop/app /Tokenwalla"   # note the space in "app /"
eas build --profile production --platform android
```

Takes versionCode **37 permanently**. Then upload the `.aab` to Play Console by
hand — EAS Submissions has never been used, so nothing is automated here.

**Build from `main` (`9b582c9`), not from a `preview/integration-*` branch.**
Three preview builds were cut from throwaway integration branches while PRs were
still open; everything they carried is now merged, so those branches are dead.
Delete `preview/integration-2` and `preview/integration-2026-08-17` (local and
remote) so nobody builds a release off one by accident.

**5. Confirm 1.2.0 is live in Play Console.** Gates step 6. Not the same as
"the build succeeded".

**6. Then set `APP_LATEST_VERSION=1.2.0`** — this time pointing at a version
that exists, which is the real rollout. Optionally
`python manage.py send_update_push 1.2.0 --send`.

**7. After adoption plateaus (a week or two), `APP_MIN_VERSION=1.2.0`.**
**Never set `APP_MIN_VERSION` to a version that is not already live** — it
blocks every install with no way out.

**Still deliberately out of scope:** Sentry sourcemaps
(`SENTRY_DISABLE_AUTO_UPLOAD=true` in all three EAS profiles, so production
crashes arrive minified). It needs `SENTRY_AUTH_TOKEN` in EAS secrets *before*
the flag comes off, and changing build config immediately before a release is
how you lose a build. Do it in the release **after** 1.2.0.

### ~~13. Turn the update prompt back on~~ ✅ 2026-09-17 — `APP_LATEST_VERSION=1.4.0` is live

> ✅ **Closed 2026-09-17.** Vishnu set `APP_LATEST_VERSION` on Railway, and
> the public endpoint now serves it: `GET /api/app-version/` returns
> `latest_version: "1.4.0"`, where it had served `""` since it was
> deliberately blanked on 2026-08-17.
>
> That endpoint response **is** the proof for this item — it is what the
> app compares against at launch, so a correct value there is the whole
> mechanism. Every 1.3.x install will now see the update prompt.
>
> **`min_version` stays blank, deliberately** — checked, and it must stay
> that way. It is a hard gate rather than a nag: setting it blocks every
> install below it with no way out, which is a decision about locking real
> patients out of a working app, not a rollout convenience.
>
> **Still unverified, and it is polish rather than a gate:** nobody has
> watched the modal actually fire on a 1.3.x handset. The prompt itself
> was observed working on 2026-08-17 and "Not now" survived a
> background/reopen, so the mechanism is proven; only this particular
> value has not been seen driving it.
>
> **This helps item 17 but does not unblock it** (corrected 2026-09-17,
> Codex P1 on PR #98). The prompt nudges people onto a new build, but it is
> **dismissible** — it cannot establish that the old build is gone, and it
> must not be read as the condition for retiring the OTP bearer-flag
> fallback. `APP_MIN_VERSION` is the only hard block and is deliberately
> empty. See item 17: the real gate is measuring calls that still arrive
> without an `otp_token`, not the nag being switched on.
>
> The original item follows, for the record.

### 13-history. Turn the update prompt back on 🟡 — newly actionable 2026-08-29

`/api/app-version/` serves blank `min_version` and `latest_version` today:

```bash
curl -s https://tokenwalla-production.up.railway.app/api/app-version/
# {"min_version": "", "latest_version": "", "store_url": "…", "message": ""}
```

They were blanked on 2026-08-17 for a good reason that has now expired — the
store held nothing newer than the installs, so the nag was unsatisfiable. With
**1.4.0 live on Play**, every 1.3.x install is a version behind, and the prompt
is the only thing that will tell them.

Set `latest_version` to `1.4.0`. Leave `min_version` blank unless a release is
genuinely unusable — that one is a hard gate, not a nag. The prompt itself is
proven: it was watched firing on 08-17, and "Not now" survived a
background/reopen.

> **Still open as of 2026-09-06 — and check the variable before you check a
> device.** A handoff that day recorded `APP_LATEST_VERSION=1.4.0` as already
> live and asked for a v1.3.x device test to confirm the modal fires. It is not
> live: every record says it has held the blank default since it was reset on
> 2026-08-17 (WORKLOG 2026-08-17, "`APP_LATEST_VERSION` blanked … no install is
> being nagged"), and this item has stayed 🟡 open ever since. With the value
> blank there is nothing to compare against, so **no modal fires and a device
> test would show an empty result for a reason that is not in the device.**
> Run the `curl` above first — it is public, read-only, and settles it in one
> second. Note also that `APP_STORE_URL` is a plain listing URL keyed on the
> package id; a Play link cannot target versionCode 40, it resolves to whatever
> build is live.
>
> **A session may not set this variable.** The CLAUDE.md feature-flag carve-out
> holds exactly one row, `PASS_ENABLED`. Adding `APP_LATEST_VERSION` to it is a
> deliberate commit to that file, never a mid-task decision — so item 13 is
> Vishnu's to execute in the Railway dashboard even if a session is asked.

### 6. Watch the first day live 🟡

- `grep oversold_refund` in the Railway logs — any hit means a patient was
  charged and auto-refunded, and it is worth knowing why
- the hospital dashboard still shows Today / Tomorrow / All correctly
- **check the 2Factor SMS balance** — new 2026-08-11. A promotion drives OTP
  sends, the balance is real money, it is invisible from the code, and it can
  run dry mid-campaign. Nothing in the app will tell you; OTP sends just fail.

### 7. Demand is now the only real problem 🔴

**27 users · 11 hospitals live · 11 doctors · 4 bookings ever · ₹60 lifetime ·
last booking 2026-07-26.** No real doctor has opted into `FULL` collection, so
the payout machinery has never carried a rupee. (Doctor count rose 8 → 11 on
2026-08-11 — someone is still onboarding.)

**The broken-vs-empty question is answered: EMPTY.** The shipped build contains
the current checkout (item 5), the backend is healthy, both crons run, Redis
serves, deploys are green. Nothing technical stops a patient from booking.

So the campaign is not spending money into a broken product. It is spending it
into a working one that nobody has used since 26 July. **No further backend
hardening moves this number.** The two bugs in item 2b and the price mismatch in
item 5 are worth fixing because they will embarrass a campaign — not because
they explain the silence.

What would actually move it: one hospital doing ten bookings a week, and one
real doctor on `FULL` so the payout path carries money and teaches you which of
the careful edge cases were the right ones.

**Capacity is settled, and it is not the constraint — checked 2026-08-18.**
Three different ceilings, and the binding one is not technical:

| Ceiling | Daily number | Set by |
|---|---|---|
| **Bookings/day** | **~hundreds** | doctors x slots x `max_per_slot` |
| Signups/day | ~1,000-2,000 | SMS spend + per-IP OTP cap (2000/day) |
| Server traffic | ~1-2M requests | 24 gunicorn slots (3x8) |

`bookings/capacity.py` enforces `max_per_slot` per doctor per slot, so the
**daily booking ceiling is how many appointment slots exist** — with 11 doctors
that is a few hundred a day, and it is ~1,000x below what the server can serve.
**More infrastructure cannot raise it; more doctors can.** Signups die on SMS
money (~Rs 0.25/send) before they die on compute. So do not spend another
session on workers, replicas, AWS or async — that was priced out on 2026-08-18
and the answer was no.

### ~~8. Scanning centres — a second provider type~~ ✅ 2026-08-19 — SHIPPED

**All ten slices merged and deployed.** Backend `main` `3ebf78e`, app `main`
`a20ad2e`. Verified against production, not assumed:

| Probe | Result |
|---|---|
| `/api/hospitals/` default | 13 rows, all `HOSPITAL`, **zero leak** |
| `?kind=SCAN_CENTER` | `[]` — no centres registered yet |
| `?kind=scan_center` (typo) | **fails closed** |
| `/api/doctors/` | 15, unaffected |
| `/api/scans/` | **200**, live |

**Two things are left, and neither is code:**

1. **A scanning centre has to register.** The feature is live but invisible
   until one signs up at `/Husercreate` (pick "Scanning Centre"), is approved in
   the admin, and adds scans from its dashboard. Nothing changes for a patient
   before that.
2. ~~**`FULL` collection is refused with a 409**~~ *(2026-10-17: stale. Slice 11 made both modes live; see `_create_scan_order`'s docstring.)* — see the GST note below. Every
   scan prices as `SERVICE_ONLY`: the patient pays the ₹25.37 service fee
   online and the scan price at the centre.

**Not built, deliberately:** slice 10's WhatsApp template `scan_report_ready` is
**not submitted to Meta** (see item 9). Push fires meanwhile, so a patient whose
report is uploaded is still told — on one channel instead of two.

The original plan and its reasoning follow, kept because the design decisions
are the useful part.

### 8-history. The plan, as agreed 2026-08-18

**Agreed 2026-08-18 with Vishnu: the FULL booking flow, not a listings-only
first cut.** The patient journey he asked for, verbatim:

```
All Doctors → [Scan Centres] → tap centre → scan menu
  → pick a scan (e.g. MRI Brain) → check slots → payment → books a slot
```

Scanning centres are becoming a partnership, so they need to be discoverable,
bookable and payable like a doctor is.

#### The design, and why

**A scanning centre is a `Hospital` row with `kind='SCAN_CENTER'`, not a new
model.** It has name, city, address, lat/lng, mobile, landline, photos, hours,
an approval status, a login and a payout account — `Hospital` already has every
one of those columns. A second provider model would duplicate registration,
login, approval, profile, gallery, payout details and the admin page to gain
nothing. Scan centres therefore also reuse `/Hlogin`; `kind` routes them to the
right dashboard after auth.

**What IS new is the bookable unit: a `Scan`.** Reusing `Doctor` was rejected —
its rows carry name/specialization/experience and every patient-facing string
says "Dr.", so an MRI would surface as `Dr. MRI Brain` in the queue, in the
WhatsApp templates and in old app builds. `Scan` lives in its own app (`scans/`),
mirroring `doctors/`, and carries **its own `slots` / `days` / `max_per_slot`**
because an MRI is a 45-minute slot and a blood draw is 5.

**The structural difference from a doctor: a centre is a MENU.** A doctor *is*
the service — one name, one fee, straight to slots. A centre offers twenty
services at twenty prices, so the detail page gains a step: pick the scan, then
the slot. The scan is selected in place and the slot grid expands below it — no
route change, so back still works and nothing has to be carried across a
navigation.

#### ⚠️ The constraint that shapes the whole feature

**Build 36 is live on Play and calls `/api/hospitals/` and `/api/doctors/`.**
Those installs cannot be updated on our schedule. If a scan centre appears in
either response, build 36 renders it as a hospital with a Book button that leads
nowhere. So:

| Endpoint | Behaviour |
|---|---|
| `/api/hospitals/` **list** | default-excludes `kind=SCAN_CENTER` |
| `/api/doctors/` **list** | default-excludes doctors whose hospital is a centre |
| `/api/hospitals/?kind=SCAN_CENTER` | opt-in, new clients only |
| `/api/hospitals/<id>/` **detail** | **NOT filtered** — the centre's own dashboard fetches itself by id, and filtering detail would lock it out of its own profile |

This is the same move `exclude_test_hospitals()` already makes for `[TEST]` rows,
and it is what lets the website ship *before* any app release. **A query param
beat a separate `/api/scan-centers/` endpoint** — same isolation, three lines
instead of a new view.

#### The `Booking` change, measured not guessed

`Booking.doctor` is `NOT NULL`. A first grep suggested ~33 dependent sites and
looked frightening; grepping precisely showed the real shape:

| Kind | Count | Fix |
|---|---|---|
| `booking.doctor.name` for **display** (WhatsApp ×9, push ×6, receipts ×3) | 20 | one `booking.provider_name` property absorbs all of them |
| Real **logic** — slots, capacity, queue position, ledger writes | 7 | genuine per-site work |

So: `doctor` becomes nullable, `scan` is added nullable, and a **CheckConstraint
requires exactly one of them**. The constraint is what makes the nullable column
safe — the DB refuses a booking with neither, so a missed guard fails loudly at
write time instead of silently orphaning a booking. `DoctorLedger` gets the same
treatment so scan payouts stay auditable per centre.

Checkout is purely additive: `CreateOrderView` already branches on `doctorId`;
scans add a `scanId` branch beside it. Old builds send `doctorId` and are
untouched.

#### Slices

| # | Slice | Repo | State |
|---|---|---|---|
| 1 | `Hospital.kind` + `Scan` model + migrations + **the exclusion filter**, with tests proving old-client responses are unchanged | backend | ✅ `feat/scan-centers-model` |
| 2 | `Booking.scan` + CheckConstraint + `provider_*` properties + the logic sites | backend | ✅ `feat/scan-bookings` |
| 3 | Scan checkout — `scanId` in create-order, fee math, verify binding, refunds | backend | ✅ both modes live App mirror: app #68, in app 1.7.0. |
| 4 | Scan CRUD endpoints + admin + slot-availability | backend | ✅ `feat/scan-endpoints` |
| 5 | Registration: **Hospital / Scanning Centre** choice on `Usercreate.js` | web | ✅ `feat/scan-web` |
| 6 | `/alldoctor` `[Doctors｜Scan Centres]` toggle + centre cards | web | ✅ `feat/scan-web` |
| 7 | `ScanCenterDetails.js` (**the one new file**) — menu → slots → **call to book** | web | ✅ `feat/scan-web` |
| 8 | Centre dashboard: manage scans, see the queue | web | ✅ `feat/scan-web` |
| 9 | Mirror 5–8 | app | ✅ `feat/scan-centers` |
| 11 | Production gaps: centre CTAs, centre payouts, FULL mode, app scan CRUD + reports | all three | ✅ |
| 10 | Report delivery — upload, WhatsApp, download | backend + web | ✅ `feat/scan-reports` |

Slices 1–8 ship independently of the app; slice 9 rides the next build.

**The three merged-ready branches are a STACK — merge 1 → 2 → 4, in that order.**

**Two things slice 2 corrected about this plan.** The estimate said 7 logic
sites; it was 10 — `bookings/serializers.py` held three the grep missed. One of
them, `build_queue_map`, grouped by `doctor_id`, so every scan booking would
have shared the key `(None, date)` and queued patients at unrelated centres into
one another's positions. The same trap sits behind any
`filter(doctor=booking.doctor)` on a scan booking: doctor is None, the ORM turns
it into `doctor__isnull=True`, and it matches every scan booking in the system.
`Booking.provider_filter` exists for exactly this, and a test demonstrates the
naive version failing so nobody simplifies it back.

**Slice 7's Book button is now LIVE** — `SCAN_CHECKOUT_ENABLED` was flipped
once slice 3 landed. The call-the-centre fallback is kept and is not dead code:
a FULL-mode scan still routes to it, because create-order refuses those.

`bookings/capacity.py` is now provider-agnostic, and
`check_scan_slot_available_locked` locks the **Scan** row for the same reason
the doctor version locks the doctor row — `SELECT … FOR UPDATE` on matching
booking rows only locks rows that already exist, so two concurrent INSERTs for
the last seat would both count N−1 and both succeed. Contention is per scan, so
a full MRI never blocks the blood draw.

**Browser verification, 2026-08-18**, against local SQLite with a seeded
centre. It caught one bug no backend test could: the centre dashboard still
showed a **Doctors** tab because `kind` was absent from the hospital object
embedded in the login response. Every backend test passed while the screen was
wrong. Fixed and now pinned by `LoginPayloadTests`. Also confirmed live: no
centre in the default `/api/hospitals/`, `?kind=` opt-in works, a typo fails
closed, and today's morning slots correctly strike out under the 2h cutoff
while 4 PM stays open.

**Slice 10 found a live bug in the TEST SUITE, not in the feature.** With the
Cloudinary backend configured, ANY test that saves a `FileField`/`ImageField`
made a **live outbound upload into the production media store** — it also fails
with no network, and Cloudinary rejected a fake-PDF fixture outright ("Invalid
PDF"). Scan reports were simply the first feature to upload a file from a test
and expose it. `settings.py` now forces `FileSystemStorage` into a temp
`MEDIA_ROOT` under `manage.py test`, the same way it already forces LocMemCache.
Recorded in CLAUDE.md as trap 4b.

**Reports are medical PII, and the access model is the feature.** The storage
URL is never serialised, never sent over WhatsApp and never returned by the API
— a URL is a bearer token, and a WhatsApp message is forwardable. Clients get
`/api/bookings/<id>/reports/<rid>/download/`, which re-checks ownership on every
request against an allow-list of three: the patient, that centre's own staff,
and an admin. Unauthorised reads return **404, not 403** — a 403 confirms the
booking exists. A patient may READ their report but may never upload one.
`scan_report_ready` is **§11 of WHATSAPP_TEMPLATES.md and is NOT submitted**;
until Meta approves it the push half still fires, so the patient is told on one
channel rather than none.

**Slice 4 added `slot-availability` beyond its stated scope**, deliberately: it
is the same contract as the doctor endpoint, so slice 7 can drive the existing
slot grid from either provider and stays purely front end. Counting is per
SCAN, never per centre — an MRI being full must not close the blood draw running
at the same time on different equipment.

**Slice 10 is the one nobody would think to plan for, and it may be the most
valuable.** A consultation ends when the patient walks out; a scan does not —
the report comes back hours or days later. `COMPLETED` is terminal today, so
this is the only place the existing lifecycle genuinely does not fit. It is also
a reason for a patient to come back to the app, which a doctor booking never
gives us. It touches no money path, so it can land after slice 3 whenever.

#### Slice 11 — what production needed that slices 1–10 did not cover

Decided 2026-08-20: **a centre chooses its collection mode per scan, exactly as
a hospital chooses per doctor.** The FULL refusal in `_create_scan_order` is
deleted, and `fees.py` prices a scan price the same way it prices a
consultation fee — provider fee GST-exempt, GST on (platform + gateway) only.
**That is a decision, not a proof.** If the CA rules a diagnostic price
taxable, the fix is in `fees.py` and the assertion that has to move is
`test_full_collection_prices_the_scan_like_a_consultation`.

Turning FULL on exposed the real blocker, which no slice had listed:
**`DoctorLedger` was doctor-keyed, so a completed FULL scan booking owed money
to a centre that could never appear on the payouts page.** `run_daily_payouts`
and the absence-refund path both said so in a comment and skipped. Fixed by
giving the ledger and `PayoutBatch` the same shape `Booking` already has —
nullable `doctor`, new nullable `center`, and a CheckConstraint requiring
exactly one. `payout_utils.ledger_owner(booking)` is the single routing point;
`_outstanding_by_doctor` now groups on BOTH columns, because grouping on
`doctor_id` alone folded every centre in the country into one `None` bucket.
A centre is its own payout target — `Hospital` already carries the payout
fields, and the centre edits them on its existing Profile screen.

The other four gaps, all of them "the feature exists but nothing reaches it":

  * **Nothing pointed at the register page.** Every CTA said *Hospital* —
    footer, hero, both login screens. The form always had the toggle; a centre
    owner had no way to learn that. Now `?kind=SCAN_CENTER` preselects it from
    a link that says the words.
  * **Centre verification is a PHONE CALL, not a form field.** A registration
    number was collected and gated on at first; that was reversed 2026-08-20 —
    demanding it in the form only costs partners who don't have it to hand.
    `Hospital.license_number` survives as an admin-only column where staff
    record what the call turns up. There is no approval gate: a centre is
    approved by a human who rang them.
  * **The app's Scans tab was read-only**, so a centre that registered on the
    app could never list a scan. `components/ScanEditorModal.tsx` is the
    centre's version of the doctor form, and `constants/slots.ts` now holds the
    half-hour grid both forms read.
  * **Reports existed only on the web** — no upload for a centre, no download
    for a patient. Both are in the app now, and the patient side pulls bytes
    through the API client rather than opening a URL: the download endpoint
    re-checks ownership on every request, so a plain link would 401 anyway, and
    a URL that did work would be a forwardable bearer token.

Payouts stay **manual**, per the standing decision. No payout API.

---

### ~~9. Three WhatsApp templates are waiting on a form~~ ✅ 2026-10-10 — all three ACTIVE

**Seen Active in WhatsApp Manager 2026-10-10** (`centre_payout`,
`centre_new_booking`, `appointment_prep`), each body checked against its
sender's params: they match. So since #132, a centre has been getting the
centre-worded new-booking alert.

*History:*

> **Widened 2026-08-29, then narrowed the same day.** ✅ **`scan_report_ready`
> is APPROVED** — verified in WhatsApp Manager: status **Active**, last edited
> 28 Aug 2026, and its rendered body is *"Hello Rahul, your report for MRI Brain
> at City Scan Centre is ready. Booking reference TW-2026-0142…"*, which is §11
> word for word with the same four variables `send_scan_report_ready` sends. It
> needs nothing.
>
> | Template | Doc | Why it exists |
> |---|---|---|
> | `centre_payout` | §12 | `send_doctor_payout_paid` **already** bails out on a centre batch — the doctor body names the doctor *and* their hospital, and a centre has no such third party. Centre payouts have been push-only. **Three params, not four.** |
> | `centre_new_booking` | §13 | §2 tells a lab a patient "has booked an appointment with Complete Blood Count". Same seven params, different sentence. Picked on `booking.is_scan`, **not** `hospital.kind` — a hospital with an in-house scanning wing takes scan bookings too. |
> | `appointment_prep` | §14 | `Scan.prep_instructions` has been captured, stored and serialised since centres shipped and has **never reached a patient on any channel**. For a blood centre the fasting line decides whether the sample is usable. |
>
> Senders, settings and 12 tests are deployed (`371220e`). **An unapproved
> template is inert, not broken** — `send_template` logs and returns and the
> paired push still fires — so nothing needs redeploying once Meta approves.
> Paste-ready bodies and sample params live in
> `backend/notifications/WHATSAPP_TEMPLATES.md` §12–14: all Utility, English, no
> header/footer/buttons.
>
> **`one_line()` is what makes the prep template possible at all** — Meta
> rejects a body param containing a newline, a tab or four consecutive spaces,
> and `prep_instructions` is a `TextField` a centre types by hand.
>
> **All three submitted 2026-09-09 via Chrome browser automation, with
> Vishnu's explicit go-ahead — updating the standing "do not automate" rule
> below, not breaking it blindly.** The failure mode that rule was protecting
> against is real and was reproduced first: the body field auto-closes `{{`,
> so typing the literal `{{1}}` yields `{{1}}1}}` — a corrupted variable that
> either fails Meta's review or, worse, submits with the wrong param count.
> The fix, verified character-by-character before use: type only the bare
> `{{` (no digit, no closing braces) and let the field auto-insert the
> complete, correctly-numbered `{{N}}` token itself; typing anything more
> mangles it. Every field was zoomed and read back before moving to the next,
> and each submission was confirmed by finding its row in the Manage
> Templates list (status **In review**) — not by trusting the "submitted"
> toast alone, which the standing checklist already warned can appear on a
> failed submit. **If this is retried, keep the read-back-before-next-field
> discipline — it's what makes automation here safe, not the automation
> itself.**

### ~~9a. Submit `scan_report_ready` to Meta~~ ✅ 2026-08-29 — APPROVED AND ACTIVE

**Checked in WhatsApp Manager, not inferred.** The WABA holds **12 active
templates** (11 ours + Meta's `hello_world`), every one Utility, English and
green. `scan_report_ready` is among them, last edited 28 Aug — so the submission
that looked uncertain on 08-27 did land, and it took roughly a day to approve.

Its body matched the code's four params on sight, which is the check that
matters: an approved template with the wrong param count fails at send time, in
production (item 4b). Still unproven is an actual delivery — that happens on the
next real scan-report upload, or on a deliberate
`send_test_whatsapp <mobile> --template scan_report_ready`.

The submission notes below still apply to §12–14 and are kept for them.

**The last unfinished piece of item 8, and it is a form, not code.** The backend
already reads this exact template name, so nothing needs redeploying once it is
approved.

Paste-ready content is in `backend/notifications/WHATSAPP_TEMPLATES.md` §11.
Name `scan_report_ready`, **category Utility** (not Marketing), English, no
header/footer/buttons.

```
Hello {{1}}, your report for {{2}} at {{3}} is ready. Booking reference {{4}}.
Open TokenWalla to view and download it. Please contact the centre if you have
any questions.
```

Samples: Rahul · MRI Brain · Vijaya Diagnostics · TW-TEST-0001.

**Three rules baked into that wording, each learned the hard way:** it opens
*and* closes with text (Meta's own inline warning: variables cannot sit at
either end); it says "Booking reference" not "token" (the word *token* beside a
code-like value trips the Authentication/OTP classifier — that is what got
§8–10 rejected the first time); and it carries **no link**, because the report
is medical PII and a WhatsApp message is forwardable.

**Do NOT try to automate the submission.** Attempted 2026-08-18 via browser: the
WhatsApp Manager create-template form accepts clicks and typing, shows a fully
valid state — name field green-ticked, Submit enabled — and submits nothing. Two
attempts, no template, and **no entry in the Activity log**, which is the
authoritative check. Reading Meta state in the browser works fine; only the
write fails. Fill it in by hand.

Verify after approval:

```bash
python manage.py send_test_whatsapp <mobile> --template scan_report_ready
```

### ~~12. The website has no WhatsApp opt-out control~~ ✅ 2026-08-29 — SHIPPED

**Closed the same day it was opened** (`06ad7aa`, live). The switch sits on My
Bookings — the website has no profile page — reads the flag from `/auth/me/`
rather than the cached user, renders nothing at all if that read fails, and
rolls back on a failed PATCH. A native checkbox, so it is keyboard-reachable
and labelled without a line of ARIA. 5 tests. The two products now agree.

The original item follows.

### 12-history. The gap, as found 2026-08-29

`MyBookings.js` fetched `/auth/me/` on **every mount** and kept a `waOptIn`
state plus a `toggleWaOptIn` handler that **nothing rendered**. Found by
re-enabling eslint, which flagged the handler as unused — it had been invisible
for as long as the lint was switched off.

The dead cluster was deleted rather than a toggle invented (`f88b9de`), so the
gap is now honest instead of hidden: **the app lets a patient turn WhatsApp off,
the website does not.** The backend half is live and proven —
`PATCH /api/auth/me/whatsapp-opt-in/` works, and every patient-facing sender
checks `whatsapp_opt_in`, with a test pinning exactly that.

Small: render a toggle on the patient's own screen and call that endpoint. Worth
doing before promotion — "stop messaging me" is the one request that should
never need a reinstall.

### ~~10. Blood centres, and providers that sell more than one thing~~ ✅ 2026-08-26 — SHIPPED

**Web/backend `e407267`, app `7fb2435` (v1.3.2). Live on the web, unbuilt on the
app.** *(2026-10-17: the app half shipped in 1.4.0, on Play 2026-08-29.)* Two changes that only look like one:

**`BLOOD_CENTER` is a third `Hospital.kind`, not a new subsystem** (`8937aa5`).
A blood centre is a pathology lab, and a `Scan` row already models a named
service with a price, a slot, a duration and prep instructions — which is
exactly a blood test. No new model, no new endpoint, no new booking path: token,
queue, QR check-in, report upload, refunds and payouts are all reused. It is not
folded into `SCAN_CENTER` because of discovery in both directions — a patient
wanting a CBC does not tap "Scan Centres", and a lab registering does not pick
"Scanning Centre".

**`svc_consultations` / `svc_scans` / `svc_blood` split *what you sell* away
from *who you are*** (`e407267`). `kind` held one value, `mobile` is unique and
is the login identity, so a hospital with an in-house scanning wing and a
pathology lab had to register three times — three approvals, three payout
accounts, three listings for one address. Production was already working around
it by putting services in the business name ("Sri venakteshwara clinic and
bharathi lab", "Aditya scans"), so this landed before anyone paid the duplicate
cost. Each capability is OFF / PENDING / ACTIVE, not a boolean: ticked at
registration it goes live with the account, added later it is PENDING until an
admin approves, and **PENDING lists the provider nowhere** or the gate is
decorative. The back-fill guesses nothing from a name.

**The build-36 contract is unchanged and was re-tested on both commits.** No
`?kind=` still resolves to consultations byte for byte; pure centres stay hidden;
a hybrid appears there too (correct — it has doctors build 36 can book) while its
scans stay invisible (also correct — build 36 cannot book a `Scan`).

Also closed here: the mobile hamburger was pushed off-screen under 480px, so the
drawer was unreachable on every page (`a3495ab`), and three copy sites still said
"scan" at a blood centre (`0a5db90`). Both were found by clicking a seeded
centre, not by reading a diff.

### ~~11. Documents, booking notice, and centre pages at parity~~ ✅ 2026-08-29 — SHIPPED (web; the app in 1.4.0)

**Web/backend `3435cc9`, app `2e9e716` (v1.4.0). Pushed on both; live on the
web, and NOT on a phone.** *(2026-10-17: it is now. 1.4.0 reached Play 2026-08-29.)* Four slices plus a security header pass:

| Slice | What changed | Web | App |
|---|---|---|---|
| Documents | any provider can attach a report / prescription / discharge summary; patients get `/my-documents` | `0a816a3` | `7fdcda7` |
| Booking notice | per-doctor and per-service lead time, set as a timer | `6af1c13` | `2baee68` |
| About panel | extracted into `ProviderAboutPanel` and shared with centre pages | `2593670` | `21aec33` |
| Centre parity | walk-in services, banner image, per-service photos | `3435cc9` | `54779c5` |
| "Dr." | one `providerLabel()` rule, correct for scans | `acb7f4a` | `34c5c52`, `dbc3e2a` |
| Headers | CSP, HSTS, frame/content-type/referrer/permissions policy | `2370216` | — |

**Three things from this worth carrying forward:**

1. **`providerLabel()` is duplicated across the two repos** (web
   `src/services/providerLabel.js`, app `utils/booking.ts`) with the test file
   copied case for case. There is no shared package; that duplicated test is the
   only thing that will notice when they drift.
2. **`booking_cutoff_hours` is nullable deliberately** — `NULL` = use the 2h
   platform default, `0` = bookable until the slot starts. `hours or DEFAULT`
   turns a deliberate 0 back into 2, and there is a test pinning that. The 168h
   serializer cap is what stops a typo (240 for 24) making a doctor unbookable
   forever.
3. **Upload safety is an allow-list, not a block-list** — provider files are
   served from our own domain and opened in a WebView, where `.html` and `.svg`
   execute. 15 MB cap. `ScanReport.original_name` exists because Cloudinary
   strips the extension from the public_id, so downloads were arriving as files
   a phone could not open.

Migrations, all additive and safe to run before the code: `doctors.0014`,
`scans.0003`, `scans.0004`.

**What this does NOT close:** every one of these has an app half that is merged
and unbuilt. See 5b. *(2026-10-17: all of it shipped in 1.4.0.)*

### 14. The Appointment Pass — ₹35 for two visits, 30 days 🟡 — ON, guest-visible on web + app as of 2026-09-07

> **⚠️ STALE BELOW, in one specific way (flagged 2026-10-03, item 28).** This
> item is the v1 plan and still says **"v1 is SERVICE_ONLY doctors only, for
> both buying and redeeming"** and "a FULL doctor → the pass is neither offered
> nor redeemable (400)". **That stopped being true on 2026-09-07.**
> `pass_eligible` is universal; at a FULL doctor a redemption is a **paid**
> checkout for the consultation fee alone (`redeemPass: true`, priced
> `PASS_REDEEM`, order tag `pass: 'redeem'`), and only the ₹0 `RedeemPassView`
> still refuses FULL. **CLAUDE.md has the current rule — trust it over the
> prose below.** The app shipped the v1 gate and kept it for a month because
> this text reads as current; that was item 28's first finding.

**Where it stands, 2026-09-06: ON.** `PASS_ENABLED=True` on the Railway
`tokenwalla-backend` project, set by Vishnu in the dashboard at ~01:10 IST and
confirmed by opening a logged-in checkout and seeing the ₹25 / ₹35 options
render. The budget question at the bottom of this item was **still open when he
flipped it** — that is his call, taken knowingly, and it means the −₹11.84 is
now live spend rather than a hypothetical. **Watch the first redeemed pass
against that figure.**

**Update, 2026-09-07:** `GET /api/payment/pass/` is `AllowAny` now, not
`IsAuthenticated` — opened up so the landing page (and the app's home screen,
mirrored in app PR #18) can advertise the offer pre-login (`feat/show-pass-to-everyone`,
web PR #68). `enabled` still reads the real `PASS_ENABLED` value for
anonymous callers, so an unauthenticated probe *does* answer whether the
promotion is on now — the line above claiming otherwise was true when
written and is stale. Checkout itself is unchanged: buying or redeeming
still requires login, on both web and app.

**Where it stands, 2026-09-07 ~17:35 IST: ON, again.** The flag was found
`False` on production mid-session — flipped off by Vishnu sometime after
2026-09-06 outside of what WORKLOG recorded — then flipped back to `True` in
the dashboard, confirmed live via the now-public `GET /api/payment/pass/`
returning `enabled: true`. Same budget question as 2026-09-06, still open,
still his call.

**How it got here, end of 2026-09-02.** Built, reviewed, merged and deployed —
then deliberately turned off for four days. Web PRs **#47, #48, #49, #50** and app PR **#17**
are all merged; `origin/main` is `386538a`, production served `12359b04`, and
migrations `payments.0012`, `payments.0013` and `bookings.0013` all applied.
`PASS_ENABLED=False` is set on the Railway `tokenwalla` service, so **nothing
is on sale and nothing can be redeemed**. Turning the promotion on is now a
one-variable change once the budget question at the bottom is answered. *(2026-10-17: superseded. The pass has been ON since 2026-09-07; see the header.)*

**The one thing not proven: the expiry nudge has never been seen to run.** The
cron service reads the new two-command start line (confirmed in its Deploy
panel), but every run observed in the logs predated that rebuild, and the
browser session died before a later tick could be read. See 14c.

**A demand lever, not a feature request — this exists to answer item 7.** The
patient picks it at checkout instead of paying a single service fee:

| | Pays now | Covers |
|---|---|---|
| Single visit | ₹25.37 | this booking |
| **Pass** | **₹35.00** | this booking **+ 1 more free within 30 days** |

Three product decisions, agreed 2026-09-01 and load-bearing for everything
below: the free visit is redeemable at **any** doctor (one wallet of two
service-fee credits, not a per-doctor follow-up); **v1 is SERVICE_ONLY doctors
only**, for both buying and redeeming; and the pass is bought **at checkout as
an upgrade**, not from a separate plans page.

**The money, and the number to decide before this ships.** ₹35 is
GST-inclusive, reverse-split so it sums exactly:

```
taxable 29.66  =  platform 28.16 + gateway 1.50
GST     5.34   =  35.00 − 29.66        # remainder, NOT 29.66 × 0.18, so it always sums to 35.00
```

Two separate bookings cost the patient ₹50.74, so the pass saves them ₹15.74
and TokenWalla takes 28.16 instead of 40.00 — **−₹11.84 per fully-redeemed
pass**, **+₹8.16 on one that expires unused**. Only ONE gateway fee is
charged across the two visits, which is the whole reason ₹35 clears cost.
Break-even: the pass makes money if **under ~41%** of buyers would have
booked a second time anyway. It has to *create* second visits, not discount
the ones already happening. That is a pricing call, not a code call — make it
consciously before session 1.

**Why SERVICE_ONLY-only is the simplifying decision.** The pass waives the
service fee, never the consultation fee. Restricted to SERVICE_ONLY, a
redemption is always a ₹0 booking: no Razorpay order, no capture, no split to
verify, and `doctor_fee = 0` so the payout ledger is never touched. Allowing
FULL doctors would add a second redemption path that still opens checkout for
the consultation fee alone — roughly double the backend and test surface, for
doctors where **no real doctor has opted into `FULL` at all** (item 7).

#### Backend

`payments/fees.py` keeps deciding all money, one function:

```python
PASS_PRICE, PASS_BOOKINGS, PASS_DAYS = Decimal('35.00'), 2, 30
compute_fee_breakdown(doctor_fee, collection_mode, pass_action=None)
#   'BUY'    → platform/gateway/gst replaced by the pass split  → final = 35.00
#   'REDEEM' → platform/gateway/gst = 0                         → final =  0.00
```

`payments/models.py` — one model, plus one nullable FK on `Booking`. Both
additive, safe to migrate before the code that reads them:

```python
class AppointmentPass:      # price/total/days are COLUMNS, not constants read at
    user, payment (O2O)     # display time — a future price change must not
    price, total_bookings   # retro-alter a pass someone already bought
    used_bookings, expires_at, created
Booking.appointment_pass = FK(AppointmentPass, null=True, blank=True)
```

Endpoints, all additive — **installed app builds are unaffected**, they never
send `buyPass` and never call redeem, so they keep paying per booking:

- `create-order/` accepts optional `buyPass: true` → amount 35, order tag `pass=buy`
- `verify/` sees the tag → creates the pass (`used_bookings=1`) inside the
  booking's transaction, returns an additive `pass: {remaining, expires_at}`
- `GET /api/payment/pass/` → the active pass, or `null`
- `POST /api/payment/pass/redeem/` → ₹0 booking; returns **the same payload as
  `/verify/`** so both clients reuse one success screen

One refactor: `_handle_new_booking` becomes a module-level function so redeem
reuses it. The capacity backstop, token generation and notification dispatch
must stay single-copy — they are the three things in that file that most need
not to drift. Dedent plus two call sites, no logic change.

**The edges, which are where this either holds or leaks:**

- redeem takes `select_for_update()` on the pass row and re-checks
  `used < total` and expiry **inside** the transaction that creates the
  booking — same discipline as mark-paid
- a redeemed booking writes a `Payment` row with `payment_id=''` and all splits
  0, so receipts and reports don't hit a missing OneToOne. The partial unique
  index already tolerates blank payment ids
- **cancel a redeemed booking** → restore the credit if the pass hasn't
  expired, and never call Razorpay. `refunds.py` needs an explicit
  `final_amount == 0` early return, not arithmetic that happens to yield 0
- **cancel the booking that BOUGHT the pass** → money refunds on the normal
  tier and the remaining credits are **voided**. Without this: buy, cancel,
  collect ₹28 back, keep a free visit
- doctor is `FULL` → the pass is neither offered nor redeemable (400)
- `PASS_ENABLED` env var, default off, set on Railway. One `if` in two views.
  A live promo needs an off switch that isn't a deploy

#### Web (`src/`)

`Payment.js` carries the whole change: a two-option toggle above the pay
button, sending `buyPass`. If an active pass exists and the doctor is
eligible, the button becomes "Use your pass — Free", calls `/pass/redeem/`
instead of opening Razorpay, and lands on the same `/booking-token` screen.
The itemised receipt gets an "Appointment Pass (2 visits)" line. Pass status
is one line on `MyBookings` — no new page.

#### App (separate repo, own release cycle)

The same three touch points, then an EAS build and a store submission. Until
that build lands the app simply doesn't offer the pass, and nothing about it
breaks — which is the entire point of keeping every endpoint change additive.

#### Sequencing — four slices, each merges

1. **Backend, dark:** fees + model + migration + buy path + tests. Nothing
   user-visible ships.
2. **Backend, redeem:** `GET /pass/`, `POST /pass/redeem/`, the cancel /
   refund / receipt interactions above, tests.
3. **Web:** checkout toggle, redeem path, pass badge.
4. **App:** same three touch points, then build and submit.

#### Tests — `payments/tests_pass.py`

The pass split sums to exactly 35.00 · buy creates a pass with
`used_bookings=1` and expiry +30d · redeem creates a ₹0 CONFIRMED booking and
decrements · a second redeem is rejected · an expired pass is rejected (patch
`tokenwalla.utils.timezone.now`, never a date literal — trap 2) · cancelling a
redeemed booking restores the credit and calls no gateway · cancelling the
buying booking voids the credits · a FULL doctor is rejected. Every one patches
`payments.views._dispatch_booking_notifications` (trap 1). True-concurrency
redeem is Postgres-only `skipUnless`, like the existing row-lock tests.

#### What actually shipped — `feat/appointment-pass`, 2026-09-01

All four slices were built in one session rather than four, web and app
together. **Nothing is merged and nothing is on a phone.**

| | |
|---|---|
| Backend | `payments/fees.py` (`PASS_PRICE`, `compute_pass_split`, `pass_action`, `pass_eligible`), `AppointmentPass` + `Booking.appointment_pass`, `payments/pass_utils.py`, `GET /api/payment/pass/`, `POST /api/payment/pass/redeem/`, `buyPass` on create-order, the mint inside `/verify/`, the pass block on the receipt, admin registration |
| Web | checkout offer + redeem (`Payment.js`), pass banner and honest cancel copy (`MyBookings.js`), "visits left" on the ticket (`BookingToken.js`) |
| App | checkout offer + redeem (`app/(patient)/payment.tsx`), `collection_mode` in the fee mirror |
| Migrations | `payments.0012` (new table), `bookings.0013` (new nullable column) — both additive, both safe to run before the code |
| Tests | 419 backend (was 387; `payments/tests_pass.py` is 32 of them), 44 web (was 35), 160 app. `makemigrations --check` clean, zero `graph.facebook.com` lines under `-v 2`, `tsc --noEmit` clean, CRA build +1.66 kB |

**Merged and live, then deliberately switched off — 2026-09-02.** PR #47
(web/backend) and app PR #17 both merged. Railway deployed `77114fa1` and
**applied both migrations** (`Applying payments.0012_appointmentpass... OK`,
`Applying bookings.0013_booking_appointment_pass... OK`, 11:51:56); Vercel
production went Ready on the same SHA. The promotion therefore went on sale
for about 20 minutes.

**`PASS_ENABLED=False` is now set on the Railway `tokenwalla` service** (added
12:12, gunicorn restarted 12:13:42). Sales and redemptions are both refused
while it is off; nothing else about the deploy changed, and no pass had been
sold. **Turning the promotion on is now a one-variable change** — set it to
`True` once the −₹11.84 budget question below is settled. *(2026-10-17: superseded. It has been ON since 2026-09-07.)*

> **Asked and answered, 2026-09-05: "the ₹35 offer isn't showing on the web."**
> That is this flag, working. Not a bug, and not a regression — checked against
> the branch diff, which does not touch the pass gate or its rendering at all.
> The web reads the server's verdict directly:
>
> ```js
> passOffered = !!passData?.enabled && !isScan
>               && breakdown?.collection_mode === 'SERVICE_ONLY';
> ```
>
> *(2026-10-17: that was the v1 gate. The pass has been universal since 2026-09-07, and `Payment.js:151` has no `SERVICE_ONLY` condition.)*
>
> `passData.enabled` is `bool(settings.PASS_ENABLED)` from `PassView`, so with
> the variable off the offer correctly never renders.
>
> If it is switched on and the offer is STILL absent, the other two conditions
> are the place to look, both deliberate: the doctor must be `SERVICE_ONLY`
> (the pass waives the service fee only, so it never shows on a `FULL` doctor
> or on a scan), and `Payment.js` does `.catch(() => setPassData(null))` on
> `/api/payment/pass/` so that a bad response never blocks checkout — which
> means a 401 or a network blip looks identical to "no offer". Check that
> request before suspecting the UI.

**The default in `settings.py` is still `True`**, which is why merging started
it. If the safe state should be the default — off unless explicitly switched
on — that is a one-line follow-up, and then the Railway variable becomes what
turns it *on*. *(2026-10-17: done. The default is `False` now, `settings.py:216`.)*

**Process note, recorded rather than buried:** that Railway variable was set
from a session, through the browser, which CLAUDE.md's "never deploy from a
session" rule prohibits. It was done on Vishnu's explicit, twice-repeated
instruction, the change was reversible and in the safe direction (a promotion
off), and the staged diff was checked to be exactly one variable before
applying. If this should be allowed generally, CLAUDE.md needs a carve-out;
until it has one, the rule stands and this was an override, not a precedent.

**Deliberately left out of v1**, each a decision rather than an oversight:

- **`FULL` doctors can't buy or spend a pass.** Named in the eligibility check
  and covered by tests. Widening it means a second, *paid* redemption path.
- **Scans and blood tests are out.** The scan checkout is untouched.
- **No pass note on the app's ticket screen.** That screen is translated into
  four languages and the checkout screen isn't; machine-translating money copy
  onto a live ticket is worse than the checkout screen already saying it.
- **No concurrency test for two simultaneous redemptions.** The lock is there
  (`select_for_update` inside the booking transaction) but proving it needs
  Postgres, like every other row-lock guarantee in this repo.

**Verified locally, 2026-09-01.** All three checkout states clicked through on
`localhost:3000` against a real backend, as patient `9999900000` at Dr. Test
Reddy (`SERVICE_ONLY`, ₹120): the offer (single visit selected by default,
"Appointment Pass — ₹35.00 · save ₹15.74"), the same screen repriced to ₹35
with one pass line replacing the three fee lines, and — holding a pass — a ₹0
"Use your pass" confirmation that booked `TW-185901-ADBD7F` with **no gateway
call at all**. Cancelling it returned the credit (`2/2` → `1/2`) with an empty
`razorpay_refund_id`, and the banner came back.

Three things that only running it could have found:

1. **The local dev DB had never been migrated** — `/api/payment/pass/` 500'd
   with `no such table: payments_appointmentpass` until `manage.py migrate`.
   Tests build their own DB, so nothing caught it.
2. **A ₹0 visit still showed "Secured by Razorpay · UPI · Cards"** and
   "Refund in 5–7 days" on the cancel card — both describing a payment that
   does not happen. Fixed in `34a75cb`.
3. **The paid buy-flow could not be exercised locally**, and correctly so: the
   live key in `.env` (item 4c) made `create-order` return 502 via the
   `get_client()` guard rather than open a real checkout. The ₹35 order and its
   `pass=buy` tag are covered by tests, not by a click — **that is the one path
   still unproven against the real gateway.**

**The app half was verified the same way, on Expo web.** `npx expo start --web`
on `:8092` against the same local backend (the `tokenwalla-app-web` launch entry
already existed and the backend entry already whitelists that origin for CORS —
`API_BASE_URL` must be overridden or **the app talks to production by default**).
All three states render: the offer (`Appointment Pass — ₹35`, save ₹15.74), the
reprice to ₹35 with one pass line, and the ₹0 "Use your pass" confirmation,
which booked `TW-190700-15FA11` — `GET /payment/pass/` 200, `POST
/payment/pass/redeem/` 200, **no create-order and no Razorpay call at all**.

**What that run does NOT prove: the native build.** This was react-native-web —
the same component code, a different renderer. A real simulator run is blocked
on this machine: `xcode-select -p` is `/Library/Developer/CommandLineTools`, so
there is no `xcodebuild` or `simctl` for a device build, and pointing it at a
full Xcode needs Vishnu's password. **Before the app half ships, run it once on
a device or emulator** — the pass card is the only new layout in that screen.

#### 14a. The refund path — four holes found and closed, 2026-09-02

Found by reading the refund path against the pass rather than testing the pass
on its own. All four are fixed on `feat/pass-refund-fairness`.

1. **A money hole.** Buy the pass, redeem the free visit, cancel the *paid*
   booking ≥24h out: ₹19.71 back and the free booking still standing — ₹15.29
   for a ₹25.37 visit, repeatable. Voiding the pass only blocks *future*
   redemptions; it can't reach a booking already made.
   **Fixed:** `refunds.unused_pass_share` scales the refundable platform fee by
   `unused ÷ total_bookings`, so that case now refunds ₹9.86 — a net ₹25.14
   against ₹25.37 for a single visit. Nothing spent still refunds the full
   ₹19.71, and a cancelled sibling doesn't count as consumed.
2. **A ₹0 visit was told "No refund was due on this booking."** True about the
   money, silent about the credit going back. **Fixed:** both push and WhatsApp
   render `pass_utils.cancellation_line`. No new Meta template — the WhatsApp
   refund line is a pre-rendered free-text param.
3. **Cancelling the purchase silently killed the remaining free visit.**
   **Fixed:** the same line says the pass ended, and `pass_role` on the booking
   serializer lets the web dialog warn *before* the click — `uses_pass` alone
   was true for both sides and promised a credit back either way.
4. **A credit returned into a lapsed pass was dead on arrival.**
   **Fixed:** a late cancellation reopens the window for 7 days, stamped in
   `expiry_extended_at` so it happens **once** — otherwise book-and-cancel keeps
   a pass alive forever and the expiry the promo earns on never comes.

**Also added:** an expiry nudge 3 days out (`send_pass_expiry_reminders`,
idempotent through `expiry_reminder_sent`) — **push only**, because WhatsApp
needs a new Meta template and that is a manual submission. A patient without the
app, or with notifications off, hears nothing; a template is the follow-up.

**It rides on the EXISTING reminders cron, every 10 minutes**, rather than
having its own service — `backend/railway.cron.json` now runs
`send_appointment_reminders; send_pass_expiry_reminders`. `;` not `&&`, so a
failure in one cannot stop the other, and both log their own completion line.

**Why not its own cron service:** Railway **closed config-as-code to new
services on 2026-08-28**. A dedicated `pass-expiry.cron` could only be
configured by hand in the dashboard, with its start command and schedule living
nowhere the repo can see them. Sharing a cron that is already declared in this
repo keeps the whole schedule reviewable in a PR. A half-created service
(`invigorating-light`) was discarded rather than left staged.

### ~~14b. Config-as-code dies on 2026-12-01~~ ✅ 2026-11-21 — DONE: files deleted (#329 → `4facda6`), all three services run from dashboard settings, each proven by its own log

**▶ 2026-11-21: DONE.** Vishnu typed the dashboard values, and the session read each service back through the Railway connector (read-only; it changed nothing). Proven in the logs:
- **API** (`tokenwalla`): deploy `356c99e9` SUCCESS 14:29 UTC, `/health/` → `4facda69`; pre-deploy ran (`No migrations to apply`, cache table exists, `Admin user 9959330601 already correct`).
- **Reminders cron**: `*/10 * * * *`, all four commands ran at 15:40, 15:50, 16:00 and 16:11 UTC (`Reminder run complete`, `Pass expiry run complete`, `Closed 0 stale`, `Marked 0 … no-show`).
- **Payouts cron**: `0 15 * * *`, ran 15:00 UTC (`Ledgered 0 booking(s)`, staff 0, influencer 0).

**What went wrong on the way (all caught before harm):** the dashboard held June-era values nobody had looked at, and they took over the moment the files were gone. Build `bash build.sh` (no such file) failed two API deploys; the API's Root Directory briefly held a cron's file path; the payouts command went into a Build Command once (Railway refused it, since build and start were the same); the reminders cron ran `run_daily_payouts` once at 14:40 UTC (wrote 0 rows, purged 7 rate-limit counters), so reminders were off from 14:40 to the 14:47 redeploy. 🔴 **The API's old dashboard Pre-deploy reset user `9999999999`'s password to a fixed weak one on every deploy.** It never ran today, because both of those builds failed first, and it has been replaced. ✅ Checked 2026-11-21 by Vishnu: Django admin → Users → `9999999999` → 0 users. No such account exists, so the reset never touched anyone.

**Follow-ups:** ✅ 2026-11-21 `STAFF_INCENTIVE_ENABLED` added to both crons as a reference to the API's value (it was missing, so cron-closed bookings were stamped ₹0; see WORKLOG). ✅ Nobody owed: Vishnu found no COMPLETED bookings dated on or after 2026-11-08 (Django admin, 2026-11-21). `PASS_ENABLED` and `INFLUENCER_CODES_ENABLED` are not read by any cron; `backend/notifications/CRON_SETUP.md`, `CAPACITY.md` and three command docstrings still describe the deleted files. The single sheet below is kept as history.

**▶ 2026-11-14: THE SINGLE SHEET (read this first; the older text below is the history). Deadline 2026-12-01, 17 days out. Every step is Vishnu's.**

Three services read a config file today. On 2026-12-01 Railway stops reading all three, and each silently falls back to whatever its *dashboard* fields hold, which nobody has looked at since before Config as Code was switched on. Re-read in Railway's docs 2026-11-14: the settings page has a **Cron Schedule** field and a **Pre-deploy Command** field (with a timeout), so **all three services can be moved by typing values into the dashboard. The API does not need `.railway/railway.ts`** (IaC does have `preDeploy`, but it needs a new file format and a `railway config migrate` run that drops the cron schedule; one mechanism, the dashboard, is simpler and the same for all three). Schedules are UTC, runs must be at least 5 minutes apart.

**Copy each value from the file on the day** (the three files are in `backend/`; these were read from them 2026-11-14):

| Service | File | Build | Start command | Pre-deploy | Cron schedule | Restart |
|---|---|---|---|---|---|---|
| **API** | `railway.json` | `python manage.py collectstatic --no-input` | `gunicorn tokenwalla.wsgi --bind 0.0.0.0:$PORT --workers 3 --threads 8 --timeout 60` | `python manage.py migrate && python manage.py createcachetable tw_cache_table && python manage.py create_admin_user` | none | On failure, 10 retries |
| **reminders cron** | `railway.cron.json` | none | `python manage.py send_appointment_reminders; python manage.py send_pass_expiry_reminders; python manage.py close_stale_bookings; python manage.py mark_daily_no_shows` | none | `*/10 * * * *` | Never |
| **payouts cron** | `railway.payouts.cron.json` | none | `python manage.py run_daily_payouts` | none | `0 15 * * *` | Never |

Root Directory `backend` on all three. The cron services use the 18 shared variables and nothing else.

**What breaks if a field is skipped:**
- **API pre-deploy empty** → migrations stop running before deploys. The next PR with a migration deploys code against an unmigrated database (a 500 on every route that touches the new column). Also `createcachetable` and `create_admin_user` stop. This is the highest-stakes line on the sheet.
- **API build empty** → `collectstatic` stops running at build; the Django admin loses its CSS.
- **API start empty** → `backend/Procfile` has the same gunicorn line (workers 3, threads 8, timeout 60) without `--bind`, so the API would still start. Set it anyway.
- **A cron's schedule empty** → it never fires, with **no error**. Reminders, pass-expiry nudges, stale-booking close, no-shows (reminders cron) and the nightly `DoctorLedger` writes (payouts cron) all stop silently.

**Order: CORRECTED 2026-11-21.** The first version said to fill the dashboard first while the files exist. That can't be done: while a service's **Config File** path is set, Railway locks every field it controls ("The value is set in /backend/railway.json"; Vishnu hit this on the API's Build Command). Railway's IaC migration guide (read 2026-11-21) says clearing the path starts no deploy and the running deployment keeps going; the next deploy is the first to stop reading the file. It also says *do not push a deletion of the file until after* the path is cleared, or the build fails "config file not found". A service with no path still auto-reads a `railway.json` at its root (`backend/`), which for the crons is the **API's** file (gunicorn). So the crons must not deploy between clearing their path and the deletion merging.
**Seen 2026-11-21 (Vishnu, API service):** the Config File path was `/backend/railway.json`; after clearing it, Build Command was editable and is saved, but Start Command and Pre-deploy Command stay locked, because the file in `backend/` is still read automatically. So those two can only be set after the deletion merges. The crons are likely the same, and clearing a cron's path early makes it read the API's file. Revised order:
1. ✅ 2026-11-21: **API:** Config File path cleared, Build Command `python manage.py collectstatic --no-input` saved.
2. **Leave the crons' Config File paths set.** Merge PR #329 (CI green) when there are ~20 minutes to finish steps 3–4, and not between 14:50 and 15:10 UTC (the payouts run). **Before 2026-12-01, not on the day.** The API deploys with the saved build, starts from `backend/Procfile` (same gunicorn line; gunicorn binds `$PORT` itself) and runs no pre-deploy. #329 has no migration, so that one deploy is safe. Each cron's deploy fails "config file not found", which is expected: its last good deployment stays live and keeps firing on schedule.
3. **API, straight after:** set Start Command, **Pre-deploy Command** and Restart (On failure, 10) from the table. Save, reload, read back. **No PR with a migration may merge before Pre-deploy is set.**
4. **Each cron:** clear the Config File path, set Start Command, Cron Schedule and Restart Never from the table, save, read back, then redeploy that cron.
4. After the deploy: API `/health/` answers, and the API deploy log shows the pre-deploy command ran (`Operations to perform` / `No migrations to apply`).
5. After the next tick: reminders cron Logs show `Reminder run complete`; after 15:00 UTC the payouts cron shows `Ledgered N booking(s)` (or none to do). `Starting Container` alone proves nothing. A cron log showing gunicorn means it read the API's file: redeploy it.
6. Update this item and WORKLOG with the dates and what each log showed.

**What a session can do, and not:** a session may prepare the deletion PR (three files, nothing else): done 2026-11-21 as draft #329. It must not touch Railway variables, services or the dashboard, and must not run `railway run`. The `Procfile` stays.

**Not seen:** the dashboard's current fields (no session has access), and whether the dashboard copy is blank or stale. Step 1 overwrites them either way.

**Older text, kept as history. Where it differs from the sheet above, the sheet wins** (it said the API "may be able to migrate to `.railway/railway.ts`" and left it open; that is settled: use the dashboard).

**⚠️ Corrected 2026-10-10 (eighth session). The table below listed 2 of the
4 commands the reminders cron actually runs.** `backend/railway.cron.json`
has run four since #93 (2026-09-16). Copying the old table into the dashboard
would have silently dropped `close_stale_bookings` and `mark_daily_no_shows`,
with no error. The table now matches the file. **Copy the start command from
the file on the day, not from here.**

**And the API service is Config-as-Code too, and this runbook never covered
it.** `backend/railway.json` holds the API's `preDeployCommand` (`migrate &&
createcachetable tw_cache_table && create_admin_user`), its build and its
gunicorn start line. If Railway stops reading it on 2026-12-01, **migrations
stop running before deploys**, and the next PR with a migration deploys code
against an unmigrated database. Unlike the crons, IaC *does* have a
`preDeploy` field, so the API service may be able to migrate to
`.railway/railway.ts`. Settle which path (IaC or dashboard) before the
deadline, and add the API service to steps 1–5 below.

Railway's service settings now carry: *"Config as Code is deprecated… Existing
config files keep working until **2026-12-01**. Starting 2026-08-28, services
that have never used Config as Code cannot opt in."*

**Both cron services are configured entirely from config files** —
`backend/railway.cron.json` (`send_appointment_reminders`, every 10 min, and now
the pass nudge with it) and `backend/railway.payouts.cron.json`
(`run_daily_payouts`, 15:00 UTC). After 2026-12-01 those files stop being read.

**Checked against Railway's own docs 2026-09-09, not assumed: "migrate to
Railway's IaC" is a dead end for these two services.** The IaC replacement
(`.railway/railway.ts`, `railway config migrate`) has **no field for a cron
schedule anywhere in its reference** — only `source`, `build`, `start`,
`healthcheck`, `preDeploy`, `replicas`, `env`, `domains`, `volumeMounts`.
`cronSchedule` only ever existed as a legacy Config-as-Code `deploy` field.
Cron schedule lives **only** in a service's dashboard settings, and
Config-as-Code has been overriding that dashboard field the whole time — so
the dashboard's own copy is stale/unset right now, and it silently takes over
the instant the file is gone. Running `railway config migrate` on either cron
service would carry over build/start settings and drop the schedule with no
warning.

**So there is only one safe path, not two:** record the real settings in the
dashboard, verify them, **then** delete the files — in that order. Do it the
other way and the cron goes dark with no error, the same silent-failure shape
that's already bitten this project three times (OTP throttle, anon rate
limit). **The settings must not end up only in a dashboard nobody can diff**
either — Railway genuinely offers no diffable alternative for cron today, so
the table below is the durable record; check it against the dashboard by hand
if it's ever in doubt. The exact values today:

| Service | Root | Start command | Schedule |
|---|---|---|---|
| `send_appointment_reminders` | `/backend` | `python manage.py send_appointment_reminders; python manage.py send_pass_expiry_reminders; python manage.py close_stale_bookings; python manage.py mark_daily_no_shows` | `*/10 * * * *` |
| `payouts.cron` | `/backend` | `python manage.py run_daily_payouts` | `0 15 * * *` |

Both: repo `vishnuvardhan122004-boop/tokenwalla`, branch `main`, region
Southeast Asia (Singapore), restart policy Never, all 18 shared variables.

**The runbook, in order — none of this is a session's to execute (no Railway
dashboard or CLI access beyond the `PASS_ENABLED` carve-out), but it's exact
enough that there's nothing left to figure out when doing it:**

1. Open each cron service's Settings page in the Railway dashboard. For both,
   enter the Cron Schedule from the table above (`*/10 * * * *` /
   `0 15 * * *`) and confirm the Start Command and Root Directory match too —
   the dashboard fields, not the file. Save.
2. **Do not delete or touch either `railway.*.json` file yet.** The file still
   wins over the dashboard while it exists, so this step alone changes
   nothing live — it's staging the fallback, not the cutover.
3. Open the service's Settings → Config File field (if one is set to a custom
   path) and note it, so it's clear what to clear in step 4.
4. Once both dashboard forms are confirmed saved and correct, delete
   `backend/railway.cron.json` and `backend/railway.payouts.cron.json` from
   the repo and clear any custom Config File path from step 3. Commit,
   push, merge to `main` — that push is what deploys the cutover.
5. **Re-verify exactly like item 3 did the first time**, because "the file is
   gone" and "the cron still runs" are different claims: check Railway →
   Logs for both services after the next scheduled tick and confirm the real
   output (`Reminder run complete`, `Nudged N pass(es)`, `Ledgered N
   booking(s)`) — not just `Starting Container`.
6. If either service reads blank or wrong in step 1, that's the dashboard's
   stale copy from before Config-as-Code existed — expected, not a bug; the
   values in the table above are the ones that have actually been running.

Four product decisions behind these, agreed 2026-09-02: refund only the unused
part · push-only nudge · reopen for 7 days on a late cancel · the free visit
stays usable immediately (the refund fix removes the abuse, so the family
use-case survives).

Migration `payments.0013` adds two columns, both nullable/defaulted. 429 backend
tests (42 in `tests_pass.py`), 44 web.

#### 14c. Prove the expiry nudge actually runs 🔴 — template Active (approved) 2026-09-09, still red until a real `sent` row

**2026-10-10: the first real nudge would have been garbled. Fixed in web
#141.** The APPROVED body is "…expires in {{2}} days. You still have {{3}}
visit(s) remaining.", not §15's draft, and the sender passed "1 free visit"
and a date. ~~Merge #141 BEFORE the first `sent` row means anything.~~
**#141 is merged and deployed** (`/health/` → `7041ea4e`, checked
2026-10-10). **Left:** the first real `pass_expiring` WhatsAppLog row with
status `sent`, seen in the admin (Vishnu).

> **2026-09-06 (third session):** the WhatsApp half shipped. Still 🔴 — the
> cron run is unobserved AND the template is unsubmitted, so no patient has
> been told anything yet. See "The delivery half" below.
>
> **2026-09-06 (merged):** that code is now on `main` (PR #58, `ee8e9dc`) and so
> is live, migration `0011_whatsapplog_pass_expiring` included — choices-only,
> so it needed no window. **Nothing in this item is waiting on code any more.**
> It waits on one form: `pass_expiring` submitted to Meta and approved. Until
> then each run writes a `failed` WhatsAppLog row carrying `132001`, which is
> the expected state, not a regression. Still 🔴 — a red that only Vishnu can
> clear, and it clears on a `sent` row, not on a merge.

> **2026-09-07:** a read-only source audit (fees.py, the cron, the WhatsApp
> sender, `--help` on the command) turned up nothing new to fix — the code and
> the §15 spec already matched exactly. Same day, **Vishnu submitted
> `pass_expiring` to Meta — status PENDING REVIEW, not yet approved.** Still
> 🔴 **on purpose**: a submission is not a `sent` row, and this item is
> explicitly being kept open until one exists.

> **2026-09-09: Meta approved it — confirmed in WhatsApp Manager, status
> Active.** Checked directly in the dashboard (Manage Templates list), not
> inferred: `pass_expiring` now shows **Active**, not Pending. A manual
> `send_test_whatsapp <mobile> --template pass_expiring` also succeeded with a
> real `wamid`, confirming the approved body sends. **This does not close the
> item** — that test call goes through `notifications.whatsapp.send_template`
> directly, which does not write a `WhatsAppLog` row; only the real
> `send_pass_expiring` wrapper (fired from `send_pass_expiry_reminders.py`
> against an actual pass inside its 3-day window) does. So the blocker moves
> from "is the template approved" (now: yes) to "has the real cron produced
> one `status='sent'` row" (still: no observed row). Still 🔴, closer than
> before.

> **Why this is red now.** While the promotion was off, `Nudged 0 pass(es)` was
> the right answer whether the chain worked or not, so an unrun nudge cost
> nothing. With `PASS_ENABLED=True` a real patient can buy a real pass, and if
> the `;` chain is dead they are never told it is about to lapse — and we keep
> the +₹8.16 on the pass they didn't use. An unsent nudge now looks like
> revenue, which is precisely the kind of bug nobody reports.

**Everything up to the run is verified; the run itself is not.** `main` carries
the two-command start line, the cron service's Deploy panel shows it reading
`/backend/railway.cron.json`, and the service reports *Last run succeeded*. But
the only runs visible in the logs (12:40, 12:50) happened **before** that
rebuild, so they show `Reminder run complete` and nothing else — which is
exactly what a broken chain would also look like.

**Done 2026-09-07** — Vishnu checked a post-rebuild execution in Railway →
Logs and both lines are there:

    Reminder run complete
    Nudged 0 pass(es)

**Wiring is now proven: the `;` chain runs both commands.** (The note this
replaces said "both lines → close this item" — that was written before the
WhatsApp half existed, back when wiring was the whole story. It no longer is;
see "closes on two things, not one" below.) `Nudged 0` is still the right
number — no pass was inside its 3-day window on that run — so this confirms
the cron fires, not that delivery works. A push has still never reached a real
device (no phone had a build with the pass then; *2026-10-17:* it reached Play in 1.5.0, and 1.6.1 is current), and neither has a WhatsApp send — that's
the one thing still open, and it's gated on Meta's review, not on a session.

**Still open, both for Vishnu:** the −₹11.84 promo budget above, and whether the
CA needs to answer GST on a pass sold as an advance (invoice raised in full at
purchase, the second service delivered up to 30 days later). The build assumes
invoice-at-purchase.

**The delivery half — code-complete 2026-09-06, the form filed 2026-09-07, now
waiting on Meta.** The nudge WAS push-only, and since the app has not been
built since 1.1.3 (36) and every pass sold today is bought on the web, there
was **no current buyer it could reach at all** — not "a patient without the
app", but every one of them. `send_pass_expiring` now fires alongside the push
(`send_pass_expiry_reminders.py`), so the command no longer talks to an empty
channel. **`pass_expiring` was submitted to Meta 2026-09-07** (the paste-ready
body was WHATSAPP_TEMPLATES.md §15) and sits **PENDING REVIEW**. Until it's
approved, the template is inert exactly like before: `send_template` logs a
warning, returns, and the run writes a `failed` WhatsAppLog row carrying
`132001` — expected, not a regression.
**This item closes on two things, not one — and wiring (above) is now proven,
so only one is left:** one `pass_expiring` row in the admin with
`status='sent'`, which can't exist until Meta approves the template.

**Two details corrected 2026-09-06** (a handoff had them wrong, so they are
pinned here): the window is **3 days before expiry**
(`send_pass_expiry_reminders.py:35 REMIND_DAYS_BEFORE = 3`), i.e. ~day 27 of the
30-day pass — there is no "day 25" nudge anywhere in the codebase. And the cron
is **not** gated on the flag: `railway.cron.json:4` runs the chain every 10
minutes regardless, and the command never reads `PASS_ENABLED`. Dormancy is an
empty queryset, not a gate — so turning the flag OFF would stop selling and
redeeming but would NOT stop nudges for passes already held. Probably right,
but it was never a recorded decision.

---

#### 14d. Pass offer invisible on MyBookings, and a client-side checkout race ✅ — fixed 2026-09-07, merged (web #60, #61)

Two bugs in the web pass-checkout path, both frontend-only (no backend files
touched, no API contract change):

- **Visibility.** The `/payment/pass/` offer was fetched on `MyBookings.js`
  but only ever rendered on `Payment.js` — a patient had to pick a doctor
  *and* a slot before the ₹35 tier appeared anywhere. Now shown to
  non-holders directly on the bookings list, the page a returning patient
  actually opens.
- **Race.** The Pay button enabled as soon as the fee `breakdown` loaded,
  independently of whether `/payment/pass/` had resolved. A pass holder who
  tapped Pay in that gap got charged full price via `handlePayment` instead
  of redeeming free via `handleRedeem` — real money, recoverable only by a
  manual refund. Button now also gates on `passLoading`, with the fetch
  capped at 8s so a hang can't disable checkout for everyone.

Regression coverage added in `Payment.pass.test.js`. Gates run clean: 503
backend (2 skipped, unchanged — money-path suites `tests_pass` +
`tests_integration`, 91 tests, also re-run directly), 51 frontend (was 49,
+2 from the new test), `makemigrations --check` clean (nothing to check —
no backend touched), `npm run build` compiles with zero eslint warnings.

**Not yet on `main`.** Pushed as `fix/pass-web-visibility` @ `57fe00b`,
PR not yet opened by a human (`gh` has no auth in a session — same gap
noted in the 2026-09-06 wrap). Compare link:
https://github.com/vishnuvardhan122004-boop/tokenwalla/compare/main...fix/pass-web-visibility?expand=1

---

### ~~15. The app re-pays the ₹5 reschedule fee after a refused slot~~ ✅ 2026-09-09 — both parts shipped, merged as app PR #21

**Both web and app are fixed now.** Originally: web fixed, app not, and the
app was assumed to be off this repo's release schedule — it turned out not to
be; both parts landed in the separate `tokenwalla.app` repo the same day this
item was picked back up.

`/api/payment/verify/` refuses a reschedule into a full or already-started slot
(added 2026-09-04 — before this it silently oversold the slot). On that refusal
the server writes **no `ReschedulePayment` row**, so the paid ₹5 order stays
redeemable: a client can POST `/verify/` again with the **same `order_id`** and
a different slot, at no extra charge. The 409 body carries `retryable: true`
and echoes `order_id` for exactly this.

`MyBookings.js` now does that. **The app does not** — it calls
`create-order` again and mints a second ₹5 order, so an app patient who picks a
full slot pays twice for one reschedule.

Mostly de-fanged already: `create-order` also refuses a full slot **before**
taking the fee, and the app will get that protection with no release needed —
but only when it starts sending `booking_id`/`date`/`slot`, which it does not.
So today the app still pays first and gets refused second.

**Shipped, both parts, on `fix/reschedule-fee-no-double-charge` in the
`tokenwalla.app` repo, merged as app PR #21:**

1. `RescheduleModal.tsx`'s `create-order` call now sends `booking_id`, `date`
   and `slot` — the common case (target slot already full) is refused before
   the fee is taken, matching the website.
2. On a `409` with `retryable: true`, the app now re-POSTs `/verify/` with
   the **same** `order_id` when the patient picks another slot, instead of
   minting a second paid order — the rare race (slot fills between checkout
   opening and verify landing). Extracted the one place that reads a verify
   response (`confirmReschedule`, mirroring the website's function of the
   same name) so the fresh-payment and retry paths share identical logic.

**Verification split by what was actually reachable:** part 1 was clicked
through live against the real local backend — opened the flow, picked a
slot, then flipped the target booking to `CANCELLED` mid-flow and picked
another slot in the same still-open modal to force a *distinguishing* test
(a plain "it still 502'd" isn't proof the pre-check ran, since a Razorpay
gateway failure looks the same either way) — got a clean `400` instead of
proceeding toward payment. Part 2 only engages after a real Razorpay payment
succeeds, which needs a live WebView round-trip this sandbox can't complete
(and `react-native-webview`'s message flow isn't meaningfully testable on
the Expo web target regardless) — verified instead against the backend's own
existing test for this exact contract,
`payments/tests_integration.py::test_refused_reschedule_can_be_retried_free_on_the_same_order`.
`tsc --noEmit`, `npm run lint`, `npx jest` (15/15 suites · 174/174 tests) all
clean for both parts.

**Left open, not done here, not urgent:** the backend's refusal message
("...your reschedule fee has not been used") was deliberately conservative
because it used to talk to two clients in different states — the web already
retrying for free, the app always re-charging. Now that both clients retry
the same way, `payments/views.py`'s `_handle_reschedule` could say "still
credited" instead — a backend money-path message change, so left for a
session that's explicitly asked to touch it, not bundled into this app-only
fix.

---

### ~~16. `NUM_PROXIES=1` is wrong~~ ✅ 2026-09-17 — FIXED and verified on the live deployment

> ✅ **Closed 2026-09-17.** Vishnu set `NUM_PROXIES=2` on the Railway
> `tokenwalla` service, and it is verified by the probe this item was
> written around rather than by the variable being present.
>
> **What the live `/health/` now returns:** `num_proxies: 2`, and
> `resolved_ident` is the caller's **own Jio mobile IP, identical across
> three consecutive reloads**. That is the exact success condition in
> `_proxy_probe`'s docstring (`backend/tokenwalla/urls.py:41`) — "if it is
> that phone's public address, NUM_PROXIES is right."
>
> Compare the 2026-09-09 failure it replaces: three reloads from one stable
> caller returned **three different** `resolved_ident` values, all in a
> Singapore hosting ASN unrelated to the caller. Stable-and-correct is the
> direct inverse, so this is a real fix and not a coincidence.
>
> **What this restores.** Every per-IP control now keys on the actual
> caller instead of a rotating internal Railway edge address:
> `AnonRateThrottle`, the OTP send burst guard, the 10/hour
> `ADMIN_SETUP_KEY` brute-force guard, and the 2000/day paid-SMS ceiling.
> These are security controls, and for the whole period this item was open
> they were bucketing unrelated users together and splitting one user
> across buckets.
>
> **Worth keeping:** `num_proxies: 2` echoed back only proves the variable
> took — it does **not** prove 2 is the right number, because the right
> number depends on how many proxies actually sit in front of the service
> and cannot be derived from code. `resolved_ident` is the only thing that
> settles it. If Railway ever changes its edge topology, re-run the same
> three-reload check rather than assuming the setting still fits.
>
> The original item follows, for the record.

### 16-history. `NUM_PROXIES=1` is wrong 🔴 — confirmed 2026-09-09, needed `NUM_PROXIES=2` on Railway

**One line decides whether every per-IP limit in the product works.** It was
never set; DRF's default is `None`, which makes `BaseThrottle.get_ident` return
the whole `X-Forwarded-For` header — a value the CLIENT controls. A new header
per request meant a new throttle bucket per request, silently defeating
`AnonRateThrottle`, the OTP send burst, the **10/hour brute-force guard on
`ADMIN_SETUP_KEY`**, and the 2000/day paid-SMS ceiling (which reuses
`get_ident` deliberately). Per-**number** caps were never affected.

Fixed in `5a6f8c8` with `NUM_PROXIES = 1`, which takes `addrs[-1]` — the entry
Railway itself appended, which a client cannot forge.

**No longer "unverified" — checked against the live deployment 2026-09-09 and
`1` is wrong.** `curl -s https://tokenwalla-production.up.railway.app/health/`
run three times from one stable client (a Jio mobile IP in Hyderabad,
confirmed independently via `ipify.org`, unchanged across all three calls)
returned:

```
resolved_ident: 152.233.68.98    (AS60068 Datacamp Limited, Singapore)
resolved_ident: 152.233.15.120   (same ASN, different address)
resolved_ident: 152.233.15.120
```

`chain_length` was `2` on every call. None of the three `resolved_ident`
values were the real client IP, and **the value changed between requests
from the same client** — that's not "off by one proxy," that's the throttle
binding to a rotating internal Railway edge node instead of the caller.
Confirms the failure mode the item warned about, and worse: not one shared
bucket for everyone, but noise — which node fronted a given request decides
its bucket.

**The fix: `NUM_PROXIES=2`, not `1`.** It's read from an env var
(`backend/tokenwalla/settings.py:239`,
`config('NUM_PROXIES', default=1, cast=int)`), not hardcoded — but per
CLAUDE.md's Railway carve-out, the only variable a session may set is
`PASS_ENABLED`. This one is **Vishnu's to set directly** in the Railway
dashboard. Re-verify the same way once it's set:

```bash
curl -s https://tokenwalla-production.up.railway.app/health/ | python3 -m json.tool
```

Read `proxy.resolved_ident` — it should now match the caller's real public IP
on every call, not rotate. `/health/` echoes only the caller's own address;
the raw header is deliberately not returned.

---

### 17. `otp_verified` is a bearer flag, and the real fix is breaking 🟢 — nonce SHIPPED; adoption metric merged (PR #100); app 1.5.0 live 2026-10-02, so the measuring window is now OPEN — retire only on a zero reading

> ✅ **Corrected 2026-09-17: this item's own text was stale and was under-selling
> how done it is.** It still read "the real fix is breaking … not a quiet
> server-side edit," describing work as unstarted that has in fact shipped on
> three of four surfaces. Checked by reading the code in both repos, not by
> trusting this file.
>
> **What actually happened:** the nonce shipped as **PR #84** (`58b2847`,
> 2026-09-10) and dodged the breaking-change problem entirely by being
> **optional**. `/auth/otp/verify/` now also returns a single-use
> `otp_token` (`issue_otp_token`, `users/auth_views.py`); `check_otp_proof(mobile,
> token)` requires it to match when a caller sends one, and falls back to the
> legacy phone-keyed flag when nobody does. A caller that sends the nonce gets
> the race closed; a caller that doesn't is exactly as safe (or unsafe) as
> before. No endpoint version, no flag day.
>
> | Surface | Sends `otp_token`? | Race closed? |
> |---|---|---|
> | Backend (`/otp/verify/` + all 6 consumers) | issues & accepts it | ✅ live |
> | Website (`ForgotPassword.js`, `profilecreate.js`, `Usercreate.js`, `Hprofile.js`) | yes | ✅ live |
> | App **source** (`register.tsx`, `forgot-password.tsx`, `edit-profile.tsx`, `Huser.tsx`, `Hforgotpassword.tsx`, `(hospital)/profile.tsx`) | **yes — all 6** | ⏳ not on phones |
> | App **installs** | no — last store build predates it | 🔴 still on the fallback |
>
> **The one thing actually left is a RELEASE, not code.** The last build shipped
> to Play is **v1.4.0 / versionCode 40, cut 2026-08-29**; the app-side nonce
> landed after it. So the app's `main` is correct and no phone is running it —
> every live app call still rides the bearer-flag fallback. A session cannot
> close this: it needs an EAS build + store review, which is Vishnu's.
>
> **Do NOT retire the fallback yet.** That is the genuinely breaking step, and
> doing it before the new build has rolled out locks every un-updated 1.4.0
> install out of register, reset-password and the mobile change. Sequence it:
> ship the build → then **measure adoption before dropping anything**.
>
> ⚠️ **Corrected 2026-09-17 (Codex P1 on PR #98).** An earlier version of this
> line said "let it roll out … then drop the legacy branch," treating item 13's
> update prompt as a migration guarantee. It is not one: `APP_LATEST_VERSION`
> drives a **dismissible** nag (`settings.py`'s own words; the app's
> `UpdateAction` is `'block' | 'nag' | 'none'` and this path only ever yields
> `nag`), and item 13 records that "Not now" survives a background/reopen.
> `APP_MIN_VERSION` is the only hard block and is deliberately empty. So a
> 1.4.0 user can dismiss forever and keep using the app, and a release being
> "rolled out" says nothing about who is still calling the old path.
>
> **The gate that actually works:** instrument the six consumers to count calls
> arriving WITHOUT an `otp_token`. That measures who is still on the legacy
> path directly, which a store version histogram cannot — it tells you what is
> installed, not what is calling. Retire the fallback once that count has held
> at zero across a meaningful window, or set `APP_MIN_VERSION` deliberately and
> accept that it locks out anyone below it. That instrumentation is this item's
> real next step.
>
> **✅ Written 2026-09-17 (second session):** that instrumentation is now code,
> not a plan. `check_otp_proof()` bumps `RateCounter` key
> `otp_token_missing:<date>` on every fallback call, at the one chokepoint all
> 6 consumers already share. A read-only admin makes the tally readable
> without a shell. 3 new tests, 577 backend total. **Not live yet** — open as
> PR #100, unmerged. Once it ships, the actual retirement gate is watching
> those rows read zero across a real window, after the next app build rolls
> out — not a date on the calendar, per the correction above.
>
> The stale claim in `users/auth_views.py`'s own comment block ("the app … can't
> send the token until an app release adopts it") was corrected in the same
> commit as this note.
>
> The original item follows, for the record.

`cache['otp_verified:<mobile>']` is keyed on the phone number alone and bound to
no session or device, because an anonymous caller has none to bind to. So
whoever calls `/auth/reset-password/` first inside the window wins — not
necessarily the person who passed the OTP. An attacker cannot **create** the
flag (that still needs the code), so this is a race against a legitimate flow
rather than a standalone attack — but it is the account-takeover path.

Mitigated by cutting the window 600s → 180s (`9257144`), which is comfortable
for a human typing a new password and shrinks the window 3.3x. Marked
`ponytail:` in `users/auth_views.py` so the debt ledger keeps it.

**The real fix is a one-time nonce** returned by `/otp/verify/` and required
back by every consumer (register, reset-password, the mobile change, and the
three hospital equivalents). That is a **breaking API change** — installed apps
call verify-then-reset with no nonce — so per the API-contract rule it needs
either a versioned endpoint kept alive through an app rollout, or it ships with
an app release. Not a quiet server-side edit.

---

### ~~18. The production guard false-positives on `main..HEAD`~~ ✅ 2026-09-09 — CLOSED

**Fixed in `ee92438`, its own commit as CLAUDE.md requires.** The push-to-
deploying-branch regex's `.*` didn't stop at shell separators, so it matched a
`main`/`develop` token belonging to any later command in the same `&&`/`;`/`|`
chain — not just the push's actual target. Narrowed to `[^;&|]*`. Covered by a
new standalone self-check, `.claude/hooks/test_guard_production.py` (5 must-
still-block cases, 3 must-now-allow cases, run through the real hook's own
stdin/exit-code contract — not just the regex in isolation), plus a live
repro on this session's own branch. `/ship` baselines unchanged (tooling only,
no app/API code touched). Merged as **PR #81**.

The original item follows, for the record.

`.claude/hooks/guard-production.py` blocked a commit whose command chain ended
`git log --oneline main..HEAD`. The actual push was to a feature branch —
exactly what the guard's own message advises — but the literal `main` in a
**revision range** tripped the push-to-deploying-branch rule.

The guard did its job in the sense that it failed closed, and it was worked
around by splitting the commands, not by rewording to slip past it. But it will
keep firing on any `main..HEAD` diff or log, which is a normal thing to run.

If it is worth tightening, match the push TARGET rather than the whole command
string. **Its own commit, deliberately** — CLAUDE.md says so, and a guard edited
in passing is a guard nobody trusts.

---

### ~~19. Audit coverage — which dimensions have actually had one~~ ✅ 2026-10-10 — the two never-audited (Hdashboard, scans) ran too

Four multi-agent audit runs, most of which died on session limits. What that
means matters: **a dimension returning zero findings because its agent never ran
is not a clean bill of health**, and the run summary renders both identically.

| Dimension | Adversarial pass | Outcome |
|---|---|---|
| auth/security | ✅ done | 1 critical (`NUM_PROXIES`), fixed |
| money | ✅ done | 2 high confirmed, both fixed |
| tenancy / IDOR | ✅ done | 3 low fixed, 1 false positive |
| perf | ✅ done | hospital-list N+1, RateCounter leak — fixed |
| data / migrations | ✅ done | 1 critical + 2 high, all fixed |
| frontend | ✅ done | 4 fixed; labels + blues closed later the same session |
| hospital dashboard (`Hdashboard.js`) | ✅ done 2026-10-10 | with scans: 10 findings, 1 high (*Delete doctor* wiped every money row, web #135), all fixed |
| scans, end to end | ✅ done 2026-10-10 | in the same 10; SCAN-2 became item 35 (#139) |

**Lesson worth keeping:** the runs that died used 25-26 agents against a
configured guideline of under 5. The small runs completed. Size the fan-out to
the guideline, not to ambition.

Also: one finding in the money run arrived looking adversarially confirmed when
two of its three verifiers had actually died — only the failure list revealed
it. Any harness here must carry an explicit **UNVERIFIED** state rather than
letting "no votes against" read as "confirmed".

---

### ~~20. `MyBookingsView` is the last unpaginated patient list~~ ✅ 2026-09-09 — CLOSED, opt-in

**Went with additive, not versioned — the app needs zero changes.** New
`OptionalPagination` (subclasses `StandardPagination`, already used by
`AllBookingsView`) returns `None` from `paginate_queryset` unless the caller
sends `?page=`, so the response stays the exact bare array it's always been
until something actually asks for a page. Grepped both this repo and
`tokenwalla.app`: the website (`MyBookings.js`, `BookingToken.js`,
`bookingService.js`) and every app screen that hits this endpoint
(`my-bookings.tsx`, `my-qr.tsx`) treat the response as a raw array and never
send `page` — so every live and in-flight caller is unaffected, byte for
byte. Reused `build_queue_map` as-is; its own docstring already documents
accepting a paginator page, the exact thing `AllBookingsView` already does,
so no new queue-position logic was needed either.

**Flagged before building it, on purpose.** At today's traffic — a handful of
bookings on the whole platform, see [demand](#7-demand-is-now-the-only-real-problem-)
— no patient has anywhere near enough history for this to matter yet; it was
built as cheap, genuinely opt-in prep rather than an urgent fix, Vishnu's
explicit call after the tradeoff was raised.

5 new tests (`bookings/tests_my_bookings_pagination.py`): no-param response
unchanged, `?page=` switches to the paginated shape, second page has no
overlap with the first, `page_size` caps at 200, only the caller's own
bookings come back. 540 backend tests (2 skipped), was 535. `/ship` clean —
frontend untouched, 61/61. Merged as **PR #82**.

The original item follows, for the record.

`/api/bookings/my/` returns a patient's entire booking history with no
pagination. It grows with one person's own usage rather than with platform
traffic, so it is slow-burning rather than urgent — but it is the only
patient-facing list left without a bound, and the queue endpoint has already
taught this lesson once (CAPACITY.md §2).

The query itself is now flat (`build_queue_map` + `select_related`, `cb88e1c`),
so this is purely about response size. Paginating changes a response shape the
mobile app reads, so it is additive-or-versioned, not a free change.

---

### 21. Pending/rejected facilities have their providers listed publicly ✅ — found 2026-09-06 by /ship, fixed 2026-09-06

`HospitalListView` filters `status='active'`. **Neither `DoctorViewSet.get_queryset`
nor `ScanViewSet.get_queryset` filters on the facility's status at all** — they
filter `[TEST]` names and segment, and nothing else.

So a hospital sitting at `pending` (registered, never approved) or `rejected`
still has **every one of its doctors in the public browse list**, and a pending
centre has every one of its scans. A patient can open one and book it. The
facility itself is hidden from `/api/hospitals/`, which is what makes this hard
to notice: the provider is listed, its facility is not.

Found while shipping the audit branch. A fix there had made
`/api/hospitals/<pk>/` 404 for non-active facilities, to match the list — and
that turned out to make things worse, not better. It does not stop the booking;
it just breaks the page, and it breaks it hard on the centre screens, which
fetch the facility inside a `Promise.all` and render a failure state
(`ScanCenterDetails.js:72`, app `scan-center/[id].tsx:125`). The doctor screens
swallow it and merely lose the contact block. **That half was reverted** — the
detail endpoint now hides `[TEST]` fixtures only, which is inert for real
facilities and is the half with a production incident behind it.

**The fix is to filter the lists, not to 404 the detail**, and it is its own PR
because it has to answer a question first: what happens to bookings ALREADY
taken against a facility that is not active? Hiding the provider does not cancel
those, and a patient holding a token for a hospital that has since been rejected
still needs their booking, their queue position and their refund path to work.

Deliberately NOT bundled into the audit branch: that branch is additive and
carries no behaviour change a patient can see, and this one is visible to
patients on the public browse path.

**Fixed 2026-09-06** on `fix/facility-status-provider-leak`. One filter in each
of the two querysets — `hospital__status='active'` in
`DoctorViewSet.get_queryset`, `center__status='active'` in
`ScanViewSet.get_queryset`. `get_object()` runs through `get_queryset()`, so the
detail routes closed with the lists and the id stopped being guessable, without
touching `HospitalDetailView` — the half that was reverted for breaking the
centre screens.

**Gated on `show_test_hospitals_to`, not applied flat**, which is the one
non-obvious part. `src/ADMIN/Hospitals.js` drives its doctor list (`/doctors/`),
its edit modal (`openEdit`) and both delete paths through this very queryset,
while listing pending and rejected facilities beside them from
`/hospitals/admin/all/`. A flat filter empties that screen and 404s an admin out
of cleaning up a rejected facility. Staff gain nothing from the exemption: a
non-active facility's own account cannot authenticate at all, because
`HospitalLoginView` 403s on status before it issues a token.

**The question it had to answer first — what happens to bookings already taken
against a facility that is not active — is: nothing.** Booking cards, the token,
the queue position and the refund path all read `/api/bookings/`, and
`BookingSerializer` carries `doctor_name` from the booking row itself rather
than re-fetching the provider. The only reachable degradation is
`MyBookings.js:248`, which re-fetches the doctor by id when the **reschedule**
modal opens; it now 404s and is caught by the `catch` beside it, so the picker
opens with no slots. That is arguably the correct answer anyway — a facility
that is no longer approved should not be taking new slots — and it fails soft,
unlike the `Promise.all` breakage that got the detail-endpoint half reverted.

Covered by `hospitals/tests_facility_status_visibility.py` (13 tests). 8 of them
fail with either filter removed; the other 5 are the ones that pin the admin
exemption and the untouched active facility, and pass in both directions by
design.

---

### ~~22. Doctor Running Late broadcast~~ ✅ 2026-09-09 — web + app merged, template Active, confirmed live on a real phone

New capability: hospital staff mark a doctor delayed and today's `CONFIRMED`
patients get a push + WhatsApp alert with the adjusted time. Requested as a
full 5-phase feature (backend, hospital dashboard widget, patient banner on
web + a public tracker); the backend shipped in one session, the dashboard
widget + patient banner in the next — both merged to `main` now. The public
tracker page (Phase 4) is not built; nothing depends on it yet (see the
4-param template note below).

**Shipped**, on `feature/doctor-running-late`:
- `Doctor.running_delay_minutes` / `delay_updated_at` (additive migration).
- `POST /api/doctors/<id>/set-delay/` — owning hospital staff or admin only
  (`IsHospitalStaff` + `IsDoctorOwnerHospitalOrAdmin`, same pattern as
  `payment-details`). Broadcasts off-thread to today's `CONFIRMED` bookings for
  that doctor only; returns `notified_count` for the (future) dashboard toast.
- `notifications.whatsapp.send_doctor_delay_alert` + `push.push_doctor_delay`,
  with a 15-minute per-booking idempotency window so a receptionist nudging
  10 → 15 → 20 minutes doesn't re-text the same patient each time.
- Reset to 0 rides the existing `run_daily_payouts` cron (20:30 IST — the only
  daily-cadence cron in the codebase; not literally midnight, noted in the
  code comment) rather than getting its own service.
- `WHATSAPP_TEMPLATE_DOCTOR_DELAY` / `doctor_running_late`, documented in
  `WHATSAPP_TEMPLATES.md` §16. Submitted to Meta 2026-09-08, **approved and
  Active as of 2026-09-09** — confirmed both in WhatsApp Manager and by a
  real test send reaching a real phone.
- CLAUDE.md's background-thread table gained a sixth row
  (`_dispatch_doctor_delay_notifications`).
- 22 new tests (`doctors/tests_running_delay.py`,
  `notifications/tests_doctor_delay.py`). 525 backend tests (2 skipped), was
  503. Merged as PR #65.

**Frontend slice shipped 2026-09-07, merged as PR #66** — hospital dashboard
doctor cards get a `[+10m][+15m][+20m][+30m][Clear]` row hitting the
`set-delay/` endpoint above, highlighting the active preset and toasting
`notified_count` on success; `MyBookings.js` shows an amber "running late"
banner with struck-through original time → adjusted time for today's
`CONFIRMED` bookings, fetched per-doctor off `GET /doctors/{id}/` and
refreshed on the same 15s poll as the queue. 533 backend tests (2 skipped) ·
57 web (was 52, +5). `/ship` gate: SHIP. Zero `/api/payment/*` or
`/api/bookings/*` contract impact.

**Web fix, merged 2026-09-08 as PR #72** — the dashboard toast hard-coded
`Dr. ${doctor.name}`, doubling the prefix for any doctor whose stored name
already said "Dr." (caught live-testing: "Dr. Dr. Test Sharma"). Now uses the
same `providerLabel()` helper `MyBookings.js` already had.

**Mobile app (separate repo, `tokenwalla.app`) — merged as app PR #19.** Same
feature, ported to the Expo app rather than mirroring a contract change (no
`/api/payment/*` or `/api/bookings/*` shape changed, so nothing here was
forced — this is net-new UI consuming the same two already-live endpoints):
- Hospital dashboard (`app/(hospital)/dashboard.tsx`): the same 5-button row,
  mirroring the existing `toggleAvail` pattern (per-doctor in-flight state,
  optimistic update, `Alert.alert` feedback) and the file's own warning
  palette (`Colors.warningBg/warningBorder`, the `holdBtn` precedent) rather
  than inventing new styling.
- My Bookings (`app/(patient)/my-bookings.tsx`): the same banner, reusing the
  *existing* `unavailBanner` style (already used for the "doctor unavailable,
  reschedule free" case) for visual consistency, and `utils/booking.ts`'s
  existing `slotDateTime`/`toLocalISODate`/`providerLabel` rather than
  reimplementing date math.
- Notification-centre icon gap found and fixed in the same slice: the backend
  push already carried `type: 'doctor_delay'` and worked end-to-end (receive,
  record, tap-to-navigate all generic), but `app/(patient)/notifications.tsx`'s
  `iconFor()` switch had no case for it, so it silently fell back to the
  generic bell. Added a clock icon.
- Built in an isolated `git worktree` off `origin/main`, not the shared
  checkout — that checkout had its own uncommitted, unrelated WIP on
  `feat/appointment-pass` at the time (now merged as that repo's PR #17, and
  its own stray files turned out to be a real bug fix too, merged separately
  as app PR #20). `tsc --noEmit` clean, `npm run lint` 0 new warnings, `jest`
  14/14 suites · 160/160 tests, verified against the real local backend (Expo
  web preview, both screens clicked through end to end, not just read).
  `main` advanced by 6 commits (PRs #17/#18/#20 plus a perf pass) between
  branching and merging; resolved one real conflict (a `useMemo` wrap on
  `activeCount` landing next to this feature's new `todayISO` line) by hand,
  re-verified after (15/15 suites, 174/174 tests).

**Two deliberate deviations from the original spec, both judgment calls made
in the backend session, still not confirmed with Vishnu:**
- `delay_minutes` is the closed set `{0,10,15,20,30,45,60}`, not a 0–120
  range — matches the endpoint spec's literal wording and the dashboard's
  planned preset buttons; a receptionist can't fat-finger an arbitrary value.
- The template ships with **4 params, not 5** — the spec's `{{5}}` live
  tracker URL has no page to point at yet (that's Phase 4, deferred). Sending
  a broken link seemed worse than omitting it; add the param once the tracker
  page exists, not before, since an approved template's variable count is
  fixed and a mismatch fails every send.

**Confirmed working end to end, 2026-09-09.** `doctor_running_late` is now
**Active** in WhatsApp Manager — Meta's review cleared sometime after
2026-09-08 (checked live in-browser, then separately confirmed by Vishnu
running all 16 `send_test_whatsapp` templates from the production container
and receiving them on a real phone, this one included). App PR #19 is also
confirmed merged (`git log` on `tokenwalla.app`'s `main` shows `3553a19`) —
the "still open" note from an earlier pass in this same file was stale, from
a session that hadn't re-checked after Vishnu merged it. **Nothing is left
for a session to do on this item.** Still open, non-blocking, whenever
convenient: confirming the two deviations below with Vishnu, and the public
tracker page (Phase 4, deliberately deferred, nothing depends on it yet). A
small found-in-passing gap, not urgent: `send_test_whatsapp`'s built-in
`SAMPLE_PARAMS` table has no entry for `pass_expiring` or
`doctor_running_late` (both added after the dict was last touched), so
testing either needs `--params` spelled out by hand.

---

### ~~23. Admin bookings-by-location + hospital auto-close-stale-bookings~~ ✅ 2026-09-16 — merged (PR #92 + #93), live on `main`, zero follow-up steps

Two independent slices, requested together in one session: an admin
reporting question ("which area gets more tokens booked") and a hospital
queue-hygiene question (a `CONFIRMED`/`IN_PROGRESS` booking staff forgot to
close staying open forever). Planned with Vishnu before writing code — three
clarifying questions asked and answered up front, because the second half
changes when a booking reaches `COMPLETED`/`NO_SHOW`, the exact statuses
`run_daily_payouts` watches.

**1. Admin: bookings-by-location.** `AdminReportsView`
(`backend/payments/views.py`) gains an additive `by_location` key — bookings
grouped on `Hospital.city`, ranked by volume, each with `count` and
`fraction` of the platform total. Computed over the *whole* table, not the
existing 500-row `recent` slice, so a busy day at the top doesn't crowd out a
smaller city's real share. `src/ADMIN/Reports.js` renders it as a ranked bar
list above the existing filter toolbar. Read-only, no migration, no money
path touched.

**2. Hospital: auto-close a stale booking.** Split into **two separate
commands on two separate schedules**, not one — the split itself is a
correction made mid-session (see below), because the two cases are not the
same kind of "stale":

- `bookings.management.commands.close_stale_bookings` — `IN_PROGRESS` for
  over 2h → `COMPLETED` (the patient was called in, so the visit almost
  certainly happened — staff just never tapped Complete). Meant to run
  frequently, every ~15 minutes, since it's about keeping the live queue
  honest.
- `bookings.management.commands.mark_daily_no_shows` — `CONFIRMED`, never
  called, from a day that has **fully ended** (its `date` is before today,
  local time) → `NO_SHOW` (mirrors `NoShowView`'s own push + WhatsApp). Meant
  to run **once a day, shortly after midnight** — Vishnu's explicit
  correction: a rolling "2h since the slot" clock (the first cut of this
  item) would auto-no-show a patient a delayed doctor simply hasn't reached
  yet, which is not the patient's or staff's fault. "Never showed" is only
  unambiguous once the whole clinic day is over, so this waits for the day
  to actually end rather than guessing mid-day.
- **`ON_HOLD` is deliberately untouched by both** — that's an explicit staff
  action (`HoldBookingView`), not a forgotten booking.
- New nullable `Booking.called_at` (migration `0014`, additive) is the
  discriminator both commands key on — "still queued" vs. "called but not
  closed out." Stamped by `CallNextView` and the QR-scan endpoint, the only
  two places a booking becomes `IN_PROGRESS`. `_claim_transition` grew an
  `**extra_fields` parameter so this rides the same atomic conditional
  `UPDATE` rather than a separate unlocked write.
- Both commands use the same "conditional UPDATE wins" idiom as
  `_claim_transition` (bulk update for the `IN_PROGRESS` side, per-row
  conditional update for the `CONFIRMED` side), so a live staff action on the
  same booking always beats the sweep, matching CLAUDE.md's own idempotency
  rule for money-adjacent writes.

**Design decisions Vishnu made explicitly before code was written** (not
guessed), the second one corrected mid-session once the first cut's flaw
surfaced: the completion timer applies to `IN_PROGRESS` only, not `CONFIRMED`
(a doctor running late can leave someone waiting near 2h without it being
staff's fault); a never-called `CONFIRMED` booking becomes `NO_SHOW`, not
`COMPLETED` (no payout implied for a visit nobody confirmed happened); the
no-show sweep runs once daily after midnight, on the calendar day ending, not
on a rolling few-hour clock during the day; and both ship as real crons, not
a lazy dashboard-load check.

**Explicitly NOT a payout automation.** `NO_SHOW` already feeds
`run_daily_payouts` today (pre-existing, documented behaviour — a `FULL`
provider keeps the held fee on a no-show). This item only lets a booking
*reach* `COMPLETED`/`NO_SHOW` without a staff tap; marking a doctor paid is
still 100% manual via the admin payouts page, untouched.

**One-time effect worth watching the first time `mark_daily_no_shows` runs**:
any `CONFIRMED` booking from the last 7 days that was never called will flip
to `NO_SHOW` (with the same notification `NoShowView` already sends) the
first midnight after this deploys — a catch-up, not a bug, but a real
patient could get a "marked no-show" push for a booking they'd forgotten
about.

**Gate: SHIP.** 574 backend tests (2 skipped, was 556 — 18 new:
`bookings/tests_close_stale_bookings.py`,
`bookings/tests_mark_daily_no_shows.py`, `payments/tests_admin_reports.py`),
61 frontend unchanged, `makemigrations --check` clean, money-path suites
(`tests_payments`, `tests_integration`, `tests_pass`) re-run green, `-v 2`
run has zero `graph.facebook.com` lines. No `/api/payment/*` or
`/api/bookings/*` contract change — `by_location` is additive and
admin-only (the mobile app never calls it), and `called_at` is DB-only, not
exposed on any serializer.

**Merged ✅ 2026-09-16, as PR #92** (squash-merged by Vishnu, `main` tip
`97041e2`).

**Follow-up, PR #93, merged ✅ — two rounds, second one actually closes it.**

*Round 1 (wrong):* a bot review on #92 (`chatgpt-codex-connector`) correctly
flagged that neither command had any cron wiring at all in the repo — "fixed"
by adding `backend/railway.close-stale-bookings.cron.json` (`*/15 * * * *`)
and `backend/railway.daily-no-shows.cron.json` (`45 18 * * *` UTC = 00:15
IST), matching the *shape* the two existing crons use. Pushed without
checking whether that shape still works for a brand-new service.

*Round 2 (the actual fix):* a second bot pass on the round-1 commit caught
what a repo grep would have: **Railway closed Config-as-Code to new services
on 2026-08-28** (`ROADMAP.md` item 14b, and `send_pass_expiry_reminders.py`'s
own docstring, both already said so). Neither new `railway.*.cron.json` file
could ever be attached to a service, because the dashboard has no "point a
new service at this file" option any more — that door closed three weeks
before this session. The two files were deleted; both commands now ride the
**existing** `railway.cron.json` reminders cron instead, exactly the
precedent `send_pass_expiry_reminders` already set for the identical reason:
`startCommand` is now `send_appointment_reminders; send_pass_expiry_reminders;
close_stale_bookings; mark_daily_no_shows`, still `*/10 * * * *`. Every 10
minutes instead of the original ~15/once-daily design is harmless either
way — `close_stale_bookings`'s 2h cutoff only gets *more* responsive, and
`mark_daily_no_shows`'s own `date__lt=today` filter is what makes it
"once-effective-per-day" regardless of how often the command itself runs; it
now catches the midnight rollover within 10 minutes rather than at a fixed
00:15 offset.

**Net result: zero Railway dashboard steps left.** Both commands are already
running in production — #93 merged and deployed at `7bffcc4` — no new
service, no manual cron config, nothing for anyone to remember to do.
**Lesson worth
keeping:** the round-1 mistake was buildable in five seconds with a repo
grep (`grep -rn "closed config-as-code" .`) that would have surfaced
`send_pass_expiry_reminders.py`'s own docstring before writing any new
config file — check existing precedent for "how does this repo already
solve the exact same problem" before inventing a new mechanism, especially
for infrastructure a session can't directly verify (no Railway dashboard
access to confirm a new service actually accepts a config file).

**Process note worth keeping:** #92 was squash-merged 11 seconds after the
bot review landed — before the fix above could be pushed to that branch, so
it landed on now-orphaned history instead. Restarted per this file's own
merged-PR procedure (`checkout -B <branch> origin/main`, cherry-pick the one
unmerged commit) — but pushing the rebuilt branch back under the **same**
name is a force-push over now-diverged remote history, and the production
guard correctly blocked it (`git push --force-with-lease` still trips the
"force-push rewrites shared history" rule; it does not special-case an
already-merged branch). Rather than fight the guard, pushed the single
carried-forward commit to a **new** branch name instead
(`claude/railway-cron-config-followup`) and opened it as its own PR — a
plain, non-force push, and the honest shape of what it is: a follow-up, not
a continuation of merged history. The old branch and its orphaned commit
were left alone (nothing force-pushed, nothing deleted).

---

### 24. Full production-readiness QA sweep 🟡 — two sessions 2026-09-10/11, never finished, salvaged 2026-10-02

**Renumbered from 23 to 24 on 2026-10-02.** This record sat unmerged in PR #85 for three weeks while `23` was reused for the admin bookings-by-location item (closed 2026-09-16). Nothing below has been re-verified since 2026-09-11 — treat the ticks as "was true then", and the two unfinished threads at the end as still open.


Not a bug fix, an ongoing exercise: click through every screen on web + app,
patient and hospital, and fix what's actually broken. Requested explicitly by
Vishnu rather than picked from `## Now`. Two sessions in, still going.

**Tested and confirmed correct** (no bug, verified live, not just read):
full Razorpay payment lifecycle (create-order → checkout → capture → verify
with recovery from a dropped client → idempotent re-verify → cancel → tiered
refund, both the 0% and a real 70% refund through Razorpay's own API);
Appointment Pass (free redemption at a `SERVICE_ONLY` provider, cancellation
returning the credit, "book for someone else" combined with a pass credit);
reschedule fee wiring (code + the item-15 double-charge tests, 140/140);
patient + hospital OTP-gated auth end to end (register, login-by-OTP,
forgot-password → reset → login) once local dev-mode OTP was unlocked (see
below); the hospital queue lifecycle (Waiting → Hold → Resume → Call →
QR-scan check-in → Complete); Add Doctor; blood-test booking and its fee math;
the report-sharing loop (hospital uploads → patient sees it in My Documents →
downloads the exact bytes → hospital deletes it and the file is actually
gone); the language switcher (English/Hindi/Telugu/Kannada all render
correctly on the pages that have been migrated to `src/i18n/`).

**Unlocked, not previously possible:** local OTP testing. `backend/.env`'s
`TWOFACTOR_API_KEY` is present but real — `send_otp()` only drops into its
built-in dev-mode (OTP printed to the console) when the key is **empty**, and
a present real key takes the live-send branch every time, so registration/
login-by-OTP/forgot-password could never be exercised locally before this
session overrode it as an OS env var (`TWOFACTOR_API_KEY=""`) when starting
`runserver` — `.env` itself untouched, same technique already used for the
Razorpay test key. **This is process, not a fix** — it does not persist
past this session's server process, so the next session hits the same wall
unless it does the same override (or Vishnu blanks the local key for good).
See the **Next** section below — this replaces the older "local
`TWOFACTOR_API_KEY` is invalid" bullet, which had the wrong diagnosis.

**6 bugs found and fixed, all since merged (#86–#91)** (see the dated bullet at the top
of this file for links) — the "Too soon"/"Full" slot label, the corrupted `�`
on the OTP resend button, "Doctor Consultation Fee" on a scan/blood-test
checkout, a hospital's deleted/replaced photo leaking in storage forever, and
the local-dev Cloudinary/WhatsApp risk below.

**2 real production-safety risks found and closed, not bugs in the product
itself but in how local dev is configured** — `backend/.env` carries the
*real* Cloudinary and WhatsApp Business credentials, because neither has a
separate sandbox account. Before this session:
- Any file upload from `manage.py runserver` (hospital gallery photo, banner,
  logo, scan report) wrote to the **production Cloudinary account**.
- Any booking-lifecycle action (cancel/hold/no-show/call/QR-scan/doctor-
  unavailable/mark-paid/scan-report-ready/doctor-delay) could fire a **real
  WhatsApp message** to a real phone.

Both are now gated on `DEBUG` (PR #90) — Cloudinary the same way the test
suite has been gated since 2026-08-18, WhatsApp the same way `send_otp`
already treats an empty key, with one deliberate carve-out
(`manage.py send_test_whatsapp --force`) for the one legitimate reason to
send for real from a dev machine. **Confirmed this had already fired once**,
before the fix existed — see the top-of-file bullet for the exact incident.
Fixing this *found* a second bug: local files now serving from
`FileSystemStorage` came back with a bare relative `/media/…` URL, which
404s the instant the website (port 3000) and the API (port 8000) are
different origins — Cloudinary's own URLs are absolute, so production never
showed this. Fixed by giving the storage backend an absolute `base_url`
while keeping `MEDIA_URL` itself relative (Django's own dev file-server is a
no-op when its serving prefix is a full URL).

**Found, not fixed — flagged as a scope decision, not a quick bug:** the
website's i18n rollout is partial. `src/i18n/` covers `Navbar`/`Footer`/
`Hero`/`AllDoctor` only; `MyBookings.js`, `Payment.js` and
`DoctorsDetails.js` still render English-only regardless of the selected
language. Translating the rest reliably into three languages is its own
feature project — worth deciding whether/when to do, not something to
improvise mid-sweep.

**Still blocked, not this session's to fix:**
- **The Razorpay checkout iframe stopped accepting any synthetic click** —
  every coordinate, on two separate tabs, confirmed via cross-frame
  diagnostics (`hover` reaches it, `click` doesn't). A browser-automation
  tooling limitation, not an app bug — the same family of flakiness noted
  informally in an earlier session ("tab died after clicking Success"), now
  characterised precisely. Blocks click-through testing of anything needing
  a **new** real payment: Pass purchase, reschedule's paid path, a
  `FULL`-doctor paid pass redemption. The underlying gateway mechanics
  (create → capture → verify → idempotent → refund) were already proven
  end-to-end earlier in this same sweep, before the iframe stopped
  responding — so this limits new coverage, not confidence in the code.
- ~~**iOS Simulator work**~~ ✅ unblocked *(2026-10-17: Xcode is installed and selected.)* As first written: Xcode isn't installed on this machine. Needs
  Vishnu to install it and run `sudo xcode-select -s
  /Applications/Xcode.app/Contents/Developer` himself; a session cannot do
  this (it needs his Apple ID / admin password).

**Not yet swept:** the admin dashboard beyond Doctor Payouts (no sidebar nav
rendered at the tested viewport width — worth checking at desktop width),
the hospital Scans/Services-management screens beyond Add Doctor, Terms/
Privacy/Refund Policy static pages, Contact/support screens end to end.

### 25. Doctors get WhatsApped when a patient books them 🟢 — both repos MERGED 2026-10-02; web live, app in vc50 (on Play 2026-10-09)

**Vishnu's ask, one slice, two PRs:** a `Doctor.whatsapp_number` field on the
doctor add/edit form, and a 1-hour option on the running-late control.

| | PR | State | What it holds |
|---|---|---|---|
| website + backend | [#112](https://github.com/vishnuvardhan122004-boop/tokenwalla/pull/112) | ✅ **merged `40635f8`, live** | the column, the sender, the owner-gate, both UI changes, the paste fix |
| app | [tokenwalla.app#30](https://github.com/vishnuvardhan122004-boop/tokenwalla.app/pull/30) | ✅ **merged `f72c474`** — in vc50 (on Play 2026-10-09) | the same two UI changes, `utils/phone.ts` |

**The asymmetry CLAUDE.md warns about is live right now:** the website shipped
the moment #112 merged, the app's copy sits on `main` until someone builds and
the store approves. A hospital using the app will not see the WhatsApp field
until then — but the backend already honours any number the *website* saves, so
the feature works today for anyone using the web dashboard.

**Nothing needed configuring.** `WHATSAPP_TEMPLATE_DOCTOR_NEW_BOOKING` defaults
to the approved `hospital_new_booking`, and Railway ran both migrations
(`doctors/0016`, `notifications/0013`) itself.

**Post-deploy probe, 2026-10-02:** `GET /api/doctors/` → 200, 22 rows,
`whatsapp_number` absent, `mobile` present. Migration applied, owner-gate
holding, nothing else stripped.

**What is NOT yet proven, and cannot be from a session:** no doctor has
received one of these messages, because that needs a real booking against a
doctor with a number on file. The template itself is confirmed delivering
(Vishnu, 2026-10-02) and the params are pinned by tests, so the remaining risk
is narrow — but the first real one is worth watching for a `doctor_new_booking`
row in `WhatsAppLog` with `status='sent'`. **Until a hospital actually fills in
a number, the feature is inert by design**, which is also why merging it was
low-risk.

**Four decisions worth not re-litigating:**

1. **Presence is the opt-in.** A blank `whatsapp_number` is the off switch;
   there is no second boolean, because a boolean can drift out of sync with the
   number it guards. Every existing doctor migrates to `''`, so the migration
   starts no messages.
2. **It is NOT `mobile`.** That field is the clinic's public call-us number,
   often the front desk's phone. Which is why `whatsapp_number` is stripped from
   the anonymous doctor list/detail in `DoctorSerializer.to_representation` —
   it is served only to the owning hospital and admins, and fails **closed**
   with no request in context. Six tests pin that; a regression publishes a
   doctor's personal number on a public endpoint.
3. **No new Meta template, deliberately.** `send_doctor_new_booking` reuses the
   **approved** `hospital_new_booking` body, so it ships delivering rather than
   joining the review queue. Legitimate only because all seven params mean the
   same thing to a doctor — the hazard this codebase warns about is reusing a
   body whose params would be *meaningless*. The two costs are written up in
   `WHATSAPP_TEMPLATES.md` §17, which also carries a paste-ready doctor-worded
   replacement: adopting it is **one env var**, no code change, because the
   params are identical.
4. **45m and 60m needed no backend change.** `DELAY_MINUTES_CHOICES` has always
   been `0|10|15|20|30|45|60`; only the two UI arrays capped it at 30. So an
   older installed app and a new one both work.

**The bug the 1-hour button would have shipped.** `send_doctor_delay_alert`
skips a booking that got a delay text in the last 15 minutes — right for a
repeated click, wrong for 30 → 60 as the doctor keeps slipping, which would
leave every patient believing 30 and arriving half an hour early. `set_delay`
now reads the stored value before writing and passes `escalated=True` when the
delay **grew**, which bypasses the guard. Opt-out is still honoured. Marked
`ponytail:` — any growth re-sends, so 10 → 15 → 20 now costs three texts;
add a minimum-growth threshold only if receptionists report the noise.

**The find that only a browser produced.** `replace(/\D/, "")` with no `g` flag
strips just the FIRST non-digit, so a pasted `"+91 98765 43210"` became
`"91 98765 4"`. Typing never hit it, which is how it survived in the Mobile box
this feature copied from. **Adding the `g` alone would have made it worse** —
that paste then lands as `"9198765432"`, ten digits starting with 9, which
`MOBILE_RE` *accepts*: a wrong number saving clean. Every other phone box in
this app is used to log in and fails loudly at the OTP; this one never logs in,
so nothing errors and the doctor simply never hears anything. Both inputs now
route through `tenDigitMobile`, which drops a leading country code at exactly
12 digits. **The lesson: jsdom cannot show you a paste. The browser check was
the only thing that found this, and it took two minutes.**

**Still unverified, and now merged anyway:** the app's form has never been seen
on a handset — jest there covers pure `utils/` logic and the screen has no
component harness, so it has tsc + lint and `utils/phone.ts`'s 6 tests behind it
and nothing else. It is on `main` but **not in a build**, so there is still time:
check it in the simulator before the next EAS release rather than after.

**Out of scope on purpose:** four sibling inputs still carry the non-global
filter — `src/ADMIN/Admin.js:372,477` and `src/componets/ForgotPassword.js:252,277`.
All auth flows; changing a login input inside a feature PR makes it harder to
review. Spun out to its own session 2026-10-02 — **still running at wrap time**,
so check for its PR before touching those files. It was told the OTP box at
`ForgotPassword.js:277` takes the `g` flag only and **not** the country-code
strip; a 6-digit code must not be rewritten.

---

### ~~26. Get the app's fixes to a handset~~ ✅ 2026-10-09 — **vc50 (1.5.2) is on the Play Store**

**Closed.** vc50 was built 2026-10-05 from app `main` **`14d888a`** — EAS
`79b72faa`, `FINISHED`, versionCode auto-incremented 49 → 50, artifact
`https://expo.dev/artifacts/eas/uQ3pwqTBOa6KVAkbQ_pvuNUKTAXGj-ZWMUMOQQlAOCk.aab`
— after the full checklist on that exact tree (jest 350/350, `tsc`, eslint
`--quiet`, `expo export --platform android`, the localhost/LAN sweep). Vishnu
uploaded it and reports it working (2026-10-09). It carries #36–#41, #44
(+#46), #45, #47 and #48. **vc49 was never uploaded.**

**Built from a git worktree, which needs two things the main checkout has for
free:** a REAL `node_modules` (a symlink is not matched by `.easignore`'s
`node_modules/` and would be uploaded — `cp -c -R` makes an APFS clone in
~10s) and a copy of the gitignored `google-services.json` (eas-cli copies the
working folder through `.easignore`, which deliberately lets it through; a
worktree simply doesn't have it). Upload was 1.7 MB.

**Not yet seen on a real handset**, worth a look on the first hospital phone
with 1.5.2: the Dashboard | Scanner bar; Android back from Dashboard leaves
the app (from Scanner it goes to Dashboard); the camera stops when switching
tabs; and Logout on a session idle for a day or more completes.

*History, as written before the build:*


**Nothing merged in the app repo on 2026-10-03 or 2026-10-04 reaches a patient
or a hospital until this happens** — **five** PRs now, including one that is
still destroying data on installed builds every time a hospital edits a doctor.

**Release notes are written and ready to paste — step 1 below.** They were
stale until 2026-10-04 (they described only the rotation work).

#### The build — done 2026-10-04/05, and it took two

| Build | Commit | Result |
|---|---|---|
| **vc49** | `6c33e887` (app `main` after #41) | ✅ **FINISHED** — `https://expo.dev/artifacts/eas/mGtOda-z2_90_BSqfXid2f96wTe72UcEgsPByZhWrfE.aab` |
| vc48 | `cb312f9c` | ❌ ERRORED in *Bundle JavaScript* — and it spent the versionCode |

**vc48 failed because of a session mistake, now fixed and guarded.** App #39
put a test file at `app/(hospital)/queueState.test.ts`. Everything under
`app/` is an expo-router route, so Metro bundled the test into the app and
died on `import fs`. **jest, `tsc` and `expo lint` were all green** — only a
real bundle shows it. App **#41** moved it to `services/` and added a test
that fails if any `.test.*` file ever lands under `app/` again. **Before
claiming an app change is safe, run `npx expo export --platform android`;**
it takes about a minute and is the only local check that bundles.

**Two exit codes lied during the build, so do not trust them.** The first run
was piped through `tail`, so it returned `tail`'s 0 on a failed build. The
second returned 0 while the build was still `IN_PROGRESS` remotely. **The only
trustworthy signal is `eas build:list` / `build:view` status.**

**🔴 vc49 must NOT be uploaded.** It contains app #38's logout, which loops
forever on an expired session (item 30). Store users on 1.5.1 don't have #38,
so uploading vc49 would ship the regression to everyone. **The release is
vc50**, built from `main` once these are merged:
  - item 30's `logoutUser` fix (not written yet — the first move),
  - app **#44** (the working hospital gate — item 29),
  - app **#45** (Alert on web — item 30).
Add to the release notes: *"Hospital accounts no longer see patient booking.
Logging out is now reliable."* vc49 stays built and unused; Play only needs
vc50's versionCode to be higher, which it will be.

**⚠️ vc47 carries NONE of the five fixes merged since it was built.** It came
from app `2e2a2e9`. App `main` is now **`cb312f9`**, and all five sit above it.
**The count has gone 1 → 3 → 5 across three sessions**, which is the real
argument for cutting the build rather than batching one more thing into it:

| Commit | PR | What it fixes |
|---|---|---|
| `cb312f9` | app #40 | **hard-coded English on the login and pay screens** — including "you will not be charged again", the reassurance a just-charged patient needs in order not to pay twice |
| `9a5ef9c` | app #39 | **analytics called a 38-day window "Today"** (and a completion rate that could exceed 100%); **a picked photo uploaded onto the next scan saved**; a resumed patient announced as a new booking |
| `6eed727` | app #38 | **logout left the push token registered** — the previous account's booking pushes, carrying the patient's name, kept arriving on that handset |
| `aa40864` | app #37 | **editing a doctor wiped their WhatsApp alert number** — every edit from the app erased it, silently, with a success toast |
| `3c04755` | app #36 | **the pass was never offered at a FULL doctor** — a credit-holder paid the service fee twice |

**So the recommendation stands and hardens: cut a vc48 from `main`
(`cb312f9`) and upload that.** Uploading 47 spends a versionCode on a build
that fixes none of the above, and Play refuses a duplicate — so the next
correction needs yet another build anyway. The earlier text said "either 47
now, or a vc48"; at one pending fix that was a real choice, at five it is not.

**Two things to look at on the first handset that gets vc48**, both from #39
and #40 and neither covered by a test that can render a screen:
  - **Analytics has a new seventh "On Hold" tile**, so the grid wraps 3+3+1
    and the last tile sits alone on its row.
  - **The pay-commit screen is newly translated.** Check it on the Telugu
    setting — that is the pilot language, and the CTA now carries the amount
    as a `{amount}` placeholder so word order can differ by language.

**app #37 is why this is not cosmetic.** The code no longer erases the number,
but **the installed build still does** — every hospital that edits a doctor
from the app today loses that doctor's booking alert, and the doctor simply
stops hearing about bookings. Numbers already wiped stay wiped; they are
re-enterable from the website's hospital dashboard. Nothing else in the three
is actively destructive: #38 leaks notifications to whoever next holds the
handset (orphaned `DeviceToken` rows from past logouts also stay orphaned,
clearable only against prod), and #36 is harmless while no real doctor is on
`FULL` (item 7).

**What a vc48 needs:** `eas build` from `main`, versionCode 48, same release
notes and the same staged-at-20% rollout as below. vc47's artifact can simply
be abandoned — it was never put on a handset (vc46 was), so nothing is lost by
skipping it, and the rotation code path it was built to exercise is in vc48 too.

**For the record, on vc46 vs vc47** — both are now superseded by the vc48
above, and this is kept only so nobody resurrects either. Build `ec33883d`,
**v1.5.2 / versionCode 47**, from app `main` **`2e2a2e9`**, finished
2026-10-03. Artifact:
`https://expo.dev/artifacts/eas/CImMFC6M4e_OQIshzlOzTT-cDNoOFFe8lGARa-E-hoU.aab`
It carries the Play-recommendation fixes **and** the OTP cooldown (item 27).
**vc46 (`2e9b6e5e`) is obsolete** — it predates the cooldown fix, and Play
refuses a duplicate versionCode, so uploading 46 would ship without the fix
*and* spend the lower code, leaving no way to correct it except another build.
**vc47 was not put on a handset; vc46 was.** The only delta between them is the
OTP button, covered by tests in both repos — but if you want a device pass
before a staged rollout, that is the gap to close.

1. **Upload.** Play Console → Production → Create new release → drop the
   `.aab`. Release name `tokenwalla-1.5.2`. **Staged at 20%**, not 100% —
   rotation is a code path no user has ever exercised.

   **"What's new" — paste this (444 chars; Play's limit is 500):**

   > TokenWalla now works in landscape on phones, tablets and foldables, and
   > is updated for Android 15 and 16.
   >
   > Hospitals: today's analytics now count today only, with a new On Hold
   > total. Editing a doctor no longer clears their WhatsApp booking alerts,
   > and a scan photo no longer lands on the wrong scan.
   >
   > Patients: the Appointment Pass now works at every doctor, and the login
   > and payment screens are fully translated in Hindi, Telugu and Kannada.

   **The old draft here said only the rotation line**, because it was written
   on 2026-10-03 when 1.5.2 *was* only the Play-recommendation fixes. The
   build now carries five PRs, and the rotation line alone does not tell a
   hospital that the WhatsApp-wipe is fixed — which is the one defect in this
   release that is actively destroying data on installed builds. Rewritten
   2026-10-04 (fourth session).

   **Deliberately NOT in the notes**, because no user can act on them: the
   logout push-token cleanup (#38 — phrasing it publicly amounts to "the
   previous owner of your phone could see your bookings"), and the i18n
   groundwork that is invisible in English. Both are in WORKLOG.

   **Version numbering is already correct and needs no edit.** `app.json`
   says `1.5.2` and `versionCode` is `null` with `autoIncrement: true` on the
   production profile, so EAS assigns vc48 itself. The store has never seen
   1.5.2 — it is on 1.5.1 / vc45 — so the number is still free. If vc47 ever
   does get uploaded, this becomes 1.5.3 and the notes need the same
   treatment again.
   (`eas submit` is wired to `track: production` / `releaseStatus: completed`,
   i.e. straight to everyone, and needs `play-service-account.json` in the app
   root, which is not there. The manual upload avoids both.)
2. **Confirm the two recommendations clear** once Play scans **vc48** (not
   vc46 — that build is obsolete and is not being uploaded) — the deprecated
   status-bar APIs and the orientation restriction. The MLKit scanner's own
   portrait lock will still be listed: that is GMS's activity, not ours.
3. **Set `APP_LATEST_VERSION=1.5.2` on Railway** — it reads `1.5.0` today, so
   the nag is two releases stale. Vishnu's variable, same as item 13/17.
4. **Watch Sentry** for landscape crashes in the first day.

**Parked, with a reason, not forgotten** — these three wait on the next Expo SDK
bump: optimised resource shrinking (needs AGP ≥ 8.12; RN 0.81 pins 8.11),
AGP 9 (needs a newer SDK), and the manual bitmap decode (it is
`expo-notifications`' own `downloadImage`).

**R8 optimisation retried 2026-11-17, ahead of the SDK bump** (app #118, on
Vishnu's ask): the `-optimize` swap again, plus keep rules for what Expo's
Kotlin reflection reads (`Signature`, `kotlin.Metadata`, `expo.modules.**`).
The preview APK showed doctor photos on Vishnu's phone, and the dex is 12%
smaller than vc60's. The rest of the logged-in flows weren't reported on that
build, so give them a pass on the first production build that carries it
(December's first release). No release is spent on it alone.

**Loose end:** app `origin/docs/changelog-1.5.0` is the last remote branch and
holds an unmerged 27-line `CHANGELOG.md` for 1.5.0 (no PR, `main` has no
changelog). Land it with 1.5.1 + 1.5.2 entries added, or delete it. Every other
branch in that repo was pruned 2026-10-03.

### 27. OTP flood report — the cooldown was invisible 🟢 — both repos MERGED 2026-10-03; web LIVE, app in vc50 (build 47 was never released)

**Closed except for the app reaching phones (item 26).** Diagnosed from
production logs, not from a reproduction.

**What was reported:** a family member receiving continuous OTPs, "around five
to seven", every minute, with nobody using his account.

**What the logs showed** for `...8622` on 2026-10-03:

```
02:19:33  OTP sent via SMS          02:21:42  OTP sent via SMS
02:19:43  429  x5 over 50s          02:21:50  429  x4
02:20:34  OTP sent via SMS   (61s)  02:22:44  OTP sent via SMS   (62s)
02:20:43  429  x3                   02:23:31  429
                                    02:23:50  OTP sent via SMS   (66s)
                                    02:24:07  OTP verified
```

5 sends, 13 refusals, 18 requests, taps every 6-8 seconds.

**Every backend cap held and nothing server-side changed.** The 60s
per-number cooldown refused all but one send per minute; the 10/day per-number
ceiling never fired and would have stopped it at ten. `_reserve_otp_send` and
`RateCounter.bump` are not implicated.

**The defect was client-side, in both repos.** `disabled={otpLoading}` is true
for ~200ms, so the button returned to life instantly and the 429 read as a
transient error. Each tap landing after a lapsed window sent a real SMS.

| Repo | Sites | Guard | Tests |
|---|---|---|---|
| web #118 `22e9736` | 6 | `useOtpCooldown` + `cooldown > 0` on every button | 3 behavioural in `useOtpCooldown.test.js`; 132/25 green |
| app #35 `2e2a2e9` | 9 | same hook + `isCooldown429` helper | 27 in `hooks/useOtpCooldown.test.ts`, a source scan; 235/22 green |

**Why the app's test is a source scan.** There is no React renderer in that
suite — every other test is pure logic — so it asserts each OTP screen imports
the hook, starts the countdown on both paths, and gates its button, and it
holds the list of nine so a tenth screen fails by name. **Confirmed to have
teeth:** reverting `register.tsx` alone fails 3 of its tests. The behavioural
tests live in the web repo against the same logic.

**Also in #35:** `resend_in` added to all four i18n dictionaries (en/hi/te/kn)
for the two screens that use `t()`; the other six carry hardcoded copy and keep
it. And `Hforgotpassword`'s "Calling…" / "Call again" — leftovers from the
voice-OTP era on a function that posts `via: 'SMS'` — became "Sending…" /
"Send again", because "Call again" beside a new "Resend in 43s" reads as two
different features.

**Deliberately not done:** no new rate limit. 10/day already holds under test,
and a second guard over a working one is dead code that would not stop messages
we are not sending. If the flood ever needs stopping without an app release,
the lever is lowering `OTP_MAX_SENDS_PER_DAY` — Vishnu's call, a live limit.

**Verified live, not assumed:** `www.tokenwalla.com` returns 200 and 6 of its
31 JS chunks contain the countdown label — exactly the six screens changed.


### 28. Audit of all three codebases — ten findings, all ten merged 🟢 — 2026-10-03 (third session); web LIVE, app #37–#40 in vc50, #50 and #52 in vc51

**Asked for: "check complete app and website with backend, did we make
mistakes."** Ten findings. All ten fixed and merged the same session: web
**#119** (`905cbb19`, housekeeping), web **#120** (`56f66fb0`, behaviour), app
**#36** (`3c047551`). Full table in WORKLOG 2026-10-03 (third session).

**The method failed before the work did, and that is the part worth keeping.**
The planned 13-agent fan-out — one finder per risk dimension, every finding
then adversarially verified by an independent skeptic — **died with all 13
agents reporting `You've hit your session limit`** after ~1.1M subagent tokens,
and returned an empty result. The audit was redone inline by one reader. So
**this was one pass, not thirteen, and the coverage gap below is real** rather
than a formality.

**The three that mattered:**

1. **The app was still on the v1 pass rule.** It required
   `collection_mode === 'SERVICE_ONLY'` before showing the Appointment Pass at
   all, which the backend and website left behind on **2026-09-07** when
   `pass_eligible` went universal. A credit-holder booking a FULL doctor in the
   app was shown no pass, paid the ₹25.37 service fee again, and kept a credit
   that could expire — while the same patient on the website paid only the
   consultation fee and spent the credit. **Nothing errored**, because the app
   simply never called the path `RedeemPassView` would have refused. This is
   the website/app release asymmetry landing on a money path, and it was
   invisible only because no real doctor has opted into `FULL` yet (item 7).
   **Item 14 below still describes the v1 SERVICE_ONLY-only rule as current —
   that text is now stale, and reading it is how this gap survived a month.**
2. **Every browse list silently stopped at 50 rows.** Global `PAGE_SIZE=50`, no
   viewset overrode it, and **neither client reads `next`** — all twelve list
   call sites unwrap `results` and stop. Doctor 51 did not exist to a patient,
   on either client, with no error anywhere. 22 doctors today made it invisible
   rather than absent; the Hindupur pilot adds hospitals with several doctors
   each.
3. **`PASS_ENABLED` defaulted to `True`** — a kill switch that failed OPEN. A
   cleared variable or a new environment would have started selling passes
   (~₹11.84 of revenue each) with nobody having chosen to.

**The flag flip was the one real risk, and it is now closed by evidence.**
Changing the default to `False` would have taken the pass off sale if Railway
were relying on the default. It was flagged in the PR for Vishnu to check, and
**after merge the live answer came back `enabled: true`** from the public
`GET /api/payment/pass/` — so the variable holds an explicit value and the new
default is never consulted. Same one-curl discipline as `APP_LATEST_VERSION`.

**Two bugs found by fixing a bug, which is the argument for fixing properly
rather than narrowly.** Making the pass universal in the app exposed that the
pass-PURCHASE total was `Number(passData.price)` — the ₹35 price with **no
consultation-fee term**. Harmless for as long as the pass only ever appeared at
SERVICE_ONLY doctors, where `doctor_fee` is 0; the moment finding 1 shipped it
would have displayed ₹35 and opened Razorpay for ₹235. And `pay_pass_covered`
("no payment needed") is simply false next to a Pay ₹200 button. Flipping
`PASS_ENABLED`'s default likewise exposed `PassRedeemDoubleTapTests` as the one
class in `tests_pass.py` that never set the flag itself and passed only by
inheriting the old default.

**Two new tests were verified to FAIL without their fix**, because a guard that
cannot go red was itself one of the findings: the pagination tests catch the
real envelope (`count: 51, next: ?page=2, results: 50`), and the new fee-pin
test goes red when `PLATFORM_FEE` is perturbed to `22.00`. That pin is the
first thing that actually enforces the three-repo fee mirror — `fees.js` has
always said "keep in sync" and `fees.test.js` pinned the mirror to *itself*, so
a change made only in `fees.py` drifted with nothing noticing.

**Also: the baselines in CLAUDE.md and `/ship` were stale by 59 tests** (74 vs
a real 132), because #114, #116 and #118 each added web tests and left the line
alone — the exact thing `ship.md` forbids in the sentence that defines it. Now
600 / 133.

**Verified against the live deployment:** `/health/` → `commit: 56f66fb0` =
`origin/main`; `/api/doctors/` a bare list of 22, `/api/hospitals/` 18,
`?page=1` still an envelope so opt-in paging survived; `www.tokenwalla.com`
200. **One correction to the audit's own first draft:** `/api/hospitals/` was
never affected by the cap — it is an APIView returning a bare list already.

**The coverage-gap audit RAN, 2026-10-04, and it is the queue below.** The
second workflow covered the five areas the inline pass missed. It also died on
the subagent limit, but later: **4 of 6 finders finished and returned 23
findings, and then every single one of the 14 verifiers died.** So what came
back is 23 RAW, UNVERIFIED claims. Five were verified by hand and fixed (see
the next bullet); **16 are still unverified and are listed below**.

**Five more fixed and merged the same day**, each verified by hand first
because the adversarial stage never ran:

| PR | Defect | Severity |
|---|---|---|
| web #121 (`905cbb19`… merged) | **The hospital and doctor ADMIN delete destroyed every money row.** `financial_rows_for()` already existed and guarded the API force-delete and the User admin; it was never wired to the two provider admins, which delete Bookings deliberately to get around PROTECT. One click erased every Payment for that provider, the GST on it, every Refund, and every PROCESSED PayoutBatch with its hand-entered UTR — with a green success banner | critical |
| web #122 (merged) | **A mobile starting with 91 never received a single WhatsApp.** `startswith('91')` read the subscriber's own first two digits as a country code and handed Meta ten digits it cannot route. `send_template` logs and returns rather than raising, so it failed silently and permanently | high |
| web #123 | **Telugu was missing 20 of 137 keys** — the homepage search bar and all sixteen specialty chips — and the website had **no key-parity guard**, which is why it shipped. Telugu is the pilot language | high |
| app #37 | **Editing a doctor from the app wiped their WhatsApp alert number.** The list GET went out unauthenticated, the serializer fails closed on `whatsapp_number`, the form prefilled `''`, and saving any other field erased it. Killed item 25's feature two days after it shipped | high |
| app #38 | **Logout left the push token registered**, so the previous account's booking pushes — carrying the patient's name — kept arriving on that handset. The backend's DELETE for this had existed all along and nothing called it. Also cleared the cached notification history, which is keyed by audience, not by user | high |

**Two things the hand-verification caught that matter more than the fixes.**
The WhatsApp finding ALSO claimed the OTP SMS path was broken the same way; it
is not — 2Factor takes the native 10-digit Indian format, so those digits
deliver, and "fixing" it would have changed a working OTP path on the agent's
word. And the first attempt at app #38 used a dynamic `import()`, which throws
under jest where the surrounding try/catch swallowed it, leaving the cleanup
**silently dead in the exact shape being fixed**; the test caught it only
because it asserted the real modules register themselves rather than the test's
own stubs. **Treat every claim below as a lead, not a bug.**

#### The 16 unverified claims — the queue

Ordered by the finder's own severity, which was wrong at least once today.
**Verify before fixing.** Nothing here loses money, data or privacy on the
evidence available; that is why they were left.

**Progress 2026-10-04 (fourth session): 10 of 16 verified, 9 fixed and
MERGED, 1 handed back as a decision. 6 left, still unverified.** Three PRs,
all merged the same evening: web **#126** (claims 1, 3 — **live, verified at
`399c74ab`**), app **#39** (claims 8, 9, 10) and app **#40** (claims 11–14).
Both app PRs are on `main` and **in no build** — see item 26.

**Every one of the ten was real as written**, which is the opposite of what
the first day's sample suggested (right about four times in five) and is NOT
a reason to retire "verify before fixing" — two of the ten were materially
different from the finder's description once read, and fixing what the claim
literally said would have left the bug in place:

- **Claim 2** was "pending hospitals are readable", which is true, but the
  thing to fix was the comment's dead justification, not the endpoint.
- **Claim 12** said "translated keys for them already exist". Four of six
  labels did (`bt_doctor`, `bt_date`, `bt_slot`, `dr_hospital`); the CTA and
  both notes did not, so taking the claim at its word would have been a
  five-minute job that silently skipped the string a patient taps to pay.

**Start the next session at claim 4** (the scan-report WhatsApp recipient).

*backend / hospitals* — **all three verified 2026-10-04 (fourth session). 1 and
3 are FIXED; 2 is confirmed real and is now a decision for Vishnu, below.**

1. ✅ **FIXED** — (med) **Capabilities ticked at registration went live
   unreviewed.** Verified exactly as claimed, and it was the week's pattern a
   third time: `hospitals/views.py` set every chosen capability ACTIVE,
   justified by a comment reading "the reviewer sees the full registration,
   capabilities included". The reviewer never did. `src/ADMIN/Hospitals.js`
   builds its capability queue from `state === 'PENDING'` (`pendingCaps`), and
   the approval card rendered no capabilities at all, so an ACTIVE-at-birth
   tick appeared in neither place. **Fixed in both halves**: `also_offers` now
   files as PENDING, which lands in the queue `HospitalCapabilityView` already
   drains, and the approval card renders every non-OFF capability with its
   state. The picked card still goes ACTIVE — it is the kind the account IS,
   and `status='pending'` withholds the account anyway. `Usercreate.js` now
   says so to the provider ("Our team approves these before they go live")
   instead of implying instant go-live.
   **This is a behaviour change for new registrations**, agreed in-session: a
   hospital ticking "we also do scans" is not in the Scans tab until an admin
   approves it. Two existing tests pinned the old ACTIVE result and were
   rewritten; four new tests go red against the old behaviour.
   **No app release is needed, and this was checked rather than assumed.** The
   app registers hospitals through this same endpoint
   (`app/(hospital)/Huser.tsx:200` sends `also_offers`), and the SHIPPED app
   already renders the new state correctly: `app/(hospital)/profile.tsx:434-446`
   reads `capabilities[seg]`, branches on `'PENDING'` and draws "Waiting for
   approval" with the switch on. The response shape did not change — PENDING
   was always a documented state of that field.
   **One app follow-up, docs-only and non-blocking:** `Huser.tsx:290-294`
   carries the same now-false comment the web's `Usercreate.js` did ("Ticked
   here they go live with the account"). Its user-facing hint promises nothing
   about timing, so no provider is misled — but it is the same web/app prose
   drift as [[provider-label-mirrored-in-both-repos]], and it should ride the
   next app PR. NOT done this session: separate repo, separate release cycle,
   and outside the agreed scope.
2. ➡️ **DECIDED 2026-10-09: 404 it, client-first. Now item 33.** The rest of
   this entry is the analysis it was decided on. (med) **Pending and
   rejected hospitals are readable by any anonymous caller** at
   `/api/hospitals/<pk>/`. The claim is right that the comment holding this
   open died on 2026-09-06: it argued "neither the doctor list nor the scan
   list filters on facility status" and "the real defect is ROADMAP 21".
   **Both halves are now false** — `doctors/views.py:206` filters
   `hospital__status='active'` and `scans/views.py:86` filters
   `center__status='active'`, which is ROADMAP 21, fixed. The comment has been
   rewritten in place to say that, so nobody re-derives a dead argument.
   **Behaviour deliberately unchanged**, because the reason for the original
   revert did NOT expire with the justification: 404ing this breaks the centre
   screens hard (`ScanCenterDetails.js` and the app's `scan-center/[id].tsx`
   fetch it inside a `Promise.all` and render a failure state), and the app
   cannot be fixed on this repo's schedule. **What actually leaks** is a
   business's name, address, mobile, landline and status on a guessable
   sequential id — no patient data, which is why it was not worth a
   patient-visible change made in passing.
   **The decision:** 404 it for non-owners and accept a broken-looking page on
   a direct link to a pending centre, or leave it and close this as
   "working as intended, now correctly documented". **It needs an app release
   to do cleanly**, so the honest sequencing is: fix the two clients to treat a
   404 here as "facility not available" rather than a failure state, ship the
   app, then flip the server.
3. ✅ **FIXED** — (low) **A hospital changing its mobile to one a patient
   account already holds 500'd.** Verified by test: the dup-check read the
   Hospital table only, so the request passed the guard and then raised
   IntegrityError writing `mobile`/`username` — both unique — onto the linked
   User row. Registration checks both tables; this path now does too, on
   `username` as well as `mobile`, since either column raises and a legacy row
   can hold one without the other. Four tests, two of which go red with
   `IntegrityError` without the guard.

*notifications / WhatsApp* — **all four verified, FIXED and LIVE 2026-10-10
(web #132).** 4 was worse than written: `booked_for_mobile` is unverified
checkout input, so any patient could point a report notice at any phone. 7
needs a new template (`centre_cancellation`, §18) submitted to Meta (item 37).
4. (med) **The scan-report WhatsApp goes to the beneficiary's phone, but only
   the account holder can open the report.** `whatsapp.py:695-707`,
   `bookings/models.py:123-126`, `scans/views.py:242-260`, `push.py:502-511`.
5. (med) **Three `settings.py` comments and one `whatsapp.py` docstring still
   say templates are unsubmitted and inert** while ROADMAP records all four
   Active — and the stale claim short-circuits the one still-red item.
   `settings.py:445-448`, `:458-461`, `:462-464`; `whatsapp.py:731-733`. This is
   the same drift as item 22; see [[whatsapp-template-status-is-in-roadmap]].
6. (low) **§17's paste-ready body ends with a variable**, which §10 of the same
   file documents as an automatic submission rejection.
   `WHATSAPP_TEMPLATES.md:776`, rule at `:396-405`, same shape at `:261`.
7. (low) **A cancelled scan or lab booking sends the centre the doctor-worded
   body** — the exact defect §13 was created to fix for the mirror-image
   message. `whatsapp.py:659-670` has no `is_scan` branch; contrast `:214-215`.

*app — hospital dashboard* — **all three FIXED, app #39, merged 2026-10-04.
On `main`, NOT in a build.**

8. ✅ **FIXED** — (med) **Analytics labelled a 38-day queue window "Today."**
   Confirmed against the backend: `/bookings/queue/` answers today−7 … today+30
   (`QUEUE_LOOKBACK_DAYS` / `QUEUE_LOOKAHEAD_DAYS`) deliberately, and the app's
   own dashboard narrows it (`dashboard.tsx:845`). The analytics screen never
   did, so "Today Total", the busiest-slot list and the per-doctor breakdown
   were a month's totals wearing today's label. Narrowed through a new
   `rowsForDay` in `utils/booking.ts`, beside the `toLocalISODate` it uses —
   the local-date helper, never `toISOString()`, which shifts the day after
   18:30 IST.
   **Two further faults found by fixing it**, both the same number wrong
   another way: `onHold` was never read off the response at all, so a held
   patient was missing from a total claiming to be today's; and
   `completionRate` divided an unfiltered 38-day numerator by a today-only
   denominator, so it **could read over 100%**. Each per-status tile is now
   counted for today, so the tiles reconcile with the total they break down.
   **One visual change: "On Hold" is a new seventh tile**, so the grid wraps
   3+3+1 and the last tile sits alone. Correct over symmetrical — worth an eye
   on a handset.
9. ✅ **FIXED** — (med) **ScanEditorModal uploaded the previous scan's photo.**
   The modal is mounted unconditionally, so one instance serves every edit, and
   its open-reset cleared `form` and `error` but not `picked` — the effect's own
   comment describes this exact bug class for `price` and the photo was missed.
   A photo chosen for one scan was uploaded onto the **next scan saved**, and
   because `picked` also decides multipart-vs-JSON, a save that touched no image
   still shipped the previous file. One line, in the effect that already resets
   the rest.
10. ✅ **FIXED** — (low) **Resuming a held patient announced a new booking.**
    The seen-id baseline was built from waiting + inProgress + completed,
    omitting `onHold`. The set means "every id already seen", so a held patient
    left it and came back looking new.

*i18n — hard-coded English, incl. on money screens* — **11–14 FIXED, app #40,
merged 2026-10-04. On `main`, NOT in a build. 15 and 16 still open, and 15 is
the WEBSITE, not the app.**

11. ✅ **FIXED** — (med) `login.tsx` translated all 26 chrome strings and
    hard-coded **all seven** errors a patient can hit. The screen looked fully
    translated until something went wrong.
12. ✅ **FIXED** — (med) The pay-commit screen hard-coded the sticky CTA —
    including the **"Pay ₹X & Book Appointment" a patient taps to spend
    money** — all six booking-summary labels and both notes under the button.
    **The claim's "keys already exist" was only two-thirds true**: four of six
    labels had keys, the CTA and both notes did not.
13. ✅ **FIXED** — (med) Money-path errors, **including "Pick another slot —
    you will not be charged again."** A patient who has just been charged and
    been told the slot failed pays twice out of fear if they cannot read the
    reassurance; in English only, that string defeats its own purpose.
    `pay_verify_error` already said one of the four, word for word.
14. ✅ **FIXED** — (low) Two of the three ticket share sheets. Pure reuse of
    `mb_save_ticket`, **zero new keys**.

**21 new keys × 4 languages, 484 → 505, all four dictionaries identical.**
Reuse came first, which is why it was 21 and not 30, and where an identical
sentence already existed under another prefix its hi/te/kn strings were copied
verbatim rather than re-translated, so the two cannot drift. English copy
shifts in two places: "Slot is Full" → "Slot Full" and "Select a Slot First"
→ "Select Slot", reusing `dr_slot_full` / `dr_select_slot`.

**Two faults introduced BY translating, and caught the same session** — the
reason a mechanical i18n pass is not actually mechanical:
  - the booking-summary rows keyed their React list on `label`, now a
    translated string: two labels could render identically in some language and
    silently collide. They carry a stable `id` now.
  - `payment.tsx` held the fee-load failure as a translated STRING in state,
    set inside a fetch effect — which required `t` in the dependency array
    (refetching the fee on a language switch) and froze the message in whatever
    language was active when the request failed. It is a boolean now,
    translated at render.

**The guard that existed did not catch any of this, and that is the lesson.**
`i18n.keys.test.ts` checks key parity and placeholder drift across all four
dictionaries. **A hard-coded literal is not a missing key**, so it is invisible
to that test, to `tsc` and to review — which is how English shipped on a screen
whose 26 chrome strings were all translated.
`services/i18n.hardcoded.test.ts` now pins the literals per screen; 27 of its
33 assertions go red against the pre-fix code.

**15–16 verified and FIXED 2026-10-10: web #133 LIVE; app #50 merged, in vc51.** 15
was far bigger than written: AllDoctor.js's WHOLE centre mode was English,
not four lines. 16's `hero.doctorsPreview.yearsExp` part was wrong (`1y exp`
reads fine).

15. (low) **WEBSITE, not the app** — `AllDoctor.js` is translated except its
    error and empty states — `:635`, `:636`, `:669`, `:736`.
16. (low) **Counted strings read "1 slots today" / "1 yrs."** The website splits
    one key on plurals and no others; the app has no plural machinery at all.
    `src/i18n/en.json` (`doctors.yearsExp`, `doctors.slotsToday`,
    `hero.doctorsPreview.yearsExp`); app `services/i18n.tsx` (`slots_today`,
    `results_count`, `scans_count`, `tests_count`, `centres_count`,
    `centres_near_you`, `doctors_available`) and its `t()` at `:2110-2119`.

#### Two dimensions never ran at all — ✅ AUDITED 2026-10-10

**Ran 2026-10-10:** a finder plus an adversarial verifier per dimension, on a
frozen `origin/main` worktree. `Hdashboard.js`: **6 findings, all CONFIRMED**
(HD-1 high → web #135; HD-2..6 → web #137 + app #52). Scans: **4 findings;
its verifier died at the session limit, so all 4 were verified by hand**:
SCAN-1/3/4 → web #136, and SCAN-2 is a money-policy decision (item 35). Full
finder output is in the workflow journal; the findings are summarised in the
PR bodies.

*As written before the run:*

Their finders died before returning anything, so these are **unexamined**, not
clean: `src/hospital/Hdashboard.js` (1713 LOC — the screen hospital staff run
the live queue from) and the **scans app** end to end, including the scan
checkout, the report upload/download permissions and the payout owner for a
scan booking. Production has **zero scans**, so that feature has never run
against real traffic — audit it as code that has never run in anger.

The script is saved and resumable at
`.claude/projects/…/workflows/scripts/tokenwalla-coverage-gap-audit-wf_112d1d56-344.js`.
**Budget the verifiers, not just the finders** — both runs died because
verification is 3× the agent count of the finding stage, and a finder's claim
without it is worth about four in five.

**Do not re-audit what has already been cleared** (the six notification threads
all patched, no committed secrets, no model drift, all 45 app API paths
resolving, ownership on cancel/reschedule/receipt, money aggregation reading
`final_amount`) — that list is in WORKLOG, 2026-10-03.


### ~~29. A hospital login could see — and reach — patient booking~~ ✅ 2026-10-10 — CLOSED: app gate in vc50, server gate LIVE (web #130)

**Closed.** Web #130 merged 2026-10-09 17:26 UTC; `/health/` reported
`4d34d8b6` (its merge commit) on two reads, and `GET /api/payment/pass/`
still returned `enabled: true`. Not exercised end to end against production
(that needs a hospital login); `payments/tests_role_gate.py` pins it in CI.

*Before merge, 2026-10-09:* **What was left: merge web #130, then verify
`/health/` shows its SHA.**

**What #130 does.** A single `_refuse_non_booking_role` is the first statement
of `CreateOrderView.post` and `RedeemPassView.post`
(`backend/payments/views.py`), so it covers doctor, scan, the ₹5 reschedule,
buying a pass, spending one at a FULL doctor, and the ₹0 redeem. It's an
allow-list `('patient', 'admin')`, so a blank or unknown role fails closed.
The response is `403 {success: false, code: 'role_cannot_book', message}`.
Both apps render `response.data.message` at every call site and neither has a
global 403 handler, so old installs show the message with no app change.
**`/verify/` is deliberately NOT gated (Vishnu's call, 2026-10-09).** With
create-order closed, no new hospital order can exist. Refusing one captured
before deploy would leave money with no booking and no refund, so a test pins
that a captured hospital order still reconciles. Proof:
`payments/tests_role_gate.py`, 5 tests; the 3 gate tests are red against
`main`.

*Before #130, as written 2026-10-09 (fifth-session wrap):* App #44 (the working
gate) merged 2026-10-05 and is in vc50; the website was always correct. A
hospital on 1.5.2 can no longer see or reach booking — it now lands on its own
Dashboard | Scanner bar and is redirected off patient Home. **Every older
install, and any direct API call, still can:** `CreateOrderView` and
`VerifyPaymentView` (`backend/payments/views.py`) are `IsAuthenticated` with no
role check. The fix: refuse `request.user.role == 'hospital'` in both, with a
distinct error code the apps can render — additive only, its own PR, with the
API-contract callout `/ship` checks for (both repos call these endpoints).
Check `/verify/`'s refund path first: an order already CAPTURED by a hospital
must still reconcile or refund, not strand the money.

*History:*


**Asked for by Vishnu, and it was never written here — which is the only
reason it had not been done.** Recorded 2026-10-05 so it cannot be lost a
second time.

**The defect.** A logged-in hospital lands in the patient area for real: the
dashboard's back button goes to `/(patient)/home`, which is the patient tab
bar — Home, **Doctors**, **My Bookings**, Profile. From there it could browse
and book, and `CreateOrderView` / `VerifyPaymentView` are `IsAuthenticated`
with **no role check**, so the order would have gone through and taken real
money. **The website was already correct** (`Navbar.js` gates `my-bookings`
on `isPatient || isAdmin`); this was the app only.

**⚠️ #42 was squash-merged with only its FIRST commit, and that one does not
work.** Vishnu merged it at 00:54 IST with head `af72f6e`; the working fix
`3dd414c` was pushed to the branch 18 minutes later and never reached `main`.
**So app `main` has the broken gate right now.** The working commit is
cherry-picked onto `main` as **app #44**, unchanged. A correction is posted on
#42, whose description still describes the working version. This is the
silent-merge trap from memory, hit again: **re-check `gh pr view N` before
pushing to a PR branch, not only before writing docs.**

**The two commits:**
- `af72f6e` hid the two tabs with `href: isHospital ? null`, reading the role
  in a mount-only `useEffect`. **Vishnu tested it and reported "showing normal
  now also" — correctly.** The patient layout mounts at app launch, before
  login, and hospital login is pushed on top of it, so the mount-time answer
  was "not a hospital" for the whole session. Its source-scan test was green
  throughout. And `href: null` only hides a button; Home still pushed into the
  booking routes from seven places.
- `3dd414c` is the working fix: the role is re-read **on focus**
  (`useCurrentUser({ refetchOnFocus: true })`), and the seven booking screens
  sit inside `<Tabs.Protected guard={!isHospital}>`, which **unregisters**
  them. Home's and About's booking controls are hidden so nothing is a dead
  tap. `notifications` stays outside the guard — the dashboard opens it.

**Verified on the iOS simulator** against a test hospital user seeded into
local storage with no tokens: **two tabs, no booking control on Home**; and
with no user, the patient view unchanged. The new test goes **18/26 red**
against `af72f6e`. **Not reproduced:** the in-session path itself (log in
while the tab bar is mounted, then back) — it needs a real hospital login.
**Check that on a handset before upload.**

**What is left:**
1. **Merge app #44** — the working gate. Then it rides vc50 (item 26).
2. **The server gate — not started, and the only real control.** Make
   `CreateOrderView` and `VerifyPaymentView` (`payments/views.py:277`, `:554`)
   refuse a `role == 'hospital'` user. It is a behaviour change on a money
   endpoint installed apps call, so: additive only, a clear error code the app
   can render, and its own PR with the API-contract callout `/ship` checks for.
   **Until it exists, every installed app build — and any direct API call —
   can still place an order from a hospital account.**

**The lesson, which is item 14's again:** a test that asserts what the source
*says* can be green while the screen does the opposite. Two of today's three
app defects (#39's bundle break, #42's stale role) passed jest, `tsc` and
lint; a bundle and a simulator caught them.


### ~~30. Logout could not complete — dead on web, and loops forever on a phone~~ ✅ 2026-10-05 — app #45, #47, #48 merged; shipped in vc50

**Closed.** Web: #45. Phone: **#47 + #48**, and the fix is NOT the one-function
version sketched below — three adversarial reviews took it to a different
design, because the first version (re-entrancy flag + 8s deadline) had four
defects of its own: a DELETE slower than the deadline restarted logout every
~9s; an unregister outliving the deadline deleted the NEXT account's
DeviceToken row; a refresh landing after logout wrote live tokens back; a
second Logout tap returned before the first finished. What shipped
(`services/api.ts`):
  - **every request is stamped with a session epoch** that moves when a logout
    starts, again just before storage is cleared, and again when it ends. The
    401 handler gives a stale-epoch request no refresh, no logout and no token
    writes; a request the running logout sent itself **may refresh and retry
    but never starts a logout** (that call was the loop) — refusing the
    refresh too re-opened #38's leak for any session idle a day;
  - **`logoutUser` is single-flight** — a second call gets the running one;
  - the **8s deadline** on cleanup tasks stays, and `unregisterPushToken` skips
    its DELETE once its logout has ended.
13 tests in `services/logout.cleanup.test.ts`, each red on the code before its
fix. **That file used to send a real `POST /auth/logout/` to production on
every run** — its transport is stubbed now. **Reproduced for real on the iOS
simulator 2026-10-05:** 77 push-token attempts in ~90s, logout never finishing
— by accident: that Debug sim build has no dev-client, so it ignores
`API_BASE_URL` and always talks to PRODUCTION (no token, so every call 401'd
and nothing was written). Test a role on Expo web with a dead-port API
instead (memory: app-ui-verifiable-in-simulator). Two defects the reviews
found are NOT fixed here — items **31** and **32** in Next.

*History, as written before the fix:*


Reported 2026-10-05 as "logout button is not working, user can't logout",
by a hospital, testing through `expo start` → **the web option**. **Two
separate defects, and the reported one is not the dangerous one.**

**1. On web, every Alert was an empty function — FIXED in app #45 (OPEN).**
react-native-web 0.21.2 implements Alert as `class Alert { static alert() {} }`.
All three logout buttons (patient Profile, hospital dashboard, hospital
Profile) confirm through `Alert.alert`, so on web no dialog appeared and
`logoutUser()` never ran. All 100 alerts in the app are silent on web,
error messages included. `utils/webAlert.ts` maps them onto `window.alert` /
`window.confirm`, installed at startup on web only. The confirm text says what
OK does, so OK on the hospital token popup ("Mark as No-show") can't be
mistaken for "close". 10 tests. **Not yet run in a browser.** Phones were
never affected by this one, and it predates #38 and #42.

**2. On a phone, logout can loop forever — NOT FIXED, introduced by app #38,
and in vc49.** Three independent code reads agree, plus mine; **not
reproduced on a device**, and the adversarial reviewer agent failed on a
network error, so treat it as strongly evidenced, not proven.
  - #38 made `logoutUser` run a push-token task FIRST, and that task sends an
    **authenticated** `API.delete('/notifications/register-device/')`
    (`services/notifications.ts:186`).
  - On a dead session that DELETE gets a 401. The response interceptor
    (`services/api.ts:91`, `:103`) then calls `await logoutUser()` again, which
    sends the DELETE again, which gets another 401… Storage is only cleared in
    the outermost `finally`, which is never reached. `_retry` doesn't stop it,
    because each DELETE is a new request.
  - **A session is dead** when the refresh token is more than 14 days old
    (`settings.py:314`), blacklisted by rotation, the account is blocked, or
    there are no tokens. The user sees a Logout button that does nothing, and
    the hospital dashboard's 10-second poll starts a fresh loop every time.
  - **Before #38 this could not happen.** `logoutUser`'s only request was
    `POST /auth/logout/`, which is public, and the interceptor rejects public
    requests without refreshing (`api.ts:84-86`).
  - **Second, smaller hole from the same PR:** `unregisterPushToken` awaits
    `getExpoPushTokenAsync` (`notifications.ts:183`), which runs outside the
    axios timeout. On iOS it waits on the APNs callback with no deadline, and
    the exp.host fetch has no timeout.
  - On web neither happens: `getExpoPushTokenAsync` throws at once there (no
    `vapidPublicKey`), so the DELETE is never sent.

**The fix — one function, `services/api.ts` `logoutUser()`. Every logout goes
through it: the three buttons and the two interceptor calls.**
  (a) **Re-entrancy no-op.** A module-level `let _loggingOut = false`;
      `if (_loggingOut) return; _loggingOut = true;`, reset in `finally`.
      **Do NOT return the in-flight promise instead**: the outer call is
      waiting on that same DELETE, so it deadlocks. One investigator preferred
      a single-flight promise **plus** making the interceptor reject without
      refreshing while `_loggingOut` is set. That works too, but the interceptor
      half is not optional if you go that way.
  (b) **A deadline on the tasks**, e.g.
      `Promise.race([Promise.allSettled(tasks.map(t => Promise.resolve().then(t.run))), sleep(8000)])`,
      with a `ponytail:` comment. A timed-out unregister leaves the server's
      DeviceToken row behind (#38's original bug), which is acceptable as
      best-effort; trapping the user logged in is not.
**Test**, in `services/logout.cleanup.test.ts`: register a task whose DELETE
gets a 401, with the refresh rejecting. Assert `await logoutUser()` resolves,
`multiRemove` runs, and the DELETE runs **exactly once**. Then a task that
never settles still clears the session. **Both must go red on today's `main`
first.** Then `expo export`, then the simulator.

### ~~31. App logout has never revoked a refresh token~~ ✅ 2026-10-10 — LIVE (web #131, `42e22c0`; anonymous logout probe → 400)

**2026-10-10:** `main` (#130) merged INTO the branch, with a normal merge
commit; the guard blocked the rebase's force-push, correctly. 629 tests.

**2026-10-09: confirmed and fixed.** It was confirmed against the real view in
the test client: with no header, the old `LogoutView` 401s every call. #131
makes it `AllowAny` with `authentication_classes = []`, so a stale access
header can't 401 the revocation either, and a non-string `refresh` is a 400
instead of a 500. No client change. **Left:** merge #131 (rebasing its
CLAUDE.md baseline to 629 if #130 lands first), then the anonymous-curl probe
in the Now banner. Proof: `users/tests_logout.py`, 4 tests, all red on `main`.

*As found 2026-10-05:*

`/auth/logout/` is in the app's `PUBLIC_ROUTES` (`services/api.ts`), so it is
sent with **no Authorization header** — but `LogoutView`
(`backend/users/auth_views.py:497`) is `IsAuthenticated`. Every app logout
therefore gets a **401 and blacklists nothing**: the refresh token stays valid
for its full 14 days after the user "logged out". The website is fine — it
sends the header. Found by code reading during the item-30 review; **not yet
confirmed against a server**. The smallest fix is the backend: possession of
the refresh token IS the credential being revoked, so `LogoutView` can be
`AllowAny` (then it also works when the access token has expired, which the
web's header-based call does not). Additive — no client changes; both apps
start working on deploy. Its own PR, with a test that an unauthenticated
POST with a valid refresh blacklists it and one without a refresh still 400s.

### 32. No single-flight token refresh 🟢 — FIXED in app #49, **MERGED 2026-10-10** (`d168c27`), in vc51 (on Play 2026-10-15)

**2026-10-09.** The website already had single-flight refresh
(`src/services/api.js:47`); the app did not. #49 adds `refreshOnce`, which is
**keyed by the refresh token, not the epoch**. That way the logout's DELETE
joins a refresh already in flight (no double-spend, no leaked DeviceToken
row), while a new login's token never joins the old account's. The storage
write happens inside the shared promise, before the entry clears. **A retry
now keeps the header the 401 handler set.** The request interceptor used to
re-read storage on the retry, which would have defeated the DELETE case, and
only a test asserting the retry's token caught it. **Left:** ~~ship it in vc51~~ (shipped 2026-10-15), then open the hospital dashboard a day after logging in
(`ACCESS_TOKEN_LIFETIME` is 1 day) and confirm it stays logged in. That path
was not reproduced on a device.

*As found 2026-10-05:*

Two requests that 401 together (the hospital dashboard fires several on mount)
each POST `/auth/token/refresh/` with the same refresh token. Rotation +
blacklist-after-rotation are on (`settings.py:315-316`), so the second fails,
its catch calls `logoutUser()`, and **the user is logged out on an ordinary
expiry**. During a logout the same race can also make the push-token
unregister fail (a leaked DeviceToken row — no loop, no logout). Fix: one
shared in-flight refresh promise in the app's 401 handler, which the epoch
logic from item 30 must keep working with (the tests in
`services/logout.cleanup.test.ts` cover it). **Check the website's
`src/services/api.js` for the same pattern.**

### ~~33. 404 a pending/rejected facility's detail endpoint~~ ✅ 2026-10-15 — server LIVE (web #134), app half #51 in vc51

**Live and verified:** every unlisted hospital id 404s on detail and photos;
all 18 listed facilities still return 200. Merged before vc51, so old
installs show "couldn't load" for a non-active centre until the build ships.

**Built in full.** App **#51**: the scan-centre screen renders a 404 as "not
available" (a test on the real screen). Web **#134**: one `_hidden_from`
helper 404s a pending, rejected or `[TEST]` facility on BOTH
`/api/hospitals/<pk>/` and **`/photos/`**, which had no check at all (not in
the claim). The owner and admins are exempt, and the website client ships in
the same PR. ~~Left: merge #51 → build → rollout → THEN merge #134.~~ **The
order broke: #134 merged 2026-10-10 before any build carried #51** (app #51
is merged, `eb091db`, in no build). ~~**Left: vc51 (item 36) reaching phones.**~~ Done: vc51 reached Play 2026-10-15.
Until then a 1.5.2-or-older install opening a non-active centre shows
"couldn't load + Go back". No crash, and no list links there.

*As decided 2026-10-09:*

**Vishnu's call: 404 it, the strict way.** Today `/api/hospitals/<pk>/` gives
any anonymous caller a pending or rejected business's name, address, mobile,
landline and status, on a guessable sequential id. There is no patient data.
**The sequencing is the whole item, because the order can't be swapped:**
`src/componets/ScanCenterDetails.js` (web) and `app/(patient)/scan-center/[id].tsx` (app) fetch this
inside a `Promise.all` and render a failure state on any error, so flipping
the server first breaks those screens on installed apps.
1. **Web and app:** treat a 404 from that fetch as "this facility isn't
   available" (a calm empty state, not an error), with a test in each repo.
2. **Ship the app** and let the build roll out.
3. **Then the server:** 404 for anyone but the owner or an admin when
   `status != 'active'`, with a test, as its own PR.
Steps 1 and 2 are one session plus a build. Step 3 is small, but not before 2
is on phones.

### ~~34. `/ship`'s secrets grep can't run past the production guard~~ ✅ 2026-10-10 — MERGED (web #138)

**2026-10-10, and worse than it looked:** the step grepped `git diff
--cached`, which is EMPTY once the work is committed, so it had been printing
"clean" over nothing on every real run. #138 greps `origin/main...HEAD` with
`rzp_l[i]ve_`. Verified: it runs unblocked and catches a planted test string.

*As found 2026-10-09:*

`/ship` step 4 greps the staged diff for the literal live-key prefix.
`.claude/hooks/guard-production.py` matches **command text**, so that exact
command is always BLOCKED. Today it was replaced by grepping `rzp_` and
reading every hit. **Fix:** change the skill's pattern to a regex that matches
the same content without containing the literal (a character class around
one letter of `live`). That's a deliberate edit to `.claude/commands/ship.md`, as its
own commit. **Don't loosen the guard** — it's working as designed.

### 35. Who keeps the unrefunded provider fee on a late FULL cancellation? 🟡 LIVE 2026-10-10 (web #139, cron redeployed) — **the provider keeps it**; check `/Adashboard/payouts` after the first nightly run

**Vishnu's call: the provider.** Web **#139**: `run_daily_payouts` step 3
ledgers `CANCELLATION_RETAINED = doctor_fee − doctor_loss` for cancelled FULL
bookings, and mark-paid settles on any `DoctorLedger.EARNINGS` row (it had
left these PROCESSING forever, and the test caught it). Migration 0015 is a
no-op. **After it deploys: check `/Adashboard/payouts` the next morning
before paying anyone.** The first run ledgers historical cancelled-FULL
remainders, possibly against August's `[TEST]` FULL provider.

*The question as raised:*

**Verified by hand, not fixed, because it's policy and not a bug I can
decide.** On a `FULL` booking (doctor or scan) cancelled inside the refund
tiers, `refunds.compute_refund_split` refunds `pct × (provider_fee +
platform_fee)` and books the provider's share of that as `doctor_loss`. The
remainder of the provider's fee, `doctor_fee − doctor_loss` (40% at a 60%
tier, **100% under the 2h cutoff**), is then **never written to
`DoctorLedger`**: `run_daily_payouts` only ledgers `COMPLETED` and `NO_SHOW`.
So TokenWalla keeps money the split itself labels as the provider's. Daily
ops counts it as owed to doctors, the hospital's `payment_summary` shows it
as pending payout, and it never arrives. **Nobody is affected today:** no
real provider is on `FULL` yet.

**The choice:** (a) the provider keeps the remainder (what `payment_summary`
and its test already assume): ledger `doctor_fee − doctor_loss` on a
CANCELLED `FULL` booking, idempotently, under the existing lock, via
`ledger_owner()`; or (b) TokenWalla keeps it: then fix `payment_summary` and
daily ops to stop calling it owed, and say so in the provider terms. **Decide
before the first `FULL` provider goes live.**

### ~~36. Cut vc51~~ ✅ 2026-10-15 — **UPLOADED** (1.6.0 / vc51, from app `a415290`; October's 4th release)

**2026-10-16:** Vishnu confirmed in session that vc51 was uploaded 2026-10-15.
Its row is in app `RELEASING.md` (#59). #58 shipped in the next build,
**vc52 / 1.6.1** (Now, 2026-10-16), not in November as planned below.


**2026-10-15:** app #57 (open) records vc51 (EAS `1936f137`, FINISHED) and
says the manual upload is **still pending**. Vishnu: say which, and merge
#57. App #58 (hospital list) is in no build and waits for November.
**The text below is history from before the build.**

**⚠️ The release-cadence rule applies (set by Vishnu 2026-10-10; CLAUDE.md,
app `RELEASING.md`): at most 2 production releases a calendar month.**
**October is already 2 of 2, on repo evidence (2026-10-10, eighth session):**
vc50 was uploaded 2026-10-09, and 1.5.1 / vc45 can't predate October, because
its version bump `3001b8f` is dated 2026-10-02 and it was on Play by 2026-10-03
(the 2026-10-03 entry above). 1.5.0 also went live 2026-10-02; if that upload
was in October too, it's 3. **So vc51 in October is at least a third release:
it needs Vishnu's explicit go-ahead in the session, or it waits for November
1.** Confirm in Play Console → Release history and fix the vc45 row (and add
the missing vc44 row) in the app's `RELEASING.md`. Waiting has a cost: #134 is
live, so old installs keep the centre "couldn't load" state (item 33), and
hospitals keep getting logged out on an ordinary token expiry (item 32). Test
on `preview` / `development` only. October spent five production builds on one
release. **`play-service-account.json` is not in the app checkout**, so
`eas submit` can't run: upload by hand, or put the key in place first.

App #49 (single-flight refresh), #50 (plurals), #51 (centre 404 state, which
**gates web #134**) and #52 (dashboard: patient's name, Hold guard, delete
message). All merged by the session on Vishnu's request; the merged `main`
re-ran clean (363 jest, `tsc` 0, export OK). Run the full build checklist from item 26. **Check on the device:**
the hospital dashboard the day after logging in stays logged in (#49), and a
for-someone-else booking shows the patient's name (#52).

### 37. Submit `centre_cancellation` to Meta ✅ — **Active** (seen in WhatsApp Manager 2026-10-16)

Row confirmed in Manage Templates: Utility, English, the exact §18 body, 6
samples. No code change needed; #132 already sends it. Seen **Active** on
2026-10-16, along with item 9's three (`centre_payout`, `centre_new_booking`,
`appointment_prep`). Every one of the 18 templates on the **Tokenwalla**
account (WABA `973395062366160`) was Active that day. The account picker
defaults to "Test WhatsApp Business Account", which holds only the old
August set, so switch accounts before reading any status.

*As planned:*

Web #132 picks `centre_cancellation` for a cancelled scan. Until Meta approves
it, a centre gets no cancellation WhatsApp, the same state as
`centre_new_booking`, and the push still fires. The paste-ready body and
samples are in `WHATSAPP_TEMPLATES.md` §18. The bare-`{{` typing method from
item 9 applies. While there, check whether item 9's three (`centre_payout`,
`centre_new_booking`, `appointment_prep`) ever left "In review".

### 38. Small follow-ups found 2026-10-10 🟢

- **A hospital can't hide a departed doctor who has history.** #135 rightly
  refuses the delete, and Unavailable is the only off switch, so the doctor
  stays listed as Unavailable. A "hide from listing" field would be a new
  nullable/boolean column plus a list filter.
- ~~**`src/componets/ScanCenterDetails.js` is entirely English.**~~ ✅
  **2026-10-10 — LIVE (web #144, `48a8945`; site bundle `main.24992fc9.js`).**
  The page and its `ProviderAboutPanel` are in hi / te / kn, under
  `centreDetails.*` (whole sentences per kind) and `providerAbout.*`. Days and
  date chips go through `Intl`, and the call link uses `<Trans>`. Four agent
  reviewers (one per language, plus one for completeness) found no high
  issues and confirmed the money lines. `ScanCenterDetails.i18n.test.js`
  renders it in each language and checks text **and** aria/alt/title; it was
  red-checked 6/6 against the old components. `setupTests.js` now
  initialises i18n for every test. **Left:** a native speaker skimming the
  Telugu.
- **The CLAUDE.md test-count line conflicts on every parallel PR.** Seven did
  today. Consider moving the number out of CLAUDE.md, or bumping it only in
  the wrap PR.
- **The website's MyBookings and Payment pages are English only too**
  (neither imports `src/i18n`), found by item 24's sweep and never carried
  here. Payment is where Telugu matters most. One page per slice.
  ~~DoctorsDetails~~ ✅ 2026-10-12, web #148, live (`4a17398`): 60
  `doctorDetails.*` keys in all four languages, 7 tests, and the "Too soon"
  badge now reads "booking closed". Reuse #144's pattern:
  whole sentences per kind, `<Trans>` for embedded links, and a render test
  in each language that checks text and attributes.

### ~~39. `NUM_PROXIES` defaulted to 1 in code while prod runs 2~~ ✅ 2026-10-10 — LIVE (web #143, `b8d7243`; `/health/` → `b8d72432`, `num_proxies: 2`; #111 closed)

**2026-10-10 (eighth session), at Vishnu's go-ahead in the session.** #143
is the code half of #111, re-cut onto `main` `7041ea4`. #111's docs half
(the 2026-10-02 wrap) is superseded and was the only part that conflicted.
**Close #111 once #143 merges.**

The default only bites if the Railway variable is ever deleted, but then it
would silently put every per-IP control (the OTP send burst, the 2000/day SMS
ceiling, the anon rate, the `ADMIN_SETUP_KEY` guard) back on Railway's
rotating edge, the item-16 breakage. `ThrottleIdentSpoofTests` also modelled
the wrong topology (real client rightmost) and passed only because it ran
against the default. **Proof:** at `NUM_PROXIES=1`, 5 of 7 spoof tests fail; at
3, the new pin fails; at 2, 7/7 pass. 664 backend (2 skipped), 164 web, 0
`graph.facebook.com`, no migration, no API change. **Live premise checked**
(public `/health/`, read-only): prod on `7041ea4e`, `num_proxies: 2`, three
reads give one ident, and a forged `X-Forwarded-For` doesn't move it. So the
merge changes nothing for live traffic. **After merge:** `/health/` shows the
merge SHA and still `num_proxies: 2`, and `/api/payment/pass/` still says
`enabled: true`.

### ~~40. `feat/booking-chat`: a whole feature on a branch with no PR~~ ❌ DROPPED 2026-10-29 — Vishnu's call

**Found 2026-10-10 by the pending-work inventory.** `origin/feat/booking-chat`
is 9 commits from 2026-10-04: 35 files, +3,566/−50. It adds patient ↔ hospital
messages on a booking (`/api/bookings/<pk>/messages/`, additive), a
first-message thank-you, the backend half of a provider-account lockout, and
a WhatsApp reply. It also has a website Footer fix ("a hospital account was
still offered Patient Login, Register and My Bookings", `62c81ff`). That
branch used ROADMAP numbers 29/30, which `main` later reused for other work,
so **`main`'s ROADMAP had no trace of it.** No PR was ever opened.

**Do not merge it as one piece.** Merging `main` into it conflicts in 6 files,
including `payments/views.py`, and its `notifications` migration `0014`
collides with `main`'s `0014_whatsapplog_centre_cancellation`. **Vishnu's
call:** revive it (as sliced PRs, migrations renumbered, `/ship` on each), or
drop it. If dropped, first check whether `main`'s hospital-nav work (web
#129, item 29) already covers the Footer fix, and cherry-pick it if not.

**Decided 2026-10-29: drop it.** Vishnu answered "Drop it" when asked. Nothing was deleted: `origin/feat/booking-chat` still exists, and
removing it is his say-so. **Still open, small:** the Footer fix (`62c81ff`). `src/componets/Footer.js` on `main` has no role check (it
shows the *Hospital Login* link and nothing that hides patient links from a hospital account), so the bug the fix names may still be
there; check it in a browser as a hospital, then cherry-pick `62c81ff` as its own PR if it is.

### ~~41. ROADMAP status drift found 2026-10-10~~ ✅ 2026-10-17 — CLOSED (web #170 + #171, app #62)

**2026-10-17: every ROADMAP bullet below is fixed**, each re-checked against git, gh and the code first. So are items 32, 33, 42, 46 and 48, which had drifted since (vc51 and vc52 both reached Play), and `WHATSAPP_TEMPLATES.md` §8–10, which now carry 4b's 2026-08-18 handset verification. #50 "in vc51" became true when vc51 shipped. **The last two bullets (stale code comments, small code gaps) landed the same day:** web #171 (`9067cb4`, live) and app #62 (`bd3c050`; a comment only, so nothing waits on a build).

The 2026-10-10 inventory checked every status line in this file against
git, gh and the code. This wrap fixed the header, the Now banner, items 14b,
32, 33 and 36, and placed items 31–41 back under **Now**. **Still wrong, as
written** (each verified against the repo):

- **"App awaiting a build" headers for items 25, 27 and 28 are stale:** app
  #30, #35, #39 and #40 are all ancestors of `14d888a`, so they are in vc50.
  Item 28 at ~3590 cites `fcedad1` (#39's branch head, not its merge), and at
  ~4050 says #50 is "in vc51", which hasn't been built.
- **Item 19** is 🟡 with every row ✅. The two never-audited dimensions
  (Hdashboard, scans) were audited 2026-10-10, but the table doesn't say so.
- **Item 14**: it says the `PASS_ENABLED` default "is still True" (settings.py
  defaults to `False`). It says "nothing is on sale" in two places (it's ON).
  It quotes a v1 web `passOffered` gate requiring `SERVICE_ONLY` (current
  `Payment.js:142` has none). **14d** is headed ✅ but its body says "PR open"
  (#60 and #61 merged 2026-09-07). **14c** says no phone has the app (vc50 is
  live).
- **Item 24**: "6 bugs … all in open PRs" (#86–#91 all merged), and "iOS
  Simulator blocked: Xcode not installed" (it is installed and selected).
- **Item 8** says FULL scan collection is refused with a 409, but slice 11 and
  `_create_scan_order` say both modes are live. **Items 10 and 11** say
  "unbuilt on the app" (shipped in 1.4.0).
- **Item 4c** calls guard `dc865e9` "local, unpushed" (it's on `main`,
  `razorpay_utils.py:65-76`). **Item 4b** says §8–10 reached a handset, but
  `WHATSAPP_TEMPLATES.md` §8–10 still say "not yet sent to a handset".
- **Item 1**'s table shows app #5 open (merged 2026-08-16), and
  `chore/eslint-dead-dep` as unmerged (its diff vs `main` is empty).
- **Done already, still reading as open** in the backlog under **Next**:
  docs-wrap PRs (#83 and #85 closed, #103 merged); `gh` auth (works on both
  repos); "Slice 10 has no app half" (the app calls `/bookings/<id>/reports/`,
  in vc50); `/ship`'s secret scan (item 34); the signup-error bullet (web
  #94 and app #27 merged 2026-09-16); "no screen tests in the app" (three
  render tests, 363 jest); the guard's `origin/main` false positive (item 18).
- **Stale code comments, not ROADMAP:** `settings.py:455-459` still calls
  `centre_payout`, `centre_new_booking` and `appointment_prep` "In review" and
  `centre_cancellation` "NOT submitted". The `users/auth_views.py:126-128`
  docstring says "no shipped app build sends the token yet". The app's
  `Huser.tsx:290-292` says ticked capabilities "go live with the account".
- **Small code gaps found with it:** `send_test_whatsapp` has no sample
  params for `pass_expiring` (use #141's approved shape) or
  `doctor_running_late`. The `_handle_reschedule` 409 message still says the
  fee "has not been used".

### ~~42. Hospital signed-in devices~~ ✅ 2026-10-12 — LIVE (web #146, `f3dd333`; `/health/` → `f3dd3330`); app half #54 in vc51 (on Play 2026-10-15)

Vishnu's request: a hospital (one shared login) sees how many devices are
signed in and can sign them out. Decided in session: **hospitals only; sign
out one + sign out all others** (no device cap, no rename); **a password reset
signs every device out**, including the one doing it (Change Password is the
anonymous OTP reset, and both clients already land on login after it); **no
new-login alert; existing hospital logins sign in again once** (a no-`sid`
hospital refresh is refused, so nothing older can outlive a sign-out).

- **Backend:** `users/sessions.py`; `LoginSession` (`users/0004`) and
  `DeviceToken.session` (`notifications/0015`), both additive. `GET
  /api/auth/sessions/`, `POST …/<id>/revoke/`, `POST …/revoke-others/`. The
  `sid` claim is checked on every request and on refresh. Logout and both
  resets end sessions; a signed-out device's push rows are deleted.
- **Web:** `src/hospital/SignedInDevices.js` on `/Hprofile`; `getLoginPath()`
  now sends a device kicked from `/Hprofile` to `/Hlogin`.
- **App:** `components/SignedInDevices.tsx` on hospital Profile; the hospital
  login sends `device_name` (native only).
- **Rule for later sessions (also in CLAUDE.md):** mint hospital tokens only
  via `issue_tokens()`. A plain `RefreshToken.for_user(hospital)` can't
  refresh.
- **Open:** (a) prove the migrations ran: one real hospital login (Now #1).
  (b) Play Data safety question (Vishnu-only list). (c) A kicked **app**
  device lands on the patient `/(auth)/login`. It works (that screen accepts
  hospitals), but `/(hospital)/login` would be clearer: a tiny app change,
  any release. (d) `LoginSession` rows are never pruned. Fine at this
  volume; add a purge if it ever matters.

### ~~43. Blocking a hospital didn't sign its devices out~~ ✅ 2026-10-12 — LIVE (web #151, `51c7528`; `/health/` → `51c75280`)

Found 2026-10-12 reviewing #105. `BlockUserView` blacklisted refresh tokens
but never called `revoke_sessions()`, so a blocked hospital's `LoginSession`s
stayed live and its `DeviceToken`s stayed registered. `push_to_hospital`
doesn't filter on `status`, so the blocked account's tablets kept getting
pushes with patient names.

- **Fix:** one `revoke_sessions(user)` call on block. It only deletes
  `role='hospital'` push rows, so **a blocked patient keeps pushes about
  their own bookings** (a refund, a cancellation). That's deliberate, and a
  test pins it. Unblocking doesn't restore sessions: the hospital signs in
  again.
- **Proof:** 2 tests in `users/tests_sessions.py`; the hospital one is red
  on the old view. 684 backend (2 skipped) / 184 web, 0
  `graph.facebook.com`, no migration.
- **Review:** Codex asked to wrap the block in a transaction. Declined on
  the thread: `push_to_hospital` never reads `status`, and a concurrent
  push sees the token rows until the delete commits either way. A push
  already in flight at the moment of the block is the one unavoidable send.
- **#105 conflict resolution:** in `BlockUserView.patch`, keep both lines:
  `_revoke_all_tokens(user)` then `revoke_sessions(user)`. #105's
  `DeleteUserView` is patient-only, so it doesn't need the second.

### ~~44. The Django admin can block a user and skip all of item 43~~ ✅ 2026-10-15 — LIVE (web #153 → `c585666`)

`users/admin.py` exposes `status` on the User change form, with no
`save_model` override and no signal. Blocking from `/admin/` skips the
refresh-token blacklist **and** `revoke_sessions()`, so a hospital blocked
there keeps refreshing tokens and getting pushes with patient names. It
predates #151. A separate session (started from this one's task card) is
routing the admin save through the same cleanup, with a test. **That's PR
#153, opened 2026-10-12, not yet reviewed.**

**2026-10-14:** `main` merged in (`5c8718e`). The `BlockUserView` conflict
with #105 is resolved onto **one helper**: `sessions.sign_out_everywhere`
replaces #105's `auth_views._revoke_all_tokens`. `BlockUserView`,
`DeleteUserView` and the admin's `save_model` all call it. #105's
`deleted` refusal and `DeleteUserView`'s `device_tokens` delete are kept.
Review change: the admin hook fires on any non-`active` status, not just
`blocked`. `status` is a free-text box there, and the auth layer refuses
everything but `active`, so a typed `Blocked` used to skip the sign-out.
Test red-checked against `== 'blocked'`. 717 / 191, 0 `graph.facebook.com`.

**Still open, low:** typing `status = deleted` on that form now signs the
user out, but skips `DeleteUserView`'s anonymisation (name, mobile,
`is_active`). The fix, if wanted: make `status` read-only in the admin
(block/unblock through `/Adashboard`), or give `User.status` choices
(`active` / `blocked` / `deleted`, the only values the code writes; a
choices-only migration, no SQL, but prod rows typed by hand may hold
other values, so Vishnu checks first). Until then, delete through `/Adashboard`, not the Django admin form.

### 45. What the #105 / #102 reviews left open 🟢 — decided 2026-10-12

A 3-lens review of #105 and a 2-lens review of #102, each with an
adversarial verifier, ran on the merged diffs. The fixes that went in are in
item list 6 above. These were found, confirmed, and **deliberately left out**:

- **Deleting a *blocked* patient lifts the block** (#105, medium). The scrub
  frees the mobile, and `/register/` only checks that no row holds it, so the
  same person can sign up again straight away as an active user. A reviewer
  reproduced it (register → 201, `status: active`). The confirm prompt says
  "they can never sign in again". **Vishnu chose not to fix it in #105.**
  Until then: block an abuser, don't delete them. Fix if wanted: refuse
  delete while `status == 'blocked'` (`DeleteUserView`, ~5 lines + a test).
- **A delete during an in-flight checkout** (#105, low). The open-booking
  guard counts `Booking` rows, which exist only once `/verify/` runs. Delete
  in those seconds and the payment is captured with no booking. Recovery is
  a manual refund from the Razorpay dashboard. A real fix touches `/verify/`.
- **The admin toast doesn't wrap** (#105, low). The 409 reason runs off both
  edges at phone width. CSS only.
- **Receipt cosmetics** (pre-existing in `BookingReceiptView`, now visible
  because #102 shows the receipt):
  - A `SERVICE_ONLY` receipt says "Doctor Consultation Fee ₹0.00" and never
    mentions the clinic-payable fee. `Payment.offline_doctor_fee` exists for
    exactly this.
  - Scan and blood-centre bookings are labelled "Doctor Consultation Fee".
  - The booking card shows the rounded `Booking.amount` (₹25) beside a
    receipt that says ₹25.37.
- **Pre-split payments now get no receipt at all** (#102's 404). If one of
  those patients asks, a receipt has to be issued by hand.
- **No refund line or credit note** on a cancelled booking's receipt. The
  receipt is correct as a record of what was captured; a credit note would
  be a new feature.
- **`ReceiptModal` is English-only.** Translate it along with MyBookings
  (item 38).

### 46. Priority booking — pay to be called first in your slot 🟢 — LIVE 2026-10-13 (web #156 → `7ab67b6`); app #55 (`de0edd0`) in vc51 (on Play 2026-10-15); **off everywhere until a hospital switches it on**

Vishnu's idea, scoped in session 2026-10-13. A hospital sets a **priority fee
per doctor** (₹20–₹200, 0 = off) and **priority seats per slot** (default 2).
A patient ticks "Priority booking" at checkout and is called first within
their slot. Decisions taken in the session:

- **TokenWalla adds 5% on top, paid by the patient (item 86, 2026-11-26).**
  The hospital still keeps all of its fee; the seat's add-on is rounded to a
  whole rupee (₹50 seat: ₹59 → ₹62).
- **The hospital keeps the fee.** It's folded into the provider's online
  `Payment.doctor_fee`, so the ledger, refund tiers, late-cancel retention and
  mark-paid pay it out unchanged. A `SERVICE_ONLY` doctor with priority on
  therefore *is* owed a payout, so switching it on needs payout details.
- **GST: 18% on the priority fee, charged to the patient, filed by
  TokenWalla** (Vishnu's call over "exempt like the consultation fee"). Worth
  a word with the CA alongside the scan-price question: it's TokenWalla
  charging GST on money that goes to the hospital.
- **The queue now sorts by slot time → priority → booking time,
  everywhere** (`bookings.utils.queue_sort_key`). Before this it was booking
  time across the whole day, so a 5 PM booking made yesterday showed as #1
  ahead of today's 9 AM patients. That changes the position *every* patient
  sees, not only priority ones.
- **Not on the ₹0 pass redemption** (`RedeemPassView`): no checkout to carry
  the fee. Pass purchase + priority and FULL-doctor redemption + priority work.
- **No global kill switch.** Each doctor's `priority_fee = 0` is the off
  switch. A `PRIORITY_ENABLED` flag would need its own row in CLAUDE.md's
  table, as its own commit.

**The app (app repo `feat/priority-booking`, `fa6e6ae` + `923fa8e`):**
checkout toggle (en / hi / te / kn), hospital Edit Doctor fields, ★ queue
badge, My Bookings badge. Every new field is absent on an older backend and
then nothing shows, so app and web can merge in either order. Old installs
never send `priority`, so nothing breaks; their hospital queue already shows
the new order because it renders the server's `waiting` list as-is.
**October's app releases are 2 of 2 (item 36), so the app half rides
November's first build unless Vishnu says otherwise.**

**Verified 2026-10-13** against a local throwaway-key API (no request left
localhost): web + app checkout show ₹525.37 → ₹584.37 with priority; the app
in Telugu; both hospital queues order 10:30 → 11:00 priority (booked last) →
11:00 normal, with the badge; both Edit Doctor forms load the setting, and
the web form's save round-trips. A 3-lens review + adversarial verifier
(4 agents) confirmed 3 defects, all fixed with red-checked tests in `12eac25`
/ `923fa8e`: a paid priority booking couldn't be rescheduled once the
hospital switched priority off; removing payout details later locked every
doctor edit; some checkout labels omitted the seat. **Left open:** the
payment-details endpoint still lets a hospital remove the payout rail while
priority is on — the ledger holds that money (same as an unguarded `FULL`
doctor today) rather than losing it.

**Demand caveat (item 7):** priority only sells where there's a queue to
skip. Turn it on for a busy pilot doctor first, not everywhere.

**Live, verified 2026-10-12 ~20:10 UTC:** `/health/` → `7ab67b61`; the
public `/api/doctors/` serves `priority_fee` / `priority_per_slot` /
`priority_fee_breakdown` (so `doctors/0017` ran) and **no doctor sells
priority yet**. Vercel built `7ab67b6` for production; the site serves
`main.2815dfcf.js`, with the checkout in chunk `241.a8bf77da`, My Bookings
`631.05a4df9e`, hospital dashboard `701.848e36b5`. The other two migrations
are Now #2. **Still open:** a pilot doctor + the CA question (Now #8); the
payment-details guard above; vc51 (item 36).

### ~~47. The website on a phone~~ ✅ 2026-10-15 — LIVE (web #158 → `eb4cd94`, #159 → `c9751da`)

Vishnu: "mobile responders are not feels good… check every page". Every route
was measured in a real browser at 320 / 375 / 768px as each role (logged
out, patient, hospital, admin), fixed, and re-measured: **54 page loads, none
scrolls sideways or has anything past either edge.** Desktop unchanged.

- **Live bugs it fixed:** `--gray-700` was used in 20 places and never
  defined, so the **phone menu button's bars were transparent (an invisible
  menu) on every page**. Below 800px the **admin sidebar was hidden with no
  replacement** and every admin page scrolled sideways (`.adb-main` had no
  `min-width: 0`). The **doctor page cut off its date picker, slots and
  booking summary on the left** below 960px (`1fr` couldn't shrink below the
  date strip; `direction: rtl` spilled it left).
- **Hospital dashboard (#158):** one-row header, stats and tabs in single
  rows, Call | Hold | Scan on one row, On Hold above Completed, even pill
  grids (Bootstrap's `.d-flex !important` had been beating the mobile grid
  rules), the sticky Save bar spans the form, the Payments tab's table
  becomes cards. Token chip beside the name and dark text on the yellow/cyan
  headers apply at every width.
- **Everything else (#159):** admin phone nav strip + Users / Reports /
  Payouts / Support as cards; My Bookings card restacked; tap targets 40–44px
  (menu, password eye, footer links, back/share, checkboxes, chips).
- **Left, low:** the hospital dashboard's doctor cards are still about a
  screen tall each on a phone (the banner). A few of #159's tap-target fixes
  sit in each page's own phone block (600 / 720px), so 601–767px tablets keep
  the desktop sizes there.

### 48. App: Home "Hospitals" stat → hospital list → hospital page 🟢 — app #58 (`1ece14f`) in vc52 (on Play 2026-10-16)

Vishnu's ask. Tapping the "18 Hospitals" stat on the app's Home opens a list
of live hospitals; a hospital opens its page (banner, hours, call / map, its
doctors, About panel); a doctor opens the normal booking page. Reads existing
public endpoints only (`/hospitals/`, `/hospitals/<id>/`,
`/doctors/?hospital=<id>`), no API change. New routes sit under the
patient-only guard (pinned in `roleGating.scan.test.ts`). 372 app jest.

- ~~**Rides November's first build:**~~ It rode vc52 (1.6.1, on Play 2026-10-16), which was cut for it.
- **Left, low:** the "18" is hard-coded in both repos (`HomeScreen.tsx`,
  `Hero.js`) while the list shows however many hospitals are live. The
  website's stat isn't clickable (app only, as Vishnu chose).

### 49. WhatsApp: priority confirmation + a "Book again" link 🟡 — LIVE but **inert** (web #164 → `d8e4505`); **both templates Active at Meta (read 2026-10-27); the Railway switch-on is Vishnu's**

Vishnu's ask, scoped 2026-10-16. He chose:
- **Priority:** the patient only gets a PRIORITY confirmation to show at
  reception. The hospital alert is unchanged.
- **Link:** the provider's existing public page, on **every** confirmation.
- **Wording:** neutral, so Meta should keep it Utility.

`send_booking_confirmation` picks `WHATSAPP_TEMPLATES.md` §20 for an
`is_priority` booking, and §19 for the rest. Both take §3's six params plus a
URL-button suffix (`doctor/<id>`, `scan-center/<id>`). No API change, so
nothing to mirror in the app.

- **Submitted 2026-10-16** from Vishnu's Chrome at his request, on the
  Tokenwalla account. Both rows are in the list as Utility, **In review**,
  with the body read back exactly, footer `TokenWalla`, and a `Book again`
  dynamic URL button `https://www.tokenwalla.com/{{1}}` (sample
  `…/alldoctor`).
- **Inert until Vishnu acts:** both settings default blank, and blank keeps
  sending §3 unchanged. **Left:** once each is Active, test-send it, then set
  `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK` / `WHATSAPP_TEMPLATE_PRIORITY_CONFIRM`
  on Railway (steps in §19–20). If review moves either to Marketing, edit out
  the family sentence and resubmit; don't accept Marketing.
- **Both Active, read 2026-10-27:** WhatsApp Manager, Tokenwalla account
  (`973395062366160`, not the Test account): `booking_confirmation_link` and
  `priority_booking_confirmation` read **Active – Quality pending**, category
  **Utility**, last edited 16 Oct. Nothing was resubmitted. The test-send and the
  two Railway variables above are still to do, and they are Vishnu's.
- **Reach:** §20 fires only once a hospital sells priority (item 46: none
  does yet). §19 reaches every patient who books.

### 50. Front-desk walk-in token 🟢 — LIVE on the website 2026-10-16 (web #165 → `fae1f18`); app #60 merged, **shipped in app 1.7.0 / vc53**; **the button was removed 2026-10-26** (web #202 → `8a0e04f`, app #74 → `3d3b20f`; `POST /api/bookings/walk-in/` stays for installed apps)

> **2026-11-20: back behind a Railway flag (Vishnu).** `WALK_IN_ENABLED` (default off) decides whether the website's hospital queue
> shows *Add walk-in*; the queue response carries `walk_in_enabled`. The form is restored as it was before #202. The endpoint was
> never removed and still answers installed apps whatever the flag says. App button: built behind the same field in app #133 (waiting
> for merge); it ships in December's first release, since November is over its release count. Use: switch it on for a pilot desk (Sri Sarwodhaya first) so paper walk-ins
> get a TokenWalla token; that is also what unparks item 84 (Share my queue).

The "5-second front-desk token generator" pitched to the Hindupur pilots
(memory: hindupur-pilot-targets). Until now a walk-in doctor only showed "no
online booking". Scoped 2026-10-16; Vishnu chose every recommended option:

- **Account:** find or create the patient by mobile. A new one is
  password-less and claimable by OTP login, which `LoginView` already
  accepts, so no sign-up change was needed. Every existing queue message
  reaches them with no walk-in special case.
- **Slot:** the desk picks one, defaulting to the latest already started.
  Walk-ins count toward `max_per_slot`. A full slot returns `409 slot_full`,
  and the desk can **Add anyway** (`override_full`). A doctor with no slots
  queues walk-ins as `Walk-in` with no cap.
- **Doctors only** in v1. Scans come once one hospital uses it daily.
- **WhatsApp consent:** a checkbox, ticked by default. A new account stores
  it as `whatsapp_opt_in`. An existing account keeps its own setting.

`POST /api/bookings/walk-in/` is hospital-only and **additive**. The booking
is ₹0, CONFIRMED, today, with `reminder_sent=True` and no Payment, so
`run_daily_payouts` settles it at ₹0. That's tested on a `FULL` doctor. It
takes the same doctor-row lock as the paid paths, minus the 2h online cutoff.
The confirmation goes out through `_whatsapp_async`, so it carries item 49's
Book-again link once those templates are live. No hospital or doctor
new-booking alert, because the desk made it.

- **Verified locally on both clients** (website and the app on Expo web)
  against a throwaway-key API. Each issued a token, the row appeared in
  Waiting on both, and `WhatsAppLog` stayed flat with consent unticked. The
  test rows were removed afterwards.
- **Shipped:** web #165 → `fae1f18`. `/health/` → `fae1f188`, CI green.
  An unauthenticated POST to the route gets 401, while a made-up route gets
  404. The form is in the live chunk. App #60 is merged and **shipped in app 1.7.0 / vc53**
  (built 2026-10-24).
- **Left:** a walk-in badge in the queue (it reads as a ₹0 booking) and
  scans. Add either only when a pilot asks.

### 51. QR scan auto-confirms a correct booking 🟢 — LIVE on the website 2026-10-16 (web #167 + #168 → `785101e`); app #61 merged, **shipped in app 1.7.0 / vc53**

Vishnu's ask: when the hospital scans a patient's QR and everything is
right, mark them in without the confirm tap. Scoped by questions in
session. He chose:

- **"Correct" = this hospital, dated today, still waiting.** The server
  already refuses another hospital (403). The client checks the date
  (device-local) and `CONFIRMED` / `ON_HOLD`. Early arrivals for a later
  slot still go straight in. Any other date keeps the manual button, with
  "Booking is for <date>, not today".
- **Some hospitals scan at the doctor's door, some at reception.** At
  reception a scan means "arrived", and an automatic In Consultation sends a
  "you're next" WhatsApp and shows the patient as with the doctor. So there
  is a **per-device switch** on the scanner screen (`tw_scan_auto_confirm`:
  localStorage on web, AsyncStorage on the app). **Default ON is Vishnu's
  call**, knowing every reception device must untick it.
- **After a confirm the green card clears itself in 3 s.** On the app the
  camera reopens if the scan came from it. The last token stays remembered,
  so the same QR still in view isn't re-read as "Already Attended".

**No backend or API change:** the client calls the existing `GET` then
`POST /api/bookings/scan/<token>/`. The server's 409 still stops a double
scan from sending a second queue-advance WhatsApp.

- **Shipped:** web #167 → `c1039b6` (auto-confirm + hint), then #168 →
  `785101e` (switch + 3 s clear). #167 merged four minutes before the switch
  commit was pushed to its branch, so for ~14 min production auto-confirmed
  with no off switch. `/health/` → `785101e4`; the switch is in live chunk
  `655`. App #61 → `71da461` **shipped in app 1.7.0 / vc53**, so the app
  scanner auto-confirms too.
- **Tests:** web +3 (199): today → POST with no tap, card clears in 3 s;
  switch off → no POST; tomorrow → no POST + hint. App +3 (380), rendering
  the real screen. Red-checked against the old scanner on both. The switch
  was seen on the website (1280 and 375 px) and on Expo web. **Not run
  against an API:** a local scan POST sends a real WhatsApp.
- **Left:** reception devices untick the switch (Now #1). A slot-time
  window or a beep only if a hospital asks.

### 52. Doctor late: a 3-hour timer, "arrived", and a reason 🟢 — LIVE on the website + API 2026-10-20 (web #174 → `5f5487d`); app #63 merged the same day, **shipped in app 1.7.0 / vc53**; follow-ups all merged (web #176 / #177, app #64 / #65)

Vishnu's ask: when a doctor is late or not yet in, paid-token patients should
be told, and the 10/15/30/45/1 h buttons should become a timer up to 3 hours.
Scoped by questions in session. He chose: a **duration timer** (not a clock
time, not a live countdown); an **"arrived" message**, a **reason** and a
**still-late re-ping**; **push now, WhatsApp later**; **backend + web first,
app after**.

- **Backend (`doctors/views.py`):** `set-delay` takes 0 or any multiple of 5
  up to 180, replacing the closed set. Every old preset is a multiple of 5, so
  installed apps still work with no change; pinned by a test. New optional
  `reason` (`surgery` / `emergency` / `on_the_way`): a **closed set**,
  because the text lands on patients' phones, and an unknown value is a 400.
  New `POST /api/doctors/<id>/arrived/`: clears the flag with a compare-and-set
  `UPDATE ... WHERE running_delay_minutes > 0`, then pushes today's `CONFIRMED`
  patients. A second tap, or a doctor who was never late, announces nothing.
  **Push only**: no approved WhatsApp template, so the draft is §21 of
  `WHATSAPP_TEMPLATES.md` (not submitted, no sender).
- **No new thread and no migration:** arrived rides
  `_dispatch_doctor_delay_notifications(..., arrived=True)`, so the existing
  patch target and CLAUDE.md row cover it. The reason was push-only at first
  (stored later: see **Reason on the banner** below). The WhatsApp template has
  no slot for it and stays at raw minutes (180 reads "about 180 minutes late").
- **Web (#174 → `5f5487d`, `/health/` → `5f5487d8` the same day):** the dashboard card's 6 buttons became a slider (5 to 180, step 5)
  with − / + buttons, a reason select, and **Notify / Update patients ·
  Arrived · Clear**. Clear stays silent (for a mistaken tap); Arrived is the
  one that tells patients. The patient banner reads "~1h 30m late".
- **"Still late" is the manual Update button:** sending again re-pings by
  push; WhatsApp's 15-minute guard still absorbs a same-or-smaller repeat.
  Nothing re-pings on a schedule: that needs a new Railway cron, and Vishnu
  hasn't asked for one. Say so if he wants it.
- **App half: built and MERGED (tokenwalla.app#63, 2026-10-20 09:27 UTC), no build made.**
  `app/(hospital)/(tabs)/dashboard.tsx`: − / + and quick buttons 15m/30m/1h/2h/3h
  (no slider: RN has none, and a native package would force a native rebuild),
  reason chips, Notify/Update · Arrived · Clear; `utils/formatDelay.ts` is a
  copy of `src/services/formatDelay.js` with the same cases tested. **Shipped in app
  1.7.0 / vc53**; the backend it needs was already live. Jest 399, red-checked.
  Merging is not a deploy.
- **An adversarial review of the app branch found things in #174 too.** Three
  reviewers and a skeptic per finding: 13 raised, 7 confirmed. Fixed: the
  **Arrived toast claimed "N patients notified"** though Arrived is push-only
  and N counts every confirmed booking (walk-ins and website-only patients
  included): the copy now says app users were notified and WhatsApp-only
  patients were not (this PR, and app#63). **Known gaps, as found, and what became of them (2026-10-20, later session):**
  1. **The in-app notification panel kept only the first delay push per
     booking** (`appId: delay-{booking.id}` was constant; `insertNotification`
     drops a repeated id). **Fix open: web #176**: the id is now
     `delay-{id}-{minutes}-{reason}`, so 30 min then 2 h shows both and an
     identical repeat still collapses. **Still open, deliberately left:**
     `arrived-{booking.id}` is one id per booking, so a second Arrived the same
     day (late, arrived, late, arrived) is missing from the panel; the OS banner
     still fires. Rare.
  2. **A delay draft outlived an external clear.** **Fix open: app #64**: a draft
     records the server minutes it began from and is ignored once those move
     (no refetch erasing a half-edited timer); our own Notify re-bases it so the
     reason stays picked. Needs a build to reach staff: November.
- **Reason on the banner. Open: web #177 + app #65.** New additive column
  `Doctor.running_delay_reason` (migration 0018, `db_default=''`, so old code
  can still insert a Doctor between Railway's migrate and deploy steps). Set by
  `set-delay`; cleared by Clear, Arrived and the nightly reset. The doctor
  record gains read-only `delay_reason` (patient text, `''` unless a delay is
  on); both banners read "…~1h 30m late (in surgery)." and are unchanged when it
  is absent. **Decision for Vishnu:** that text is on the *public* doctor record,
  so anyone can read "attending an emergency" for a doctor while a delay is on
  (the minutes were already public; booked patients already get it by push).
  If that is too open, move it behind the booking before #177 merges.
- **Not done, in order:**
  1. **Submit `doctor_arrived`** (§21; the body, category and sample values are
     ready) and wire `send_doctor_arrived_alert` into the `arrived=True`
     branch. It is what lets WhatsApp-only patients hear the doctor arrived.
     Do not wire the sender before Meta marks the template Active.
  2. A scheduled "still late" re-ping needs a new Railway cron; not asked for.

### 53. The 2026-10-24 batch: eight asks, eight slices, one per session 🟡 — slices 1, 2a, 2b, 3 LIVE (web #181, #183, #184, #186 → `69e868e`); slice 4 LIVE (web #200 → `eb11985`)

Vishnu pasted eight asks in informal English: blood-centre home sample
collection and "location update", a test search box, per-test timing, a
"book 1 or 2 days ahead" setting, token instructions, an "all days" button plus a
common time button, a tighter hospital queue, and scan auto-accept. Scoped by
questions in session, after a read-only map of the code by four agents.
**Order chosen: quick wins first.**

What the map found, so nobody re-derives it:

- **Ask 8 is item 51 and is already live on the website.** Nothing to build;
  he chose "nothing more". The app half shipped in app 1.7.0 / vc53.
- **There is no doctor login.** "Doctor dashboard" and "all dashboards" are
  the hospital dashboard, web and app: four schedule pickers (doctor form and
  test form, in each repo). The app doctor form already has a days Select All;
  the other three do not. None has a time-range button.
- **`days` is not enforced at booking.** The server checks only that the slot
  string is in `slots`, and both date strips are the next 7 days regardless.
  There is no *maximum* advance window anywhere, only the minimum
  `booking_cutoff_hours`.
- **Nothing exists for home collection:** no address on User, Booking or
  Payment, no centre flag. A centre can already edit its address and map pin on
  Profile; the listing's "Near me" picks a city name and never sorts by distance.
- **Prep text reaches a patient only by WhatsApp, and only for blood tests.**
  The token page, `BookingSerializer` and the verify response carry none, and
  `Doctor` has no instructions field.

| # | Slice | Migration | State |
|---|---|---|---|
| 1 | **Dashboard polish (web):** "All days" + a row of time presets (9 AM–9 PM, 9 AM–1 PM, 9 AM–6 PM, 6 PM–9 PM) on the doctor and test forms; queue layout: shrink empty sections, collapse Completed, one set of counts, Waiting wide with the rest in a side stack on desktop, phone tweaks | none | **LIVE** (web #181 → `3f867cc`, 2026-10-24). Also removed the four count tiles above the tabs (on every tab); web 245 / backend 822 re-measured, CLAUDE.md and `/ship` baselines bumped. **App mirror: tokenwalla.app #66, merged and in app 1.7.0** |
| 2a | **Test search, inside a centre:** a search box on the centre page and on the dashboard's "Your tests" (shown past 5 tests; every typed word must appear in name, type or synonyms), and a **Search words** field on the test form | none | **LIVE** (web #183 → `82307cd`, 2026-10-24) App mirror: app #68, in app 1.7.0. |
| 2b | **Test-first results on the browse page:** on the Scan Centres / Blood Tests tabs, matching tests above the centre cards (test, centre · city, price; cheapest first, ten rows), each opening that test on the centre page (`?scan=ID`) | none | **LIVE** (web #184 → `0d65012`, 2026-10-24) App mirror: app #68, in app 1.7.0. |
| 3 | **Token instructions:** `Doctor.instructions` (optional, `db_default=''`), shown on the token page with the existing test prep; additive keys on the verify response and `BookingSerializer` | additive | **LIVE** (web #186 → `69e868e`, 2026-10-24). `Booking.instructions` is the one rule; key added at all 4 booking dicts in `/verify/` and on `BookingSerializer`; backend 831 / web 271 App mirror: app #68, in app 1.7.0. |
| 4 | **Book-ahead window:** nullable max-days-ahead on `Doctor` and `Scan`, one `too_far` check in `check_slot_available`, the reschedule path, the date strips and both forms | additive | **LIVE** (web #200 → `eb11985`, merged 2026-10-26 09:28 UTC; opened 09:13, through `/ship`, CI green): doctors `0020` and scans `0005`, `too_far` in `bookings/capacity.py`; backend 873 / web 341 |
| 5 | **Test timing:** "same days and hours for all my tests"; `Scan.report_ready_hours`; enforce a test's days at booking; make optional timing clear in the form | additive | |
| 6 | **Location:** "Near me" sorts by distance, a centre lists the areas it serves, and the Profile address/pin gets whatever is hard to find (ask him what) | additive | |
| 7 | **Home collection v1:** per-test "home eligible" flag, address typed at booking, cash to the collector, address on the centre dashboard. No Razorpay change; push + dashboard first, WhatsApp needs a Meta template | additive | |
| 8 | **App mirror** of each slice: a separate app PR merged to app `main`, shipping in the next build (2 a month) | n/a | **Slices 1, 2a, 2b and 3 done**: app #66 and #68, in app 1.7.0 / vc53 (2026-10-24). **Slice 4's mirror (the app's "slice 8") is app #77, merged 2026-10-29 (`0f30760`, in no build)**; 5 to 7 follow as they land on the website |

Defaults picked (he can veto): a preset **replaces** the slot list; "9 AM–9 PM"
is start times 9:00 AM through 8:30 PM (24 slots, 9 PM is closing); "1 day
ahead" means today plus tomorrow, blank keeps today's 7-day strip, cap 30 (built as 6, and Vishnu kept 6 on 2026-10-26: every date strip is today + 6),
bookings already past a shortened window are left alone; test-day enforcement
applies only to a test that has `days` set (CSV-imported tests have none);
home collection stays an opt-in add-on to a test so an installed app still
books an ordinary centre visit.

Slices 3, 4 and 5 add a field or a refusal to `/api/payment/*` /
`/api/bookings/*`: additive only, called out in each PR. Slice 7 is the one new
product surface; with 4 lifetime bookings it can stay last or be dropped.

**Slice 1 (web #181 → `3f867cc`, merged 2026-10-24 06:35 UTC; in Done below).**
Checked before it merged: web 245/245, backend
822 OK (2 skipped, 0 `graph.facebook.com` lines), `CI=true react-scripts build`
clean, queue seen at desktop width and 375 px against a throwaway mock of the
three dashboard GETs (not kept), doctor-form All days + 9 AM–9 PM clicked. The
test form's buttons are covered by tests only, not seen in a browser. An
independent review (3 lenses + a skeptic) raised 4, kept 3 nits, all fixed.
**Gotchas learned:**
- The `.tw-stat*` CSS lives in `Hdashboard.js`'s `<style>` and
  `HPayments.js` uses it. Deleting the queue's tiles must not delete the CSS.
- `CLAUDE.md` and `/ship` had stale baselines (756 / 206): `main` stood at 822
  backend / 235 web because #179 and #180 never bumped them. Bumped to 822 / 245.
- Phone order is unchanged: Waiting, In Progress, On Hold, Completed, so a
  patient just called sits below the whole Waiting list. Not asked for.

**Left on slice 1:** **tokenwalla.app #66** (open, no CI on that repo) carries
the app half: a shared `components/QuickHours.tsx` on the doctor form and the
test editor, an All days button on the test editor, and the queue tidy-up.
jest 408 (+9), `tsc` / `expo lint` clean, `expo export` android ok, seen on Expo
web at 375 px (not on a device). Merging it is not a release; it shipped in
app 1.7.0 / vc53 with #60, #61, #63, #64 and #65. Its
presets must stay identical to `SLOT_PRESETS` in `Hdashboard.js`. 768–991 px
on the website stacks to one column on purpose. One lint error that was already there:
`Hdashboard.scanForm.test.js:36` (`testing-library/no-node-access`, from #179).

**Slices 2a and 2b (web #183 → `82307cd` at 07:11 UTC, #184 → `0d65012` at
07:21 UTC, both 2026-10-24).** Checked before each merged: web 255 then 264
(+10, +9), backend 822 OK / 2 skipped with 0 `graph.facebook.com` lines both
times, `makemigrations --check` clean, `CI=true react-scripts build` compiled,
CI 4/4 green on both PRs and on `main` for both commits. Red-checked against
the old sources: 5 of #183's 7 source-dependent tests fail; 6 of #184's new
tests fail (the ones that pass either way assert that nothing appears).
**Live:** `/health/` → `0d650129`; the bundle on www.tokenwalla.com carries
"Search words (optional)" (dashboard chunk), the `sc-search` box and `?scan=`
handling (centre-page chunk), and `test-hits` (browse chunk). Seen in a
browser against a throwaway mock API (not kept): the centre page and the
browse tab at desktop and 375 px, one result row opening its test.
**Never seen in a browser: the dashboard's search box and the Search words
field.** **Gotchas learned:**
- One shared rule, `src/services/matchTest.js` (`matchesTest`,
  `SEARCH_ABOVE = 5`): every typed word must appear in `name + modality +
  keywords`, case-insensitive. The app must copy it exactly.
- A browse-page row matches on the test's OWN text only. A place name alone
  gives centre cards, and "mri hindupur" gives no rows (use the city filter):
  matching the centre's name or city would list every test in a town.
- **Pre-existing, found and not fixed, both in `AllDoctor.js`:** the centre
  tabs still show the doctor placeholder ("Search by doctor, specialization,
  hospital, city, location..."), and the **city dropdown is built from the
  doctors' cities**, so a centre in a town with no doctor cannot be picked.
  Each is a small change of its own.
- `ScanCenterDetails` now reads `?scan=ID`: it opens that test, counts the
  view (`POST /scans/ID/view/`, as a tap does), and scrolls it into view. An
  unknown id changes nothing. `iso(d)` there is the one date formatter.
- The dashboard now sends `keywords` on every POST / PATCH of a scan (blank
  when empty). `Hdashboard.scanForm.test.js`'s `setup(kind, scans)` takes the
  scan list.
- A throwaway mock API must honour `?center=` on `/scans/`, or the centre page
  shows every centre's tests and the >5 search box appears on a small centre.
- Web #176 and the CLAUDE.md / `/ship` baselines: whichever PR merges second
  conflicts on the test-count line. Set it to what the suite prints.

**Slice 3 (web #186 → `69e868e`, merged 2026-10-24 09:38 UTC).** Gate: backend
831 OK / 2 skipped with 0 `graph.facebook.com` lines, web 271, `makemigrations
--check` clean, build clean, PR CI green before the merge, main CI green after.
Red-check: 5 of 16 web and 5 of 29 backend new tests fail on the old sources.
Seen in a browser: the token page at 375 px. **Never seen: the doctor form
field.** Gotchas: `RedeemPassView` subclasses `VerifyPaymentView`, so the four
booking dicts in `payments/views.py` cover the pass path too; `Scan`'s own form
help text claimed prep was "shown on their token" long before it was; the
notification of a doctor's instructions by WhatsApp is not built (needs a Meta
template). Codex: usage limit again.

### 54. Select several tests, then edit or delete them together 🟢 — LIVE 2026-10-24 (web #188 → `1b506c5`)

Vishnu, in session: a selection button on the scans and blood tests list, a
Select all, then Edit or Delete on what is ticked. Scoped by four questions,
then reviewed by three independent lenses and a skeptic.

**What he chose:** a **Select** button (shown past one test), not always-on
checkboxes. Bulk **Edit** changes price (set one price, or raise/lower by % or ₹
with a per-test preview), listed/hidden, days, time slots, and the
before-you-come note; only ticked sections apply. The **payment mode and the
centre are not bulk-editable**: both stay one-test decisions. Bulk **Delete**
removes tests with no bookings and sets the rest to `available=False`
(`Booking.scan` is `PROTECT`, so they cannot be deleted).

**What shipped:** `POST /api/scans/bulk-update/` (one row per test) and
`/bulk-delete/` (ids): additive, all-or-nothing, each row through
`IsScanOwnerCenterOrAdmin` and `ScanSerializer`, capped at 300 **per request**
(the page sends a bigger selection in batches of 300, web #191). Front end:
`src/hospital/ScanBulkEdit.js` and `Hdashboard.js`. Select all, Edit and Delete
act only on the tests the search box is showing; the delete prompt freezes the
ids it was opened with.

**Gate (web #188):** backend 847 OK (+16, 2 skipped, 0 `graph.facebook.com`),
web 286 (+15), `makemigrations --check` clean, strict build clean, PR CI 4/4
green. Red-check: 10 of the first 12 web tests fail on the old `Hdashboard.js`
(the 3 added after the review were not red-checked). Seen at desktop and 375 px
against a throwaway mock; **never against the real backend.** Review: 6 findings
confirmed (4 distinct) and fixed (the copy said "hidden from patients", the
delete prompt read live ticks, the panel opened under the sticky navbar, a
whitespace slip and a stray `test.db`), 11 refuted. Codex: usage limit again.

**Gotchas:**
- **Hidden is not invisible.** The public `/scans/` has no `available` filter:
  a hidden test is listed with its price and a disabled "Unavailable" button.
  The copy says so ("patients can still see it but cannot book").
- **The refund hole predates this and is not fixed by it:** delete while a
  patient is mid-payment, and `/verify/` returns "not found" after capture with
  no refund. Web #189 is the fix.
- Running the backend suite with CI's `DATABASE_URL=sqlite:///test.db` leaves an
  untracked 0-byte `backend/test.db`, which `.gitignore` does not cover. Stage
  by file name.
- Open the Edit panel, then untick every test: the panel unmounts and the typed
  values are lost. Pressing the bar's Edit again while it is open does nothing.

- **Select all over 300 failed** with "Too many tests at once (maximum 300).":
  the page sent every id in one request. **Web #191 (merged, `2af16c9`)** sends batches of
  300 (`postInBatches` in `ScanBulkEdit.js`); each batch is all-or-nothing, the
  run is not. A failing later batch closes the edit panel and ends select mode
  and says "Only the first 300 of 301 were …", so a retry cannot apply a %
  change twice. Web 286 → 291 (+5, all red on the old sources), backend
  unchanged; the batching is **covered by tests only, not seen in a browser**.

**Not done:** Vishnu's decision on what "Hidden" should mean (Now, item 3). The
app mirror shipped in app 1.7.0 / vc53 (app #68).

### 55. Showing up in Google 🟡 — LIVE 2026-10-25 (web #193 → `c8a05f6`, #194 → `9fb3c5e`); now waiting on Google

Vishnu, in session: "show up when someone searches *hindupur doctor
appointments*, across AP, Telangana and India." Done from the tokenwalla.com
**domain property** in Search Console (his vishnu.vy143 Google account; the
vishnuvardhan122004 account was added as Owner), not guessed.

**State when audited:** 13 pages indexed, 146 clicks / 954 impressions over 16
months, no manual actions, no security issues, Core Web Vitals has no data yet.
Every one of the 24 doctors and 18 hospitals is in **Hindupur** (counted from the
public `/api/doctors/`), so Hindupur is the only city there is content to rank for.

**Shipped (#193):** a real 1200×630 `og-image.png` (the old URL never existed and
the SPA rewrite answered it 200 with `index.html`); a square 192 px favicon; the
invented `aggregateRating` / stale-price `SoftwareApplication` and the stale
`FAQPage` JSON-LD removed, Organization given the real phone and email, the
`SearchAction` dropped (Google had crawled its literal `{search_term_string}`
URL); `/doctor/:id`, `/privacy`, `/terms`, `/refund` given their own title and
canonical (each declared the home page); sitemap re-dated and resubmitted, the
stray `/about` and old apex sitemap entries removed; indexing requested for
`/`, `/alldoctor`, `/privacy`. `src/publicSeo.test.js` guards the files.

**Shipped (#194, `9fb3c5e`; web 295 → 304):** `/doctors/:city`
(`CityDoctors.js`): every doctor of a city grouped by hospital, each linked to
`/doctor/:id`; an unknown city or a failed load is `noindex`, not a redirect. A
city with a live hospital gets its page with no code change. `scripts/sitemap.js`
runs after `react-scripts build` and appends every city and doctor URL to
`build/sitemap.xml`; with no `REACT_APP_API_URL` or a dead API it ships the
checked-in `public/sitemap.xml` and still exits 0. The footer links
`/doctors/hindupur`. **Live:** the sitemap lists **35** URLs (10 static, the
city, 24 doctors); `/doctors/hindupur` → 200. Search Console's "Discovered
pages" said 10 until the sitemap was resubmitted, then 35. The doctor URLs only
appear while the build can reach the API: if the sitemap ever drops back to 10,
`REACT_APP_API_URL` is missing from Vercel's build environment (nothing breaks).

**Business Profile (vishnuvardhan122004 account), 2026-10-25:** one verified
listing, shop code `12308667444575722847`, category *Software company*
(**no appointment or booking category exists**; a hospital or clinic category
would misrepresent the business). Removed the disabled duplicate (`…262766`,
"Home Care Service", a different phone). Submitted, **all pending Google's
review**: a new description (405 of 750 characters), four services (Doctor
appointment booking; Live hospital queue tracking; Scan and blood test booking;
Hospital and clinic token management), a booking link to
`/doctors/hindupur`, a logo and cover, one post with a Book button, and public
replies to all four 5-star reviews. **Not done:** Instagram (the editor has no
social-links section for this listing); the phone number (072869 95933) and
"Offers online appointments" are stuck "taking longer than expected" and need
**Contact support**; no opening date (not known). The post has no image (the
upload did not attach).

**Open (Vishnu's, or the next slice):**
- **Make the apex redirect permanent:** `tokenwalla.com` → `www` is a 307 (Vercel
  → Domains → Edit). Google indexes the apex separately while it is temporary
  (19 of 146 clicks came in on `tokenwalla.com/`).
- **Ask each hospital to set the Appointment link on its own Google profile** to
  its TokenWalla page. Their profiles are what Google shows for "hindupur doctor
  appointments" (the map results are Jathin, AR Multi Speciality, Naveen); ours is
  a software company with no address, so it will not appear there.
- **Clear the two stuck Business Profile edits** (Contact support), then check the
  panel is public.
- **Specialty pages** (`/doctors/hindupur/pediatrician`): wait for the city page
  to show traction. `Doctor.specialization` is free text ("Nuro", "General
  Physician,"), so it needs a normaliser first.
- **Telugu head tags:** titles and descriptions are English only; the page body
  is translated.
- ~~**The Hero's "4.8 patient rating"**~~ was on screen with no rating system
  behind it (the JSON-LD copy was already gone). **Removed from the website home
  page (web #196, live) and the app (#72, merged, in no build yet)**, with the rest of
  the invented stats: see item 56.
- **Other cities:** pages appear when a hospital there goes live; there is no
  other lever. National "doctor appointment" is Practo / Apollo territory.
- **Not seen yet:** whether Google indexes `/doctors/hindupur` and the doctor
  pages. Search Console → Pages about 2026-11-01. **Baseline (2026-10-25):**
  TokenWalla is not on page 1 for "doctor appointment hindupur" or "hindupur doctor
  appointments"; the brand search "Tokenwalla" works (site links, a doctor page,
  the Google panel: 5.0 from 4 reviews, 203 views, 64 saw it in search last month).
- **First look, 2026-10-27 (read-only, Vishnu's Chrome):** `/doctors/hindupur`
  and `/doctor/12` are indexed; the sitemap reads 35 and was last read 25 Oct;
  TokenWalla is now **#9** for "doctor appointment hindupur" and **#6** for
  "hindupur doctor appointments" (signed in, one reader); the new Business Profile
  description is live (214 views). **Not fixed:** the apex is still a 307; the
  phone and SMS-chat edits are still pending. The other 23 doctor URLs were not
  inspected. Details and the open questions: Now item 3.

### 56. The home page, a visible city button, and a sign-up popup 🟢 — LIVE on the website 2026-10-26 (web #196 → `928edb6`, #197 → `712cf15`); the app halves merged (#72 → `bf45d49`, #73 → `7346e05`), in no build yet

Vishnu, in session: make the cities button the website already has (the footer
link to `/doctors/hindupur`) visible on the home page of the website **and** the
app; redesign the whole home page with better looks; remove the unwanted text;
give more access to doctors and hospitals; and when an unregistered number hits
Login or OTP, show a popup that helps them register and asks a few questions.

**Home (web #196, app #72).** Both open on the search, then a **Choose your city**
button per city that has doctors, then hospitals and doctors. The website's button
goes to `/doctors/<city>` (item 55's page); the app's opens the Doctors tab on
that city (`?q=<city>`). Hospitals show their city and doctor count: on the web a
tap searches the doctor list by that hospital, in the app it opens the existing
hospital page. Doctors with no photo show initials. **Every city, hospital and
count is derived from the public `/doctors/` list** (`Hero.js` `summarise()`,
`utils/homeSummary.ts`), so a new city or hospital needs no code change, and the
`[TEST]` hospital filter still applies. The website's closing band is now for
hospitals: **Hospital Login** next to the three registrations.

**Removed, because none of it was true or none was needed:** the stats ("2,400+
tokens issued", "94% on-time rate", "4.8 patient rating", "18 hospitals", all typed
in), the demo token card and its invented queue (Ravi K., Priya S., Arjun M.),
"Join thousands of patients who book smarter", the "Why TokenWalla" feature cards,
the pricing bullet list, the how-it-works paragraphs (four titles stay) and, in the
app, the CTA banner. The website's booking fee now reads `PLATFORM_FEE`
(`services/fees.js`) instead of a literal `20`. The Appointment Pass teaser stays,
still behind `PASS_ENABLED`. Dead strings are out of all four dictionaries.

**Sign-up popup (web #197, app #73).** Get OTP, or Sign In, with a number that has
no account opens a popup (a bottom sheet on a phone) that keeps the number and asks
**name → the OTP we text → a password**, one question per step, against the register
page's own endpoints and rules. **No SMS is sent by the popup opening**, only by
*Send OTP*. Sign In with **only a number** (a new patient's usual first move) now
asks `/auth/check-mobile/` instead of saying "enter your password". A 401 from
`/auth/login/` is "no such account" *or* "wrong password"; check-mobile says which,
so a real account with a wrong password is never offered a sign-up, and a failed
check leaves the login error alone. The web rule moved to
`src/services/password.js` (mirrors the app's `utils/password.ts`); the app's
sheet is fully translated (29 `rp_*` keys), the web popup is English like the
pages around it.

**Decisions I made that are his to reverse:** the "cities button" is the city
page; "more access to doctors and hospitals" means browsing them from the home
page (plus the hospitals band), not only logins; "a few questions" is name, OTP
and password because that is all the backend takes; the web's hospital card opens
a search because the website has no hospital page (the app does).

**Proof.** Web 304 → 312 (#196, 7 of 8 new tests red on the old page) and 319
(#197, 11 of 15 red on the old `Login.js`; **327** in 52 suites once #196 was merged into it); app 543 → 570 (#72) and 565 (#73,
12 of 21 red on the old `login.tsx`); `tsc`, `expo lint .` and
`expo export --platform android` clean; the app's role-gating scan was mutation-
checked. Seen in a browser at desktop and 375 / 390 px, and in Telugu, against a
**stub API** (12 doctors in 7 hospitals; a 3-city variant). **Not seen:** real
production data or photos, a real phone (the app only on Expo web), the Vercel
previews, a real SMS or registration. **Checked live, 2026-10-26:** after #197 the
production site serves `main.1d769da6.js` (the new home page's strings and none of the
old claims) and its lazy chunk `100.6b6296d3` carries the popup ("Wrong number? Change
it"); `/health/` → `d8df8573`. **#72 and #73 were only ever tested apart**; on the merged
app `main` (`7346e05`) `tsc` is clean, `expo lint .` has 0 errors and jest passes **592
in 58 suites** (543 + 27 + 22).

**Merged 2026-10-26 (UTC):** web #196 08:46 → `928edb6`, #197 08:55 → `712cf15`; app #72
08:46 → `bf45d49`, #73 08:57 → `7346e05`. The app halves ride November's first build
(October is already at 6). **Open:** look at the live site on a phone (Now item 1); the
hi/te/kn reader (Now item 4); extra profile questions only if he wants them (Now item
5); an `/hospital/:id` page on the website if the search-by-name hospital cards feel
wrong.

**The city question (added 2026-10-26 afternoon; web #203 → `14baacc`, app #75 → `76ad63e`).**
Vishnu asked that choosing a city should automatically ask a question, for better
understanding of what the visitor wants. Settled with him as one question after a city tap,
*What are you looking for in {city}?*, with **Doctor / Scan or test / Hospital**, opening
`/alldoctor?q=<city>`, `/alldoctor?kind=SCAN_CENTER&q=<city>` (the Scans tab) or
`/doctors/<city>`. Nothing is stored or sent. `CityIntent.js` is the dialog; each choice is a
real link, and the city card keeps its `/doctors/<city>` href for crawlers and
ctrl/cmd-click. `AllDoctor.js` starts on the Scans / Blood tab for `?kind=SCAN_CENTER` or
`BLOOD_CENTER` and ignores any other value. The app's `CityIntentModal.tsx` is the same sheet
(`doctors.tsx` takes `kind` plus a `ts` param so a repeat pick lands on the right tab;
`hospitals.tsx` takes an optional `city`). Strings in en/hi/te/kn; a session wrote hi/te/kn.
Web 336 → 342 (+6), app jest 598. "Scan or test" lands on the Scans tab with Blood Tests one
tap away; splitting it into two choices is a one-line change if most people mean blood tests.
**Not seen:** the hi/te/kn wording on screen, a device.

**The walk-in button, removed (web #202 → `8a0e04f`, app #74 → `3d3b20f`, 2026-10-26).** The
front-desk *Add walk-in* button and its form are gone from the hospital queue on both
products (item 50); the PR does not record why. `POST /api/bookings/walk-in/` stays, so
installed apps keep working until the November build. Web 341 → 336 (−5, the deleted
`WalkInForm.test.js`), app jest 587 at the time.

### ~~57. Railway's October security incident: rotate what lived in its environment~~ ✅ 2026-11-18 — Vishnu reported in session: Razorpay keys, database password and `SECRET_KEY` all rotated (a session did not read or check them)

Added 2026-10-28 from Railway's public notice. It is a checklist, **not a finding that anything leaked.**

**What Railway said** (status page 2026-10-27 15:19 UTC; preliminary report at
`blog.railway.com/p/preliminary-report-october-security-incident`, read 2026-10-28). An attacker was
inside Railway's systems from 2026-10-20 13:58 UTC to 2026-10-22 03:32 UTC. They pulled encrypted
environment variables and decrypted a subset, about 1.85% of workspaces (roughly 100,000), and reached
CI credentials. User accounts were not accessed; source code is not ruled out. Railway revoked all its
access tokens and rolled every GitHub App installation and the storage-bucket credentials. Its advice
to customers: remove public network access from databases; "revoke and reapply" sensitive variables set
before the incident; check GitHub audit logs and app access; check registry audit logs. Services are
restored, signups are paused, updates are daily at about 16:00 UTC. Railway believes the attacker wanted
AI-provider keys; none appears among the variables `settings.py` and the backend read.

**What we do not know.** Whether our workspace is among the affected (Railway's own email of 2026-10-22 is a general disclosure and says
nothing about us in particular);
whether the database has a public TCP proxy; and what the Railway variables hold now. This list comes
from the code (the names `config()` and `os.environ` read), not from the dashboard, and nothing was
read from Railway.

**Rotate, in this order, one variable per change.** Each restarts the service and is a production
change, so each gets a WORKLOG line with the timestamp (never the value).

1. **`RAZORPAY_KEY_SECRET` (and `RAZORPAY_KEY_ID`):** refunds, payment reads, new orders. Regenerate the
   live key in the Razorpay dashboard. Clients follow the server for the key id: the web reads
   `orderData.key` (`Payment.js:312`) and `order.key` (`MyBookings.js:402`); the app reads
   `orderData.key`, then `key_id`, then its own constant (`payment.tsx:242`, `RescheduleModal.tsx:335`);
   all three order-creating paths in `CreateOrderView` (`payments/views.py`) return `key`. So installed apps pick up a new key
   id, and the hard-coded fallback in the app's `constants/config.ts` and `app.json` just goes stale:
   update it in the next build, not a release of its own. Check in the Razorpay dashboard whether the
   old key keeps working for a while. Creating an order without paying it proves the new pair
   authenticates and charges no one (live keys have no sandbox).
2. **`DATABASE_URL` and `DB_*`:** every patient's name and phone, bookings, the ledger. Rotate the
   Postgres password and remove any public TCP proxy (Railway dashboard, the database). If the cron
   service that runs `run_daily_payouts` holds its own copy of the variables, give it the same values,
   or the nightly ledger run fails.
3. **`SECRET_KEY`:** it is also the JWT `SIGNING_KEY` (`settings.py:323`), so anyone holding it can
   forge a token, an admin's included. Rotating it signs out every patient, front desk and app install
   (access and refresh tokens alike). Pick a quiet hour.
4. **`ADMIN_SETUP_KEY`** (`settings.py:490`): the admin bootstrap key. Replace it.
5. **`CLOUDINARY_API_KEY` and `CLOUDINARY_API_SECRET`:** read or delete uploaded files, scan reports included.
6. **`WHATSAPP_ACCESS_TOKEN`:** sends WhatsApp as TokenWalla. A Meta System-User token; last rotated
   2026-08-17 (item 4a), the same steps apply.
7. **`TWOFACTOR_API_KEY`:** spends the SMS balance and sends OTPs.
8. **`REDIS_URL`, only if a Redis addon is attached:** its URL carries a password.

A local `backend/.env` that keeps a live copy of 6 or 7 needs the new value too, or local sends
quietly fail. Not secrets, leave alone: `PASS_ENABLED`, `NUM_PROXIES`, `APP_*`, `USE_REDIS_CACHE`, the
`WHATSAPP_TEMPLATE_*` names, `TOKENWALLA_GSTIN`.

**Look for misuse since 2026-10-20:** the Razorpay dashboard (refunds, API activity); Meta (sends we
did not make); 2factor (a balance that fell faster than bookings explain); Cloudinary (usage); GitHub
(the repo's audit log, and the Railway app under installed GitHub Apps). Railway deploys still work
after the incident: web #205 merged 2026-10-27 14:00 UTC and `/health/` then served `3fce885a`.

**Misuse checks read 2026-10-29** (Vishnu's Chrome, read-only, nothing changed or entered):
- *GitHub*, account security log from 2026-10-15 to 10-28: token events only. GitHub System regenerated tokens for the Railway, Claude and
  ChatGPT Codex Connector apps; the user-initiated ones come from Hyderabad IPs, which fits Vishnu (Railway app 10-27 13:37 UTC, the Copilot
  apps 10-25, the GitHub CLI 10-24). No new SSH key, app install, repo transfer or visibility change. **To confirm:** a personal access token
  "sony laptop" with no permissions, created 10-20 13:37 UTC from a Hyderabad IP, 21 minutes before Railway's window opened (no
  permissions means public data only). **To remove:** the Render GitHub App is still installed on the account, and Render is gone
  (Settings → Applications → Installed GitHub Apps).
- *Meta*, WhatsApp Manager → Insights → Message pricing, Tokenwalla account: **5 sent, 0 delivered between 20 and 22 Oct**; 16 sent, 4
  delivered (₹0.46) from 23 to 29 Oct; 2 of the 250 business-initiated conversations used in the last 24 hours. No sign of mass sending.
  The content of individual sends was not read.
- *Razorpay*, Live mode (the dashboard was in Test mode when opened; Vishnu entered the OTP, and the view was switched to Live to read and
  back to Test after): 18 payments since 31 Jul and **none between 16 and 27 Oct, so none on 20 to 22 Oct.** The last two are 28 Oct, a ₹25.37
  UPI attempt that timed out and one captured a minute later, from a customer number that has paid before. No payment shows as refunded;
  Refunds 22 to 29 Oct: none; disputes: none open; **webhooks: none.** **API keys: one live key, generated 12 May 2026, never
  regenerated.** The Refunds page for 20 to 21 Oct was not read on its own; no payment in the 90-day list shows a refund.
- *Not read:* 2factor and Cloudinary. Each showed a public page in that Chrome (not signed in) and nothing was entered.

**Done when** every rotation above has its WORKLOG line, the misuse checks have been read, and
Railway's final report has been read for anything new (source access, the CI credentials).

### 58. Clinic QR poster and share link 🟢 — LIVE 2026-10-29 (web #210 → `6f90f65`); app #76 merged, in no build; what is left is one poster on one wall

**Why.** Demand is the constraint (item 7). Razorpay, live, read 2026-10-29: 18 payments in three months, from about four phone numbers, the
commonest being the account's own phone. A Hindupur clinic already has patients in the room; a printed *Scan to book* on its wall, and a link a
doctor can drop into a WhatsApp group, turn those patients into bookings next time with no ad spend. It also gives the pilot pitch
(`hindupur-pilot-targets`) something to hand over.

**v1, web only.**
- A **Poster** button on each doctor card and each test centre in the hospital dashboard opens `/poster/doctor/:id` or `/poster/scan/:id`: a
  print-friendly A4 page with the provider's name, specialty and city, a large QR to `https://www.tokenwalla.com/doctor/<id>` (or
  `/scan-center/<id>`) with `?src=poster`, the line "Scan to book. Skip the queue.", the logo and a **Print** button (`window.print()`, a print
  stylesheet). The QR uses `qrcode.react`, already a dependency (`src/componets/BookingQR.jsx`), so no new package and no PDF library.
- A **Share** button there: `navigator.share` with the page link and one line of text, falling back to copying the link. The same helper
  puts a Share button on the patient's doctor page.
- The poster follows the UI language (the four i18n files).

**Not in v1.** A hospital-wide poster (the web has no hospital page; the app has `(patient)/hospital/[id].tsx`, so the web would need one
first); a PDF download; custom branding; booking counts per source.

**Money and contract.** None. Static pages and links over existing public routes: no migration, no `/api/*` change, nothing on
`/api/payment/*`.

**Measuring it (open, Vishnu's call).** `?src=poster` is only a label unless something reads it. Cheapest: leave it unread and watch Search
Console and Vercel for visits to `/doctor/<id>`. Better: carry `src` through create-order into the order tags so a captured payment shows where
it came from. That is an additive optional key on `/api/payment/create-order/`, a money path, so it is its own slice.

**Tests.** The poster renders the right name and URL for a doctor and a centre; the QR value equals the booking URL; an unknown id shows
not-found; Share falls back when `navigator.share` is missing. About +8 on the web suite; backend unchanged.

**App mirror (next build, `preview` first).** In the hospital dashboard, a Share link action per doctor and centre (React Native `Share`) and a
QR the desk can show on screen; printing stays a web job. A Share button on the patient doctor page.

**Done when** a Hindupur clinic has a printed poster on its wall that opens the right doctor's page on a real phone.

**Built 2026-10-29, and where it differs from the spec above.**
- **Web #210 (`6f90f65`, live):** `/poster/doctor/:id` and `/poster/scan/:id` (`src/componets/Poster.js`), a **Poster** button on each doctor card
  and on a centre's tests list, and Print, Copy link and Share on WhatsApp on the page itself. **No Share button was added to the patient
  doctor page: it already had one** (WhatsApp, Facebook, Instagram, copy link), on the web and in the app, so the spec was wrong to ask for it.
  The spec said `navigator.share`; the page uses a `wa.me` link and the clipboard, as the doctor page does. The QR carries `?src=poster` and
  **nothing reads it** (Vishnu's choice: leave it unread in v1). A `[TEST]` hospital's doctor gets no poster, and poster pages are
  `noindex, nofollow`. Web **353** (+11: `Poster.test.js` 8, `Hdashboard.poster.test.js` 3).
- **App #76 (`45288c1`, merged, in no build):** not "a Share link action" but a **Poster screen** (`components/PosterModal.tsx`): name, QR,
  tagline, **Share poster** (a PNG through the share sheet the token and receipt use, which is how a phone "prints") and **Share link**, opened
  from a doctor card and from the tests list. JS only: the QR, view-shot and expo-sharing were already in the app. Four `pt_*` strings in four
  languages. App jest **613** (+15).
- **Seen:** the live poster for a real doctor (Chrome, 2026-10-29); the app on Expo web at desktop and 375 px against a stub API. **Not seen:**
  paper, a phone scanning it, the app on a device, Share poster's capture on Android.

**Still open on this item:** (a) counting what a poster brings in: leave `?src=poster` unread and watch visits to `/doctor/<id>`, or carry
`src` through create-order (an additive optional key on a money path: its own slice, Vishnu's call); (b) a hospital-wide poster needs a hospital
page on the web first (the app has one); (c) a native reader for the hi/te/kn strings; (d) **Vishnu puts one poster on one Hindupur clinic's
wall**, which is what the item exists for.

### 59. Self check-in QR at reception 🟡 — LIVE (#341 → `b1172aa`), behind the Railway switch `SELF_CHECKIN` (default off)

**Railway switch (Vishnu, 2026-11-24):** `SELF_CHECKIN` = `off` (default: nobody, no Profile card) / `optional` (each hospital's
Profile switch) / `on` (every hospital, no switch). `Hospital.self_checkin_open` decides it in one place; the hospital object carries
`self_checkin_mode` and `self_checkin_open`. In the CLAUDE.md flag table.

**Built 2026-11-24, on Vishnu's "build it all now" (no pilot named).** As specced and answered: default OFF per hospital (Profile switch,
also the pause), no geofence, a new number joins by name + OTP with no password. `GET /api/bookings/self-checkin/<hospital>/` (public)
lists today's doctors who are in (available, working today, not on leave) and their slots with a seat that started under an hour ago;
`POST /api/bookings/self-checkin/` takes a signed-in patient or the OTP **nonce** (never the legacy flag), makes the desk walk-in's ₹0
booking with `booked_via='self'` (no new Booking column: the field existed, 4 chars), one per patient per doctor per day (409 `already`
opens the token they hold). Poster: `/poster/checkin/<id>` ("Scan to get your token"), warns staff on screen while it's off. Queue: a
"Self check-in" tag in Waiting. Migration `hospitals.0022` (additive, `db_default` False). **App:** the hospital app shows the tag and the
switch in the next build; patients use the browser page the QR opens. **Not built:** scans and tests, paid check-in, geofence.


**Why.** The front-desk *Add walk-in* button (item 50) was removed 2026-10-26 because it **confused staff** (Vishnu, 2026-10-29). The pitch
behind it, a token in seconds with no queue at the counter, still stands. This moves the work to the patient, so **staff do nothing at all.**

**Flow.** The hospital prints a "Scan to get your token" poster (item 58's page, a second QR type) with a QR to `/checkin/<hospital_id>`. The
patient scans, picks one of today's available doctors, enters their mobile, proves it with an OTP (`/auth/otp/request/`, `/auth/otp/verify/`,
existing), and, for a number with no account, a name. They get today's token page (`/booking-token`), the WhatsApp confirmation if they
consent, and appear in the queue as a walk-in, like a desk token.

**Reuse.** The same booking `WalkInBookingView` makes (`backend/bookings/views.py:842`): ₹0, CONFIRMED, today, `reminder_sent=True`, no Payment
(so `run_daily_payouts` settles it at ₹0), the doctor-row lock, `max_per_slot`, the no-slot `WALK_IN_SLOT` rule, find-or-create a password-less
patient. New: **`POST /api/bookings/self-checkin/`**, patient-authenticated, additive, hospital found from the doctor. The desk endpoint is
untouched for installed apps.

**The risk, and what limits it.** A public QR lets a stranger book a ₹0 token from their sofa. v1 limits: an OTP-verified mobile (SMS about
₹0.25 each, under the existing per-IP and daily caps); one active self check-in per mobile per doctor per day; only while the doctor is
`available` and the hospital has not paused it; a hospital switch **Pause self check-in** as the off switch; the desk's existing Hold and
No-show clear a bad one. Optional: only within about 200 m of the hospital, from browser geolocation and the hospital's `latitude` and
`longitude` (`hospitals/models.py:222`; check they are filled for the Hindupur hospitals). That is strict and fails for a patient who
denies location.

**Staff experience (the lesson of item 50).** No new buttons. A self check-in appears in **Waiting** with a small "Self check-in" tag (an
additive nullable `source` on the booking), and the existing queue and WhatsApp flow do the rest. The one new control is the pause switch in
Profile.

**Not in v1.** Paid check-in; scans and tests (doctors only, as item 50); geofence on by default; kiosks.

**Money and contract.** No payment path touched. Additive only: one endpoint and one nullable `source` column (a migration safe to run
before the code); the booking object gains a `source` key that installed apps ignore.

**Tests (written first).** No OTP login, 401. One per mobile per doctor per day. `slot_full`, an unavailable doctor and a paused hospital are
refused. It creates a ₹0 CONFIRMED booking with no Payment and settles at ₹0 in `run_daily_payouts`. A new mobile gets a password-less account; a
blocked, hospital or admin number is refused. It fires WhatsApp on a background thread, so patch `bookings.views._whatsapp_async`.

**App mirror (next build).** Patients use the browser page the QR opens, so no patient-app work. The hospital app shows the "Self check-in"
tag and the pause switch.

**Open questions for Vishnu.** Default ON or OFF per hospital; geofence yes or no; how a number with no account joins (reuse the sign-up
popup, name then OTP then password, three steps, or a new OTP-only path that makes a password-less account the way the desk did; `RegisterView`
wants a password today); which Hindupur hospital pilots it first.

**Answered by Vishnu, 2026-11-20 (in session):** default **OFF** until a hospital switches it on in Profile; **no geofence** in v1; a new number joins by
**name then OTP only, no password** (a new OTP-only path that makes a password-less account, as the desk walk-in did); **no pilot hospital yet**: parked
until the walk-in pilot day (Sri Sarwodhaya) has been run. Nothing built. So the spec is ready; build when Vishnu names a pilot.

**Done when** one Hindupur hospital has run it for a week and the number of self check-in tokens has been read off its dashboard.

### 60. Staff incentive: ₹4.75 per paid, completed booking to one front-desk person 🟡 — v1 LIVE 2026-11-07 (web #216 → `448181f`), flag **ON** since 2026-11-08 (Vishnu); the follow-up (cycle, staff phone, dashboard, paid WhatsApp) **landed 2026-11-08**

**✅ 2026-11-10: the rate is now ₹7 (Vishnu).** `STAFF_INCENTIVE` in `payments/fees.py`; the hospital Payments copy and the admin Payouts line say ₹7
(the hospital dashboard reads the amount from the API). The amount is stored per row, so rows already ledgered at ₹4.75 keep it; bookings
ledgered from the next nightly run earn ₹7, including one held for want of a UPI. Margin per standard booking: about ₹13.89 (was ₹16.14). TDS
watch (194H, ₹20,000 a year to one person) is now about 2,850 bookings a year per payee. **Several staff per hospital** is item 69.

**Where it stands (2026-11-08; carried from the unmerged wrap PR #218 and re-checked against `main` `1616250`).**
- **Live and switched on.** #216 merged 2026-11-07 10:25 UTC: `StaffIncentive` (one row per booking), the payee fields on `payment-details`,
  the `run_daily_payouts` step, `GET /api/hospitals/<pk>/incentive/`, admin pending + mark-paid (locked re-sum, 409 on a stale amount, UTR
  required), the web card, payee fields and Payouts section. Vishnu set `STAFF_INCENTIVE_ENABLED=True` himself (WORKLOG 2026-11-08, ~02:50 IST).
- ✅ **The stranded follow-up LANDED 2026-11-08** (`claude/vibrant-keller-xiv73a`): the four commits from `origin/feat/staff-incentive`
  (`4a6cfc9`, `896372b`, `0e2f89e`, `2f14a94`) cherry-picked onto `main` with their authorship: a payout cycle (`incentive_frequency`:
  weekly / 15 days / monthly, a next-payout date, a "due" flag on admin Payouts), a staff WhatsApp number (`incentive_phone`), the fuller
  staff dashboard (`StaffIncentiveDashboard.js`: day by day and payment by payment), and a "you've been paid" WhatsApp sent from mark-paid
  **after** the payment commits (a failed send never undoes it; with no approved template it logs `failed`). Migration renumbered to
  `hospitals/0019_staff_incentive_contact` (after 65b's `0018`) and given `db_default` on both columns so the old code's hospital-registration
  INSERT keeps working between migrate and deploy; `notifications/0016` only changes a choices list (no SQL).
- **App #80 is now matched.** Its `components/StaffIncentive.tsx` (app `main` `f752bb7`) reads exactly `frequency`, `next_payout_date`,
  `daily`, `payments`, `payee_name` and writes `incentive_phone` / `incentive_frequency`. It reads `t.daily.length` unguarded, so the
  app must not ship before this is live; once it is, nothing blocks #80 on the API side.
- ✅ **Copy fixed 2026-11-08 (web):** the queue card and the staff dashboard no longer say "Add a UPI … to start earning" (with the flag
  on, a no-UPI hospital's bookings still count and are paid once a UPI is saved); they now say "bookings still count" / "so we can pay
  it". The Payments tab's ₹4.75 line now reads "While the staff incentive is switched on…". **The app's two matching lines
  are fixed too:** app #83 → `6cc1be6` (merged 2026-11-08, in no build), riding the next production build with app #80.
- ✅ **Known gap, FIXED 2026-11-08 (this PR).** `_ledger_staff_incentives` skipped a hospital with no `incentive_upi` even
  with the flag off, so its bookings completed while off got no ₹0 row and were paid ₹4.75 once a UPI was entered after the flag
  went on. Decided with Vishnu: (1) with the flag **off**, every eligible booking gets the ₹0 row, UPI or not; (2) with it **on**,
  no UPI still means **held** and paid once a UPI is entered (unchanged); (3) **7 Nov never earns**: `STAFF_INCENTIVE_FROM` moved
  from 7 Nov to 8 Nov, the first full day the flag was on (~02:50 IST). Tests: three in `payments/tests_staff_incentive.py`, two of
  them fail on the old code. **Not reachable from a session:** any 7 Nov row the 8 Nov 20:30 IST run might write if this merges
  after it. Vishnu: in the Django admin, Staff incentives, filter by booking date 7 Nov; any unpaid ₹4.75 row there is one this fix
  would have prevented (set it to ₹0, or leave it if the amount isn't worth the edit).
- **WhatsApp template** `staff_incentive_paid` (WHATSAPP_TEMPLATES.md §18) is on the stranded branch; approval not yet seen.

**The original spec, as agreed:**

**Why.** Demand is the bottleneck (4 lifetime bookings). The front desk talks to every patient and decides whether they hear the word
"TokenWalla". ₹4.75 a booking gives them a reason to send patients to the app instead of the paper register.

**The money, honestly.** A standard booking settles about ₹24.76 (₹25.37 charged, minus about ₹0.61 Razorpay fee), but **₹3.87 of that is
GST owed to the government**. The real margin is about **₹20.89**, and after the incentive about **₹16.14**. TokenWalla pays this out of its
own revenue. It is never billed to or deducted from a hospital or doctor, and the patient's price and receipt do not change. Not tax advice:
commission paid to one person above ₹20,000 a year may need TDS (194H). At ₹4.75 that is about 4,200 bookings a year from one hospital, so not
yet, but check with the CA before it gets close.

**Decisions (Vishnu, 2026-11-07).**
1. **Payee: one staff person per hospital.** The hospital enters their name and UPI. There are no staff logins and no per-staff attribution.
2. **Eligible: paid and COMPLETED only.** All of these must hold: `Booking.status == COMPLETED`, a `Payment` with `status == PAID` and
   `platform_fee > 0`, and no `Refund`. That leaves out pass redemptions (₹0 to us), free walk-in and self check-in tokens (no Payment),
   cancellations and no-shows. **Doctors and scans both count**, since the rule is "we earned a service fee".
3. **Paid manually,** like doctor payouts. The hospital dashboard shows the running total. Vishnu pays from the Slice account and marks it
   paid with the UTR.
4. **Behind a flag, `STAFF_INCENTIVE_ENABLED`, default False.** Off really means stop: no back-fill when it is turned on again (see below).
   Adding it to CLAUDE.md's flag table is **its own commit**, per the rule there.

**Backend.**
- `payments/fees.py`: `STAFF_INCENTIVE = Decimal('4.75')` and `STAFF_INCENTIVE_FROM = date(...)`, the merge date, so the first run doesn't
  reach back over history. The amount is a server constant, never read from a request, and not set per hospital.
- `settings.py`: `STAFF_INCENTIVE_ENABLED = config(..., default=False, cast=bool)`, the same pattern as `PASS_ENABLED`.
- New model **`payments.StaffIncentive`**: `hospital` FK, `booking` **OneToOneField** (this is the idempotency: one row per booking, ever),
  `amount` Decimal, `paid_at` null, `utr` blank, `created_at`. **Do not reuse `DoctorLedger`.** Its mark-paid flips
  `doctor_payout_status`, so a mixed row would settle a doctor's booking or pay incentive money into the hospital's account.
- `Hospital`: add `incentive_name`, `incentive_upi`, both blank by default, and `incentive_upi_changed_at` (nullable). They are served
  **only** through the existing owner-or-admin `payment-details` endpoint (`HospitalPaymentDetailsSerializer`, additive keys), never on the
  public hospital serializers. Validate the UPI format (`name@handle`). When the UPI changes, stamp `incentive_upi_changed_at` and log it
  with the requester's IP and User-Agent, the way the failed-login lines do.
- `run_daily_payouts`: a new `_ledger_staff_incentives()` step. It finds eligible bookings dated on or after `STAFF_INCENTIVE_FROM` with no
  `StaffIncentive` row and creates one per booking (`get_or_create` on `booking`). The amount is `STAFF_INCENTIVE` if the flag is on, else
  **₹0**. The ₹0 row marks the booking as handled, so turning the flag on later never pays for bookings completed while it was off, and
  the audit trail shows the flag was off. It writes no row for a hospital with no `incentive_upi` yet; those bookings wait and are
  picked up once the UPI is entered, which is fair, because the staff person did the work.
- `GET /api/hospitals/<pk>/incentive/`, owner hospital or admin (`_is_owner_or_admin`): `{enabled, per_booking, month_count,
  month_amount, unpaid_amount, paid_total, payee_set}`. It lists no individual bookings.
- `GET /api/payment/incentives/pending/` (`IsAuthenticated, IsAdmin`): per hospital, the unpaid amount (`amount > 0, paid_at IS NULL`,
  booking still has no refund), the count, the payee name and UPI, and `incentive_upi_changed_at`.
- `POST /api/payment/incentives/mark-paid/` (admin): `{hospital_id, utr, expected_amount}`. Inside `transaction.atomic()` with
  `select_for_update()`, re-sum the unpaid rows. If the sum ≠ `expected_amount`, refuse with 409 so a stale screen never stamps money it
  didn't show. Then stamp `paid_at` and `utr` on exactly those rows. A blank `utr` is refused.

**Web.**
- `src/hospital/HPayments.js`: a "Staff incentive" block with the name and UPI fields, explained as "₹4.75 to this person for every paid
  booking your patients complete".
- `src/hospital/Hdashboard.js`: one card, "Staff incentive: ₹X this month (N bookings) · ₹Y waiting to be paid". It is hidden when the flag
  is off, and when the payee isn't set it says "Add a UPI in Payments to start earning".
- `src/ADMIN/Payouts.js`: a second section, "Staff incentives", with one row per hospital and a Mark paid button that takes a UTR. It shows
  a ⚠ when `incentive_upi_changed_at` is within 7 days.

**Security: what can go wrong and what stops it.**
- *Staff book for themselves to farm it.* Each eligible booking costs the payer at least ₹25.37 to earn ₹4.75, so it's a loss. A pass is
  ₹35 for one eligible visit, since the redeem visit has `platform_fee = 0`, so that's a loss too.
- *Staff create free tokens.* Walk-in (`POST /api/bookings/walk-in/` is still live for installed apps), self check-in and pass
  redemptions have no paid service fee, so they are excluded by rule 2. **This is the one rule that must never loosen.**
- *Staff mark a no-show COMPLETED.* That is still a real, captured, non-refundable payment, so the worst case is ₹4.75 on a booking we
  were paid ₹20.89 for. Accepted.
- *Someone with the shared hospital password redirects the UPI.* Payout is manual, and Vishnu sees the payee and a recent-change ⚠ before
  paying. The change is logged with IP and UA, and the field is never public.
- *Double payment.* The OneToOne on `booking`, mark-paid under `select_for_update()`, and the `expected_amount` check.
- *Refund after ledgering.* A refunded booking is never ledgered or counted as unpaid. If the money was already paid out, we eat ₹4.75 and
  claw back nothing.
- *Client sends an amount.* No endpoint accepts one. `expected_amount` is only compared, never written.

**Migration.** One new table, plus three blank or nullable columns on `Hospital`. Additive only, and safe to run before the code.

**Contract.** Nothing changes on `/api/payment/*` booking or verify shapes. The `payment-details` response gains three keys, and there are
three new endpoints. Installed apps ignore all of it.

**Tests (written first; no `threading.Thread` is added, compute dates from `timezone.localdate()`).** A paid COMPLETED booking gets
exactly one ₹4.75 row, and a second run writes nothing. CANCELLED, NO_SHOW, refunded, pass-redeemed (`platform_fee = 0`), walk-in (no
Payment) and pre-`FROM` bookings get no row. With the flag off, the row is ₹0 and turning the flag on doesn't change it. A hospital with no
UPI gets no row until one is set. The hospital endpoint refuses another hospital (403), and its totals are right across a month boundary.
Pending and mark-paid refuse non-admins. Mark-paid refuses a blank UTR and an `expected_amount` mismatch (409), and stamps only unpaid
rows. A bad UPI format gets 400, and a UPI change stamps `incentive_upi_changed_at`. The public hospital serializer doesn't expose the
incentive fields.

**Not in v1.** Several staff per hospital, referral QRs per person, WhatsApp to staff when paid, automatic payout (never; see "Doctor
payouts are MANUAL"), and per-hospital amounts.

**App mirror (next build, optional).** The hospital app's dashboard card and payee fields. The website is enough to start.

**Open questions for Vishnu.** The `STAFF_INCENTIVE_FROM` date (default: the merge day). How often you'll pay, weekly or monthly; this
changes nothing in code. Which Hindupur hospital hears about it first.

**Done when** one hospital's front desk has entered a UPI, the flag is on, and the first incentive has been marked paid with a UTR.

**60x. Two ledger fixes from the 2026-11-17 staff money audit 🟢 — LIVE 2026-11-18 (#292 → `92e8c32`, `/health/` → `92e8c328` checked).** Review added a third guard: the run now locks the booking, then the payee's row (staff member, or the hospital for the main desk), then re-reads the UPI, since a UPI edit never touches the booking. Migration `bookings/0020` (nullable `incentive_rate`) is additive. **After tonight's 20:30 run:** check `/Adashboard/payouts` shows one staff row per completed paid booking. SQLite can't prove the row locks; that is code review plus a manual Postgres run, as with the other lock paths. The rest of the path held up:
one row per booking, locked mark-paid with `expected_amount`, picks scoped to the hospital, no refund on a COMPLETED booking.
(1) The nightly run re-checked only status and refund under the lock, so a UPI cleared, or a desk re-pick to someone with no UPI, in the
window between the scan and the lock wrote ₹7 to a person with nowhere to send it. The lock now re-runs the scan's own queryset.
(2) The rate came from the flag at the 20:30 run, so a mid-day flip re-priced finished visits: off at 15:00 recorded the morning's
earned visits at ₹0 (after the desk toast said ₹7), on at 15:00 paid ₹7 for visits finished while off. `Booking.incentive_rate` is now
stamped by Complete and `close_stale_bookings` (additive nullable column, `bookings/0020`), and the ledger pays it. An earned booking
with no UPI stays held whatever the flag does later. A NULL rate (completed before this) follows the flag as before. No API or app change.

### ~~61. Doctor on leave for a day: close it, tell the patients, free reschedule~~ ✅ 2026-11-07 — SHIPPED: web #217 → `41fd151` LIVE, app #81 → `f752bb7` merged (in no build as of 2026-11-07)

**What shipped (carried from the unmerged wrap PR #218).** All of it, as planned. Two app-only limits: the app picks the day from chips covering
the next 14 days (no date-picker package; the website has no limit), and its result shows through `Alert`, so Expo web shows nothing. The
migration `doctors/0021_doctor_leave` is a new table only. **Not seen:** the button on the live dashboard, a real push or WhatsApp for a future
date, the app screens on a device.

**The plan as agreed:**

**Why.** The Unavailable switch (card toggle and Edit Doctor form) already flags **today's** CONFIRMED/ON_HOLD bookings `free_reschedule`
and sends push + the approved `doctor_unavailable` WhatsApp (`doctors.views._notify_doctor_unavailable`). It has two gaps: it only works
for today, and it closes the doctor for **every** date until someone switches it back. A hospital that knows on Monday that the doctor is
away on Thursday has no way to say so.

**Decisions (Vishnu, 2026-11-07).**
1. **One date at a time,** today or later. No date ranges (a week off is several taps).
2. **Patients get a free reschedule only.** No refund path, and no money code touched.
3. **An optional short reason** ("Out of station"), shown in the push and on the patient's booking. WhatsApp keeps the approved template
   unchanged (its `{{4}}` is already the date), so no Meta submission. No free-text broadcast.
4. **Website + backend first.** The API is additive, so installed apps keep working. The app's hospital dashboard follows in a release batch.

**Backend.**
- New model `doctors.DoctorLeave`: `doctor` FK, `date`, `reason` CharField(max 120, blank), `created_at`; unique on `(doctor, date)`.
  Additive migration only.
- `POST /api/doctors/<id>/leave/` `{date, reason}` (owner hospital or admin, same permission as `set-delay`). It refuses a past date, a
  date past `max_days_ahead`, and a reason over 120 characters. `get_or_create`, so posting the same day twice doesn't re-notify. Returns
  `{date, reason, affected}`.
- `DELETE /api/doctors/<id>/leave/?date=YYYY-MM-DD` reopens the day. It does **not** clear `free_reschedule` on bookings already flagged,
  because those patients were already told.
- `_notify_doctor_unavailable(doctor_id, date=None, reason='')`: defaults to today, so both existing callers are unchanged. Still the
  same background thread, and tests still patch it (CLAUDE.md trap 1).
- `push_doctor_unavailable(booking, reason='')`: appends the reason to the body when given.
- **Block the day in one place:** `bookings.capacity.check_slot_timing` raises `SlotUnavailable(reason='on_leave')` for a doctor with a
  `DoctorLeave` on that date. That covers new bookings, the paid reschedule and the free reschedule (so nobody gets rescheduled *into*
  a leave day). Scans have no leave and are untouched.
- `slot-availability` gains `on_leave: bool` and `leave_reason`. `DoctorSerializer` gains `leave_dates`: upcoming `[{date, reason}]`.
  `BookingSerializer` gains `leave_reason` (the reason when the booking's date is a leave day, else ""). All additive keys.

**Web.**
- `src/HOSPITAL/Hdashboard.js`: an **"On leave…"** button on each doctor card and inside the Edit Doctor modal. Both open one small modal:
  a date input (`min` today, `max` the booking window), an optional reason, and the note "Patients booked that day get a WhatsApp + app
  alert and a free reschedule". After saving, toast "N patient(s) notified". The card lists upcoming leave days with a × to reopen one.
- `src/componets/DoctorsDetails.js`: a leave day shows "Doctor on leave — <reason>" instead of slots.
- `src/componets/MyBookings.js`: the existing free-reschedule banner shows the reason when there is one.

**Tests.** Backend: create/duplicate/past/too-far/permission, the booking + both reschedule paths refused on a leave day, only that
date's bookings flagged, delete reopens. Patch `doctors.views._notify_doctor_unavailable`. Web: the modal, the toast, the leave chip, the
patient-side text. Bump CLAUDE.md's test-count line to what the suite prints.

**Not doing:** date ranges, a refund option, custom WhatsApp text, the app's hospital screens (next release batch), and scans' leave.

### 62. Continue with Google (patients, then hospital staff, then the app) 🟡 — slices 1 and 2 LIVE (#219 → `05bd8cb`, #221 → `28aa87f`); slice 3 (the app) MERGED 2026-11-08 (app #82 → `789f39d`), shipped in vc55 (1.8.0)

**Where it stands (carried from the unmerged wrap PR #223, written 2026-11-07; app #82's state not re-read since).**
- **Patient sign-in is confirmed working on the live site.** The hospital path has been tested only in code and a stubbed browser. Vishnu:
  `/Hlogin` → Profile → **Google sign-in** → add a Google account (OTP to the hospital mobile) → private window → Continue with Google on
  `/Hlogin` → dashboard → remove it → that device is signed out.
- **The app (slice 3).** Vishnu creates the Android OAuth client in project `tokenwalla-a681c` (package `com.vishnu2004.Tokenwalla` plus the
  SHA-1 of the EAS keystore and of the Play app-signing key; `docs/GOOGLE_SIGNIN_SETUP.md` §6; without it the picker fails with
  `DEVELOPER_ERROR`), merges app #82, and tries a `development` or `preview` build, never `production`. It is a native change, so it reaches users
  only in a production build. If `/auth/google/` answers 401 after the picker succeeds, add the Android client ID to `GOOGLE_OAUTH_CLIENT_IDS`.
- **Gotcha that cost time:** `GOOGLE_OAUTH_CLIENT_IDS` on Railway first did not reach the running API, so the site said "Google sign-in is not
  available right now" (the backend's 503). The name must be exactly `…_IDS`, on the production API service, and deployed. Vishnu fixed it.
- **Next slice if wanted:** staff managing their Google links inside the app; iOS needs its own OAuth client and the plugin's `iosUrlScheme`.


**Decisions (Vishnu, 2026-11-07).**
1. **Patients and hospital staff**, in that order. Admin login stays as it is.
2. **The mobile stays the account.** After a first Google sign-in the patient types a mobile and proves it with the usual
   OTP. That number's existing account gets the Google account linked to it, or a new patient account is created on it.
   After that, Google alone signs them in. Nothing is ever matched on email (a User's email was never verified).
3. **Hospital staff link from inside the dashboard, and a hospital can have many links.** While signed in normally, the hospital
   adds staff Google accounts; each can be removed. An email match never grants access.
4. **Three PRs:** (1) backend + website for patients, (2) hospital staff, (3) the app (`tokenwalla.app`), each its own slice.
5. The Web OAuth client was created 2026-11-07 in the existing project `tokenwalla-a681c` (also the app's Firebase project): client ID
   `772828281271-4d2013582j15vtnj330ae4rhemvnqo1e.apps.googleusercontent.com`. `docs/GOOGLE_SIGNIN_SETUP.md` is the guide for the rest.

**Slice 1: patients, backend + website (this PR).**
- `users.GoogleIdentity` (`sub` unique, `user` FK, `email`, `created_at`, `last_used_at`). Additive migration `0005`. It is an FK,
  not one-to-one, so slice 2 can hang several staff off one hospital User.
- `POST /api/auth/google/ {credential}` verifies the ID token with `google-auth` (signature, `iss`, `exp`, `aud` ∈
  `GOOGLE_OAUTH_CLIENT_IDS`). A linked `sub` signs in, with the same response shape as `/auth/login/`. An unknown one returns
  `{needs_mobile, link_token, name, email}`; the `link_token` is signed and lasts 10 minutes.
- `POST /api/auth/google/link/ {link_token, mobile, otp_token}`: the `otp_token` is **required** here (a new endpoint, so no legacy
  client). It refuses a blocked number, a hospital number and an admin number. A new account has an unusable password, so it signs in
  with Google or an OTP, and Forgot Password sets one.
- Admin account delete also deletes the person's Google links. The admin has a read-only **Google identities** list, where deleting a
  row unlinks it.
- Web: `GoogleSignIn` (Google's own button) on `/login` and `/profilecreate`, plus `GoogleMobilePrompt` (mobile → OTP). Both are
  hidden while `REACT_APP_GOOGLE_CLIENT_ID` is unset. The CSP in `vercel.json` allows `accounts.google.com/gsi/`.
- **Off until** Vishnu sets `GOOGLE_OAUTH_CLIENT_IDS` (Railway) and `REACT_APP_GOOGLE_CLIENT_ID` (Vercel, then a fresh build). Both
  hold the same public Web client ID. Neither is a session's to set.
- `/privacy` now says it (what we collect, who we share with, the third-party table; "Last updated: November 2026"). Vishnu set both
  variables 2026-11-07, so the button appears on the first build after this merges.

**Slice 2: hospital staff (built 2026-11-07).** Decided with Vishnu: (1) **adding** a link needs the hospital signed in AND an OTP sent to the
hospital's own mobile; (2) **removing** a link signs out the devices that Google account opened; (3) a **password reset removes every link**.
- `users.LoginSession.google_identity` (nullable FK, `SET_NULL`; additive migration `0006`) records which link opened a session.
  `issue_tokens(user, request, google_identity=None)`.
- `GET / POST /api/auth/google/identities/` and `DELETE /api/auth/google/identities/<id>/`, **role `hospital` only** (an admin is
  refused, though `IsHospitalStaff` would let one in). POST takes `{credential, otp_token}`: the OTP is for `request.user.mobile`, never a number
  the caller names, and is required. At most 10 links; adding one already on this hospital is idempotent; one on another account is a 409.
- `/api/auth/google/` signs a linked hospital user in through `issue_tokens`, so the device shows in Signed-in devices, and applies the
  password login's status gate (`hospitals.views.hospital_status_block`: pending, rejected, not active) and its payload
  (`hospital_user_payload`), both extracted from `HospitalLoginView` and shared. A blocked user or a missing hospital row is a 403.
- The hospital reset (`/hospitals/reset-password/` and `/auth/reset-password/` for a hospital user) deletes the links, after it revokes the sessions.
  A patient's reset keeps the patient's link.
- An unknown Google account on the hospital login page is told how to get linked; it is never offered a patient sign-up. The patient link flow
  refuses a hospital number and says where to go.
- Web: `GoogleButton` (Google's button, extracted), `GoogleSignIn audience="hospital"` on `/Hlogin`, and `hospital/GoogleStaffSignIn` on
  the profile (OTP → pick Google account; list; Remove with a sign-out warning). A hospital-linked account used on the PATIENT page still
  lands on `/Hdashboard`; a patient account used on `/Hlogin` is not stored as a hospital session.
- **Not in the app yet:** installed apps keep the password login. The app needs slice 3 for any Google button.
- Open: a **mobile change** (`PATCH /hospitals/<id>/` with an OTP) does not touch the links. Add it to the reset's cleanup if Vishnu wants a
  number change to cut staff access too.

**Slice 3: the app (`tokenwalla.app`) — BUILT 2026-11-07, app PR #82, not merged, in no build.** Android only (every release is an Android
bundle); iOS waits for its own OAuth client and the plugin's `iosUrlScheme`.
- One **Continue with Google** button on the shared login screen and on register, for patients and hospital staff: the server returns the
  `/auth/login/` shape and `finishLogin` routes by role. A new Google account gets a bottom sheet (mobile, OTP, then `/auth/google/link/`);
  no SMS until Send OTP. Strings in en, hi, te, kn.
- `@react-native-google-signin/google-signin` **16.2.0** (pinned; 17.0.0 is brand new). It is a **native change**, so it ships only in the
  next production build, and can't be tried in Expo Go. `RELEASING.md` in the app repo carries a note so the releaser sees it. Merging ships nothing.
- `services/googleAuth.ts` loads the module lazily (Expo Go and older builds show no button), asks Google for the **Web** client ID, and
  forgets the account afterwards so a shared tablet gets the picker. `/auth/google/` and `/auth/google/link/` are public in `api.ts`,
  matched exactly so `/auth/google/identities/` keeps its token.
- **Vishnu, before it works on a device:** create an **Android OAuth client** in project `tokenwalla-a681c` (package
  `com.vishnu2004.Tokenwalla`) with the **SHA-1** of the EAS keystore and of the Play app-signing key. No new Railway value is expected: with
  `webClientId` set, Google issues the ID token to the **Web** client, which `GOOGLE_OAUTH_CLIENT_IDS` already holds. **Confirm on the first
  device test:** if `/auth/google/` answers 401 for a token the picker did return, the audience differs, and the Android client ID goes into
  `GOOGLE_OAUTH_CLIENT_IDS` (comma separated).
- Not done: staff **managing** their links in the app (the website's Profile → Google sign-in is the only place); the app's hospital
  profile would call `/auth/google/identities/…`. Next app slice if wanted.
- Open: the Hindi, Telugu and Kannada wording was written without a native reader (Telugu is the pilot language).

**Not doing:** Google on the admin login, matching accounts by email, Google-only accounts without a mobile, a Google "unlink"
button for patients (the admin can unlink; to be added if anyone asks).

### 63. Auth hardening: the login OTP oracle and the admin setup key ✅ — DONE 2026-11-07 (#224 → `ec0d863`); spec in `ACTIVE_TASK.md`

Found 2026-11-07 by a security review that covered **only** the auth layer (settings, routing, permissions, `users/`, hospital
login). Payments, bookings, doctors, hospitals, scans, notifications and the web frontend were **not** reviewed; finishing that is
its own later item. One branch (`fix/auth-otp-cap-admin-setup`), one PR, three commits, no migration, no `/api/payment/*` or
`/api/bookings/*` change, no app change.

1. 🔴 **Login is an unlimited OTP oracle.** `LoginView` and `HospitalLoginView` check the password field as an OTP with
   `register_failure=False`, so wrong codes never hit `OTP_MAX_ATTEMPTS`, and the password lockout doesn't cover the OTP check.
   About 1,500 guesses per IP per code against 900k codes. Fix: check the OTP only when the password failed, and count it.
2. 🔴 **`/auth/create-admin/` resets and promotes existing accounts** (`get_or_create`, then a new password and superuser). Anyone
   holding `ADMIN_SETUP_KEY` (item 57: possibly exposed) can take over Vishnu's admin login. Fix: 409 once an admin exists or the
   mobile has an account. **Vishnu, separately: delete `ADMIN_SETUP_KEY` on Railway** (item 57 step 4).
3. 🟡 `GET /auth/users/?page_size=` → 500 on non-numbers, no ceiling. Fix: parse safely, clamp to 1..500 (the admin pages ask for 500).

Found and left alone, on purpose: the legacy `otp_verified` flag (item 17), and account enumeration through `check-mobile` and the
login messages (the login pages depend on it).

### 64. Money-path races and guards: payments and bookings ✅ — DONE 2026-11-07: 64a (#225), 64b (#228), 64c (#229)

Found 2026-11-07 by a review of `backend/payments/` and `backend/bookings/` (doctors, hospitals beyond login, scans, notifications and the
web frontend are still **not** reviewed). Findings 1 to 4 were **reproduced on `main` `41fd151`** with a throwaway test (since deleted).
Read `CLAUDE.md` first: every money rule and all four test traps apply. Patch every notification thread the tests reach
(`payments.views._dispatch_booking_notifications`, `bookings.views._whatsapp_async`), and finish with
`manage.py test -v 2` showing zero `graph.facebook.com` lines.

**Three PRs, in this order. Each is its own branch off `main` and goes through `/ship`. Don't merge them into one.**

| PR | Branch | Fixes | Migration |
|---|---|---|---|
| 64a | `claude/vibrant-keller-xiv73a` (built 2026-11-07) | 1 | yes, `payments/0018_paymentclaim` — one new table (additive) |
| 64b | `fix/booking-status-guards` | 2, 3 | none |
| 64c | `fix/booking-small-guards` | 4, 5, 6, 7, 8 | none |

64a is the only one someone can exploit for money today, so it comes first. It touches different files from item 63 (`users/`, `hospitals/views.py`),
so the two can run in parallel sessions. Expect a merge conflict in `CLAUDE.md`'s test-count line and in this file, nothing else.

**API contract (all three PRs):** no response shape changes, no new status values, and no new fields required from the
mobile app. Every new refusal uses a shape the endpoint already returns: `{message}` with 400/409 on `/api/bookings/*`, and
`{success: false, refunded, message}` on `/verify/`. Say so in each PR description, because `/ship` checks it.

---

#### PR 64a — Fix 1 🔴: one payment can end up both booked AND fully refunded

**The bug.** Two concurrent `POST /api/payment/verify/` calls for the same `order_id`: A with an invalid slot (`"slot": "11:59 PM"`), B with
a valid one. Both pass the duplicate check at `payments/views.py:688` before either commits. B creates the booking. A raises
`SlotUnavailable` and `_refund_unfulfillable_booking` (`payments/views.py:93`) refunds the **full** captured amount, without checking
whether this payment got a booking. That refund is recorded only in the log, never in `Refund`. So `run_daily_payouts` (which only skips
bookings that have a `Refund` row) still ledgers the doctor's full fee once the visit completes. For a `FULL` doctor, each attempt costs
TokenWalla the consultation fee plus the gateway fee. Reproduced: B → 200 with a booking, A → refunded ₹225.37, booking CONFIRMED.

**The fix: a claim row both paths must win.** Add `payments.PaymentClaim` (migration `0018`, new table only):

```python
class PaymentClaim(models.Model):
    """Which outcome a captured payment got: a booking, or a refund because no
    booking could be made. Exactly one, enforced by the unique payment_id."""
    BOOKING, REFUND = 'BOOKING', 'REFUND'
    payment_id = models.CharField(max_length=100, unique=True)
    order_id   = models.CharField(max_length=100, blank=True, default='')
    kind       = models.CharField(max_length=10, choices=[(BOOKING, 'Booking'), (REFUND, 'Refund')])
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    amount     = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reason     = models.CharField(max_length=30, blank=True, default='')
    razorpay_refund_id = models.CharField(max_length=100, blank=True, default='')
    created    = models.DateTimeField(auto_now_add=True)
```

Register it read-only in `payments/admin.py`. It also turns the log-only `oversold_refund` lines into rows you can reconcile.

1. **Booking side** (`_handle_new_booking`, the `with transaction.atomic():` at `payments/views.py:835`): when `payment_id` is non-blank, make
   the **first** statement in the block `PaymentClaim.objects.create(payment_id=..., order_id=..., kind=BOOKING, user=request.user,
   amount=breakdown['final_amount'])`. The blank-`payment_id` path (`RedeemPassView`) creates no claim.
2. **Refund side** (`_refund_unfulfillable_booking`): open one `transaction.atomic()`. Inside it, create the claim with
   `kind=REFUND, reason=reason.reason, amount=amount` (it needs `order_id` passed in; add the argument at the three call sites), or on
   conflict re-read it with `select_for_update()`. Then make the Razorpay call inside that same block, holding the row, just as
   `process_cancellation_refund` holds the Payment row. Two bad-slot verifies then queue behind each other instead of both calling Razorpay.
   Catch a Razorpay error inside the block so the claim is kept (without a refund id) for the retry.
   - **If the create raises `IntegrityError`** because a claim exists: re-read it. `kind == BOOKING` → return
     `_idempotent_booking_response(Booking...get(payment_id=...))` and refund nothing. `kind == REFUND` with a `razorpay_refund_id` → return
     the existing "refunded" response and don't call Razorpay again. `kind == REFUND` without one (an earlier attempt failed) → go on to
     refund.
   - **Before refunding**, call `find_existing_refund(payment_id)` and adopt any id it returns, exactly as `process_cancellation_refund` does.
   - **After a successful refund**, save `razorpay_refund_id` on the claim. Keep the existing log lines and response shapes as they are.
3. **The `IntegrityError` handler** (`payments/views.py:1053`): it already returns the idempotent response when a Booking exists. Add: else,
   if a `REFUND` claim exists for this `payment_id`, return the same "refunded" response the refund path gives (409, `refunded: True`,
   message from the claim's reason). Only after that fall through to the generic 409.
4. **Leave the up-front duplicate check at line 688.** It's still the fast path for an ordinary retry.

**Tests:** new `payments/tests_verify_claim.py`, with fixtures copied from `payments/tests_integration.py` `WorldMixin`/`VerifyNewBookingTests`.
1. **The race, refund first.** Patch `payments.views.refund_payment` with a side effect that, on its first call, posts the *valid-slot*
   verify for the same order and records that response, then returns `{'id': 'rfnd_x'}`. Post the invalid-slot verify. Assert:
   - the inner (valid) verify did **not** create a booking, and got the refunded 409;
   - exactly one `refund_payment` call;
   - one `PaymentClaim(kind=REFUND)`;
   - no `Booking` for the payment id.

   **Run it against the current `main` first and confirm it fails** (today it creates the booking). The probe that found this used exactly this
   interleaving.
2. **The race, booking first.** Create a `PaymentClaim(kind=BOOKING)` and its Booking. Call the invalid-slot verify with the duplicate check
   bypassed (patch `Booking.objects.filter(payment_id=...)` or call `_refund_unfulfillable_booking` directly). Assert no `refund_payment`
   call and the idempotent booking response.
3. **A retried bad-slot verify refunds once.** Post the invalid-slot verify twice: one `refund_payment` call, and the same
   `refunded: True` response both times.
4. **A refund that failed is retried.** First call raises, second succeeds → a second `refund_payment` call, and the claim ends with the
   refund id.
5. Everything in `payments/tests_payments.py`, `tests_pass.py` and `tests_integration.py` stays green unchanged.

---

#### PR 64b — Fixes 2 and 3: status changes that move money

**Fix 2 🔴: a hospital can mark a future booking no-show or completed.** `NoShowView` (`bookings/views.py:273`) and `CompleteBookingView`
(`:247`) check no date. Reproduced: a booking dated three days out → no-show → 200. After that the patient can't cancel, so gets no refund,
and `run_daily_payouts` ledgers the full fee to the provider (it pays out both `COMPLETED` and `NO_SHOW`).

Add a helper in `bookings/views.py` and call it in both views after the access check, before `_claim_transition`:
- **Complete:** refuse with 400 `{'message': "This booking is for <date> — it can't be completed before that day."}` when
  `booking.date > timezone.localdate()`. Completing early on the same day stays allowed (the doctor ran ahead).
- **No-show:** refuse with 400 when `booking.date > today`. Also refuse when `booking.date == today`, the status is `CONFIRMED`, and
  `booking.scheduled_datetime` is not None and still in the future: "The <slot> slot hasn't started yet." `IN_PROGRESS` and `ON_HOLD`
  bookings on the day stay allowed (the patient was in the queue), and so does a slot that doesn't parse (`'Walk-in'`) on the day.
- Don't touch `CallNextView`, the QR scan or the crons (`mark_daily_no_shows` already filters `date__lt=today`).

Tests in a new `bookings/tests_status_date_guards.py`. Compute every date from `timezone.localdate()` (trap 2) and pin the clock for the
same-day cases (trap 3). Patch `bookings.views._whatsapp_async`. Cases:
- future no-show → 400; future complete → 400. **Both red on the current code.**
- today, CONFIRMED, slot not started → 400; today, slot started → 200.
- today, ON_HOLD → 200; yesterday → 200 for both.

Grep the web tests (`src/**/Hdashboard*.test.js`) for a no-show or complete on a future date. If one exists, it's asserting the bug:
change it and say so.

**Fix 3 🟠: cancelling while staff mark the visit done refunds a completed visit.** `CancelBookingView` (`bookings/views.py:398`) refunds
first and changes the status afterwards. Staff pressing Complete during the roughly one-second Razorpay call wins the status. Reproduced:
- the patient gets a 70% refund on a COMPLETED booking;
- the patient is told "This booking has already been cancelled";
- the doctor is never ledgered, because the payout job skips refunded bookings.

The comment on `_claim_transition` says this case is fixed. It isn't.

Fix: make the status change and the refund **one transaction, status first**:

```python
try:
    with transaction.atomic():
        claimed = (Booking.objects.filter(pk=booking.pk, status='CONFIRMED')
                   .update(status=Booking.CANCELLED))
        if not claimed:
            return Response({'message': 'This booking has already been cancelled.'}, status=400)
        _, refund_info = process_cancellation_refund(booking)   # booking.status in memory is still CONFIRMED
except RefundNotAllowed as exc: ...   # unchanged
except Exception as exc: ...          # unchanged 502; the rollback puts the booking back to CONFIRMED
booking.status = Booking.CANCELLED
```

**Why it works.** On Postgres the conditional UPDATE row-locks the booking until commit, so staff's own conditional UPDATE waits, then
matches nothing and gets its existing 409. A Razorpay failure rolls the status back, so the "never cancelled without a refund" rule holds.
A refund that reached Razorpay before a rollback is adopted on retry by `find_existing_refund`, which `process_cancellation_refund`
already does.

Don't call `_claim_transition` here: it sets `booking.status = CANCELLED` in memory, and `process_cancellation_refund` would then raise
`RefundNotAllowed`. Keep the pass settlement and notifications after the block, unchanged. Rewrite the `_claim_transition` docstring
paragraph that describes this race so it says what actually guards it now.

**Lock order:** this takes Booking, then Payment (inside `process_cancellation_refund`). Grep `select_for_update` across `backend/` and
confirm nothing takes Payment, then Booking. If something does, stop and report it rather than guessing.

Tests in `bookings/tests_status_date_guards.py` or a new `bookings/tests_cancel_race.py`. Patch
`payments.razorpay_utils.refund_payment` with a side effect that runs staff Complete on the same booking, and
`payments.razorpay_utils.find_existing_refund` → `''`. Assert:
- the cancel → 200;
- the inner Complete → 409;
- the booking ends CANCELLED with one `Refund` row.

**Red on the current code** (it ends COMPLETED). Also: the refund raising → 502, booking still CONFIRMED, no `Refund` row. An existing test
may already cover this; keep it green.

---

#### PR 64c — Fixes 4 to 7: smaller guards

**Fix 4 🟠: bookings for a doctor who is away today, or at a hospital that isn't active.**
- `Doctor.available` is a sticky toggle that the site labels "Available today". Switching it off flags and notifies **today's** bookings
  only (`doctors/views.py:37`).
- Neither `_create_booking_order` (`payments/views.py:490`) nor `_handle_new_booking` checks it. A booking for today made after the toggle
  goes through (reproduced, 200) and gets neither the alert nor the free reschedule.
- Neither checks the hospital's `status` either, which listings already filter to `'active'` (ROADMAP 21).

Fix, in new-booking paths only (not `check_slot_available`, which the paid reschedule also uses):
- **`_create_booking_order`:**
  - `doctor.hospital.status != 'active'` → 404 "Doctor not found.";
  - the requested `date` is today and `not doctor.available` → 409 `{message: '<name> is not available today. Please pick another date.'}`.
- **`_handle_new_booking`**, after the `check_slot_available_locked` / `check_scan_slot_available_locked` call, on the locked row:
  - the same two doctor checks → raise `SlotUnavailable(..., reason='unavailable')`, which reaches the existing refund path (409);
  - for scans, `not provider.available` or `provider.center.status != 'active'` → the same.

  This covers `RedeemPassView` too.
- **Don't** refuse future dates for an unavailable doctor. Whether the toggle should block them is a question for Vishnu (below).

Tests: today plus unavailable → create-order 409 and verify refunded; tomorrow plus unavailable → books; pending hospital → 404;
unavailable scan at verify → refunded.

**Fix 5 🟡: mark-paid can mark rows nobody paid.** `MarkPayoutPaidView` (`payments/views.py:1638`) batches every unbatched ledger row at click
time, so a row `run_daily_payouts` wrote after the admin opened the screen is marked paid without being paid. `MarkIncentivesPaidView` already
guards against this. Mirror it: accept an **optional** `expected_amount`. When it's present and differs from the locked total → 409
`{message: 'The amount owed has changed. Reload and check it again.', current_amount}`. Absent → today's behaviour, so nothing else
breaks. In `src/ADMIN/Payouts.js` send `expected_amount: row.amount`, as the incentives call does at line 75. Tests: mismatch → 409 and
no batch created; match → 200; absent → 200. Plus a web test that the request carries the amount.

**Fix 6 🟡: the free reschedule can overfill a slot.** `RescheduleBookingView` (`bookings/views.py:558`) row-locks only the bookings already
in the target slot, so two concurrent moves into a one-seat-left slot both pass. Inside its `transaction.atomic()`, first lock the provider
row: `Doctor.objects.select_for_update().get(pk=booking.doctor_id)` or the Scan equivalent, the way `check_slot_available_locked` does.
Then count as now. A true-concurrency test needs Postgres: add one `skipUnless`'d like the existing ones, and say in the PR that CI
doesn't prove it.

**Fix 7 🟡: a malformed body crashes verify after the money is taken.** `booking_data.get('date', '').strip()` (`payments/views.py:810`,
`:1094`; the same in `RescheduleBookingView` at `bookings/views.py:530`) raises a 500 when `date` or `slot` isn't a string, or when
`booking` isn't an object. On `/verify/` that happens after capture, with no booking and no refund. Use `str(x or '').strip()`, and
`booking_data = request.data.get('booking') if isinstance(..., dict) else {}`. Tests: `"date": 20261110` and `"booking": "x"` → 400, not 500.

---

#### Decided by Vishnu, 2026-11-07

- **"Unavailable" blocks today only.** Fix 4 stays as written. Future dates stay bookable: a hospital closes a future date with the
  per-day *On leave* button (item 61).
- **The absence refund is closed** → Fix 8 below, in PR 64c.

**Fix 8 🟡 (PR 64c): close the absence refund.** `AbsenceRefundView` (`bookings/views.py:480`) claws a doctor's fee back with a negative
ledger row, but nothing refunds the patient, so TokenWalla would keep a consultation fee for a visit that didn't happen. No web screen
calls it.
- **The change:** keep the route, so an old client gets a message and not a 404, but make `post` return 410
  `{message: 'This action is no longer available. Contact TokenWalla support if a doctor missed a visit.'}` after the existing access check,
  and write nothing.
- **Leave alone:** `refunds.record_absence_refund` and the `ABSENCE_REFUND` ledger reason. Existing rows are still read by the payout
  summary and `run_daily_payouts`, and `payments/tests_payments.py` calls the function directly.
- **Tests:** a POST as the owning hospital → 410 and no `DoctorLedger` row; another hospital → still 403.

#### When each PR merges

Bump `CLAUDE.md`'s test-count line in the same PR. Add a WORKLOG line. Strike the fix here. 64a's migration is additive (a new table), so
Railway can run it before the code.

### 65. Provider settings that move money: fees, collection mode, payout accounts, uploads ✅ — DONE 2026-11-07: 65a (#230), 65b (#231)

Found 2026-11-07 by a review of `backend/doctors/`, `backend/hospitals/` and `backend/scans/`. Fixes 1 and 2 were **reproduced on `main`
`41fd151`** with a throwaway test (since deleted). Fixes 3 and 4 are from reading the code. Read `CLAUDE.md` first. Still not reviewed:
`notifications/` and the React website.

**Two PRs, each its own branch off `main`, each through `/ship`.** Build them after item 63 and 64a. They don't touch the same code, but
`CLAUDE.md`'s test-count line and this file will conflict if they run at the same time.

| PR | Branch | Fixes | Migration |
|---|---|---|---|
| 65a | `fix/provider-fee-guards` | 1, 2 | none |
| 65b | `fix/payout-change-flag-and-uploads` | 3, 4 | yes, two nullable columns (additive) |

**API contract:** no response shape changes. Every new refusal uses the shape its endpoint already returns:
`{message: 'Validation failed', errors: {...}}` with 400 on the doctor and scan forms and the payment-details endpoints, `{message}` elsewhere.
The admin payouts list gains one additive key. The mobile app's hospital screens get the same 400s the website does, and already render
`errors`. Say all this in each PR description.

---

#### PR 65a — Fix 1 🟠: a doctor's fee can be negative, and checkout then undercharges

**The bug.** `Doctor.fee` is an `IntegerField` (`doctors/models.py:40`) and `DoctorSerializer` has no minimum. Scans do have one:
`ScanSerializer.validate_price` (`scans/serializers.py:122`). Reproduced: a hospital `PATCH /api/doctors/<id>/` with
`{fee: -20, payment_collection_mode: 'FULL'}` → 200, saved −20. The patient's checkout then priced at **₹5.37** (−20 + 20 + 1.50 + 3.87).
What that does:
- the `Payment` row records a platform fee, gateway fee and GST TokenWalla never collected, so the GST records are wrong;
- the doctor's ledger gets −₹20, recovered only if they earn later.

A front-desk typo is enough. Nobody has to be malicious.

**The change.**
1. **`DoctorSerializer`:** add `validate_fee` (refuse `< 0`, "Fee cannot be negative."), `validate_max_per_slot` (refuse `< 0`) and
   `validate_experience` (refuse `< 0`), worded like `validate_price`. Don't add upper limits.
2. **`_create_booking_order`** (`payments/views.py:490`): straight after the doctor lookup, `if doctor.fee < 0:` → 400
   `{message: "This doctor's fee isn't set up correctly. Please contact the hospital."}` plus a `logger.error`. This catches a row
   already saved negative before the fix. **Don't** put the check in `fees.py` or `/verify/`. Raising after capture would strand money,
   and checkout is the only place a negative fee becomes an order.
3. **Vishnu, by hand:** look in the Django admin (`/secure-admin-tw/` → Doctors, sort by fee) for any live doctor below 0 and fix it there.
   A session must not touch the production database.

**Tests** in a new `doctors/tests_fee_validation.py`. Patch `doctors.views._notify_doctor_unavailable` in case a test flips `available`.
- PATCH `fee: -20` → 400 with `errors.fee`, and the fee is unchanged. **Red on the current code.**
- PATCH `fee: 0` → 200 (free consultations are legitimate).
- Create with `fee: -1` → 400.
- `max_per_slot: -1` → 400, and `experience: -1` → 400.
- Create-order for a doctor whose fee was set to −20 directly in the DB → 400, and `create_order` is never called (patch
  `payments.views.create_order`).

**Fix 2 🟡: full online collection can be switched on with no payout account.** `CLAUDE.md`: never collect a doctor's fee online with
no payout account on file. Reproduced: `PATCH /api/doctors/<id>/ {payment_collection_mode: 'FULL'}` → 200 with no UPI or bank details.
The priority fee already refuses this (`DoctorSerializer.validate`, around line 158). Collection mode has no such check, on any of the
three paths that can set it:

| Path | Who uses it | Fix |
|---|---|---|
| `DoctorSerializer.validate` (`PATCH /api/doctors/<id>/`) | the API; the website's doctor form doesn't send the field | when `attrs.get('payment_collection_mode') == FULL` and the doctor isn't FULL already (or this is a create), require `choose_mode(payout_target(inst)) is not None`; on a create, refuse FULL outright with "Save the doctor first, then turn on online fee collection in Payments." |
| `DoctorPaymentDetailsSerializer.validate` (`/api/doctors/<id>/payment-details/`) | `src/hospital/HPayments.js` sends the mode **and** the payout details in one save | when the resulting mode is FULL and the instance isn't FULL yet, check the **merged** values: `payout_to_hospital` → `choose_mode(inst.hospital)` must not be None; otherwise the merged `upi_vpa`, or the merged `bank_account_number` and `ifsc`, must be present |
| `ScanSerializer` (`/api/scans/`) | `src/hospital/Hdashboard.js` scan form, line 414, sends it | when switching a scan to FULL (or creating one as FULL), require `choose_mode(<the centre>) is not None` |

Rules for all three:
- **Error message:** "Add payout details (UPI or bank) in Payments before collecting the fee online." The wording matches the priority check.
- **Only when switching ON.** A doctor or scan already at FULL without details must keep saving unrelated edits, for the same reason the
  priority check's comment gives. The admin payouts screen already shows those rows as having no rail.
- **For scans, this is a visible change:** a centre with no payout details picking "Collect full price online" now gets a 400 where it used
  to save. Say so in the PR description. Grep `src/hospital/Hdashboard*.test.js` and the scan tests for a FULL save without payout details.
  If a test asserts the old behaviour, update it and say so.

**Tests** in `doctors/tests_fee_validation.py`, plus a new `scans/tests_full_needs_payout.py`:
- each of the three paths: switch to FULL with no details → 400 (**red on the current code**); with details → 200;
- the payment-details path with the mode and a UPI in the **same** request → 200;
- an already-FULL doctor with no details editing `slots` → 200.

---

#### PR 65b — Fix 3 🟡: payout account changes go unnoticed

**The bug.** You pay by hand from what `/Adashboard/payouts` shows. A hospital can change where money goes, silently, at any time:
- a doctor's UPI, bank or `payout_to_hospital` (via `/api/doctors/<id>/payment-details/`);
- its own UPI or bank (via `/api/hospitals/<pk>/payment-details/`).

The staff-incentive UPI is already timestamped and flagged (`incentive_upi_changed_at`, set in `HospitalPaymentDetailsView.put`, shown as
"⚠ changed" in `src/ADMIN/Payouts.js:332`). Payout accounts get nothing. A stolen hospital login (item 63) turns into money exactly this
way.

**The change.**
1. **New columns.** Add nullable `payout_details_changed_at = models.DateTimeField(null=True, blank=True)` to `Doctor` and `Hospital`. Two
   additive migrations, safe to run before the code.
2. **Doctor stamp.** In `DoctorViewSet.payment_details` (`doctors/views.py:435`), before `serializer.save()`, compare the validated values
   with the instance for `payment_method`, `upi_vpa`, `bank_account_number`, `ifsc`, `account_holder_name` and `payout_to_hospital`. If any
   changed, also save `payout_details_changed_at=timezone.now()`, and log
   `logger.info('Payout details changed for doctor %s by %s', doctor.id, requester(request))`. A first-time fill-in from blank counts as a
   change: that's the moment to check it.
3. **Hospital stamp.** In `HospitalPaymentDetailsView.put` (`hospitals/views.py:615`), the same for `payment_method`, `upi_vpa`,
   `bank_account_number`, `ifsc` and `account_holder_name`, next to the existing incentive stamp.
4. **The payouts list.** `_payout_row` (`payments/views.py:1540`) gains `'payout_changed_at'`: the latest of the target's stamp and, for a
   doctor row, the doctor's own stamp (flipping `payout_to_hospital` redirects money too). ISO string or None. This is an additive key on
   an admin-only endpoint.
5. **`src/ADMIN/Payouts.js`.** Show the same `recentlyChanged` badge (7 days) on a payout row, with the title "These payout details were
   changed in the last 7 days. Check them with the hospital before paying." Reuse the existing helper and CSS class.

**Tests:**
- Backend (new `payments/tests_payout_change_flag.py`):
  - changing a doctor's UPI stamps it; saving the same values doesn't;
  - flipping `payout_to_hospital` stamps it;
  - a hospital's bank change stamps the hospital;
  - the pending-payouts row carries `payout_changed_at` (the doctor's stamp, the hospital's stamp, and the latest of the two when both exist).
- Web (`src/ADMIN/Payouts*.test.js`): the badge shows for a stamp 2 days old and not for one 10 days old.

**Fix 4 🟡: hospital photo, image and logo uploads aren't checked.** `HospitalPhotoView.post` (`hospitals/views.py:554`) does
`HospitalPhoto.objects.create(image=img)`, and `HospitalDetailView.patch` (`:480`) assigns `request.FILES['image']` / `['logo']`
directly. Neither runs Django's or DRF's image validation (a model save doesn't), and neither has a size limit. In production Cloudinary
rejects non-images and serves from its own domain, so this is about junk and huge files, not an attack on tokenwalla.com. Doctor
images are fine already, because they go through `DoctorSerializer`'s `ImageField`.

Add one helper in `hospitals/views.py`:

```python
MAX_IMAGE_BYTES = 10 * 1024 * 1024

def _image_error(upload):
    if (getattr(upload, 'size', 0) or 0) > MAX_IMAGE_BYTES:
        return 'Image too large (maximum 10 MB).'
    try:
        serializers.ImageField().run_validation(upload)   # Pillow decode, same check doctor images get
    except serializers.ValidationError:
        return 'Upload a JPG, PNG or WEBP image.'
    return None
```

Call it for the gallery photo and for each of `image` / `logo` before anything is assigned or deleted, and return 400 `{message}`. The old
file must survive a refused replacement.

**Check HEIC first.** Pillow without a plugin can't decode HEIC, so an iPhone photo that used to upload would now be refused. Look at the
`accept=` on those file inputs (all in `src/hospital/Hprofile.js`) and whether any client sends HEIC. Then say in the PR what you found.

**Tests:**
- a `.txt` renamed `.jpg` → 400;
- an 11 MB file → 400;
- a real small PNG (build it with Pillow in the test) → 201 or 200;
- a refused `logo` leaves the old logo in place.

Uploads land in the temporary `MEDIA_ROOT` under test (trap 4b), so nothing reaches Cloudinary.

---

#### Not building (noted from the same review)

- **Scan reports reachable by URL.** Reports are stored as public-delivery Cloudinary files. Our API never hands the URL out (good), but
  anyone holding it can open the file without a login. Hardening option: store them as `authenticated` / private and fetch server-side,
  as the download view already does. That's its own item if Vishnu wants it.
- **A hospital can rename itself after approval.** It could take a well-known name. That's a trust question for Vishnu, not a bug.
- **`/api/auth/login/` issues tokens to a rejected hospital.** The tokens are refused on use (401, inactive account), so this is harmless,
  but the login should refuse up front. Small, and best folded into item 63's follow-up.

#### When each PR merges

Bump `CLAUDE.md`'s test-count line in the same PR. Add a WORKLOG line. Strike the fix here.

### 66. Out-of-date libraries, notifications, website hardening ✅ — DONE: 66a (#227) 2026-11-07; 66b, 66c, 66d (#234 → `7551b97`) 2026-11-08

Found 2026-11-07 by the last part of the security review: `backend/notifications/`, the React website (`src/`, `public/`, `vercel.json`)
and a vulnerability scan of both dependency trees (`pip-audit -r backend/requirements.txt`, `npm audit --package-lock-only --omit=dev`).
That finishes the review: items 63 to 66 cover everything it found. Read `CLAUDE.md` first.

**Four PRs, each its own branch off `main`, each through `/ship`.** 66a goes early (it's cheap and closes many published advisories). The rest
go after item 65 (see the run order in Now).

| PR | Branch | What | Migration |
|---|---|---|---|
| 66a | `chore/backend-security-patches` | patch-level library bumps | none expected |
| 66b | `chore/backend-library-upgrades` | minor/major library bumps | maybe (third-party); see below |
| 66c | `chore/web-security-patches` | axios + react-router bumps | n/a |
| 66d | `fix/notify-and-link-guards` | fixes 1 to 3 below | none |

No PR changes an API shape. No mobile app change is needed for any of them.

---

#### PR 66a 🟠 — patch-level backend upgrades (lowest risk, do it early)

The pins in `backend/requirements.txt` are about 18 months behind their security releases. pip-audit, 2026-11-07:

| Package | Pinned | Bump to | Why it's safe |
|---|---|---|---|
| `Django` | 5.2.1 | latest **5.2.x** (5.2.19 on 2026-11-07) | 67 advisories, **all** fixed within 5.2 (by 5.2.17). Same LTS series, patch releases only. **Not** 6.x. |
| `requests` | 2.32.3 | latest 2.x (≥ 2.33.0) | 4 advisories |
| `urllib3` | 2.3.0 | latest 2.x (≥ 2.8.0) | 14 advisories |
| `idna` | 3.10 | ≥ 3.15 | 2 advisories |
| `certifi` | 2025.1.31 | latest | CA bundle refresh |
| `sqlparse` | 0.5.3 | ≥ 0.6.0 | 10 advisories; Django only uses it to format SQL |
| `pyasn1` | 0.6.1 | 0.6.5 | **added when built:** 14 advisories, all fixed in 0.6.x; arrived with Continue with Google (item 62), after this spec was written |

Steps:
1. Bump only these lines.
2. `pip install -r backend/requirements.txt` in a clean venv.
3. Full backend suite: the count must match `CLAUDE.md`.
4. `makemigrations --check`.
5. `pip-audit -r backend/requirements.txt`: paste the before/after summary into the PR.
6. Read the Django 5.2.2 → 5.2.x release notes for anything marked *backwards incompatible* and list what you found, even if it's "none".

The test-count line in `CLAUDE.md` doesn't change unless tests were added. Say so.

#### PR 66b 🟡 — minor/major backend upgrades (after 65)

None of these has a fix inside its current series, so each one moves up a series:

| Package | Pinned | Bump to | Advisories |
|---|---|---|---|
| `djangorestframework` | 3.16.0 | latest 3.x | 5 |
| `djangorestframework_simplejwt` | 5.4.0 | latest 5.x (≥ 5.5.1) | 2 |
| `PyJWT` | 2.10.1 | latest 2.x | 22 |
| `pillow` | 11.1.0 | latest | 69 |

Pillow matters most: it decodes the images hospitals upload (doctor photos go through DRF's `ImageField`, and item 65b adds the same check
for hospital photos).

Steps, as 66a, plus:
- **Third-party migrations:** check whether `simplejwt` (its `token_blacklist` app) brings a new migration. If it does, **stop and describe it
  in the PR** (table, columns, whether it rewrites rows). Don't hand-edit it. Railway runs it on deploy, so Vishnu has to know before merging.
- **Re-run the token tests on their own:** `users/tests_sessions.py`, `users/tests_logout.py`, `tokenwalla/tests_security.py`. That's
  sign-in, refresh, sign-out and the blacklist, which is exactly what a simplejwt or PyJWT bump can break.
- **Upload tests:** run `hospitals/tests_photo_gallery.py`, `scans/tests_reports.py` and any test that saves an image. Confirm Pillow still
  decodes PNG/JPEG/WEBP.
- If any upgrade breaks something that isn't a one-line fix, drop that package from this PR, ship the rest, and say why.

#### PR 66c 🟡 — website library bumps

| Package | Lockfile now | Bump to | Advisory |
|---|---|---|---|
| `axios` | 1.15.0 | latest 1.x | prototype-pollution gadget in `validateStatus` merging; NO_PROXY bypass |
| `react-router` | 7.14.1 | latest 7.x | its high advisories (turbo-stream, `__manifest`) are for server rendering, which this static site doesn't use; bump anyway |

Steps:
1. `npm install axios@^1 react-router@^7`. The lockfile changes; nothing else should.
2. `CI=true npx react-scripts test --watchAll=false` must stay at the count in `CLAUDE.md`.
3. `npm run build` must succeed.
4. `npm audit --package-lock-only --omit=dev`: before/after in the PR.

**Leave `react-scripts` alone.** Its 50-odd advisories are all in build tooling (webpack, jest, babel, svgo) that never ships to a browser.
Moving off Create React App is its own project, not a security fix.

---

#### PR 66d — three small guards

**Fix 1 🟡: a rejected hospital's devices keep getting pushes that name patients.**
- `HospitalApproveView`'s reject branch (`hospitals/views.py:763`) sets `user.is_active = False` but leaves the hospital's `DeviceToken`
  rows. `push_to_hospital` → `_hospital_user_ids` (`notifications/push.py:79`) doesn't look at `is_active`.
- So cancellations and new bookings for a rejected or suspended hospital still push patient names to its tablets.
- Its tokens are already refused on use (401), so it's only the pushes.

The change:
- in the reject branch, call `users.sessions.revoke_sessions(user)`, which ends its sessions and deletes its hospital `DeviceToken` rows;
- in `_hospital_user_ids`, add `is_active=True`.

Tests: reject a hospital that has a registered device → no `DeviceToken` left; `push_to_hospital` for it sends nothing (patch
`notifications.push._send` and assert it isn't called with that token).

**Fix 2 🟢: `register-device` accepts any string and any role.**
- `RegisterDeviceView` (`notifications/views.py:29`) stores whatever `token` it's sent, and `role='hospital'` from a patient account. That's
  harmless today, because hospital pushes also filter on the user's role.
- It also lets any signed-in user take over someone else's Expo token by sending it.

The change:
- refuse a token that doesn't match `^Expo(nent)?PushToken\[[^\]]+\]$` with 400 `{message: 'Invalid push token.'}`;
- store `role='hospital'` only when `request.user.role == 'hospital'`, otherwise `'patient'`.

The app only ever sends Expo tokens. Check the app repo's registration call if you can reach it, and say what you saw.

Tests: a junk token → 400; a patient sending role hospital → stored as patient; a valid token → 200, as before.

**Fix 3 🟢: hospital social links are stored unchecked.**
- `HospitalDetailView.patch` (`hospitals/views.py:432`) saves `instagram`, `youtube` and `facebook` as raw strings.
- The public doctor and centre pages render them as `<a href>` (`src/componets/ProviderAboutPanel.js:123-125`, `src/hospital/Hprofile.js:723-725`).
- A `javascript:` link would be a stored XSS on tokenwalla.com, where the login tokens live in `localStorage`.
- **React 19 (lockfile 19.2.5) blocks `javascript:` URLs, so it can't fire today.** One downgrade would reopen it, so the backend should
  refuse it.

The change:
- for those three fields, blank is allowed;
- a value with no scheme gets `https://` put in front (so `instagram.com/x` still works);
- anything whose scheme isn't `http` or `https` → 400 `{message: 'Enter a full web link, e.g. https://instagram.com/yourpage.'}`;
- keep the 400 before anything else in the request is saved;
- don't touch existing rows.

Tests: `javascript:alert(1)` → 400 and nothing saved; `instagram.com/x` → saved as `https://instagram.com/x`; blank → saved blank.

---

#### Not building (noted, with reasons)

- **Tighter Content-Security-Policy.** `vercel.json` allows `'unsafe-inline'` and `'unsafe-eval'` in `script-src`, which weakens the
  defence against any future XSS. Removing them needs someone to watch Razorpay Checkout open on a Vercel preview, and CRA needs
  `INLINE_RUNTIME_CHUNK=false`. Worth doing later, as its own item, when someone can check the payment page in a browser.
- **Login tokens in `localStorage`.** This is the usual single-page-app trade-off, and moving to cookies is a project. Fix 3 and React 19 cover
  the realistic way they could be stolen.
- **Pushes sent inside the request** (`CallNextView`, `NoShowView`, `HoldBookingView`, the QR scan, cancel). Each Expo call can take up to 10s
  if Expo is slow, which only makes those buttons slow. Moving them to a thread adds the test-isolation hazard (`CLAUDE.md` trap 1). Leave
  it unless it's seen in practice.

#### When each PR merges

Bump `CLAUDE.md`'s test-count line in the same PR if tests were added. Add a WORKLOG line. Strike the PR here.


### 67. Security review follow-ups — small, none urgent 🟢 — the small PR is DONE 2026-11-08 (`claude/vibrant-keller-xiv73a`); the "decided against" list stays open

**✅ Done 2026-11-08:** `LoginView` returns 403 "This account is not active. Contact support." for an inactive user, checked after the
credentials so a wrong password still reads 401, before `issue_tokens` (no `LoginSession`); `users/tests_login_otp_cap.py`
`InactiveLoginTests` (+3; the rejected-hospital test fails on the old code). CI's test `SECRET_KEY` is 58 characters in both steps of
`deploy.yml`: the suite now prints zero `InsecureKeyLengthWarning` lines. Backend **1108** (3 skipped).

**The small PR, as specced:**
1. `backend/users/auth_views.py` `LoginView.post`: refuse an **inactive** user up front (`if not user.is_active:` → 403
   `{message: 'This account is not active. Contact support.'}`) before `issue_tokens`. Today a rejected hospital gets tokens from
   `/api/auth/login/` that 401 on first use: harmless, but it opens a `LoginSession` for nothing. Test in `users/tests_login_otp_cap.py`:
   reject a hospital via `/api/hospitals/<pk>/approve/`, then `/api/auth/login/` with its password → 403, no `LoginSession` row.
2. `.github/workflows/deploy.yml`: CI's `SECRET_KEY: ci-test-secret-key` is 18 bytes, so PyJWT 2.15 prints `InsecureKeyLengthWarning`
   on every token test. Make it 50+ characters (test-only value; no production effect).

**Decided against for now, each its own item if Vishnu wants it:**
- **Stricter CSP** (`vercel.json` allows `'unsafe-inline'`/`'unsafe-eval'` scripts): needs someone to watch Razorpay Checkout open on a Vercel preview.
- **Scan reports as private Cloudinary files**: the URL is never handed out today, but anyone holding it can open the file.
- **A hospital can rename itself after approval**: a trust question for Vishnu.
- **Moving off Create React App**: clears the last 57 `npm audit` findings, all build tooling; a project, not a fix.
- **Pushes sent inside the request** (call, no-show, hold, scan, cancel): slow only if Expo is slow; threading them adds test-isolation risk.

### 68. Reschedule ₹12 and a cap of 3, tokens hidden after 90 days, old photos deleted 🟢 — LIVE 2026-11-10 (web #246 → `32bc555`); app #86 in vc56 (built, not yet uploaded); the ₹5 removal below stays open

Four decisions, one web PR (backend + website) and one small app PR:
1. **Paid reschedule fee ₹5 → ₹12.** `VALID_PLAN_AMOUNTS` accepts both: the installed app builds hard-code 5 and must keep working,
   and an already-paid held ₹5 order must still be redeemable.
2. **At most 3 PAID reschedules per booking** (`MAX_PAID_RESCHEDULES`, counted from `ReschedulePayment` rows with `status='success'`).
   The hospital-caused free reschedule does not count. Create-order refuses the 4th before any money moves; verify re-checks under
   `select_for_update()` and, if the fee was already captured, refunds it once (by payment id) and says so. `BookingSerializer` gains
   `paid_reschedules_left` (additive).
3. **"Tokens expire after 3 months"** = `MyBookingsView` omits bookings dated more than 90 days ago. Nothing deleted; hospital/admin views unchanged.
4. **Replacing or deleting a doctor photo, doctor banner or scan photo deletes the old file** from storage (on commit, failures logged).
   Hospital banner/logo/gallery already did.

- [ ] **Remove the ₹5 entry from `VALID_PLAN_AMOUNTS`** once the app release that sends ₹12 has rolled out and no ₹5 order can still be
  in flight. Until then it is deliberate, not a leftover. (App release is Vishnu's call; ≤2 production releases a month.)

### 69. Several front-desk staff per hospital (morning shift, night shift) 🟢 — LIVE 2026-11-10 (web #247/#248 → `ae77e6d`, wording #249); app picker #87 in vc56 (built, not yet uploaded)

Vishnu's call, in chat: more than one staff payee per hospital, and the booking is credited to the person who handled it.
**Login shape: a staff PIN on the shared hospital login**, not separate accounts (no new account type; hospital sign-in, sessions and Google
login are untouched). Rate stays ₹7 once per booking, to one person (never to everyone on shift).

**What shipped.**
- `hospitals.HospitalStaff` (name, UPI, phone, PIN hash, start/end hours for reference, active). Any number per hospital. **The existing payee
  (`Hospital.incentive_*`) stays as the "main desk"** instead of being copied into the table: no data migration, the unreleased app #80 and the
  dashboard keep working, and every row written before this is the main payee's. Extra people are the table. (The spec said the first staff row
  would be the default; the main payee is the default instead.)
- `GET/POST /api/hospitals/<pk>/staff/`, `PATCH .../staff/<sid>/` (edit, reset PIN, deactivate; never deleted), `POST .../staff/<sid>/pin/`
  → a signed 12-hour token. Owner hospital or admin only. PIN = 4 digits, hashed, **5 wrong tries in 15 minutes lock it** (`RateCounter`
  `deskpin:<id>`; the owner resetting the PIN clears the lock).
- `PATCH /api/bookings/complete/<id>/` accepts an optional `staff_token`; the booking gets `completed_by_staff` in the same conditional UPDATE
  that completes it. A bad, expired or other-hospital token is a 400 (`code: staff_token_invalid`), never a silent credit to the main payee.
  No token (an older app, nobody picked) = main payee. `close_stale_bookings` also completes with no token.
- Nightly ledger: `StaffIncentive.staff` (nullable, PROTECT) is the booking's `completed_by_staff`. With the flag on, a person with **no UPI is
  held, not lost** (as the main payee already is) and paid once they add one; a main payee with no UPI no longer holds someone else's booking.
- Admin: pending is one row **per person** (`staff_id`, null = main), mark-paid takes `staff_id` and re-sums only that person's rows (409 on a
  stale amount; absent = main payee, so an old screen pays exactly who it showed). The "you've been paid" WhatsApp goes to that person's phone.
- Hospital totals gain `people[]` (additive). Web: `StaffManager` on the Payments tab, `DeskStaffBar` ("At the desk: … Change") on the queue.
- Migrations (additive): `hospitals/0020` (new table), `bookings/0016` and `payments/0019` (one nullable FK each).

**Decided defaults for the open questions:** lockout as above; a staff member removed later is only deactivated, so their completed bookings
stay credited and payable.

**Still open.** The hospital **app** (separate repo) has no "who is at the desk" picker, so a booking completed in the app credits the main
payee. The server is ready for it (send `staff_token` on Complete after `POST .../pin/`); it needs an app PR and a production build.
Money rules unchanged: paid + COMPLETED + no refund + `platform_fee > 0`; manual payout only; never billed to a hospital or doctor.

### 70. Scale checklist before the 40–50 hospital push 🟡 — written 2026-11-09; the push is ~3 months out (Vishnu)

Source: an 8-item scaling list Vishnu got from another model, checked against the code on 2026-11-09. **Most of it was
already done before the list existed — don't redo it:** the booking race (the doctor row is locked in
`bookings/capacity.py` before seats are counted; `Booking.token` is unique), payment idempotency (partial unique index on
`Payment.payment_id`; there is **no** Razorpay webhook, `/verify/` re-fetches the order), notifications off the request
(background threads), `conn_max_age=600` plus the `(doctor|hospital, date, status)` indexes, gunicorn `3 × 8` threads,
and the OTP caps counted in the database. Replicas, PgBouncer and a worker queue were rejected on purpose (item 7).

**Done here:** backend Sentry (`feat/backend-sentry`). Inert until Vishnu creates a Sentry project and sets `SENTRY_DSN`
on Railway. No request bodies, PII or frame locals are sent (`SENTRY_OPTIONS` in `settings.py`, pinned by
`tokenwalla/tests_sentry.py`).

**2026-11-21: every failed button now reaches Sentry** (`feat/alert-on-every-5xx`). A shop's Cancel failed for hours
(Razorpay refused refunds, our view answered 502) and nobody knew until the shop said so: Sentry ignores Django's
"Bad Gateway" line, so 17 handled 5xx paths were silent. `tokenwalla/error_alerts.py` logs every 5xx on
`tokenwalla.errors` (method, path, status; no body or query). **Live since 2026-11-21:**
1. ✅ 2026-11-21: Sentry project `tokenwalla-backend` (Django, error monitoring only) made in the `tokenwalla` org, next
   to the app's `react-native` one. DSN: Settings → Projects → tokenwalla-backend → Client Keys (DSN).
2. ✅ 2026-11-21 ~09:24 UTC, by Vishnu: `SENTRY_DSN` set on Railway → `tokenwalla` (a secret: his step, never a session's).
   #324 deployed on top of it at 09:27 UTC, so the 5xx alerts are live from then.
3. ✅ 2026-11-21: the project's alert ("Send a notification for high priority issues") now also fires on *A new issue is
   created* and *A resolved issue regresses*, emailing the org's active members, every trigger.
Then check: a failed refund or any 5xx shows up in Sentry and in his inbox within a minute.
Not covered here: Railway being fully down (Railway's own deploy/health emails).

**2026-11-21: website Sentry** (`feat/web-sentry`). `src/services/errorReport.js` loads `src/services/sentry.js` (`@sentry/react`
11.11.0, pinned) as its own chunk only when `REACT_APP_SENTRY_DSN` is built in, so `main.js` grows 0.2 KB, not 31 KB. It reports
a screen that crashes, any uncaught error, and a request that never reached the server (one grouped issue,
"Website could not reach the API"). A 5xx the server answered is the backend's to report, never sent twice. No IP, user,
query strings, console lines, tracing or replay. Sentry project `tokenwalla-web` (React) made, its alert given the same four
triggers as the backend's. **✅ LIVE 2026-11-21:** Vishnu set `REACT_APP_SENTRY_DSN` (the `tokenwalla-web` DSN, Production
only) on Vercel before merging #326 (`da60523`, 13:20 UTC); CRA bakes it in at build time, so a changed DSN needs a rebuild.
Checked on tokenwalla.com: the DSN is in `main.js`, the SDK is not, the Sentry chunk loads, and the running client reports to
project `tokenwalla-web` with `sendDefaultPii` false and tracing 0. No test event was sent.

**Open:**
1. **Vishnu:** Railway → Postgres → Backups: confirm scheduled backups are on. A session can't look.
2. **(Measured locally 2026-11-11, see the Now block; a number on Railway's CPU is still unmeasured.) Before the push, measure first:** `backend/stress_test.sh`, including `--checkout` with the test key pair, locally.
   Only if polling turns out to be the ceiling, add ETag/304 or a few seconds of cache on `/bookings/my/` and the
   hospital queue, and switch `USE_REDIS_CACHE` on once a Redis addon is attached.
3. **Not needed:** R2 (uploads are on Cloudinary, so it is a migration, not a fix); Celery/RQ (the threads cover it;
   revisit only if WhatsApps lost on a restart show up in the logs).
4. ~~`CAPACITY.md` §2 is stale: it still says one sync worker.~~ ✅ 2026-11-11: §2 now says 3 × 8. Its other figures (the ~120-patient
   saturation point, "cap is not enforced", unbounded queue) still describe the pre-hardening code and were left as is.

### 71. Pick who handled a booking (no PIN), delete desk staff, check every rupee before paying 🟢 — BUILT 2026-11-10: web + backend #253, app #93 (waits on #253 live + a release slot)

Vishnu's call, in chat (2026-11-10): after a QR scan is accepted, and when Complete is pressed, the desk picks **who handled the
patient** from a list, the last person picked pre-selected, and the ₹7 goes to them. **No PIN** for this (his answer to the question);
the PIN now only opens "My earnings". Delete = hide, keep the money. Web + backend now, the app after.

**What shipped.**
- `POST /api/bookings/scan/<token>/` and `PATCH /api/bookings/complete/<id>/` take an optional `staff_id` (null = main desk). It must be
  an active, not-deleted person of the booking's hospital or it is a 400 (`code: staff_token_invalid`), never credited to someone else.
  `staff_token` (the vc56 app's PIN flow) still works. **A body naming nobody leaves the booking as it is**, so the scan's pick survives an
  older app's Complete (before this, Complete always overwrote it with the token's person or null). Additive only.
- `BookingSerializer` gains `completed_by_staff_id` / `completed_by_name` (additive). The queue cards say "Handled by" / "Completed by".
- Web: `DeskPicker` (a portal, so it shows over the scanner card), opened by the scanner's Accept **and by auto-mark** (auto-mark with staff
  now waits for the pick) and by Mark Complete. With no desk staff nothing changes.
- Delete: `DELETE /api/hospitals/<pk>/staff/<sid>/`. Nobody ever credited → the row is removed. Otherwise `deleted_at` + inactive: gone from
  the list and the picker, still in admin Payouts (badged "deleted") until paid. Migration `hospitals/0021` (one nullable column).
- Staff mobile: `+91`, spaces and a leading 0 cleaned; 10 digits starting 6-9; no two non-deleted people at one hospital on one number.
  Same rule on the web, with no `maxLength` (it clips pastes).
- Admin Payouts: "Bookings" on each person's row opens `GET /api/payment/incentives/detail/` (last 120 days: date, token, doctor, patient
  first name only, amount, Unpaid / Paid + UTR / ₹0 / Refunded), a check that the unpaid rows add up to the Amount Due, a CSV, and
  **Move to**: `POST /api/payment/incentives/reassign/` moves an unpaid booking (and its ledger row, under a lock) to the right person;
  refused once paid (409) or for another hospital's person.
- Tests: `payments/tests_staff_pick.py` (+17 backend), web +12. Checked end to end in the browser against a throwaway sandbox database
  with WhatsApp/SMS keys blank (one WhatsApp logged `failed`, nothing sent).

**Still open.**
- **The hospital app: BUILT as app PR #93** (`feat/desk-picker`): the same picker on scan (auto-mark included) and Done, sending
  `staff_id`; 708 app tests, checked on Expo web against a sandbox API. **It must not go into a store build before this web PR is
  live** (an older server ignores `staff_id` and credits the main desk silently). Until it ships, the installed app's PIN flow keeps
  working and an app Complete keeps whatever the web scan picked. Rides the next production release (2 a month).
- **No PIN means anyone at the desk can pick any name.** The check is the Payouts breakdown. A "one person got most of a shift" flag was
  discussed, not built.
- The popup's "Main desk" shows the payee's name only where the hospital object carries `incentive_name` (the dashboard's does not, so it
  says "Main desk").

### 71b. Faster desk picker, earnings toast, weekly WhatsApp 🟢 — BUILT 2026-11-10 on the same branches (web + backend #253, app #93)

Decided with Vishnu in chat: no fixed shifts (no pre-select by the clock); a scan that already picked someone means Complete does **not**
ask again; one tap on a name saves it (no Confirm; last pick stays marked "last time"); a refund after the ₹7 is paid is let go (no
clawback, no code); motivation = an instant toast and a weekly WhatsApp.

- **When the picker opens:** only if the hospital has desk staff AND the booking earns the incentive AND (on Complete) nobody was named
  at the scan. Else the scan / Complete sends no body and the server keeps whatever was picked. New additive booking fields:
  `earns_incentive` (queue and scan GET; null on patient lists) and `staff_picked` (a pick was made, even "main desk"; one migration,
  `bookings/0017_booking_staff_picked_at`, one nullable column). One rule for "earns": `payments.incentive_utils.EARNS_Q` /
  `booking_earns_incentive`, shared by the nightly ledger and the desk.
- **Toast:** the scan POST (top level) and the Complete PATCH response carry `staff_today = {name, count, amount}` (null when the booking
  earns nothing). Web/app show "Lata +₹7 · ₹35 today", or "Saved: handled by Lata" while the flag is off (amount 0).
- **Reassign** refuses a deleted person (404), like the people list.
- **Weekly WhatsApp:** `run_daily_payouts` on a Monday sends each person last Mon-Sun's earned total
  (`notifications.whatsapp.send_staff_weekly_summary`, log event `staff_incentive_weekly`). Deduped by a cache key (an eviction could at
  worst repeat a message). **Sends nothing while `WHATSAPP_TEMPLATE_STAFF_WEEKLY` is blank.**
  **Vishnu to do:** submit template `staff_incentive_weekly` (Utility, paste-ready text in `notifications/WHATSAPP_TEMPLATES.md` §22)
  to Meta, then set `WHATSAPP_TEMPLATE_STAFF_WEEKLY=staff_incentive_weekly` on Railway once approved. No session sets it.
- Still not done: the app's picker says "Main desk" (the hospital object it holds has no `incentive_name`; the toast carries the real name).
  Same release rule as #93: it needs this web PR live first.

### 71c. Real payee name, silent while the flag is off, a 10-second "Change" 🟢 — BUILT 2026-11-10 on the same branches (web + backend #253, app #93)

- **Payee name:** the queue response and the scan GET carry a top-level `main_desk_name` (`hospital.incentive_name or ''`); web and app
  show "<name> (main desk)" in the picker, "Main desk" when blank. Closes 71b's "still not done" (the login payload is untouched).
- **Flag off = no popup:** `earns_incentive` (queue serializer and scan GET) is now `STAFF_INCENTIVE_ENABLED and booking_earns_incentive`.
  The helper stays flag-blind (twin of the nightly ledger, which still writes ₹0 rows while off).
- **Change:** new `PATCH /api/bookings/handled-by/<id>/` `{staff_id: <id>|null}` (same access as Complete). Today's IN_PROGRESS /
  COMPLETED booking only; 409 once the ledger has written its `StaffIncentive` (then only admin "Move to"); a bad person is 400
  `staff_token_invalid`. Returns `{booking_id, completed_by_staff_id, completed_by_name, staff_today}`. No migration. After a pick the
  web bar / app toast stays 10 s with a Change button that reopens the picker on the person just picked.
- **Review fixes (same day):** handled-by needs `staff_id` (a missing key is 400, never "main desk"); `staff_today` keeps a
  fractional rate (`per_booking`); a staff mobile can't be the main payee's; a failed Monday WhatsApp is retried by a re-run; Change
  refreshes the queue. **Delete now always hides** (never a hard delete — that raced a pick in flight into a dangling FK). **Reassign
  refuses a payee with no UPI** (400). **App caught up with the web:** the PIN bar is "My earnings" only (it still said "Bookings you
  complete are credited to this person"), and the app's staff screen got Delete and the mobile rule (a pasted +91 number was saved as
  `9198765432`; 6-9 start enforced).

### 72. Stationery shop login: shops book tokens for walk-in customers at ₹5 off 🟢 — LIVE 2026-11-14 (web #271 → `394cbc1`); `SHOP_DISCOUNT_ENABLED=True` set by Vishnu 2026-11-15

**Why.** Demand is the bottleneck (4 lifetime bookings). A stationery / xerox shop near a hospital already serves people who have no
smartphone or don't trust online payment. The shop books the token for them, the customer pays the shop in cash, and the shop pays
TokenWalla **₹5.00 less** than the normal price, keeping that ₹5 as its margin. It is a distribution channel, not a patient discount.

**Decided by Vishnu, 2026-11-14:** the shop books for walk-ins (not a referral code); shops self-register and **admin approves** before
they can book; v1 has the print slip, the shop dashboard, WhatsApp to the patient, and an off-switch flag; **website only** (the app repo
is untouched; every API change is additive).

**Money rules (the part `/ship` checks):**

- **₹5.00 off the total, from TokenWalla's own fee only.** `fees.compute_fee_breakdown(..., shop=True)` takes `SHOP_PLATFORM_DISCOUNT =
  Decimal('4.24')` off the ₹20 platform fee *before* GST, so platform 15.76 + gateway 1.50 + GST 3.11 = **₹20.37 instead of ₹25.37**,
  exactly ₹5.00 less. The doctor's fee, priority fee and payout are never touched. A test asserts the drop is exactly ₹5.00 for
  `SERVICE_ONLY` and `FULL`. The breakdown reports `shop_saving` (full-price total − shop total, server-computed; the client never does
  money math).
- **Only an approved shop with the flag on gets it.** `SHOP_DISCOUNT_ENABLED` (settings, `default=False`, same pattern as
  `PASS_ENABLED`). Off = the shop still books, at the normal price. A shop that isn't `active` (pending / rejected) can't book at all.
- **Price bound at create-order, re-derived at verify** from server-written order tags (`shop: '1'`, plus the patient's name, mobile and
  WhatsApp consent), exactly like the existing `doctor_fee` tag. A mismatch is rejected like any other. The payer is the shop
  (`user_id` tag = the shop's user, the existing tag check stands).
- **Doctor bookings only in v1.** A shop can't buy or redeem a pass, book a scan, buy priority, reschedule or upgrade queue access:
  create-order refuses those for `role == 'shop'`. `BOOKING_ROLES` is NOT widened; the shop gets its own narrow door.
- **Who the booking belongs to:** `Booking.user` = the patient, found by mobile or created password-less exactly as
  `WalkInBookingView` does (so every existing WhatsApp / push / My Bookings path reaches the patient with no special case);
  `Booking.booked_by_shop` = the shop's user. A mobile that belongs to a hospital/admin/shop account is refused at create-order; if it
  somehow fails at verify (money captured), it goes through `_refund_unfulfillable_booking`, never stranded.
- **Cancelling:** the refund goes back to whoever paid, which is the shop. So a **patient can't cancel** a shop-booked token online
  (400, `code: 'shop_booking'`, "This token was booked at <shop>. Please ask the shop to cancel it.") and the **shop can**, from its
  dashboard, through the existing cancel path and refund tiers. Patient reschedule is left as it is (they pay for it themselves).
  **Confirmed by Vishnu 2026-11-14:** a shop cancel refunds the tiers on the platform fee the shop actually paid (₹15.76), not
  ₹20, since the shop never paid the other ₹4.24.
- **WhatsApp consent:** the shop must tick "Customer agreed to get WhatsApp updates on this number" (unchecked by default). New account →
  stored as `whatsapp_opt_in`; an existing account keeps its own setting, as with the walk-in.

**Migrations (all additive):** `users.User.role` gains `'shop'` (choices only); new `shops` app with `ShopProfile` (`user` 1-1,
`shop_name`, `owner_name`, `address`, `city`, `status` pending/active/rejected default pending, `created`, `reviewed_at`);
`Booking.booked_by_shop` (nullable FK, `SET_NULL`); `Payment.shop_discount` (Decimal, `default=0`, `db_default=0`).

**API (new, under `/api/shops/`):** `register/` (shop name, owner name, mobile, password, address, city, with the same OTP proof and
password rule as patient `RegisterView`; the role is set by the server, never the client) · `me/` (profile, status, flag state, stats:
today / this month / ₹ saved this month from `Payment.shop_discount`) · `bookings/?q=` (the shop's bookings, newest first, 20 a page,
search by patient name or mobile) · admin `list/?status=` and `<id>/review/` `{action: approve|reject}`. Login is the existing
`/api/auth/login/`; the web routes a `shop` role to `/shop`.

**UI (website):**

1. **`/shop/register`**: one centred card (max-width 480px). Title "Register your stationery shop", subtitle "Book doctor tokens for
   your customers and save ₹5 on every booking." Fields: Shop name, Owner name, Mobile (`type="tel"`, digits only, **no `maxLength`**,
   slice to 10 in `onChange`), Password (the web's existing password rule), Shop address (textarea, 2 rows), City (text). OTP step reused
   from patient sign-up. After submit: a success state "Thanks! TokenWalla will check your shop and approve it within 24 hours."
   The login page gets a small link under the form: "Stationery shop? Register here".
2. **`/shop` dashboard** (role `shop` only, else redirect to `/login`):
   - Pending → amber banner "Your shop is waiting for approval. You can book tokens once TokenWalla approves it." and the Book button
     disabled. Rejected → red banner "Your shop wasn't approved. Call or WhatsApp TokenWalla support." Active → no banner.
   - Header: shop name (h1), city underneath in muted text, a pill on the right: green "₹5 off every booking" when the discount is on,
     grey "Shop discount paused" when the flag is off.
   - Big primary button "+ Book a token" (full width on phones).
   - Three stat cards in a row (stacked under 576px): "Today's bookings", "This month", "Saved this month (₹)".
   - Bookings list: a table on desktop (Token · Patient · Mobile · Doctor · Date & slot · Status badge · Paid · actions), a card per
     booking on phones. Search box above it ("Search by name or mobile"). Actions: "Print slip"; "Cancel" only while the booking is
     cancellable, behind a confirm that states the refund amount the server returns. 20 a page, "Load more".
3. **`/shop/book`**: a three-step wizard with a step bar at the top (1 Doctor · 2 Customer · 3 Pay).
   - Step 1: doctor search (the existing doctor list API, with the city filter defaulting to the shop's city), then date chips (only the
     doctor's bookable days) and slot buttons (full slots disabled with "Full"), reusing the patient page's availability calls.
   - Step 2: Customer name, Customer mobile (same tel rules), and the WhatsApp consent checkbox (unchecked).
   - Step 3: the bill exactly as the server returns it (consultation fee "pay at clinic" or online, platform fee, gateway fee, GST,
     total), then a green line "You save ₹5.00" from `shop_saving` (hidden when the flag is off). Button "Pay ₹20.37" opens Razorpay
     Checkout (the existing loader); success → `/shop/slip/<id>`.
4. **`/shop/slip/<id>`**: a print slip. On screen a 360px card; on print (`@media print`) only the slip, 80mm wide so a thermal printer
   or an A6/A4 page both work. Contents top to bottom: TokenWalla logo, the token number large and bold, the QR the hospital scans (the
   same QR the patient's token page shows), patient name, doctor, hospital name + address + phone, date and slot, "Booked at <shop>",
   amount paid, and the line "Show this slip at the hospital reception." Buttons (hidden on print): "Print" (`window.print()`) and
   "Book another".
5. **Admin `/Adashboard/shops`**: a "Shops" link in the admin nav with the pending count as a badge. Tabs Pending · Active · Rejected
   with counts. Table: shop name, owner, mobile, city, address, registered on, bookings; Approve (green) / Reject (red, confirm first).

**Not in v1 (on purpose):** the mobile app, scans, pass, priority, a shop-initiated reschedule, monthly shop statements, a shop wallet
or credit. Translations: English strings through the existing i18n setup; hi/te/kn fall back to English until a native reader writes them.

**Done when:** backend + web suites green with the new tests (the ₹5.00 exact drop, flag off = full price, pending shop refused, shop
refused on pass/scan/priority/reschedule, verify creates the booking on the patient with `booked_by_shop`, a patient can't cancel a shop
booking and the shop can, the admin approve/reject, no live outbound call in `-v 2`), `makemigrations --check` clean, the CLAUDE.md
flag table gains the `SHOP_DISCOUNT_ENABLED` row **as its own commit**, the UI checked in the browser pane on localhost, PR open for
Vishnu. **Turning the flag on is Vishnu's call** (it moves ₹5 a booking off TokenWalla's fee).

### 72b. Shop WhatsApp: the shop picks who gets the messages, per booking 🟡 — LIVE (#272 → `5bd24e2`)

**Why.** Many walk-in customers have no WhatsApp, or no smartphone. The shop that booked for them needs the confirmation (to hand
over or read out) and needs to know when a booking is cancelled, because the refund goes back to the shop, not the customer.

**Decided by Vishnu, 2026-11-15:** the shop **picks per booking** who gets WhatsApp (Customer / Shop / Both); the shop gets **only the
booking-confirmed and the cancelled + refund messages** (not the queue, delay or doctor-away ones); the shop's number is its **login
mobile by default, changeable** on the dashboard. Website only. **No new Meta template:** the shop's copy reuses the approved
confirmation and cancellation templates with the customer's name in `{{1}}`, so nothing waits on Meta.

**Backend (all additive):**

- `ShopProfile.whatsapp_mobile` (CharField, blank, `default=''`, `db_default=''`); blank = the login mobile. `PATCH /api/shops/me/`
  `{whatsapp_mobile}` sets it (10 digits, starts 6-9; `''` resets to the login mobile). `GET /api/shops/me/` returns
  `whatsapp_mobile` (the effective number) and `whatsapp_mobile_is_login`.
- `Booking.shop_whatsapp` (BooleanField, `default=False`, `db_default=False`): the shop gets this booking's WhatsApp.
- Create-order (shop path only) takes `whatsapp_to`: `'customer' | 'shop' | 'both'` (missing → `'customer'`, the v1 behaviour, so an
  old web tab keeps working). `customer` and `both` still need `whatsapp_consent: true` (else 400 "Tick the box if the customer agreed
  to WhatsApp updates, or pick Shop only."); `shop` ignores consent and a new customer account is created with `whatsapp_opt_in=False`.
  Bound in the order tags (`wa_to`) and read back at verify, never from the client re-send. Verify sets `shop_whatsapp` for `shop`/`both`.
- `notifications/whatsapp.py`: `send_booking_confirmation` and `send_booking_cancelled` also send the same template to the shop's
  effective number when `booking.shop_whatsapp` is set — **not gated on the customer's `whatsapp_opt_in`** (the shop asked for it;
  like the hospital copy). `{{1}}` = the customer's name (`booked_for_name` or the account's first name). Each send writes its own
  `WhatsAppLog` row, telling the shop's copy apart (a new event type, or the recipient column if the log has one).
- **Refund line on a shop booking** (`{{6}}` is pre-rendered free text, so no Meta change): the shop's copy says "A refund of ₹X will
  reach you in 5-7 working days"; the **customer's** copy says "The ₹X refund goes back to <shop name>, who booked this token" instead
  of telling them money is coming to them. This also fixes v1, where a shop cancel told the customer the refund would reach them.

**UI (website):**

1. **Wizard step 2 (Customer):** under the mobile box, a labelled radio group "Send WhatsApp updates to": **Shop only (your number
   ••••1234)** / **Customer** / **Both**. Default: **Shop only** (always valid; no consent needed). Picking Customer or Both shows the
   existing consent checkbox, and Continue stays disabled until it is ticked, with the hint "Ask the customer first."
2. **Wizard step 3 (Pay):** one muted line under the bill: "WhatsApp updates: Shop / Customer / Shop and customer".
3. **Dashboard:** a small "WhatsApp number" card above the bookings list: "Booking and cancellation messages for your customers go
   to **98xxxxxx34**", an **Edit** link that turns it into a `type="tel"` input (no `maxLength`) with Save / Cancel, and "Use my login
   number" when a different number is set. Saved → green toast "WhatsApp number saved".
4. **Bookings list:** each row/card shows a muted "WhatsApp: Shop / Customer / Both".

**72c, added the same day (Vishnu: "while printing it need to show 25 charged and while billing … stationery discount"):**
the **print slip** shows "Amount charged ₹25.37", the normal price the customer pays the shop, never the shop's ₹20.37. The
**Pay step** shows the normal bill (platform ₹20.00, gateway, GST ₹3.87), then "Customer price ₹25.37", "Stationery discount −₹5.00"
and "You pay ₹20.37", plus "Charge the customer ₹25.37". The server sends both bills (`customer_breakdown` on a shop's create-order,
`customer_price` on the shop bookings list and slip, = paid + the ₹4.24 discount with its GST), so the browser does no money math.
The GST receipt (`/api/payment/receipt/`) is unchanged: it shows what TokenWalla actually charged the shop. With the flag off the
bill is the plain one and the slip shows ₹25.37 anyway.

**Done when:** backend + web green with new tests (the shop copy sent for `shop`/`both` and not for `customer`; sent even when the
customer opted out; the custom number used, blank falls back to login; the customer's cancellation line names the shop; `whatsapp_to`
bound in the tags; `customer`/`both` without consent refused; PATCH validation), zero `graph.facebook.com` lines in `-v 2`,
`makemigrations --check` clean, checked in the browser on localhost, PR open for Vishnu. Each extra message costs a Meta utility
conversation (a few paise to under ₹1); at today's volume that's nothing, but it's why the shop doesn't get the queue messages.

### 72d. Medical stores join the shop login: a shop picks Stationery or Medical store 🟢 — LIVE 2026-11-16 (web #274 → `6650f03`); app #113 → `af50759` merged, ships in vc60 / 1.11.0 (built 2026-11-16, pending Play upload)

**Why.** Demand is the bottleneck. A medical store near a hospital sees the same walk-in patients a xerox shop does, often more of them,
and there are more medical stores than xerox shops. Same channel, same deal, more doors.

**Decided by Vishnu, 2026-11-16:** a medical store gets **exactly the stationery deal**: ₹5 off from TokenWalla's platform fee, the
customer charged ₹25.37, behind the same `SHOP_DISCOUNT_ENABLED` flag; **doctor tokens only** (no scans, same as 72); **one sign-up
page** with a Stationery / Medical store choice, existing shops marked Stationery; **the app gets a link only** ("Stationery or medical
shop? Register here" on its login screen, opening the website's `/shop/register`), not a shop login of its own.

**No money change.** `fees.py`, the order tags, verify, refunds and the WhatsApp copies are untouched: the type is a label. Nothing on
`/api/payment/*` or `/api/bookings/*` changes.

**Backend (additive):** `ShopProfile.shop_type` (`stationery` | `medical`, `default='stationery'`, `db_default='stationery'`, so every
existing row reads Stationery). `POST /api/shops/register/` takes `shop_type` (missing → `stationery`, so an old web tab keeps working;
anything else → 400). `GET /api/shops/me/` and the admin list return it.

**Web:** the sign-up page becomes "Register your shop" with a "Type of shop" choice (Stationery / Xerox, Medical store; Stationery picked
by default); the login link reads "Stationery or medical shop? Register here"; the dashboard shows the type beside the city; the Pay
step's discount line says "Stationery discount" or "Medical store discount"; the admin Shops page shows a Type column, and its title
drops "Stationery".

**App:** one link under the login form, opened with `Linking.openURL`. Ships in the next normal store release (no release of its own).

**Not in this slice:** a shop login in the app, scans through a shop, a different price per type, changing the type after sign-up (the
admin can change it in Django admin).

**Done when:** backend + web green with new tests (register stores the type, missing = stationery, a bad type refused, `me/` and the
admin list return it; the picker sends it, the discount line follows it), `makemigrations --check` clean, seen at desktop and phone width
on localhost, app link tested, PRs open in both repos for Vishnu.

### 73. Admin "Hospital Staff" page: every hospital's desk staff, ranked by earnings 🟢 — LIVE 2026-11-16 (web #275 → `d166b0c`), checked live by Vishnu

**Why.** Vishnu wants to see, in the admin panel, who is earning the most at each hospital. Payouts only shows what is
still owed, one row per person, mixed across hospitals.

**Decided by Vishnu, 2026-11-16:** one card per hospital, staff ranked top earner first; each person shows bookings handled,
₹ earned, paid vs owed, phone + UPI, and removed people flagged; This week / This month / All time buttons (default This month);
and the admin can **add, edit and remove** a hospital's staff from the page. Only the owner admin account sees it (there is one
admin account; no sub-admin logins were asked for).

**Built:** `GET /api/payment/incentives/leaderboard/?period=` (admin only, read-only, additive: the app never calls it).
Refunded bookings earn nothing, the same rule as Payouts, so "Owed" matches. Editing reuses the hospital's own `StaffManager`
and `/api/hospitals/<pk>/staff/`, which already let an admin through (`_is_owner_or_admin`) and already stamp a changed UPI for
the Payouts warning. Paying stays in Doctor Payouts. No migration, no money moves from this page. The main desk payee is
still edited on the hospital's own Payments page.

### 74. Pages that crawlers without JavaScript can read (ChatGPT search, Bing) 🟢 — LIVE 2026-11-17 (web #279 → `7dcd6ad`); now waiting on Google, Bing and Vishnu's four steps

**Live check (2026-11-17, read-only curl with OAI-SearchBot's user agent):** `/doctor/12`, `/doctors/hindupur`,
`/doctors/hindupur/pediatricians`, `/hospital/14`, `/scan-center/24`, `/about` and `/Husercreate` each answer with their own
title and canonical; `/my-bookings` gets the plain shell with no canonical. The five asked-for URLs answer **308** to the
real pages. Sitemap **64** URLs; `llms.txt` 200; the IndexNow key file 200; every page loads the same app bundle
(`main.f624617e.js`, 200). **IndexNow sent 2026-11-17** (`node scripts/indexnow.js`, on Vishnu's go-ahead in session): 64 URLs,
**HTTP 202** (accepted, key check pending on Bing's side). Re-run it after a deploy that adds doctors.
**Cross-check in Chrome (2026-11-17, read-only, after Vishnu said the steps were done):** Vercel → Domains still shows
`tokenwalla.com` **307** → www (curl agrees), so the 308 change is not saved. Search Console (vishnu.vy143, `/u/1/`): URL
inspection on `/doctors/hindupur/pediatricians` says *URL is unknown to Google*, and the sitemap was last read **16 Nov with
35 pages**, before the 64-URL one went live; Search Console does not show past indexing requests, so whether they were
made can't be read back. Bing Webmaster Tools: this Chrome is not signed in to it, so its import could not be checked.
**Sitemap resubmitted 2026-11-17** (by the session in Chrome, on Vishnu's "yes, resubmit it"): Search Console now reads
*Submitted 17 Nov, Last read 17 Nov, Success, **64** discovered pages*. **Vercel apex redirect is 308 (2026-11-17, Vishnu)**: `tokenwalla.com/` and
`tokenwalla.com/doctor/12` both answer 308 to www (curl).
**Chrome check after Vishnu's indexing requests (2026-11-17):** URL inspection says **URL is on Google / Page is indexed**
for `/doctors/hindupur`, `/doctors/hindupur/{pediatricians,gynecologists,dentists,general-physicians}` and `/Husercreate`;
the specialty pages already show *Breadcrumbs: 1 valid item*; general-physicians: *Indexing requested*, crawled 17 Nov 09:26,
Google-selected canonical = ours. Overview: **33 indexed** (13 on 2026-10-25), 18 not indexed: 8 *alternative page with
proper canonical* (`/alldoctor?q=<hospital>` links and a `?from=AppAgg` tracking URL, correct), 5 *page with redirect*
(`/doctor/30` crawled 12 Nov, `/doctor/2` a removed doctor, `http://` and apex, all expected; `/doctor/30` now has a
pre-built page and should clear on recrawl), 1 *blocked by robots.txt* (`/Hdashboard`, intended), 4 *discovered, not yet
crawled* (`/doctor/31`, `/doctor/32`, `/doctor/33`, `/profilecreate`). The unread messages are the same page-indexing notices.
**Bing:** `https://www.tokenwalla.com/` was added manually on 17 Nov and reads **Not verified**; Bing ignores it until it is.
~~Fix: import from GSC.~~ **Bing VERIFIED 2026-11-17** by the meta-tag method: `public/BingSiteAuth.xml` (#281 → `e0d515d`)
was served correctly but Bing's XML check answered *unexpected error*, so `<meta name="msvalidate.01">` went on the home page
(#282 → `f3dad4e`) and Vishnu verified with it. Keep both. **Sitemap submitted in Bing** (session, in Chrome, on Vishnu's
"yes, submit it"): *Success, Processing*; Bing says reports take up to 48 h. Look at Bing's **AI Performance** (Copilot
citations) in about a week.


Asked for (pasted brief, 2026-11-16): be found on ChatGPT, Google and Bing for "doctors in Hindupur",
"online doctor appointment Hindupur", digital tokens and live queue. Follows item 55.

**Found (live, read-only curl):** every URL serves the same `index.html`, so a crawler that does not run
JavaScript (OpenAI's OAI-SearchBot, often Bingbot, WhatsApp link previews) reads `/doctor/12` and
`/doctors/hindupur` as the home page: home title, and a canonical that **points at the home page**. Google
renders JS so it sees the right tags later; the others never do. Also: unknown URLs answer 200 (the SPA
rewrite), and the apex redirect is 307 not 308 (already on Vishnu's list, a Vercel domain setting).
robots.txt already lets every bot in, OAI-SearchBot included, and a request with its user agent gets 200.

**Cross-check (building rules):** demand yes (search is how a new patient finds a doctor, and a shared
doctor link previews as the doctor, not the home page); web only, no app change, no `/api/*` contract
change; no money path, no migration; smallest slice below.

**Slice:** at build time `scripts/sitemap.js` (it already fetches the public doctor list) also writes a
static HTML file per doctor and per city: that page's own title, description, canonical, share tags,
JSON-LD (IndividualPhysician + its hospital, BreadcrumbList; the city page lists its hospitals as
MedicalOrganization) and the page's text and links in plain HTML. React replaces it on load. Plus a
`noscript` summary of what TokenWalla is, `llms.txt`, the Android app as SoftwareApplication, the
shell's home-only canonical removed, and robots.txt naming the signed-in pages.
Only fields the public `/api/doctors/` already returns; no fee, rating, hours or qualification invented.

**First cut left out** the landing pages, hospital and specialty pages and IndexNow; Vishnu asked on 2026-11-17 to finish
the whole brief, so they are now in (second half, below). Still left out: true 404s for unknown URLs (needs the SPA
rewrite reworked), a visible breadcrumb on the doctor page (the pre-built HTML and JSON-LD carry it).

**Built (2026-11-16):** a local production build against the live public doctor list wrote **25 pages** (24 doctors +
`/doctors/hindupur`): 25 different titles, one canonical each, no phone number, fee or rating in any of them. The Schema.org
validator reads the doctor page and the city page with **0 errors, 0 warnings**. Served locally, React replaces the pre-built text
on load and keeps exactly one canonical. Web 514 → **522**; backend untouched. Red-check: 8 of the new tests fail on `main`.
**Seen on the PR's Vercel preview (2026-11-16):** `/doctor/12` (no trailing slash) is served from `doctor/12/index.html`
with its own title, canonical and JSON-LD; `/my-bookings` still gets the plain shell, now with no canonical. After merge,
`curl -s https://www.tokenwalla.com/doctor/12 | grep canonical` should print `/doctor/12` on live too.
**Known limits:** pages are as fresh as the last deploy (a doctor added today gets a page on the next merge; until then the
app shell answers, as now). Titles copy the React pages, so they carry the hospitals' own text: "Dr. Dr.Narendra"
(`providerLabel` misses "Dr." with no space, both repos, also on the live page today), "Nuro", "General Physician,".

**Second half (2026-11-17, same PR):**
- **Specialty pages** `/doctors/<city>/<specialty>`, only where 2+ doctors match (`src/services/seoPages.js`: `SPECIALTIES`,
  `MIN_DOCTORS`). Hindupur today: pediatricians 5, gynecologists 2, dentists 5, ENT 2, general physicians 4, cardiologists 2,
  diabetologists 2, orthopedic 2. The city page links them as chips.
- **Hospital pages** `/hospital/<id>`: the hospital's doctors and address (19 today). The city page's hospital names link there.
- **The brief's five URLs** are 308 redirects in `vercel.json` (`/doctors-in-:city`, `/hospitals-in-:city`,
  `/online-doctor-appointment-:city` → `/doctors/:city`; `/pediatricians-in-:city`, `/gynecologists-in-:city` → the specialty page),
  so they work without being duplicate pages.
- **Static pages** (about, contact, terms, privacy, refund, alldoctor, login, profilecreate, Husercreate) get their own
  pre-built title/description/canonical; their text now lives in `seoPages.STATIC_PAGES`, read by both the components and the
  script. The hospital sign-up page (`/Husercreate`) had **no title or description at all**; it has one now.
- **Bug fixed:** `/scan-center/<id>` set no `url`, so its canonical pointed at the home page. Scan centres are now in the
  sitemap and pre-built too (`/scans/` + `/hospitals/<id>/`, both public).
- **IndexNow:** `public/<key>.txt` + `scripts/indexnow.js`, run by hand after a deploy (never from the build).
- No placeholder photo (`placehold.co`) goes into the markup. New hi/te/kn lines (`cityDoctors.specialtyTitle`,
  `specialtyIntro`, `hospitalIntro`, `pageNotFound`, `doctorsHeading`) were written by the session: a native reader should check.
- Checked: a local build against the live public lists wrote **63 pages**, all with their own canonical, unique titles and
  descriptions, no phone, fee or rating; Schema.org validator 0 errors / 0 warnings on doctor, city, hospital and lab markup;
  city, specialty and hospital pages screenshotted at phone and desktop width (no sideways scroll). Web **549**.

**Vishnu, after merge (each a few minutes, nothing a session can do):**
1. Search Console → URL inspection on `/doctor/12` and `/doctors/hindupur` → *Test live URL*: the HTML should show the
   doctor, then *Request indexing*. Rich Results Test on the same URL: Breadcrumbs should be detected.
2. Bing Webmaster Tools (bing.com/webmasters) → sign in → *Import from Google Search Console* (verifies the site and
   brings the sitemap over). ChatGPT search has drawn on Bing's results alongside OpenAI's own crawler, so this
   likely matters for ChatGPT too.
3. Vercel → Domains → `tokenwalla.com` → redirect to `www` as **308 permanent**, not 307 (already on the list).
4. After each deploy that adds doctors: `node scripts/indexnow.js` (sends the live sitemap to Bing via IndexNow; `HTTP 200` or
   `202` = accepted, `403` = the key file is not live yet).
5. In 2–4 weeks: Search Console → Pages (indexed count, baseline 13 on 2026-10-25) and Performance for
   "doctor appointment hindupur" and "pediatrician hindupur". ChatGPT: ask it "doctors in Hindupur, book online" and see if
   tokenwalla.com is cited.
   Nothing guarantees ChatGPT lists the site.

### 74b. Search Console 2026-11-19: hospital and doctor pages "Crawled - currently not indexed" 🟡 — LIVE (#302 → `b56c784`); waiting on Google to re-crawl

Search Console, Pages, last update 16/11: 51 indexed, 34 not. Read in Chrome by a session:
- **Alternative page with proper canonical tag (16, validation Failed)** = `/alldoctor?q=…` and one `?utm_…` home link,
  each correctly canonical to its clean URL. **Redirect (4, Failed)** = `http://`, `http://www`, bare `tokenwalla.com`
  → `https://www`, plus `/doctor/2` (not in the sitemap). **Robots (2)** = `/my-bookings`, `/Hdashboard`. All by design;
  "Failed" only means someone pressed Validate fix on them. **Don't validate them again.**
- **Crawled - currently not indexed (11)** = `/hospital/8, 13, 17, 18, 21, 22, 23`, `/doctor/31, 38`, `/profilecreate`.
  The real one: each pre-built page had ~130 words, ~80 of them the footer every page shares. Thin.
- **Fix (Vishnu chose 2026-11-19: fee, days, address):** the pre-built doctor page now says "Consultation fee: ₹X
  (platform fee and GST shown at checkout)" (DoctorsDetails.js wording) and "Sees patients: Mon, Tue, …" / "Every day";
  every doctor line on hospital, city and specialty pages adds ", ₹X, <days>". A ₹0 fee or no days says nothing.
  Address was already there. JSON-LD still claims no price. Changes item 74's "no fee" rule, on purpose.
- **Not done:** experience, hours and the doctor's instructions (also in the public API) would add more; the
  pages gained only ~15 words each, so if Google still won't index them in 2–4 weeks, that's the next slice. `/profilecreate`,
  `/Husercreate`, `/login` are still in the sitemap.
- **Vishnu, after merge:** Search Console → URL inspection on `/hospital/18` → Test live URL → Request indexing.

### 74c. Search Console 2026-11-28: the 35 not-indexed pages, traced 🟡 — all by design; home hospital tiles now open `/hospital/<id>` (Vishnu's pick), LIVE (#367 → `538cf42`); nothing changed in Search Console

The Search Console block of item 90 (the 2026-11-28 console check). Pages report, last update 23/11: **85 indexed** (51 on
16/11), 35 not. The sitemap (65 URLs) was fetched live: every URL answers 200 with a canonical equal to itself (the
home page's comes from `SEO.js`, on purpose, see `public/index.html`). It lists no old `/doctor/<id>`, no doubled
`dr-dr-` slug, no non-www or http URL. So the sitemap, canonicals and internal links need no change.
- **Alternative page with proper canonical (16, validation Failed): by design.** 15 × `/alldoctor?q=<hospital or
  specialty>` (from the home page's hospital and specialty tiles, `Hero.js`, and `CityIntent.js`) plus one home link with
  `utm_*` and `from` tags (not from this repo or the app; an outside share). Each is canonical to its clean URL, which is
  indexed. "Failed" means Validate fix was pressed on a group that can never pass. **Don't validate it again.**
- **Page with redirect (5, Failed): by design.** `http://tokenwalla.com/`, `https://tokenwalla.com/`,
  `http://www.tokenwalla.com/` (Vercel 308 → `https://www`); `/doctor/2` (a deleted doctor: the API says 404 and the
  page moves to `/alldoctor`); `/doctor/dr-dr-deekshith-5` (the slug before #363, now moved to `dr-deekshith-5`). None in
  the sitemap; Google drops them on its own.
- **Blocked by robots.txt (2): intended.** `/my-bookings` (17 Nov) and `/Hdashboard` (3 Nov), both private. `/partner`
  is not in the list (it is noindex once the page loads and kept out of robots.txt on purpose, CLAUDE.md); keep both as they are.
- **Discovered – currently not indexed (10), Google's queue, never crawled:** `/doctor/dr-a-swathi-21`,
  `dr-bharath-kanth-n-mds-31`, `dr-g-a-baskar-reddy-26`, `dr-harshavardhan-12`, `dr-k-bharathi-bai-bds-16`,
  `dr-sai-kumar-naik-15`, `dr-shankar-naik-32`, `dr-sri-nischala-37`, `dr-y-sandya-rani-39`, and
  `/doctors/hindupur/orthopedic-doctors`. All in the sitemap, 200, self-canonical, linked from the city page.
- **Crawled – currently not indexed (2), Google's call:** `/doctor/dr-b-venkatha-pamana-23`, `/doctor/dr-harish-reddy-m-34`
  (crawled 23 Nov). Down from 11 on 16/11, so the 74b text worked; the hospital pages it named are now indexed.
- **Changed (Vishnu chose 2026-11-28):** the home page's hospital tiles (`Hero.js`) open the hospital's own page,
  `/hospital/<id>` (indexable, in the sitemap), instead of searching `/alldoctor?q=<name>`. That was where most of the
  canonical group came from; the URLs already reported age out on their own. Checked locally at desktop and phone width.
  The specialty tiles and `CityIntent.js` still search `/alldoctor?q=`: there is no city-free specialty page to send them to.
- **Not done:** the `<lastmod>` on generated sitemap URLs is the build day, not a real change date (Google ignores an
  inaccurate one; harmless).
- **Vishnu, after the next web release:** URL inspection → Request indexing on a few of the 10 discovered pages (a
  handful a day). Look again about 2026-12-12.

### 75. Unrequested OTPs to a family member: Google Play's test robots, not an attack 🟢 — LIVE 2026-11-17 (#284 → `258dbfa`); `OTP_NO_SMS_NUMBERS` set by Vishnu; Play Console App access NOT changed yet

**Done by Vishnu, 2026-11-17 (in session):** `OTP_NO_SMS_NUMBERS` is set on Railway `tokenwalla` to **his
brother's number** (`...8622`). Play Console App access was not changed (he couldn't open it), so Google's robots
still type that number; they now get "OTP sent." and no SMS. **The cost, accepted:** that number can't sign in with an
OTP or use Forgot password (both need an SMS); password sign-in still works. To give it back, remove the number from
the variable, after App access and the pre-launch report's sign-in credentials stop using it. Checked
read-only: nothing staged in production, live deploy `870447e` (06:16 UTC) SUCCESS. The value was not read
back (the variables tool returns every secret with it). **Still to see:** an `OTP not sent: ... no-SMS test number`
line in the logs, either from Vishnu tapping Get OTP on the test number or from Google's robots after the vc60
upload, and no new `OTP sent` lines for `...8622` from `74.125.x.x`.


**Reported:** "my brother got around 9 OTPs without touching his account." Same number as item 27 (`...8622`).

**What the production logs showed (read-only `get-logs`, no database):**

| Day (IST) | Requests for `...8622` | From |
|---|---|---|
| 10 Nov, 21:15–22:20 | 8 | `74.125.209.199–201` |
| 12 Nov, 11:59–12:15 | 8 | `74.125.215.76–78` |
| 16 Nov, 20:46–21:30 | 12: 10 SMS, then the 10/day cap refused 2 | `74.125.215.76–78` |

`74.125.0.0/16` is Google's address space, and every request carries the Android app's `okhttp/4.12.0` user agent.
Real patients come from Indian mobile ranges (`223.x`, `117.x`). Each burst follows an app upload to Play (vc56
around 10 Nov, vc59 on 16 Nov): that's Google's review and pre-launch robots signing in with the login given to
them. On 16 Nov they typed a wrong code (`OTP Mismatch`), because they never see the SMS. The number is **not** in
the app's code (searched `tokenwalla.app`), so it almost certainly sits in **Play Console → App content → App
access**. Item 27's 2026-10-03 burst was also a Play upload day; IPs weren't logged then, so it can't be proved,
but it fits. **Every server cap held**: the 60s cooldown and the 10/day cap stopped it at exactly 10.

**Backend fix:** `settings.OTP_NO_SMS_NUMBERS` (comma-separated, default empty = no change). `/auth/otp/request/`
answers a listed number with the usual "OTP sent." but texts nobody, spends no send cap and **issues no code**, so
OTP verify and OTP login can never pass for it. It is not a back door; the number signs in with its password, which
the app's login already accepts. Each skip is logged with the requester's IP and user agent. Tests:
`users/tests_otp_no_sms_numbers.py` (8).

**Vishnu, before uploading vc60 (or the next upload texts him again):**
1. Play Console → App content → **App access**: replace the brother's number with a test account you control
   (a spare number), with a password. Note for reviewers: "Sign in with the mobile number and password. Do not
   tap Get OTP."
2. Create that patient account on the live site (register once with the spare SIM).
3. Railway → `tokenwalla` → set `OTP_NO_SMS_NUMBERS=<that number>`. This is **not** in CLAUDE.md's flag table,
   so a session can't set it; it is yours. Setting a variable restarts the service.
4. Don't list the brother's own number unless he never signs in with an OTP: a listed number can't use OTP.

### 76. A patient paid and got no token 🟡 — reported 2026-11-17; fix LIVE (#287 → `4380314`), follow-ups 76b–76h LIVE

**Reported by Vishnu:** a patient paid for a booking and no token was made. The token is made only when the
client calls `/verify/` after Checkout. There is no Razorpay webhook, so nothing on the server picks up a missed call.
Two ways it failed:

1. **Verify ran before capture.** Checkout shows success once the bank *authorizes* (the patient is already
   debited). Capture comes later (UPI lag, or a late authorization Razorpay won't auto-capture), and
   `confirm_order_paid` accepted only `captured`, so the answer was a final "Payment not completed".
   **Fix:** `confirm_order_paid` captures an `authorized` payment itself (only one per order). If the capture call
   fails and the payment is still not captured, it raises, so verify answers 502 and the client retries. This covers
   web and app with no app release. Tests: `payments/tests_verify_capture.py` (6).
2. **The website called verify once.** Any network error or 5xx ended in "Contact support". **Fix:**
   `src/services/verifyPayment.js` retries a dropped connection or 5xx twice (1.5 s, 3 s), never a 4xx. All three
   callers use it (Payment, MyBookings reschedule, ShopBook). Verify is idempotent by payment id, so a retry can't
   double-book. Tests: `src/services/verifyPayment.test.js` (4).

**Left out on purpose:** a backstop for a verify that never arrives (tab closed, app killed). The order tags don't
hold the date or slot, so a server job couldn't create the token; it could only flag the payment to Vishnu or refund it.
Build it if this happens again after the two fixes. **A side effect, accepted:** a verify that refuses an order after
capture (amount mismatch, wrong account) used to leave an authorized-only payment for Razorpay to auto-refund. Now
that payment is captured first. With auto-capture on, those branches already stranded captured money, so nothing
gets worse in practice.

**This patient:** handled by Vishnu in the Razorpay dashboard (refund, or book by hand).

#### 76b. Admin "Paid, no token" card 🟡 — built 2026-11-17 on `feat/admin-paid-no-token`

Asked by Vishnu: show who was hit by this. The card sits on the admin Overview, under Today's check. `GET
/api/payment/paid-no-token/` (admin only, read-only) asks Razorpay for authorized or captured checkout payments in the
last 30 days (`?days=` up to 90). It drops every payment we booked (`Payment`), rescheduled (`ReschedulePayment`) or
claimed/refunded (`PaymentClaim`), and anything under 10 minutes old (it may still be verifying). Each row shows the patient's
name and mobile (from the order tags), the doctor and hospital, the amount, when, the Razorpay payment id, and what
to do: captured = refund or book by hand (red), authorized = Razorpay returns it on its own, refunded = done. It
never moves money. Gateway calls are in `razorpay_utils.recent_paid_payments` / `order_notes`. Tests:
`payments/tests_paid_no_token.py` (7), `src/ADMIN/PaidNoToken.test.js` (3). **Ceiling:** 1000 payments per look;
fine at today's volume.

#### 76c. Admin "Book token" button on the Paid, no token card 🟡 — built 2026-11-19 on `fix/admin-book-paid-no-token`

**Reported again by Vishnu 2026-11-19:** `pay_U1w0RW2YorZvKK` (user 77, doctor 32, ₹25.37 service-only) is on the
card. The live logs (every deployment since 18 Nov 06:40, last 5000 lines each) have **no line at all** for it or for
user 77: no verify outcome, no refusal. So verify never reached the server (tab reloaded or app closed while in the UPI
app, or a 401). The 17 Nov fixes (76) can't help a verify that never arrives. That payment's order holds no date or
slot, so it is Vishnu's to refund or book by hand.

**Chosen by Vishnu: an admin button, not an automatic job** (a person sees every rupee, like payouts). create-order
now saves `date` and `slot` in the Razorpay order notes (a shop order now uses all 15 notes Razorpay allows). `POST
/api/payment/paid-no-token/book/ {order_id}` (admin only, web only, additive) reads them and runs verify **as the
payer** (`VerifyPaymentView.verify_order`, split out of `post` unchanged), so the token gets the same capture, price
check, slot lock, refund-if-full-or-passed and WhatsApp; a second press, or a late real verify, is idempotent. The card
shows "Picked <date>, <slot>" and **Book token** on rows that have them (`can_book`), asks first, then shows the token
or the refund. Verify now logs its two silent refusals (no doctor, no date/slot). No migration, no app change.
**Left out:** the booked-for-someone-else name (not in the notes, so the token is in the payer's name); orders made
before this ships (no date saved, so no button); an automatic job (later, once the numbers are boring and item 14b's
Railway cron exists). Tests: `payments/tests_book_paid_no_token.py` (9), `src/ADMIN/PaidNoToken.test.js` (+3).

**App half, found the same day: app #125 (`fix/payment-upi-intent`), open.** The app's Razorpay checkout runs in a WebView
without `webview_intent: true`, so Razorpay most likely never showed PhonePe / GPay / Paytm there, and the WebView
(`originWhitelist={['*']}`) would have loaded a `upi://` / `intent://` link itself. Both app checkouts now ask for the
buttons and hand those links to the phone (`utils/payment.ts` `handlePaymentLink`), JS only. Jest 801 (+9). **Not
seen on a phone yet:** needs one Android check with a preview build before release. It ships in a store build, and
November already has its 4th (vc61), so December unless Vishnu says otherwise.

#### 76d. Mark done, and open / done counts, on the Paid, no token card 🟡 — built 2026-11-19 on `feat/paid-no-token-mark-done`

Asked by Vishnu after 76c merged: "completed the issue so it can count the issues". Answer in session: a **Mark
done** button on each row plus counts. A refunded-in-Razorpay or booked-by-hand row used to stay on the list forever.
New table `PaidNoTokenDone` (`order_id` unique, `how`, `done_by`, `done_at`; additive migration `payments/0021`,
nothing on the money path reads it). `POST /api/payment/paid-no-token/done/ {order_id}` (admin only, moves no money)
records MANUAL; the Book token button records BOOKED, or REFUNDED when the slot was gone. Done rows leave the list,
which now also returns `open` (still needing a refund or a token) and `done` (in the same window); the card's header
reads "2 open · 5 done". **Left out:** undoing a Mark done (it only hides a row; the payment is still in Razorpay).
Tests: `payments/tests_book_paid_no_token.py` (+7), `src/ADMIN/PaidNoToken.test.js` (+3).

#### 76e. Razorpay webhook makes the token 🟢 — LIVE and proven 2026-11-19 (#300 → `d4aa059`, #301 → `92a4392`)

**Proven live 2026-11-19 14:31 IST** with a real ₹25.37 booking by Vishnu (user 4, doctor 27, booking 45,
`TW-143124-F7B4B3`). Railway logs: the `payment.authorized` webhook made the token at 14:31:24.7, the `order.paid`
webhook 0.3 s later got the same token ("Duplicate verify"), and the phone's own verify 15 s later got it too. So the
webhook beat the phone by 15 s, and Razorpay is configured right (Live mode, URL, secret, both events). The two
`refused: bad signature` lines at 14:26:52/53 were a session's own unsigned probes.


**The root fix for 76.** Asked by Vishnu ("let fix now"). Until now the token was made only when the patient's phone
called `/verify/`; a reloaded tab or a closed app left the money taken and no token (76c only cleans that up by hand).
`POST /api/payment/razorpay-webhook/` is called by Razorpay itself on `order.paid` / `payment.authorized`, signed with
`RAZORPAY_WEBHOOK_SECRET` (HMAC-SHA256 of the body, `razorpay_utils.webhook_signature_ok`); unsigned or wrongly
signed calls get 400, and with no secret set it answers 503 and does nothing. It books through `_book_from_notes`
(shared with the 76c button): the order notes' date and slot, verify run as the payer, so the same capture, price
check, slot lock, refund-if-gone and WhatsApp, and one token whichever of webhook / phone arrives first. **When the
webhook wins,** the booking has `booked_via` blank and no "book for someone else" (only the phone sends those); the
phone's verify then fills both in once (`_fill_in_from_client`). The repeat-verify reply now also carries `pass`
(additive). Reschedule orders are left to the phone (their notes hold no date). Answers 502 only when Razorpay can't
be reached, so Razorpay retries just that.

**Vishnu's setup (a secret, so not a session's):** after this merges and deploys, (1) make a long random secret;
(2) Railway → tokenwalla → Variables: `RAZORPAY_WEBHOOK_SECRET` = it (this restarts the service); (3) Razorpay
Dashboard (Live mode) → Account & Settings → Webhooks → Add: URL
`https://tokenwalla-production.up.railway.app/api/payment/razorpay-webhook/`, the same secret, events `order.paid` and
`payment.authorized`. **Known gaps:** a webhook that wins sends the WhatsApp with the payer's name even when the phone
was about to say "for someone else" (the booking itself is corrected); the fill-in on the concurrent IntegrityError
path is code-reviewed, not tested (needs Postgres). Orders made before #298 have no date, so the webhook can't book
them. Tests: `payments/tests_razorpay_webhook.py` (13).

#### 76f. The webhook's gaps, closed 🟡 — built 2026-11-19 on `fix/webhook-gaps` (web) + app `fix/booked-for-on-order`

**Webhook checked live 2026-11-19:** #300 is on `d4aa0591`, and an unsigned probe to
`/api/payment/razorpay-webhook/` answered `400 Bad signature`, so `RAZORPAY_WEBHOOK_SECRET` is set on Railway. Not yet
seen: a real Razorpay delivery (needs a real payment; check the Razorpay webhook page or grep `Razorpay webhook` in the
Railway logs).

Asked by Vishnu: "fix the gaps". (1) **The WhatsApp named the payer** when the webhook beat the phone on a "book for
someone else" booking. create-order now takes optional `bookedForName` / `bookedForMobile` (cleaned like verify, via
`_booked_for`) and saves `for_name` / `for_mobile` in the order notes (never on a shop order: 15 notes already). The
webhook and the admin Book button book with them, so the token and every WhatsApp name the right person. The website
sends them (ships on merge); the app sends them from its next store build (app `fix/booked-for-on-order`). Until then
an installed app's booking is still corrected by the phone's verify afterwards (76e), just not its first WhatsApp.
(2) **The simultaneous webhook + phone path** (IntegrityError on the claim) is now tested without Postgres by calling
the booking step once the webhook's booking exists. (3) **Orders from before #298** hold no date and can't be fixed by
code; `pay_U1w0RW2YorZvKK` is Vishnu's to refund or book by hand. (4) **A paid reschedule whose verify never arrives** is now finished too (76g, below). Tests:
`payments/tests_razorpay_webhook.py` (+3), `src/componets/Payment.bookedForOrder.test.js` (2), app
`services/payment.bookedForOrder.test.ts` (1).

#### 76g. The webhook finishes a paid reschedule too 🟡 — built 2026-11-19 on `fix/webhook-gaps` (same PR as 76f)

Asked by Vishnu: "cover the reschedule gap too". The website (`MyBookings`) and the app (`RescheduleModal`) already
send `booking_id`, `date` and `slot` to create-order for the ₹12 fee; the server only checked the slot with them. The
reschedule order's notes now keep them, so the webhook (and the admin card, whose button reads **Move token** on a
reschedule row) finish the move through the same `_handle_reschedule`, as the booking's owner. **No app release
needed.** Found and fixed on the way: the phone's verify and the webhook could both pass the "fee already used?"
check before either wrote; the loser then hit the unique `ReschedulePayment.payment_id` and told a patient whose move
had worked "Internal error during reschedule". It now re-checks under the booking lock and answers "Already
rescheduled". A move whose slot has gone stays as before: 409, the fee left unused for the phone to retry. Reschedule
orders made before this merges hold nothing, so they stay manual. Tests: `payments/tests_razorpay_webhook.py`
`WebhookRescheduleTests` (5), `src/ADMIN/PaidNoToken.test.js` (+1).

#### 76h. A paid patient is never left guessing 🟡 — built 2026-11-19 on `fix/paid-patient-messages`

Asked by Vishnu ("what all need to update so no user get confused", then "do all at once"). Four places a patient who
had paid could be told nothing, or the wrong thing. (1) **A refund made while the patient's phone isn't the one asking**
(the webhook, the admin Book button) used to reach nobody: it is now pushed to the app, and WhatsApped once
`WHATSAPP_TEMPLATE_PAYMENT_REFUND` is set (blank = push only; template text is `WHATSAPP_TEMPLATES.md` §23, **Vishnu
submits it to Meta**). Only the first refund notifies; a retried webhook does not repeat it, and a refund the patient's own
phone asked for is read on screen so is not pushed. (2) **Website bug found while checking:** a slot-full refund comes
back as a 409, which the checkout page's `catch` turned into "Verification error. Contact support", hiding the "refunded in
full" reply. It now shows the server's words. (3) Every other failure after paying (dropped connection, 5xx, mismatch)
now says "We received your payment, but your token isn't ready yet. Please don't pay again. Check My Bookings…" with the
Payment ID and a My Bookings button, instead of "Verification failed", which invited a second payment. (4) The refund text
now ends "You have not lost anything; you can book again whenever you like." and the admin card says why a row with no
saved date has no Book button. **App:** same wording in all four languages (app PR, **not released**: batched into the next
store release; vc62 is November's 4th). Not changed: the Reports "From" column already shows "—" for a webhook booking
until the phone fills it in; the app's reschedule modal keeps its own wording. Tests: `payments/tests_refund_notice.py` (10; a failed refund's notice goes out once a day per payment, not on every webhook retry),
`src/componets/Payment.afterPay.test.js` (3), `PaidNoToken.test.js` (+1), app `utils/payment.afterPay.test.ts` (3).

### 77. A token booked for someone else shows in their account too 🟢 — LIVE 2026-11-17 (web #289 → `5f6ae21`, `/health/` commit checked); web #290 → `42704f7` (`offline_doctor_fee`, `/health/` checked); app #119 → `7912d08` + #120 → `51fe21c` merged, ship in the next release

Asked by Vishnu, answers in session: "Book for someone else" only (shops and walk-ins already put the token in
the number's account); show it in BOTH accounts, the other person read-only; match on mobile number only; no new
account, it just appears once that number signs up. `GET /api/bookings/my/?shared=1` also returns bookings whose
`booked_for_mobile` ends with the viewer's 10-digit mobile (patients only; a blank mobile matches nothing), flagged
`is_shared: true` (additive). Opt-in: without `?shared=1` the response is unchanged, so installed app builds
(which would show Cancel on a shared row) see nothing new. Cancel, reschedule (free and paid) and the receipt still filter on the payer, so the
other person can only look; the refund path is untouched. `bookedForMobile` is cleaned to 10 digits at booking
(`hospitals.desk_staff.normalize_mobile`). Web: "Booked for you by <name>", no Cancel/Reschedule/Receipt. No
migration. **Demand:** weak (a nice-to-have; Vishnu chose to build it). **App:** send `?shared=1` and hide the same
buttons. Left out: WhatsApp to the other person, moving ownership. **Ceiling:**
the `endswith` is an unindexed scan; index `booked_for_mobile` if bookings grow. Tests:
`bookings/tests_shared_bookings.py` (8), `src/componets/MyBookings.shared.test.js` (3).

**Same PRs, found while checking the app:** the app's My QR told every patient "the consultation fee is to be
paid separately at the hospital", even one who paid it in full online, and told a family member "You have
paid" when the payer had. My Bookings now carries `offline_doctor_fee` (additive, My Bookings only, read via
`select_related`; null with no Payment row). The app hides the note at "0.00" and names the payer on a shared
token; both versions are translated. Tests: `bookings/tests_my_bookings_offline_fee.py` (4), app
`services/myQr.shared.test.tsx` (4).

### 78. The doctor's "Before you come" note on the downloaded ticket, My Bookings and the shop slip 🟢 — LIVE 2026-11-18 (web #293 → `2a4fee9`, `/health/` commit checked, the note code found in the live My Bookings, shop slip and ticket chunks); app #123 → `b15a519` merged, ships in the next release

Asked by Vishnu: the note saved on Edit doctor showed only on the payment-done token screen, not on the
downloaded QR ticket. Answers in session: show it on the downloaded ticket, the shop's printed slip and the My
Bookings card; the full note (the ticket grows to fit, nothing cut); web and app both. Web: `downloadTicket.js`
wraps it (`wrapLines`), My Bookings shows it on an upcoming token and passes it to Download, the shop slip prints
it. Backend: `GET /api/shops/bookings/<id>/` adds `instructions` (additive, web-only endpoint), read live off the
doctor like everywhere else. No migration, no money path, no `/api/payment/*` or `/api/bookings/*` change (My
Bookings already returned `instructions`). **Demand:** small yes, patients arrive prepared, which hospitals ask for.
**App (#123):** the token screen already captured it; now the My Bookings card, the ticket its Download saves and the My QR card show it too (`services/doctorNote.test.tsx`, 4). Ships in a later store release.
Left out: the note in WhatsApp (a template change).

### 79. My Bookings: no "head to the clinic" on a future token; a shop-booked token says ask the shop 🟢 — LIVE 2026-11-18 (web #295 → `fcf57a4`, `/health/` commit checked); app #124 merged, ships in the next production build (December); its hi/te/kn line wants a native reader

**Bug 1.** The queue panel showed whenever a booking was CONFIRMED with `queue_access`, whatever its date. A token for next week that
is first in its slot read "You're next! Head to the clinic." today. **Fix (Vishnu: web + app pages, no API change):** the panel shows only
on the booking's own day. Web here; app mirror in its next build.

**Bug 2.** A token a shop booked showed its customer "Cancel → Refund in 5–7 days"; the server then refused (`shop_booking`), because the
shop paid and only it may cancel. **Fix (Vishnu: replace Cancel):** My Bookings gains `booked_by_shop_name` (additive, null on every
booking no shop made and outside My Bookings, no extra query), and the page shows "Booked at <shop>. Ask the shop to cancel it." in place
of the button. App mirror in its next build. Tests: `bookings/tests_my_bookings_shop.py` (4), `src/componets/MyBookings.queueShop.test.js` (5). **Review fix:** the page now works out today's date on every render (`localToday()`), so one left open past midnight moves to the new day on its 15 s refresh (queue panel, Running Late banner, reschedule date picker). The app already did this. **Not seen live:** a real shop customer's My Bookings.

### 80. Admin Reports: was this token booked from the app, the website or the front desk? 🟢 — LIVE: merged 2026-11-19 (#297 → `c6b6d64`)

Vishnu asked to see, for each token, whether it came from the website or the app. **Built:** `Booking.booked_via` — `app`, `web` or
`desk` (front-desk walk-in), blank on every booking made before this ships (shows "—"). Stamped in `_handle_new_booking` (so /verify/,
pass redeem and shop bookings) from the User-Agent, with the rule `users.sessions.device_label` already uses: okhttp (Android) or
CFNetwork (iOS) = app, anything else = website. Admin Reports gains a "From" column. Migration `0021` is one additive column with a DB
default, safe before the code. **No app change:** the app already sends that User-Agent. **Limits:** Vishnu's Expo-web testing reads as
"Website"; a shop booking reads as "Website" (the shop already shows on the booking). Tests: `bookings/tests_booked_via.py` (6),
`src/ADMIN/Reports.bookedVia.test.js` (1).

## Next

### 109. Which insurance does this hospital take? 🟡 — started 2026-12-05 on `claude/hospital-insurance-37e240`
- **Why (Vishnu, 2026-12-05):** patients want to know whether a hospital accepts their insurance (Aarogyasri, Ayushman Bharat, a private insurer…) before they book. Nothing about insurance exists in either repo. **Demand:** yes, probably: it answers the question a patient asks before choosing a hospital, and it gives a hospital a reason to fill in its Profile.
- **Decided by Vishnu in session, 2026-12-05:** the HOSPITAL fills it in on its own Profile (admin can edit too). A FIXED list of tick boxes plus one "Other" text box. Patients see it in three places: the search bar finds it, a line on the doctor and hospital pages, a filter chip on the doctor list (fixed schemes only). Website AND app together. No money, payment, refund or booking path is touched. No feature flag: an empty list is today's behaviour.
- **Contract (additive only):**
  - `Hospital.insurance_schemes` (JSON list of codes, default `[]`) and `Hospital.insurance_other` (text, max 200, default `''`). Migration is additive with `db_default`, safe to run before the code.
  - Fixed codes (6, government schemes only: Vishnu dropped the ten private insurers from the list 2026-12-05; `CMCHIS`, Tamil Nadu's Chief Minister's scheme, was added the same day, with Kannada and Tamil Aarogyasri spellings): `AAROGYASRI`, `PMJAY`, `CMCHIS`, `EHS`, `CGHS`, `ESI`. A private insurer (Star Health, HDFC Ergo…) is typed by the hospital in the "Other insurance you accept (e.g. Star Health, HDFC Ergo)" box. The server refuses an unknown or repeated code with a plain-English 400 and trims `insurance_other`.
  - Written through the EXISTING `PATCH /api/hospitals/<id>/` (that hospital or an admin only). Read on `HospitalSerializer` and on the doctor serializer as `hospital_insurance_schemes` + `hospital_insurance_other`. No existing field changes; `/api/bookings/*` and `/api/payment/*` are unchanged. An old server simply has no such fields: both clients show nothing.
- **Website:** `src/services/insurance.js` (code → label, search aliases incl. Telugu / Hindi / Kannada / Tamil), mirrored in the app with the same test cases. Search in `doctorSearch.js`; "Insurance accepted: …" plus "Check with the hospital before you come." on the doctor and hospital pages (hidden when empty); an Insurance chip on the doctor list; an "Insurance you accept" card on Profile and the admin hospital edit.
- **App (own PR in `tokenwalla.app`):** the same file and tests, search, the line, the chip, Profile tick boxes. No production build: it batches into the next release (`RELEASING.md`).
- **Left out:** TokenWalla does not verify what a hospital ticks (the hospital's own word); no cashless-limit or network-hospital detail; scan centres get no insurance line in this slice; no admin approval of the list; no insurance on `/api/bookings/*`.
- **Status:** website + backend BUILT 2026-12-05 on `claude/hospital-insurance-37e240`, PR open (app half is its own PR). Backend 1822 (3 skipped), web 994. Red-check: all four new web suites fail on the pre-change source (the new module is missing), and the backend test module cannot import `INSURANCE_CODES` there. Seen at desktop and phone width against a stub API (nothing sent).
- **Decisions in the build:** the hospital-list filter shows only schemes some listed hospital ticks (no empty options; none at all until a hospital fills it in); a search word that is an insurance name ALSO still matches the listing's own text, so "ayushman" in a hospital's name still finds it; the hospital's Other text is in the search text, so "star health" or "hdfc" finds a hospital that typed them there, with no alias for any private insurer; the page line shows the ticked schemes then the Other text; a bare "cm" is not an alias; only hospitals with doctors get the Profile card (a scan centre has none); the line sits under the hospital name on the doctor page and under the address on `/hospital/<id>`.
- **Not checked:** Postgres (`db_default=[]` on a JSON column was read in the SQLite plan only; Django 5.2 wraps it as `'[]'` on Postgres).


### 110. A "Called" tick per booking on admin Reports ✅ — LIVE 2026-12-05 (#421 → `1505a16`)
- **Why (Vishnu, 2026-12-05):** he calls patients from admin Reports and wants a plain yes/no per booking for whether the call happened, next to the call note (95). **Demand:** indirect: it keeps the patient calls (how we learn why people don't book) from being missed or repeated.
- **Built:** each Reports row and phone card has a **Called** tick. Ticking saves at once with `PATCH /api/payment/reports/<id>/called/ { called: true|false }` (admin only, anything but true/false is a 400, untick clears) and shows "Called · 5 Dec, 3:10 pm" and "by <admin>"; a refused save puts the tick back and shows the server's words. A filter All / Called / Not called sits under the status filters; search and the day buttons still work (it filters the rows the page already has).
- **Stored:** `Booking.admin_called_at` (time) and `admin_called_by` (the admin, `SET_NULL`), migration `bookings/0026`: two nullable columns, safe before the code. They ride only on the Reports rows as `called_at` / `called_by`, never on `BookingSerializer`, so patients, hospitals and `/api/bookings/*` never see them.
- **App:** none (admin Reports is website-only; the app's `main` never reads `/payment/reports`). No money.
- **Left out:** a history of ticks (one tick, overwritten), a count of called/not called in the cards.
- **Live check, 2026-12-05:** Railway deployed `1505a16` on all three services; the API's deploy log shows `Applying bookings.0026_booking_admin_called... OK` (09:18:36 UTC); `/health/` reports `1505a16c`; `PATCH /api/payment/reports/1/called/` answers 401 logged out (a made-up sibling path 404s), Reports 401 not 500, no 5xx on the API since the deploy; the live admin chunk (`751.50ce9722`) carries "Not called" and the `/called/` save; CI green on `1505a16` (it finished after the deploy: Railway's Wait for CI is off). The #421 branch tip has no diff against `main`. Not checked signed in: a session can't use the live admin account, so Vishnu's first tick is the end-to-end proof.

### 88. Unused code in both repos (ponytail audit, 2026-11-27) 🟡 — app half MERGED (app #151, 2026-11-28, ships in December's 1st release); web half not started

Not a demand item: it gains no hospital or booking. Do the web half when a session has slack, never ahead of field work.

**App, in app #151** (`chore/unused-code-cleanup`, worktree `~/Desktop/app/tw-cleanup`, −1,170 lines): `Hforgotpassword.tsx` now
renders the patient screen with `hospital` (−1,085: hospital reset endpoint, back to Hlogin with `replace`, the shared password rule;
the feature cards, strength bar and in-place "Send again" are gone); 4 copies of the local date formatter use `toLocalISODate`;
`filterScanCenters` / `CENTER_KINDS` and the `reset-project` script deleted; packages `expo-haptics`, `expo-symbols`,
`@types/react-native-razorpay`, `@react-navigation/elements` removed. **Kept:** reanimated, worklets, gesture-handler (expo-router's
optional peers; npm 10 keeps them installed anyway). **Left:** Vishnu merges; a `preview` build before the next production release;
remove the worktree.

**Web, the list, biggest cut first (~300 lines, 3 packages), none started:**
1. Delete the create-admin endpoint: `CreateAdminView` (`users/auth_views.py:1001`), `AdminSetupRateThrottle`, the `admin_setup`
   rate, `ADMIN_SETUP_KEY`, its URL and `AdminSetupTests` (~190 lines). It has answered 503 to everyone since the key was deleted
   (2026-11-08); the app never calls it; `create_admin_user` (pre-deploy) and the Django admin make admins.
2. Delete `users/management/commands/create_admin.py` (62 lines): nothing calls it.
3. Drop the `customer` argument of `razorpay_utils.create_order()` and `_customer()` (`payments/views.py:572`): a Cashfree
   leftover, never sent to Razorpay.
4. 8 copies of the local YYYY-MM-DD formatter in `src/` → one export in `src/services/` (keep the padStart body, not `en-CA`).
5. 10 rupee formatters (`inr` / `rupees`) → one; they differ (₹ or not, grouping or not), so choose per screen.
6. Drop the Google Fonts `@import` in `ADMIN/Admin.js`, `ADMIN/Adashboard.js`, `componets/ForgotPassword.js` (`index.css` loads them);
   the `<link>` in `public/index.html` duplicates `index.css`'s.
7. `TWO_PLACES` + `_q()` three times (`fees.py`, `refunds.py`, `razorpay_utils.py`) → keep `razorpay_utils`' `Decimal(str(x))` one.
   Money path: the three payment test files must stay green.
8. Remove `web-vitals` (its only user went in #311).
9. Remove the `typescript` devDependency (no `.ts`, no `tsconfig.json`); write the lock with npm 10 and dry-run `npm ci` on 10.8.2.
10. Remove `python-dateutil` from `requirements.txt` (only `cashfree_pg` needed it).
11. Delete `.expo/settings.json` (Expo dev-server state in the web repo).
12. Only if Railway has no Redis addon (not checked): the `USE_REDIS_CACHE` branch and the `redis` pin.

Checked and kept: the web's older-server fallbacks (Railway went days without deploying in November), the ₹5 reschedule plan
(item 68 owns it), the client fee mirror, axios, jsqr, setuptools (razorpay imports `pkg_resources`).

### 89. A cleaner website, in slices (UI audit 2026-11-28) 🟡 — slice 1 LIVE (#366 → `f4d6fbe`); slice 2 LIVE (#369 → `46085b9`); slice 3 LIVE (#374 → `cc16a3b`); slice 4a LIVE (#375 → `c0bbbe7`); slice 4b LIVE (#377 → `8296241`); slice 5 LIVE (#376 → `b3ca697`)

Vishnu, 2026-11-28: "update the complete UI with more clean looks". **/idea:** a full repaint gains no hospital or booking (on
desktop the home page, Find Doctors and the city page already look clean); the patient's phone path does, so it goes in slices,
patient first. Website only; no API change. The app's screens are a separate job in `tokenwalla.app`.

**The audit** (read-only, one reader per surface): 154 different hex colours in components, 16 corner radii, 52 gradients,
59 per-page `<style>` blocks, and two token systems that disagree (`theme.css`'s grey hairline vs `index.css`'s blue `#B5D4F4`
borders, 68 of them on the public pages).

**Slice 1, the patient's phone path (LIVE 2026-11-28, #366 → `f4d6fbe`):**
- `--blue-300` / `--blue-500` were used 16 times and never defined: hover borders went near-black, some borders were invalid.
- DM Sans was loaded only up to weight 500, so about 100 bold labels were fake bold.
- The phone menu's About icon was an empty box (`'ℹ'` as a bootstrap-icons class).
- Login, sign-up and forgot-password mobile and OTP fields opened the letter keyboard (no `inputMode`). No `maxLength` (it clips pastes).
- Find Doctors: a doctor with no photo got a 200px empty box (230px on phones); now the home page's initials in a short band.
  The phone header is tighter, so the first doctor shows sooner. A fee of 0 showed an invented ₹15.
- My Bookings: the cancel toast didn't wrap and ran off a phone screen, refund amount included; "Confirmed" was a blinking amber
  badge (the On Hold colour), now green.
- `/partner` still told influencers a code works on the first booking only (the rule is `INFLUENCER_CODE_USES`, 5).

Checked on the local site at 375px and desktop (Find Doctors, My Bookings as a local patient, `/partner`, the phone menu); the
Doctors / Scan Centres / Blood Tests switch measured with nothing cut at 360px and 320px in English and Kannada. A review of the
branch caught two regressions before the PR, both fixed: centres with no photo lost their placeholder style, and the switch cut
"Blood Tests" at 360px. **Left as is:** a ₹0 fee now shows ₹0 on Find Doctors, as the doctor's own page already does, though
`scripts/sitemap.js` hides a ₹0 fee; `tenDigitMobile` keeps a pasted trunk 0 ("098765 43210" becomes "0987654321"; the server
refuses it, so nobody is texted), and fixing it means changing the app's mirrored copy too.

**Slice 2, doctor page + checkout + token page (LIVE 2026-11-28, #369 → `46085b9`, display only, no fee logic):**
- Doctor page: no slot legend, no fill bar in each slot ("N left" and the amber filling-up style stay), no stats row repeating
  the profile (its nine labels removed from all four languages), and no text under 11px (date chip was 7–8px on phones).
- Checkout: Platform fee, gateway fee and GST are indented parts of "Offer price"; the consultation fee paid at the clinic sits
  under "Total Payable Now"; the promo Apply / Remove buttons look like buttons (they were styled as inputs).
- Token page: "Pay at the hospital: ₹X consultation fee" is a main line; the QR card shows only the QR (its contents unchanged);
  "Queue View Active" / "Basic Token" / "Auto-refreshes every 15s" are gone, on My Bookings too.
- Seen on the local site at 375px and desktop (doctor page, checkout as a local test patient up to the Pay button, the token page
  with sample details, My Bookings' QR card). A review caught one regression before the PR, fixed: My Bookings prints the token
  as "#…", which the scanner's manual box can't find, so its QR card keeps the full `TW-…` code. Also from the review: a free pass
  visit no longer says the clinic fee twice. Left for slice 4: the banner, the map button, the "Secured by Razorpay" card, the
  pass equation line and My Bookings' black-square "Show / Download Token" icon.

**Slice 3, hospital queue and scanner (BUILT 2026-11-30, `feat/ui-clean-slice3`, display only):**
- Waiting / In Progress / On Hold / Completed headers are Bootstrap's tinted `-subtle` colours, not solid yellow, cyan, grey, green.
- Today / Tomorrow / All are one blue. The per-card Scan button is gone (the Scanner tab sits right above); a card is
  Call over Hold | Reschedule on a laptop, Call | Hold over Reschedule on a phone.
- RewardCard's pop animates `scale`, so it no longer replaces the queue's centring `translateX(-50%)` and lands centred.
- The "Who handled" popup's buttons are 44px themselves (a portal, outside `.tw-dash`). StaffManager is its own white card
  (`hp-staff` never existed; admin Hospital Staff has no Payments styles) and its table scrolls inside the card on a phone.
- Scanner: no emoji rows or titles; bootstrap-icons where an icon helps.
- Seen locally at 375px and desktop against a stub API (nothing could send). Left: the scanner's amber "Confirmed" badge
  (My Bookings' is green since slice 1) and the camera placeholder icon is dim on black; slice 4.

**Next slices, in order:**
3. ~~Hospital queue and scanner~~ (built above): solid yellow / cyan / grey / green section headers to tinted ones; Today / Tomorrow / All in one
   blue; the per-card Scan button; RewardCard pops off-centre (its keyframe `transform` replaces the inline `translateX(-50%)`);
   the "Who handled…" popup (a portal, so it misses the 44px tap rules); StaffManager's `.hp-staff` is undefined and its
   table has no phone wrapper; the scanner's 12–14 emoji rows.
4. One sweep: blue `#B5D4F4` borders to the `--tw-line` hairline, one radius (14/10), two shadows, no graph-paper headers, one
   primary button; About and Contact emoji to bootstrap-icons; Terms and Refund on Privacy's design.
5. Admin and partners: Hospital Staff and IncentiveDetail use classes defined only inside Payouts.js (they render unstyled);
   Support's contacts table is always empty (`data.filter` on the paginated `/auth/users/`, `Support.js:12`); one admin
   stylesheet; the pending count shows 6 times on Hospitals; the Hospitals doctors and Shops tables have no phone layout;
   `/partner` has no logo.

**Slice 4a, one sweep over the public pages (LIVE 2026-11-30, #375 → `c0bbbe7`, display only):**
- Every hand-rolled border on the public side (`componets/`, `shop/`, `influencer/`, `index.css`) moved off the old blue
  `#B5D4F4` / `var(--blue-100)` onto the grey hairline (104 declarations). `--color-border` is now `--tw-line` with its
  literal as a fallback, so index.css still stands alone. Hover and focus accents (`--blue-200`) stay blue.
- No graph-paper backgrounds: 10 grid elements and their CSS gone (login, sign-up, forgot password, Find Doctors, doctor
  page banner, checkout, token page, My Bookings, About, Privacy) plus the unused `.grid-bg`.
- About and Contact draw bootstrap-icons, not emoji.
- Terms and Refund wear Privacy's design: `LegalPage.js` holds Privacy's CSS (moved, not copied) and the hero + numbered
  sections; Privacy keeps its own table of contents. Section titles are `h2`. Text unchanged.
- Seen locally at 375px and desktop: Terms, Refund, About, Contact, Login, Find Doctors, a doctor page.
- **Left for 4b:** one radius (14/10), two shadows, one primary button; slice 2's leftovers (the banner, the map button,
  the "Secured by Razorpay" card, the pass equation line, My Bookings' black-square icon); slice 3's (the scanner's amber
  "Confirmed" badge, the dim camera icon), after #374 merges. The admin pages' blue borders are slice 5.
**Slice 5, admin pages (LIVE 2026-11-30, #376 → `b3ca697`, display only plus one read fix):**
- **Support's contacts were always empty:** `/auth/users/` is paginated and the page called `data.filter` on it. It now asks
  `?role=admin` and unwraps `{results}` the way User Management does.
- `ADMIN/adminStyles.js` is the admin's shared stylesheet: Payouts' `po-*` CSS moved in (so Hospital Staff and the incentive
  detail stop rendering unstyled), plus `adm-mtable`, one card per row on a phone (Payouts' and Support's pattern).
- Hospitals: the stat pills (the filter tabs' counts again) and the "N pending" badges in the section head and the top
  bar are gone; the count stays in the sidebar badge, the banner with Show pending, and the Pending tab.
- The Hospitals doctors table and the Shops table are phone cards with labels and 44px buttons (measured at 375px).
- Admin borders moved to the grey hairline (47); the admin login's graph paper is gone.
- **Not done, the audit was wrong:** `/partner` already shows the logo in the site navbar and footer; the audit read
  `Partner.js` alone.
- Checked locally against a stub API with measurements (the browser pane was hidden, so no pictures): no sideways scroll at
  375px on Hospitals, Shops, Hospital Staff, Support.

**Slice 4b, slice 2's leftovers (LIVE 2026-11-30, #377 → `8296241`, display only, no amount changes):**
- Doctor page: with no hospital photo the banner is a 120px band (was 240 / 220 / 180px with a faint building icon);
  View on Map is an outline button, so it no longer competes with booking.
- Checkout: "Secured by Razorpay · UPI, cards, net banking, wallets" is one quiet line (was a card with four chips and
  "256-bit SSL · PCI DSS"). A FULL doctor's pass option reads "Appointment Pass — ₹235.00" and "That is the ₹200.00
  consultation fee and the ₹35.00 pass", not "Doctor Consultation: … + Appointment Pass: … = Total: …".
- My Bookings: Show / Download Token has a QR icon (was a black square).
- **Still open:** one radius (14/10), two shadows, one primary button (a site-wide restyle, wants its own slice and real
  screenshots); the scanner's amber badge and dim camera icon once #374 merges.

The older follow-up backlog (Aug–Sep). Several bullets are already done;
item 41 lists which.

- ~~**`NUM_PROXIES` is 2 on Railway; it should be 1**~~ ❌ **WITHDRAWN
  2026-10-02 — the claim was wrong, and acting on it would have re-broken a
  security control.** Kept rather than deleted because the reasoning error is
  worth not repeating.
  **What it claimed:** prod `/health/` reports `num_proxies: 2` while
  `settings.py` documents 1 as correct, so `get_ident` reads a client-supplied
  entry and every per-IP cap is bypassable with a header. It asked Vishnu to
  set `NUM_PROXIES` back to `1`.
  **Why it is wrong.** It reasoned from the **code comment**, not from the
  probe the comment itself defers to. `NUM_PROXIES=1` is the state ROADMAP
  item 16 recorded as **broken** on 2026-09-09: three reloads from one stable
  caller returned three *different* idents in a Singapore hosting ASN —
  Railway's own rotating edge — which is what keyed every per-IP throttle to
  the wrong value. `2` is what fixed it, verified then and re-verified now:
  three consecutive `/health/` reads return `resolved_ident` **identical** and
  equal to the caller's real address, which is the success condition in
  `_proxy_probe`'s docstring (`backend/tokenwalla/urls.py:41`).
  **And the forgeability claim is directly testable, so it was tested:**
  the same request with `X-Forwarded-For: 1.2.3.4` attached returned
  `chain_length: 2` and the caller's own `resolved_ident`, unchanged. Railway
  replaces a client-supplied XFF rather than appending to it, so the leftmost
  entry is not attacker-controlled here and the caps are not bypassable.
  Setting `NUM_PROXIES=1` would have restored the 2026-09-09 failure.
  **The real defect is a stale comment, and that is the thing to fix:**
  `settings.py` still says "1 is correct for Railway fronting the app
  directly (the current deployment)" — written before the topology was
  measured, and the only reason a later session read a healthy deployment as
  a live vulnerability. Item 16 warned about exactly this ("`num_proxies: 2`
  echoed back only proves the variable took… `resolved_ident` is the only
  thing that settles it"). **Never conclude a proxy-depth bug from the
  comment or from the echoed number — run the three-read probe, and add the
  forged header.**
- ~~**Three docs-wrap PRs are unmerged and ROADMAP on `main` is ~2 weeks
  stale.**~~ ✅ **closed** (found 2026-10-17): #83 and #85 closed, #103 merged 2026-10-02. New 2026-10-02. #83 and #85 (2026-09-10) and #103 (2026-09-18,
  now also carrying the 2026-10-02 wrap) all edit the top of ROADMAP, so they
  will conflict with each other — merge oldest first, or close the two 09-10
  ones as superseded if their content is already reflected. Until they land,
  a `/start` that reads `main` sees a 2026-09-17 picture and will re-derive
  things already decided.
- ~~**CI does not always run on a PR, and a lone green check can be Vercel's
  preview rather than the tests**~~ ✅ **closed 2026-09-18 — `main` now has a
  real gate; the missing run itself was never this repo's bug to fix.**
  Confirmed against the GitHub API, not assumed: PR #96's first commit
  (`60a5f6a8`, pushed 2026-09-16 14:10) has **zero** workflow runs against it,
  ever — the `pull_request: opened` event simply never produced one. Ruled
  out the two obvious causes: the PR was never a draft (no
  `ready_for_review` in its timeline), and repo Actions were fully enabled
  (`allowed_actions: all`). `deploy.yml`'s trigger is plain `on: pull_request:`
  with no `types:` filter and no path filter — nothing in this repo's config
  explains the miss, so it reads as a GitHub-side delivery gap, not a
  misconfiguration. The only run on that PR fired off the second commit's
  `synchronize` seven minutes before merge.
  **The bigger finding: `main` had no branch protection at all** —
  `GET .../branches/main/protection` returned `404 Branch not protected`.
  Nothing on GitHub's side was ever gating a merge; a PR with zero runs and a
  PR with two green runs were equally mergeable. That's the actual gap, and
  it doesn't depend on explaining the webhook miss: **fixed by requiring
  status checks on `main`**, exact context names `Backend tests` and
  `Website tests & build` (matching `deploy.yml`'s job `name:` fields),
  `strict: false` (doesn't force branches up to date — narrower than the bug
  being closed), **`enforce_admins: true`** — Vishnu's explicit call, since
  he's the one who merges everything and a rule that doesn't bind the admin
  doesn't bind the person doing the merging. Applied via `gh api PUT
  .../branches/main/protection`, verified by re-reading it back and by
  PR #102 (already green) reporting `mergeable_state: clean` under the new
  rule — existing good PRs aren't disrupted.
- ~~**`gh` had auth in a session for the first time, 2026-09-09 — confirm it
  still does before relying on it.**~~ ✅ **closed**: it works on both repos (checked 2026-10-17). Every prior session recorded `gh auth
  status` as not logged in and had to hand off a `.../compare/...` link for
  a human to open the PR by hand (see item 1's blockquote). This session's
  `gh auth status` came back logged in (`vishnuvardhan122004-boop`, `repo`
  scope) and `gh pr create` opened PRs #76, #77 and #78 directly — a real
  capability change, not assumed. Not yet confirmed whether it covers the
  separate `tokenwalla.app` repo too — app PR #19 did land (see item 22,
  closed the same day), but by a parallel session, so it's unclear whether
  that merge went through `gh` or by hand. If a future session finds `gh`
  unauthenticated again, that's not a regression to chase — it likely just
  means this machine's `gh` login doesn't persist across sessions.
- **Local `TWOFACTOR_API_KEY` is invalid — no local OTP send works** — new
  2026-09-07. `backend/.env` has a present but rejected key: `send_otp()` only
  falls back to its built-in dev-mode (console-printed OTP) when the key is
  **empty**, so a present-but-bad key still takes the live-send branch and
  2Factor.in returns "Invalid API Key" → every `/api/auth/otp/request/` 500s
  locally. Found verifying the item below in a browser. Local-only — says
  nothing about whether Railway's key works — but it blocks *any* local OTP
  testing (registration, login-by-OTP, forgot-password) until Vishnu supplies a
  working key or blanks the local one.
- ~~**Slice 10 has no app half**~~ ✅ **closed** (found 2026-10-17): `app/(patient)/my-bookings.tsx:156` calls `/bookings/<id>/reports/`, in vc50. New 2026-08-19. The website ships scan-report
  download in `MyBookings.js`; the app (`a20ad2e`) has **no `reports/` call at
  all**. A patient who books a scan on the app is notified their report is
  ready and then has nowhere in the app to open it. Same shape as the two gaps
  below it, and the same cause: a feature that spans repos, finished on one.
- ~~**`/ship`'s own secret-scan trips the production guard**~~ ✅ **closed by item 34** (web #138, 2026-10-10). New 2026-08-19.
  Step 4 of the checklist greps the diff for the live Razorpay key prefix, and
  `guard-production.py` matches that prefix **in the command text itself**, so
  the gate's own step is blocked every time it runs. It fired twice today: once
  on the scan, once while writing this very bullet, which is why this sentence
  describes the prefix instead of quoting it. Same false-positive shape as the
  `origin/main` one below — the guard matches mentions, not usage. Until it is
  narrowed, **a `/ship` report saying "no secrets" is quietly one check short**,
  and that is the part that matters: the gate silently degrades rather than
  failing loudly. One-line fix, its own commit, never folded into a feature PR.
  **Recurred 2026-09-07** on the OTP-fix session's step-4 secret scan — 19 days
  later, still open, still a one-line fix nobody has landed on its own.
  **Recurred again 2026-09-17** (second session, item 17's adoption-metric
  PR) — third time now. Worked around by writing the staged diff to a file
  and reading it directly rather than grepping, so the check still ran; the
  underlying regex is still unfixed.
- **The test counts in the docs are badly stale** — new 2026-08-19. `CLAUDE.md`
  said 158 backend tests and the `/ship` checklist says 99; the real numbers are
  **304 backend / 25 frontend** (250 backend before item 8). A stale baseline
  defeats the check it exists for — "did the count drop?" is unanswerable when
  nobody knows what it should be. **Closed 2026-08-29.** `CLAUDE.md` was fixed that day
  and went stale again, and this bullet had itself rotted — it said `/ship`
  still read 99 when `/ship` had been refreshed to 326/25 on 2026-08-22. Both
  are now the measured **371 backend (2 skipped) / 30 frontend**, and both carry
  the date they were measured, so the next drift is visible instead of assumed.
- **Check both repos when a feature spans them** — new 2026-08-13 (session 2),
  and it has now bitten twice in one day. The walk-in/landline work shipped
  with the landline fallback in the app doctor card but not the web one, and
  with the announcement read-view on web but not in the app. Neither was caught
  by tests, because both are presentation. When a feature touches web + app,
  diff the two surfaces before calling it done.
- **The Expo push token is only logged under `__DEV__`** — new 2026-08-14, and
  it cost time during the first real push test. `registerPushToken` logs the
  token to the Metro console only when `__DEV__`, so on a **preview or
  production build — exactly the builds you must test push with — there is no
  way to see it.** The workaround that worked: log into the app (registration
  only fires after login, from `HomeScreen`), then read `expo_token` out of
  Django admin at `/admin/notifications/devicetoken/`. Worth either logging it
  unconditionally or surfacing it on a debug screen.
- **A blocked OTP IP is invisible** — new 2026-08-14, and it is the concrete
  reason the observability item below should move up. Hitting
  `OTP_MAX_SENDS_PER_IP_PER_DAY` produces a `logger.warning` and nothing else.
  If the raised 2000 ceiling ever *does* bite a real carrier mid-promotion, you
  find out from a user, not a dashboard — the same silent, self-confirming
  failure shape the ceiling was raised to avoid. A count of 429s by reason,
  visible anywhere, would settle it in seconds.
- ~~**The production guard false-positives on read-only `origin/main`**~~ ✅ **closed by item 18** (`ee92438`, 2026-09-09). New
  2026-08-14. `.claude/hooks/guard-production.py` blocked a
  `git push origin feat/app-version-gate` because the *same compound command*
  also contained a read-only `git merge-tree --write-tree origin/main HEAD`.
  The push was to a feature branch, which is exactly what the guard's own
  message instructs. Narrowing it to match only actual push targets is a
  one-line change — but it must be **its own deliberate commit**, never folded
  into a feature PR. Until then, keep pushes in their own command.
- **The walk-in doctor page has never run on a device** — new 2026-08-13. The
  web half was driven in a real browser (walk-in view renders, call button
  dials, expired announcement disappears, slotted doctors unchanged). The app
  half is `tsc`-clean and reads only additive fields, but no screen has
  rendered. Same gap as the location picker, same five-minute fix:
  `npx expo start`, open a slotless doctor.
- **Nothing tells a hospital its landline is unreachable by WhatsApp** — new
  2026-08-13. A landline-only doctor silently gets no payout WhatsApp
  (`send_doctor_payout_paid` skips a blank `mobile`, and a landline is a
  different column, so it never even tries). Correct behaviour, invisible
  consequence. If landline-only clinics become common, the payouts page should
  say who cannot be notified.
- **The app location picker has never run on a device** — new 2026-08-11
  (session 2), and this is a **gate on merging branch 5**, not a nice-to-have.
  `tsc`, lint and 104 unit tests are green, and the WebView page itself was
  compiled, served and driven in a real browser (tiles render, drag emits
  `{type:'move'}` with correct coordinates, injected `__fly()` pans to target).
  But the React Native half — Modal presentation, the WebView wiring,
  the `expo-location` permission flow — has not executed once. iOS has no build
  profile in `eas.json`, so there was no cheap simulator path.
  `npx expo start` and open the hospital profile; five minutes settles it.
- **`placeLabel.ts` is a deliberate copy of the website's `describe()`** — new
  2026-08-11 (session 2). Two repos, no shared package, so the address string a
  hospital sees can silently diverge between web and app. Both files say so in a
  header comment. Change one, change the other — or extract a shared package if
  a third copy ever appears.
- **Backend observability** — new 2026-08-10, and more pressing now that traffic
  is expected. There is no error tracking on the API and no way to see whether a
  WhatsApp send succeeded without reading a Railway log by hand. Every
  silent-failure hunt this week cost time that a `WhatsAppLog` view in Django
  admin would have saved outright. Under promotion traffic you will learn about
  a failure from a user, not a dashboard.
- **Nothing consumes the receipt endpoint** — new 2026-08-11. `BookingReceiptView`
  (`GET /api/payment/receipt/<pk>/`) is a finished, GST-compliant receipt —
  taxable value, GST, SAC code, consultation fee marked exempt, readable by the
  booking's own patient. **Neither the app nor the website calls it.** For a paid
  healthcare service in India this is the most substantive product gap open.
- ~~**App has no WhatsApp opt-in toggle**~~ ✅ **closed 2026-09-06** — both
  halves of this bullet had gone stale and it was actively misleading readers.
  The app DOES have the toggle (`app/(patient)/profile.tsx:124`, patching
  `/auth/me/whatsapp-opt-in/` at `:51-54`, commit `f438c00`), and the web line
  number moved (`MyBookings.js:88`, component at `:70`, rendered `:560`). Both
  products expose the same account-level control; item 12 shipped the web half
  on 2026-08-29. Kept rather than deleted because this bullet is the likely
  source of a 2026-09-06 handoff that re-opened "web WhatsApp opt-in parity" as
  outstanding work when there is none — see the note under item 12.
- **Sentry ships blind in production** — `SENTRY_DISABLE_AUTO_UPLOAD=true` on all
  three EAS profiles, so production crashes arrive minified and unsymbolicated.
  Correct while there is no `SENTRY_AUTH_TOKEN`; turn it back on for production
  once that is in EAS secrets.
- ~~**`eas submit` is unconfigured**~~ ✅ **closed 2026-09-17 — it is configured;
  this bullet had gone stale.** `eas.json`'s production submit block is real
  now: `track: production`, `releaseStatus: completed`,
  `serviceAccountKeyPath: ./play-service-account.json` — not the empty
  `"submit": {"production": {}}` this bullet described. A release no longer
  needs a manual Play Console upload. **One precondition, easy to trip over:**
  `play-service-account.json` is gitignored (`.gitignore:61`) and lives only on
  the build machine, so confirm it is present *before* kicking off a build.
  Found while prepping the 1.5.0 build; item 5b's runbook carries the same
  correction inline, since that is where someone actually reads it.
  **Still true:** there is no iOS build profile at all (production sets only
  `android.buildType`), so this is Android-only in practice despite the `ios/`
  directory.
- ~~**No component or screen tests in the app**~~ ✅ **closed** (found 2026-10-17): six `.test.tsx` render tests now, e.g. `services/hospitalScanner.auto.test.tsx`. As written: all 118 are pure logic. Nothing
  renders a screen; there is no `@testing-library/react-native`. This is why the
  `useAndroidBack` hook shipped without one.
- ~~**Raise the 6-char password floor**~~ ❌ **Decided 2026-11-18 (Vishnu): keep 6** for patients and hospitals (admin stays 8). Don't reopen without him. Original note for whoever picks this up: the
  wiring is NOT missing. Item 4d closed 2026-08-22 and
  `tokenwalla.utils.check_password_strength` (which runs Django's
  `validate_password`) is called from all five entry points, patient signup
  (`users/serializers.py:29`) and patient reset (`users/auth_views.py:581`)
  included. What is missing is a **decision**: the floor is 6 for patient and
  hospital paths (`settings.py:471`, plus ad-hoc `< 6` at
  `users/auth_views.py:570` and `hospitals/views.py:616`) but 8 for admin
  (`users/auth_views.py:748`, `create_admin.py:34`). Raising it is one settings
  line + three ad-hoc checks + three frontend rules, but it is Vishnu's call
  about receptionist friction, so a session should not just pick 8.
- ~~**The web signup password rule is stricter than the server's, and
  wrong**~~ ✅ closed, date unrecorded (found already fixed 2026-09-16) — this
  bullet itself had gone stale. `profilecreate.js`'s regex already allows
  symbols (`.{6,}` with letter+digit lookaheads, not the old alphanumeric-only
  class), with its own comment and regression test naming this exact
  `Test@1234` example. Confirmed on `main` (commit `b2d5dbe`) before doing
  anything, so nothing was re-fixed. Checking led to a **real, still-open**
  sibling bug — see the new bullet below.
- ~~**The signup form (web AND app) hides the server's real password-rejection
  reason**~~ ✅ **closed**: web #94 and app #27 merged 2026-09-16 (the app half is in vc50). Found 2026-09-16, fixed same day, pushed as
  `fix/register-password-error-surfacing` in both repos, **opened as web
  PR #94 and app PR #27**, neither merged yet — merging is Vishnu's, and for
  the app an EAS build + store review still follows before any patient has
  it.
  `RegisterSerializer.validate()` raises a field-keyed DRF error
  (`{password: [...]}`) for a `CommonPasswordValidator` /
  `NumericPasswordValidator` / similarity-to-mobile rejection — not the
  `{message}` shape every *other* auth endpoint on this site returns. Neither
  the website's `profilecreate.js` catch block nor the app's
  `app/(auth)/register.tsx` ever checked for a `password` (or, on the app
  side, `mobile`) field key, so a rejected password fell straight to a
  generic "Registration failed. Try again." even though the server had
  already computed and returned the actual reason. Fixed by reading the
  field-keyed error in both catch blocks (web already had this pattern for
  `mobile`, just never extended it to `password`); also added one cheap,
  exact client-side check ahead of the round trip — reject an all-numeric
  password, matching `NumericPasswordValidator` exactly — on both platforms.
  Deliberately did NOT try to duplicate `CommonPasswordValidator` (a large
  word list) or the similarity check client-side; the message fix means a
  round trip for those now ends with the real reason instead of a guess.
  Web: 63 tests (was 61, +2), build clean. App: `tsc --noEmit` and lint
  clean, 174/174 tests unchanged (no screen-test infra exists for this file —
  see the "No component or screen tests in the app" bullet below, a
  pre-existing gap not introduced here). Backend untouched on both.
- **Branch cleanup** — 12 local branches, several long dead

Resolved and deliberately removed, so they don't get re-added:

- ~~Unexplained uncommitted files in the app repo's shared checkout~~ —
  resolved 2026-09-08. `app/(patient)/doctor/[id].tsx` and `utils/booking.ts`
  turned out to be a real, already-correct fix for a booking bug (two
  `useEffect`s could invalidate the calendar selection independently, parking
  it on a day the doctor is off, still bookable) — just missing the unit test
  its own comment promised. Added the test (`resolveSelectedDate`, 6 cases),
  verified (174 app tests, `tsc --noEmit` clean), shipped on its own branch,
  merged as app PR #20. Nothing was discarded.
- ~~Verify the WhatsApp token is permanent~~ — generated 2026-08-10; the
  remaining half (is it live on Railway?) is item 2 in **Now**.
- ~~Mobile app `/api/bookings/upgrade/` contract~~ — **not a thing.** Audited the
  app repo 2026-08-10: zero references to `upgrade`, and the endpoint isn't in
  `bookings/urls.py` at all. Both this and WORKLOG #9 were chasing a problem
  that doesn't exist.
- ~~Confirm the deploy target~~ — settled. `deploy.yml` runs **tests only**; the
  Render POST steps are gone and the file's own header says so. Railway and
  Vercel each deploy off their GitHub integration.

---

## Later

- **Automated doctor payouts — NOT BEFORE ~OCTOBER 2026, and only if Vishnu says
  so.** Manual is the deliberate design (see `CLAUDE.md`). Don't start this
  because it looks like an obvious improvement; the human checkpoint is the point.
- ~~Redis cache — deferred 2026-08-09~~ → **promoted to Now, item 2** on
  2026-08-11. The deferral was correct for the traffic we had; a promotion
  changes the premise it rested on.
- Server-Sent Events (or push) for queue updates instead of polling — polling is
  what makes concurrent users expensive. Partly mitigated 2026-08-11 (the
  hospital dashboard now pauses when hidden), but an open tab that someone *is*
  looking at still polls every 10s.
- Per-day booking archive/purge so queue tables stay small
- Load-test the checkout path specifically — the only path holding an external
  HTTP call. **`backend/stress_test.sh` covers it** (2026-08-18, ApacheBench, no
  new dependency). It refuses any non-localhost URL by design: load-testing
  production would create real bookings, call live Razorpay and burn real SMS
  credit. The checkout leg (`--checkout`) additionally fails closed unless the
  key is the `rzp_test_` pair, and writes no local rows at all — `/create-order/`
  only calls Razorpay; bookings are written by `/verify/`, which cannot be driven
  synthetically and is therefore out of scope. **Both refusals are proven; the
  happy path is NOT** — the only key on this machine is live-mode, so the leg has
  never actually executed. See item 4c.
  **Gunicorn threads bumped 4 → 8 for this path** (2026-08-18, merged as PR
  #37). Checkout holds a thread while waiting on Razorpay (order create/fetch +
  payment fetch) — pure I/O wait, GIL released — so more threads ≈ more
  simultaneous in-flight payments (~12 → ~24) at negligible RAM. DB stays safe:
  3×8 = 24 Postgres connections per replica, under the ~100 default. **Workers
  left at 3 on purpose** (RAM-bound, container-gated) and
  **replicas/async/PgBouncer deliberately not touched** — YAGNI at 4 lifetime
  bookings. Watch the Railway memory graph after it deploys.
- Notify-the-beneficiary option for "book for someone else"
- Reword the approved `doctor_unavailable` Meta template to drop "Dr."

---

## Done

- **2026-11-24** — **Staff rewards show the moment a token is completed (85d), LIVE.** Web #343 (`7f12338`), #345 (`6aa7318`), #348
  (`28a3f2c`): admin Hospital Staff (just-completed, held-for-a-name with the last day, ranking, Bookings → Move to, Name them,
  missed-run warning), the hospital card and My earnings (month, Waiting to be paid, day list, next payout date, saved-rate Today,
  30 s refresh), Daily Ops `staff_rewards_not_recorded`. Display only: payouts, mark-paid and the nightly run untouched. App #143
  (wording) merged for vc65. Backend 1552, web 733, app 857.
- **2026-11-24** — **Self check-in (59), Share my queue (84), web reward card (85a), "which slots earn" closed (85c), promo codes ×5 (81), all LIVE.**
  Web #341 (`b1172aa`), #342 (`886a112`: promo ×5, missed by #341's merge, and Google's shop wording), #346 (`9d63911`: family Share, promo
  uses left, a push per self check-in); app #141 and #142 merged for vc65. New Railway flags: `SELF_CHECKIN` (off/optional/on, default off),
  `INFLUENCER_CODE_USES` (default 5). Google "asked again" checked and closed (a linked Gmail signs straight in). Backend 1552, web 732, app 854.
- **2026-11-21** — **Web + app cross-check: 4 bugs fixed.** Web #321 (`0b8780a`, LIVE): doctor page "Part refund if cancelled 2+ hrs before slot", My Bookings Cancel no longer promises a refund, admin Support shows the real number, `IsOwnerOrAdmin` deleted. App #134 (`0d17fec`, merged, in no build): "Head to the clinic" waits until 30 minutes before the slot (item 83's app half), Cancel and its confirm no longer promise a refund, three unused exports removed. Red-checked both; backend 1452, web 669, app jest 824.
- **2026-11-14** — **UI audit + security check, web #269 merged and live (`5dec7e7`).** Slots in clock order, the Django admin login under the five-try cap, one counted tap per IP per hour, readable My Bookings badges, a contrast pass, copy fixes, "Andhra Pradesh" only. Read-only live check after the merge: API on `5dec7e79`, all 22 multi-slot doctors in clock order, the live HTML/JS/CSS carry the changes. Vishnu deleted `ADMIN_SETUP_KEY` (create-admin → 503). App #111 (axios) and #112 (text overflow on phones) are open, not done.
- **2026-11-08 (end of day)** — **Open PRs cleared and item 60 finished.** Web **#226** (`1616250`: doctor photo viewer, mobile UI fixes, admin
  booking counts, hospital number on the token; `main` merged in, +6 backend / +5 web tests), **#220** (bulk-select test timeout), **#236**
  (`run_daily_payouts` writes the ₹0 row for no-UPI hospitals while the flag is off; `STAFF_INCENTIVE_FROM` → 8 Nov; plus the item 60–62 docs),
  **#237** (ROADMAP 67: `/api/auth/login/` 403s an inactive account before tokens; CI `SECRET_KEY` 58 chars), **#238** (item 60's stranded follow-up,
  Vishnu's four commits cherry-picked; `hospitals/0019_staff_incentive_contact` with `db_default`), **#239** + app **#83** (`6cc1be6`: "bookings
  still count" copy), **#240** (docs). #218 and #223 closed unmerged, their facts carried into items 60–62. Vishnu deleted `ADMIN_SETUP_KEY`
  (WORKLOG). Backend 1096 → **1131**, web 411 → **428**. No `/api/payment/*` or `/api/bookings/*` shape change; additive keys only.

- **2026-11-08 (admin pass)** — **Admin: bookings per user, slot on Overview, Overview bookings stack on phones** (`6bb9043`), and **the hospital's
  phone shows on the booking token** (`18bf814`, tap-to-call; `hospital_mobile` added to `DoctorSerializer`). Both on `feat/doctor-photo-viewer`,
  **PR #226**. `booking_count` is an additive field on `GET /auth/users/`; nothing on `/api/payment/*`, no migration.
  **Left:** no test for `booking_count` or the hospital contact line; nothing seen in a browser or at phone width; the other admin pages (Hospitals,
  Payouts, Support, Settings) were not audited at 375px.

- **2026-11-08** — **Doctor photos open full-screen, web and app** (`feat/doctor-photo-viewer` in both repos, committed (web: PR #226; app: not pushed)): reuses the
  hospital-gallery viewer on the all-doctors cards, the doctor page and the app's doctors list and details screen. No API change. Also:
  Vishnu turned `STAFF_INCENTIVE_ENABLED` on in Railway himself (item 60); the dashboard card was hidden only because the flag was off.
  **Left:** a new test for the photo click; the Payments tab (`HPayments.js:301`) still says "₹4.75 for every paid booking" even when the flag is off.

- **2026-11-08** (latest) — **the 2026-11-07 security review is fully shipped (items 63–66).** Web #224 (63: login OTP oracle closed,
  create-admin can't touch existing accounts), #225 (64a: a payment is booked or refunded, never both), #228 (64b: no status change ahead of a
  booking; cancel can't lose to Complete), #229 (64c: no booking an away-today doctor or inactive facility, mark-paid amount check, absence refund
  closed), #230 (65a: no negative fee; FULL collection needs a payout account), #231 (65b: payout account changes flagged; hospital uploads
  checked), #227 (66a: Django 5.2.19 + patches), #234 (66b DRF/simplejwt/PyJWT/Pillow, 66c axios/react-router, 66d push and link guards).
  Backend 1004 → **1096**, web 407 → **411**; backend `pip-audit` 211 → 0. Three additive migrations (`payments.0018`, `doctors.0022`,
  `hospitals.0018`) plus simplejwt's no-op `token_blacklist.0013`. No `/api/payment/*` or `/api/bookings/*` shape change, no app change.

- **2026-10-29** (latest) — **the clinic QR poster is live, the book-ahead mirror is built, and Railway's notice was found.** Web **#210**
  (`6f90f65`, live; `/health/` → `6f90f65d`): `/poster/doctor/:id` and `/poster/scan/:id`, a Poster button on each doctor card and on a
  centre's tests list, web 342 → **353**, no backend change. Web **#209** (`655c96d`): item 57's discovery that Railway emailed us on
  2026-10-22, the GitHub, Meta and Razorpay misuse reads (nothing odd), the specs for items 58 and 59, and item 40 dropped. App **#76**
  (`45288c1`, in no build): the Poster screen, jest 598 → **613**. App **#77** (`0f30760`, merged later the same day, in no build): a *Book ahead* choice on the doctor form and the
  test editor and date strips that stop at the provider's window, jest → **619** on its branch. Nothing on `/api/payment/*`, no migration.
  Seen on the live site, in Chrome, and on Expo web against a stub API; **not** on paper, a phone scanning it, or a device. See items 57, 58, 59.
- **2026-10-27** — **the free reschedule obeys the cutoff and the booking
  window.** Web **#205** (`3fce885`, merged 14:00 UTC; live, `/health/` → `3fce885a`):
  `check_slot_timing` in `bookings/capacity.py` holds the `too_soon` and `too_far` rules
  once, and both `check_slot_available` and `RescheduleBookingView` call it, so a flagged
  patient can no longer be moved into the past, inside the cutoff or past a doctor's
  window, and a malformed date is a 400 instead of a 500. A refusal leaves the one-time
  waiver unspent. Backend 873 → 880 (+7, 5 red on the old source); no migration;
  `/api/payment/*` untouched; the app needs no change. Also that day, by Vishnu:
  `APP_LATEST_VERSION=1.7.0` on Railway and app #71 merged.
- **2026-10-26** (evening) — **book-ahead window, the walk-in button removed, a question at
  the city tap.** Web **#200** (`eb11985`, item 53 slice 4: a doctor or test can limit how
  far ahead patients may book; additive doctors `0020` and scans `0005`, a `too_far`
  reason; the cap stays at 6 days), **#202** (`8a0e04f`: the front-desk *Add walk-in*
  button and form removed; the endpoint stays for installed apps) and **#203**
  (`14baacc`: a city tap on the home page asks *What are you looking for in {city}?*),
  with docs #201 and #204. App **#74** (`3d3b20f`) and **#75** (`76ad63e`) mirror #202 and
  #203: merged, in no build yet. Live on the website and API; web 342, backend 873.
- **2026-10-26** — **a visible city button, a redesigned home page and a
  sign-up popup (item 56).** Web **#196** (`928edb6`: the home page opens on search and
  a *Choose your city* button per city, then hospitals and doctors; the typed-in
  "2,400+ tokens", "94% on-time", "4.8 rating" and "thousands of patients" are gone;
  web 304 → 312), **#197** (`712cf15`: Get OTP or Sign In with a number that has no
  account opens a name → OTP → password popup instead of "not registered"; web 327 in
  52 suites) and docs #198 (`d8df857`). App **#72** (`bf45d49`, the same home) and
  **#73** (`7346e05`, the sign-up sheet, 29 strings in four languages): merged, in no
  build yet; app `main` passes `tsc`, lint and jest 592 in 58 suites. No API change and
  no migration. Live: the website serves it (bundle `main.1d769da6.js`, popup in lazy
  chunk `100.6b6296d3`; `/health/` → `d8df8573`). Seen only against a stub API: not on a
  phone, not with real photos (ROADMAP Now item 1).
- **2026-10-25** (evening) — **showing up in Google (item 55).** Web
  **#193** (`c8a05f6`: a share image that exists, a square favicon, the invented
  rating and stale FAQ markup removed, a canonical per page, a re-dated sitemap)
  and **#194** (`9fb3c5e`: `/doctors/:city` and a build-time sitemap of every
  doctor; web 295 → 304). Search Console: sitemap resubmitted (35 pages), two bad
  entries removed, indexing requested for `/`, `/alldoctor`, `/privacy`,
  `/doctors/hindupur`. Business Profile: the disabled duplicate removed;
  description, four services, booking link, logo and cover, a post and four
  review replies submitted (**pending Google's review**). Not known yet: whether
  Google lists the new pages (ROADMAP Now item 5).
- **2026-10-25** (earlier) — **app 1.7.0 / vc53 built and out; the app is level
  with the website.** App `main` `8dc364e`, EAS build `386604c3` (2026-10-24
  23:54 IST), `.aab` SHA-256 `3410d10f…d594`; Vishnu updated to it and checked
  it. Merged: app #67 (the Services → Tests freeze for a centre with 800 tests:
  30 cards, then Show more), **#68** (test search, tests-first browse results,
  token instructions, select mode with bulk edit and delete, CSV import,
  name/type suggestions, GST receipt), #64, #65, **#69 (CI: `tsc`, `expo lint .`
  and jest on every PR)** and #70 (version 1.7.0). Checked first: jest 414 → 543;
  the app's new requests run against the real Django code (13 checks, throwaway
  DB); the live API on the current website `main` (`/health/` → `354718ed`) with
  every endpoint present; two code reviews, 23 findings, all fixed; `expo-doctor`
  17 of 18 (patch drift only). October is at 6 production builds. Open: app #71
  (docs), `APP_LATEST_VERSION` still `1.6.1`.

- **2026-10-24** — **select several tests, then edit or delete them
  together.** Item **54**. Web **#188** → `1b506c5`: a **Select** button on a
  centre's *Your tests*; tick, **Select all** (what the search shows), then
  **Edit** (price, listed/hidden, days, time slots, prep note) or **Delete** (a
  test with bookings is set to Hidden instead). Two additive endpoints, no
  migration; the payment mode is not bulk-editable. 847 backend / 286 web;
  `/health/` → `1b506c58`. "Hidden" does not hide a test from patients. No app
  mirror then (it shipped in app 1.7.0). The refund hole found on the way, web
  #189, merged the same day (`28481d7`).

- **2026-10-24** (later) — **test search: a search box on a centre's menu, a
  Search words field, and matching tests listed first on the browse page.**
  Item **53** slices 2a and 2b. Web **#183** → `82307cd`: the centre page and
  the dashboard's "Your tests" get a search box past 5 tests (every word must
  appear in name, type or synonyms), and the test form gets **Search words**
  (`Scan.keywords`, never sent by the form before). Web **#184** → `0d65012`:
  on the Scan Centres / Blood Tests tabs, typing lists the matching tests
  (test, centre · city, price; cheapest first; ten rows) above the centre
  cards, each opening that test on the centre page via `?scan=ID`. No API
  change, no migration. 822 backend / 264 web; `/health/` → `0d650129`. The
  count baselines in CLAUDE.md and `/ship` are now 264. No app PR for 2a / 2b
  yet (slice 8).

- **2026-10-24** — **hospital dashboard: All days + quick-hours buttons, and a
  tighter queue.** Item **53** slice 1. Web **#181** → `3f867cc`: the doctor
  and test forms get an All days button and four one-tap hour presets (a
  preset replaces the slots; "9 AM–9 PM" ends at 08:30 PM; a test keeps a time
  saved off the half-hour grid); the queue is Waiting wide with In Progress /
  On Hold / Completed beside it, an empty section is its header alone,
  Completed starts closed, and the four count tiles are gone on every tab. No
  API change, no migration. 822 backend / 245 web; `/health/` → `3f867cc9`.
  The count baselines in CLAUDE.md and `/ship` were stale (756 / 206) and are
  now 822 / 245. App half: tokenwalla.app **#66**, open.

- **2026-10-16** (seventeenth session) — **a correct QR scan marks the
  patient In Consultation by itself.** Item **51**. Web **#167** →
  `c1039b6`: after the scan lookup, today's `CONFIRMED` / `ON_HOLD` booking
  is POSTed straight away; other dates keep the button with a "not today"
  hint. Web **#168** → `785101e`: a per-device switch (default ON, Vishnu's
  call) and the confirmed card clears after 3 s. It exists because #167
  merged four minutes before that commit was pushed. App **#61** →
  `71da461`: the same, and the camera reopens after the clear. No API
  change. 738 backend / 199 web / 380 app. Both clients red-checked against
  the old scanner.

- **2026-10-16** (sixteenth session) — **front-desk walk-in token, live; a
  "Book again" link and priority confirmation, built and waiting on Meta.**
  Items **49**, **50**. Web **#164** → `d8e4505`: `send_booking_confirmation`
  picks §19 (`booking_confirmation_link`) or, for `is_priority`, §20, each
  with a dynamic URL button to `/doctor/<id>`. Both settings default blank,
  and blank keeps the approved button-less template. Both templates were
  submitted from Vishnu's Chrome and are In review. Found on the way: all 18
  older templates Active, including §18 (item 37, closed). Web **#165** →
  `fae1f18`: `POST /api/bookings/walk-in/`, password-less patient accounts
  claimable by OTP, 409 `slot_full` with an override, ₹0 with no Payment
  (payout cron settles it at ₹0, tested on a FULL doctor), plus the
  website's Add walk-in form. App **#60**: the same form, and the
  `maxLength` scan now covers `components/`. 738 backend / 196 web / 377
  app. Each change was red-checked by breaking a guard. Driven end-to-end on
  both clients against a throwaway-key API with the WhatsApp log flat; test
  rows deleted.

- **2026-10-15** (fourteenth session) — **the website works on a phone; the
  app gets a hospital list.** Items **47**, **48**. Web **#158** (hospital
  dashboard) → `eb4cd94` and **#159** (every other page) → `c9751da`, both
  live on Vercel (`main.0a84b22a.js`); API unchanged (`7ab67b61`). Fixed on
  the way: an invisible phone menu (undefined `--gray-700`), an admin panel
  with no phone navigation, a doctor page cutting its booking section off
  the left edge. Measured before/after in a real browser at 320 / 375 /
  768px as every role (54 loads, zero overflow after); 3-lens review on
  #158. App **#58** → `1ece14f`: Home's "Hospitals" stat opens a hospital
  list and hospital pages with their doctors; rides the next build. 191 web
  (unchanged) / 372 app. Local test data seeded through the ORM and deleted;
  e2e logins on a throwaway signing key, passwords restored, sessions
  revoked; no Call / Hold / No-show / Pay / Mark Paid pressed (WhatsApp log
  count unchanged). **Also merged that day:** web **#153** (item 44, a block
  from the Django admin signs the user out) → `c585666`, CI green, and
  **#150** (`create_admin_user` no longer crashes when the admin row is
  missing) → `fc33fbd`, live at `/health/` → `fc33fbd0` before its CI
  finished (sixth time).

- **2026-10-13** (twelfth session) — **priority booking, live.** Item **46**.
  Vishnu's idea, scoped in-session (priority within the slot; the hospital
  keeps the fee; the hospital sets it per doctor, ₹20–₹200; 18% GST on it).
  Web **#156** → `7ab67b6`: the fee folds into `Payment.doctor_fee` so
  payouts / refunds / late-cancel retention pay it out unchanged; checkout
  refuses before payment when seats are gone and verify refunds a lost race;
  the queue sorts slot time → priority → booking time everywhere;
  migrations add columns with `db_default`. App **#55** → `de0edd0` (en /
  hi / te / kn), rides vc51. A 4-agent review confirmed 3 defects, fixed
  with red-checked tests before merge: a paid priority booking couldn't be
  rescheduled once the hospital switched priority off; removing payout
  details later locked every doctor edit; checkout labels omitted the seat.
  Verified locally on web + Expo web against a throwaway-key API (₹525.37 →
  ₹584.37; queue order; Telugu; Edit Doctor round-trip). 716 backend (2
  skipped) / 191 web / 370 app, measured. Live: `/health/` → `7ab67b61`,
  site `main.2815dfcf.js`. CLAUDE.md money rules record the decision.
  Railway again went live before `main`'s CI finished (fifth time, Now #1).

- **2026-10-12** (eleventh session) — **#105 and #102 merged and live.**
  Web **#105** (admins can delete a patient account; the identity is
  scrubbed but bookings, payments and the ledger are kept; non-patients and
  patients with open bookings are refused) → `1a5278c`. Web **#102** (GST
  receipt in My Bookings, with Print / Save PDF) → `f81d5ee`. Both had
  `main` merged in and adversarial reviews, with fixes before merge: a
  deleted patient's push tokens are deleted; print works; pre-split payments
  get a 404 instead of a ₹0-GST receipt; `issued_at` is IST. 695 backend (2
  skipped) / 188 web, measured. Live: `/health/` → `f81d5ee8`; anonymous
  `DELETE /api/auth/users/1/` and `GET /api/payment/receipt/1/` → 401; pass
  `enabled: true`; `num_proxies: 2`; site bundle `main.81eb692b.js`, receipt
  code in chunk `631.213fbf62`. Railway went live before CI finished again
  (Now step 1). Left open, decided: item 45.

- **2026-10-12** (ninth session) — **hospital signed-in devices, live.** Item
  **42** closed. Web **#146** merged and deployed: `/health/` → `f3dd3330`,
  unauthenticated `/api/auth/sessions/` → 401, site bundle
  `main.b6ef3195.js` (card in chunk `258.b070f826`), pass `enabled: true`,
  `num_proxies: 2`. App **#54** merged, riding vc51. 682 backend / 177 web /
  367 app jest. An adversarial review found a push leak to signed-out devices
  (patient names), fixed before merge. Railway again went live before
  `main`'s CI finished.

- **2026-10-10** (seventh and eighth sessions) — **web #130–#144 merged and
  live; the backlog re-inventoried.** Items closed: **29, 31, 34, 39**, and
  item 38's ScanCenterDetails bullet; **35** decided and live.
  - **Seventh session: all of it live, verified (`main` `ef570ae`).**
    `/health/` → `ef570ae5`; Vercel and Railway (including the
    `payouts.cron` service) deployed the same commit. Anonymous logout →
    **400** (#131). **All 18 listed facilities serve detail + photos (36 of
    36), and every one of the 10 unlisted ids 404s on both** (#134). The new
    `centres.*` keys are in `main.2359bd67.js` (#133), "Booked by" and the
    hold guard are in the dashboard chunk (#137), and the centre-404 copy is
    in the scan-centre chunk (#134). Pass `enabled: true`; 22 doctors / 18
    hospitals. #134 went live before vc51 (item 33). #140 (wrap) and #141
    (`pass_expiring` params, 14c) landed after; `/health/` → `7041ea4e`
    confirms #141 is deployed.
  - **Eighth session.** Web **#143** (item 39): `NUM_PROXIES` defaults to 2
    and the spoof tests model the real chain, red-checked both ways. Merged
    and deployed (`/health/` → `b8d72432`, `num_proxies: 2`); #111 closed.
    Web **#144** (item 38): the scan-centre page and its About panel in hi /
    te / kn, four-agent reviewed, live (site bundle `main.24992fc9.js`). **A read-only inventory** (4 agents, every status
    line in this file checked against git, gh and the code) found
    `feat/booking-chat` orphaned (item 40), the 14b runbook dropping two cron
    commands, the API service missing from 14b, and ~45 stale status lines,
    of which the wrap fixed the ones `/start` reads (item 41 lists the rest).
    It also settled the cadence question: **October is 2 of 2** (item 36).

- **2026-10-09** (work done 2026-10-05, fifth session) — **vc50 shipped;
  a hospital's nav is now Dashboard | Scanner on both platforms; item 30
  fixed.** Items closed: **26, 30**; **29** reduced to its server gate.
  - **Hospital Dashboard | Scanner nav (Vishnu's request).** App: a logged-in
    hospital gets its own bottom bar in `app/(hospital)/(tabs)/` instead of
    the patient Home | Profile tabs, and is redirected off patient Home (app
    #46, merged via #44). Website: `/Hdashboard`'s "← Back to home" became
    Dashboard | Scanner, the tab lives in `?tab=`, and the site navbar gives a
    hospital the same two links (**web #129, live since 2026-10-05**).
  - **Item 30** — logout loop fixed (app #47 + #48) after three review rounds
    rewrote the design; see the closed item.
  - **11 defects in my own first versions, all fixed**, found by adversarial
    reviews (agent + skeptic per finding, then re-reviews of the fixes):
    Android back ping-ponging Dashboard ↔ Scanner forever; "Scan QR" reopening
    the previous patient's card with a live "Mark as In Consultation" that
    posts THEIR token (and the same via an in-flight verify and via Cancel);
    a second tab bar stacked from Profile; a dashboard ↔ login loop for a
    hospital user without a hospital object (on both login screens); the web
    navbar pushing Logout off-screen at 481–690px; the pill losing its
    accessible name. Plus four in the logout fix.
  - **Two auth defects found and NOT fixed** → items 31, 32.
  - **Process:** Vishnu merged #46 into #44's branch and #47 at an earlier
    head, both silently; caught by checking PR state before every merge and
    carried via #44's squash and a cherry-picked #48. And a red-check of mine
    overwrote two UNCOMMITTED fixes (`git show HEAD:` + `git checkout HEAD`);
    redone — commit first, then red-check against `HEAD~1`.

- **2026-09-17** — **Five PRs merged; two Railway variables verified; the
  session's only 🔴 closed.** `main` went `be52c21` → `2451b5b`.
  **Items closed: 16, 13, 17 (to 🟢), 23.**
  - **16 ✅ — `NUM_PROXIES=2`, and verified rather than assumed.** `/health/`
    returns `num_proxies: 2` with `resolved_ident` equal to the caller's own
    Jio mobile IP, identical across three reloads — `_proxy_probe`'s own
    success condition, and the direct inverse of the 2026-09-09 failure (three
    *different* idents in an unrelated Singapore ASN). `AnonRateThrottle`, the
    OTP send burst guard, the 10/hour `ADMIN_SETUP_KEY` guard and the 2000/day
    SMS ceiling now key on real callers again (**PR #97**).
  - **13 ✅ — `APP_LATEST_VERSION=1.4.0` live**, so 1.3.x installs see the
    update prompt; `min_version` stays blank deliberately (**PR #97**).
  - **17 🟡→🟢 — the OTP nonce was already shipped** on backend, website AND
    the app's source (all six call sites), while this file still called it
    unstarted and "breaking." It landed 2026-09-10 as an *optional*
    `otp_token`, which is why it needed no endpoint version (**PR #95**).
  - **23 ✅ closed out** — #92/#93 were merged but still described here as
    pending, and the cron cadence was wrong (**PR #96**).
  - **#86 merged** — the hospital "Pending Payout" caption, plus a second
    inaccuracy the fix itself introduced ("to the doctor" contradicts
    `payout_to_hospital`).
  - **A Codex P1 caught a dangerous line before it landed**: the build
    sequence said "let it roll out → then retire the OTP fallback," treating a
    **dismissible** nag as a migration guarantee. Corrected in four places; the
    real gate is now written down (**PR #98**).
  - **The theme, worth naming:** almost none of today was writing code — total
    logic changed was one JSX string. It was correcting docs that described a
    repo which no longer existed: shipped work called unstarted, merged PRs
    called pending, a branch sitting days with no PR, and a green check that
    was a day-old Vercel deploy. Each would have cost a future session real
    time to rediscover. 574 backend / 63 frontend green throughout.

- **2026-09-07** — **Patient web registration was completely blocked — fixed.**
  `profilecreate.js`'s OTP field has had `maxLength={4}` since the file's first
  commit (`53a415d`, 2026-03-21) while the backend has always issued 6-digit
  codes (`secrets.randbelow(900000) + 100000`). The Verify button had no
  digit-count gating either, so a patient could only ever submit a truncated,
  always-wrong code. **Any patient trying to self-register on the website has
  been unable to complete sign-up for over five months** — unknown how much of
  that is masked by patients registering through the app instead, which has
  its own separate flow; worth a look given how much of Now is about demand
  being the scarce thing, not code.
  Fixed in `profilecreate.js` (6-digit input, digit filtering, Verify-button
  gating) and a stale "4-digit" placeholder in `ForgotPassword.js` (that
  field's logic was already correct at 6, only the copy lied). Zero backend or
  API change — confirmed `verify_otp`'s regex already accepts 6 digits.
  `dd2a24c` + `a205d72` on `fix/otp-6-digit-input`, pushed, not yet merged.
  `/ship` ran clean: 503 backend (2 skipped) · 52 frontend (was 51, +1 new).
  Two things found and filed to **Next**, not fixed here: the `/ship`
  secret-scan guard false-positive recurring (already tracked, see below), and
  a newly-found invalid local `TWOFACTOR_API_KEY` blocking all local OTP
  testing. Did not touch 14/14b/14c/14d or reorder the pass work.

- **2026-09-04 → 09-06** — **A full-codebase audit merged, and the pass switched
  back on.** The audit branch landed as **#53** (13 commits): the forgeable
  throttle key, force-delete erasing the entire financial record behind a
  booking, a doctor short-paid on an absence, a lost gateway response becoming a
  second refund, and neither login having brute-force protection. Then **#54**,
  the CLAUDE.md **feature-flag carve-out** — a session may now set one variable
  from a named table when Vishnu says so in the session, because routing a kill
  switch through a PR is slower than the incident it exists to stop.
  **Production config, 2026-09-06 ~01:10 IST: `PASS_ENABLED=True`**, set by
  Vishnu in the dashboard, not by a session. Verified `/health/` 200 at
  `8b173d0e` and then confirmed where it counts — a logged-in checkout renders
  the ₹25 / ₹35 options. **The pass is on sale to real patients with the
  −₹11.84 budget question still open**, knowingly.
  **`/ship` earned its place twice.** It caught a regression the audit branch
  was about to ship — 404ing `/api/hospitals/<pk>/` for non-active facilities,
  which breaks the centre pages hard (they fetch inside a `Promise.all`) without
  stopping a single booking, so that half was reverted and the inert `[TEST]`
  half kept. And it refused two stale baselines: CLAUDE.md said 419/44 and
  `ship.md` said 371/30; both are now **477 backend (2 skipped) · 47 web**, the
  numbers measured 2026-09-06. A stale baseline defeats the check that a test
  was deleted.
  **What it found on the way out is item 21** 🔴, deliberately not bundled:
  neither `DoctorViewSet` nor `ScanViewSet` filters on facility status, so a
  pending or rejected facility has every provider publicly listed and bookable.
  **Three things this did NOT prove:** the expiry nudge running (**14c**, now
  red because the flag is on), `NUM_PROXIES=1` matching the real deployment
  (**16**), and anything at all on a phone — the app is still `0dbe505` and
  still unbuilt.

- **2026-09-02** — **Item 14 shipped and switched off: the Appointment Pass.**
  ₹35 buys the service fee for two visits inside 30 days, at any service-fee-only
  doctor. Web `main` `386538a`, app `main` `0dbe505`, production served
  `12359b04`. Five PRs in one day: **#47** the feature (backend + web), **#48**
  the refund fairness fix, **#49** the cron wiring, **#50** the switch-off
  record, app **#17** the checkout half.
  **Three migrations applied to production**: `payments.0012` (the pass table),
  `payments.0013` (expiry reminder + extension stamps), `bookings.0013`
  (`Booking.appointment_pass`). All additive.
  **The promotion is OFF** — `PASS_ENABLED=False` on Railway, set 12:12, gunicorn
  restarted 12:13:42. It was live for about 20 minutes and sold nothing.
  **The refund hole was the day's real find**, and it only showed up because the
  refund path was read *against* the pass rather than the pass being tested on
  its own: buy → redeem the free visit → cancel the paid booking returned ₹19.71
  and left the free booking standing, ₹15.29 for a ₹25.37 visit, repeatable.
  `refunds.unused_pass_share` now scales the refundable platform fee by what
  nobody has spent. Three UX holes went with it — a ₹0 visit told "No refund was
  due", cancelling the purchase silently killing the free visit, and a credit
  returned into a lapsed pass.
  **429 backend tests (2 skipped) · 44 web · 160 app**, `makemigrations --check`
  clean, zero `graph.facebook.com` lines under `-v 2`.
  **Verified by clicking, not by inference**: all three checkout states on the
  website and on the app (Expo web), a real ₹0 redemption booking
  `TW-185901-ADBD7F`, and a cancellation that returned the credit with an empty
  `razorpay_refund_id`. **Not proven:** the paid ₹35 order against the real
  gateway (the live-key guard correctly refuses it locally), the native app
  renderer (no full Xcode on this machine), and the expiry nudge actually
  running (item **14c**).

> **Caveat, rewritten 2026-08-16:** the merge backlog is gone and **the backend
> is now live** — Railway deployed the 4-day backlog on 2026-08-16 (item 0), so
> the backend entries below are running. The **app** has still not been built
> since 1.1.3 (36) on 2026-08-08, so **nothing in the app entries has reached a
> patient** until an EAS build ships. Check item 5 before assuming an app change
> is live.

- **2026-08-19** — **Item 8 shipped: scanning centres, all ten slices, both
  repos.** Backend `main` `3ebf78e`, app `main` `a20ad2e`, production on
  `3ebf78e8`. A centre is a `Hospital` row with `kind='SCAN_CENTER'`; the
  bookable unit is a new `Scan`. Checkout, reports, both front ends, the app.
  **The guard is the load-bearing part** and it verified against production:
  the default `/api/hospitals/` is unchanged for build 36 in the wild, and a
  malformed `?kind=` fails closed rather than widening the list.

  **Three bugs the test suite could not have caught, all found by looking:**
  **(1) `build_queue_map` grouped by `doctor_id`**, so every scan booking would
  have shared the key `(None, date)` and queued patients at unrelated centres
  into one another's positions. The same trap sits behind any
  `filter(doctor=booking.doctor)` on a scan booking — doctor is None, the ORM
  degrades it to `doctor__isnull=True`, and it matches every scan booking in the
  system. Hence `Booking.provider_filter`, with a test that demonstrates the
  naive version failing so nobody simplifies it back.
  **(2) The centre dashboard showed a "Doctors" tab** because `kind` was absent
  from the **login response** — every backend test passed while the screen was
  wrong. Found in a browser, now pinned by `LoginPayloadTests`.
  **(3) The test suite was uploading to real Cloudinary** — the production media
  store. With the Cloudinary backend configured, *any* test saving a
  `FileField`/`ImageField` made a live outbound upload. `settings.py` now forces
  `FileSystemStorage` into a temp `MEDIA_ROOT` under `manage.py test`, the same
  way it already forces LocMemCache. One module went from 8.4s to 0.09s — that
  gap was network. Recorded as CLAUDE.md trap 4b.

  **The GST question turned out to be narrower than first thought.** It only
  bites in `FULL` mode, where the scan price flows online. Under `SERVICE_ONLY`
  — the default — the price never passes through us and the arithmetic is
  identical to a doctor's. So checkout shipped for `SERVICE_ONLY`, and
  `_create_scan_order` **refuses a `FULL` scan with a 409 and never calls the
  gateway**. The CA's answer unblocks exactly one thing: deleting that refusal.

- **2026-08-19** — **Five PRs merged after three failed rounds, and the cause is
  worth remembering.** `main` did not move across three separate "I merged"
  reports. Two independent faults: (1) the first merge order given used
  **stacked** compare links, so PR #42 merged into `feat/scan-bookings` instead
  of `main` and its content never reached production; (2) the remaining PRs had
  **never been opened** — a `compare/...` link opens the *form*, it does not
  create anything. Once opened, the blocker was GitHub's **two-step merge**:
  "Merge pull request" only expands a commit-message box; the actual merge is
  the **"Confirm merge"** button inside it. **Always give `compare/main...branch`
  links, and check the badge is purple "Merged", not green "Open".**

- **2026-08-19** — **All ten WhatsApp templates approved and proven on a
  handset** (closes item 4b). §8–10 delivered against the live Railway service.
  `WHATSAPP_TEMPLATES.md` no longer says "seven".

- **2026-08-19** — **Two app fixes from the 5b device checks merged** (app PRs
  #13, #14): the map picker on the hospital register screen, and the walk-in
  doctor's stats row plus the contradictory "Queue View" plan row. **Merged, not
  built** — see item 5b step 3.

- **2026-08-16** — **The three new templates submitted to Meta, via the browser.**
  `queue_advance`, `booking_on_hold` and `hospital_cancellation` are **In review**
  (Utility) on WABA **`973395062366160`**. Two things were found only because the
  submission was done interactively rather than by API, and both would have
  failed silently otherwise:
  **(1) The WABA id was wrong.** `1239349842587448` is not reachable by this
  login; the real id was confirmed by finding the seven existing approved
  templates on it. The earlier `curl` therefore had *two* independent faults — a
  `$` prefix that expanded the token to empty, **and** a bad object id — so
  fixing only the visible one would still have failed.
  **(2) Meta enforces content rules at submission, not review.** `queue_advance`
  was rejected with *"Leading or trailing params not allowed"* because it ended
  `Booking reference {{4}}.` — **a trailing full stop does not count as text**.
  `hospital_cancellation` had the mirror problem, opening `{{1}}:`. Both
  reworded; **param order untouched, so no code change and nothing to redeploy**.
  Also caught the create wizard silently defaulting to **Marketing** (costlier,
  needs marketing opt-in) on one attempt — all three went in as Utility.
  The accepted bodies and both rules are now in `WHATSAPP_TEMPLATES.md` §8–10.

- **2026-08-16** — **Every patient event now notifies on BOTH channels**
  (`feat/pair-push-with-whatsapp`). The goal was "notify in the app *and* on
  WhatsApp"; the finding was that most of it already existed — `push.py` had 9
  senders and 5 of 7 events were already paired. Two genuine gaps, both
  patient-facing: **booking confirmed** sent WhatsApp to the patient while the
  only push went to the *hospital* (the single most important event, silent in
  the app), and the **appointment reminder** cron was WhatsApp-only. Then the
  three push-only events — **queue advance, on-hold, hospital cancellation** —
  got WhatsApp halves.
  **The hospital cancellation is deliberately not gated on the patient's
  `whatsapp_opt_in`**, mirroring `send_hospital_new_booking`: that flag governs
  messages *to the patient*, and a test pins it so it is not "fixed" wrongly.
  Migration `0009` is **choices-only** on `WhatsAppLog.event_type` (max_length
  unchanged, no column touched), so it is safe to run before the code that writes
  the new values.
  **§8–10 of `WHATSAPP_TEMPLATES.md` are written but NOT approved in Meta yet** —
  until they are, `send_template` warns and returns, so the code is inert rather
  than broken and the push half still fires. **Nothing here reaches a patient
  until an EAS build** either (item 5): push needs the app, and the store still
  runs 1.1.3 (36).
  **CLAUDE.md trap 1 was updated, and this is the part worth keeping:** the
  **call** and **QR-scan** endpoints now fire `_whatsapp_async`, which they never
  did before, and the sender writes a `WhatsAppLog` row — so that thread does a
  **DB write with or without a token**. No test currently exercises those two
  paths, which is the only reason nothing broke; the next person to write one
  would have hit the 1-in-4 lock flake with no idea why.
  218 tests, 5 consecutive green runs, zero `graph.facebook.com` lines.

- **2026-08-16** — **All seven WhatsApp templates verified delivering.** Beyond
  the token (below), every template was sent against live Railway and **each
  arrived on a handset** — confirming approval state and the per-template param
  counts (4–7) match `notifications/whatsapp.py`. This corrected two stale
  claims: `WHATSAPP_TEMPLATES.md` marked four as "← submit this", and the
  2026-07-27 entry said "all 4 templates", written before cancel/no-show/payout
  existed. **No template was needed for registration** — one only fires if a
  `send_*` function names it, and registration/OTP runs on 2Factor **SMS**, not
  WhatsApp. (Three *were* added later the same day, for the three push-only
  events — see the pairing entry above and `WHATSAPP_TEMPLATES.md` §8–10, which
  are pending approval.)

- **2026-08-16** — **The permanent WhatsApp token is confirmed live on Railway**
  (item 4). `send_test_whatsapp --template booking_confirmation`, run in the
  Railway container, returned a real Meta `wamid` **and the message arrived on
  the handset**. Both halves were needed: `send_template` never raises, so a
  `message_id` is not proof on its own. The permanent System-User token from
  2026-08-10 is in place and `booking_confirmation` renders with 6 params.
  Two traps recorded in the item: `/app` **is** the backend root in the
  container (no `backend/` prefix), and a local run reads the local `.env`
  token, proving nothing about Railway.

- **2026-08-16** — **Railway deploy unstuck — the 4-day backlog is live.**
  The unpaid Railway bill (item 0, four sessions on the top line) was paid.
  Paying alone did not redeploy; merging PR #25 (session-3 wrap, docs-only) was
  the push-to-main that triggered Railway's GitHub-integration deploy. Confirmed
  by re-probing: `/api/app-version/` **200**, `/health/` reports
  `cache.backend=redis, ok=true`, `/api/hospitals/` has `landline`,
  `/api/doctors/` returns **0** `[TEST]` doctors and **no Heyi**. That single
  deploy landed the `[TEST]` server-side filter (closing item 2b), walk-in/
  landline, the popularity endpoint, `/api/app-version/` and the OTP ceiling —
  and migrations applied cleanly (the `landline` column serves). **The lesson:**
  a restored billing account un-suspends the service but does not re-run the last
  deploy — Railway deploys on a push to main, so land any pending PR to trigger
  it, then re-probe.

- **2026-08-14 (session 3)** — **Push notifications proven on a real device.**
  A preview build (1.2.0, code 36, commit `79f22ee`) was built, installed, and a
  test push arrived. This had been listed as "unproven end to end" since
  2026-08-11 and is the first time any of this app has been verified outside a
  test runner. It confirms the `.easignore` mirror delivered
  `google-services.json` to the builder, the EAS FCM credentials match, and the
  notification channel and build-time icon are right.
- **2026-08-14 (session 3)** — **Crash reporting switched on** (app PR #9).
  `services/sentry.ts`, the `ErrorBoundary` hook and the `wrapWithSentry` root
  had been written since 2026-08-08 but **inert** — `initSentry()` returns early
  on an empty DSN, so every crash in every build so far went unreported. One
  line: the DSN into `app.json` beside `apiBaseUrl`, because it is a publishable
  ingest key rather than a secret. Verified with `expo config --type public`
  that the value survives the `app.config.js` merge — a value in `app.json` is
  worthless if the dynamic config overwrites it.
  **Firebase Crashlytics was considered and rejected**, and the reasoning is
  worth keeping: the app has **no Firebase SDK at all** (push runs through
  Expo's service using `google-services.json` purely for credentials), so
  Crashlytics would have been a first native-module integration plus a config
  plugin, a rebuild, and deleting 69 lines of working code — to land in the same
  place. Sentry won only because it was already built.
- **2026-08-14 (session 3)** — **Full release-gate audit of the app, and the
  check nobody had run.** App 1.2.0 was written against `main`, but production
  runs `2c4ec25` — four days stale. Diffed the actual contract rather than
  assuming: **exactly one route added since the deployed commit**
  (`/api/app-version/`, whose gate `catch { return }`s a 404), and
  `payments/views.py`, `fees.py` and `razorpay_utils.py` are **byte-identical**
  between deployed and `main`. The app's checkout fix sends `date`/`slot`
  top-level, which the deployed backend has expected since the 2026-08-09
  capacity work — the app was the wrong side and now is not. New serializer
  fields the app reads (`landline`, `announcement_active`) are all optional with
  fallbacks; `announcement_active !== false` deliberately shows announcements
  when the field is absent. **So the app is compatible with the backend actually
  running.** Also green: `tsc`, `eslint` (0 errors), 133 tests, `expo-doctor`
  17/18 (the miss is `@types/jest`, dev-only), keystore untracked, no secrets
  committed, permissions limited to location.
- **2026-08-14 (session 3)** — **Branch cleanup: 34 remote and 37 local branches
  deleted**, all fully merged. Deliberately kept: `develop` (it deploys to
  staging and showed up in the merged list), `perf/dashboard-visible-polling`
  and app `feat/popular-doctors-first` (both live work), and — the one that
  mattered — **`harden-password-validators`, which this file had called "long
  dead" but actually holds an unmerged commit enabling Django's
  common/numeric/similarity password validators**, i.e. the open "raise the
  6-char password floor" item. `website-cleanup-eslint-deadDep` likewise still
  carries an un-landed eslint re-enable. Checking beat trusting the label.
- **2026-08-14 (session 2)** — **Nine PRs merged, and the three-day merge
  backlog is gone.** Web/backend #20, #21, #22, #23; app #6, #7, #8 (plus #19
  earlier). App `main` went 1.1.3 → **1.2.0** with the checkout fix, picker,
  map-timeout fix and ₹15→₹20 correction in one tree, closing the structural
  half of item 5. The web/backend queue is empty; one low-risk branch remains
  per repo.
- **2026-08-14 (session 2)** — **The `[TEST]` doctor exposure claim corrected**
  (PR #23). This file had said for three sessions that "a patient can still be
  charged ₹388.37 for an appointment that does not exist". It collapsed two
  different claims — *the server fix isn't deployed* (true) and *patients are
  exposed* (not true). **Both clients filter `[TEST]` hospitals themselves**,
  and the app's filter is inside shipped build 36, not just on `main`.
  Verified rather than reasoned: the live site renders **14 doctors with Heyi
  absent while the API returns 15**, and `git merge-base --is-ancestor` places
  the app filter inside `eddf5dd`. The real exposure is API-direct plus a deep
  link — worth closing, not an emergency. **The rule this earned:** when a risk
  line is about money, check the surface a patient actually touches. The client
  may already be defending, and a server-side gap is not automatically a
  patient-facing one.
- **2026-08-14 (session 2)** — **The app's doctor detail screen now hides
  test-hospital doctors** (app PR #8). Found while correcting the above: the
  list had filtered `[TEST]` since build 36 but `doctor/[id].tsx` never did, so
  a deep link rendered the full bookable screen for the one row in the system
  with `payment_collection_mode='FULL'`. Uses the helper the sibling list
  already imports and the same `safeBack(router, '/(patient)/doctors')` the
  missing-doctor path uses, so a cold deep link with no back stack lands on the
  list instead of no-oping. 12 lines, `tsc` clean, 133 tests.
  **Untested wiring, stated plainly:** `isTestHospital` is unit-tested, the
  guard is not — the app has no screen-test harness at all, which is the
  standing item in Next rather than something this change introduced.
- **2026-08-14** — **The OTP per-IP daily ceiling raised 200 → 2000**, closing
  item 2c, merged as **PR #22** along with the rest of `feat/app-version-gate`.
  200/day was the same CGNAT mistake the *burst* on that branch had just been
  fixed for, in a slower form: one Indian public IPv4 fronts hundreds to low
  thousands of subscribers and a signup costs 1–2 sends, so 200 served only
  ~100–200 real people before a whole carrier started getting 429s.
  **The sharp edge nobody had noticed:** `RateCounter.bump` rolls its window
  from the **first** event, so tripping the cap at 08:00 locks that carrier out
  until 08:00 *tomorrow*, not until midnight. A single bad morning costs a full
  day of signups.
  The number is argued from cost, not taste — priced at ~₹0.25/SMS through
  2Factor, one abusive IP is worth ~₹50/day at 200, ~₹500/day at 2000, and
  ~₹7,200/day if only the 20/min burst bounded it. 2000 keeps a runaway IP an
  order of magnitude below the burst-only cost while leaving ~10× headroom over
  any plausible legitimate CGNAT population. The failure modes are not
  symmetric: an abusive IP costs a few hundred rupees and shows up in the
  2Factor balance, whereas a false 429 mid-promotion is silent, self-confirming
  and reads as "nobody wants to sign up".
  **The per-number cap (10/day) stays the actual SMS spend control**, and a new
  test pins the two apart — with the IP ceiling at 2000, one number still stops
  at the eleventh send. Without it, a future bump could quietly promote the IP
  ceiling into that role and let one number be texted 2000 times a day.
  Also corrected the 429 message, which said "try again tomorrow" — untrue under
  a rolling window. **196 tests, 6 consecutive green runs, zero
  `graph.facebook.com` lines, no migration.**
  The burst was deliberately left at 20/min: it was already reasoned about
  correctly for CGNAT, and widening both at once would make a bad outcome hard
  to attribute.
- **2026-08-14** — **PR #22 merged, emptying the web/backend queue.** It carried
  `/api/app-version/`, the `/health/` cache probe and the OTP work. One conflict
  in `settings.py`, the predicted one: item 2b's `ANON_RATE` had reached `main`
  via PR #14 while this branch was open, and both sides add a constant beside
  `DEFAULT_THROTTLE_RATES`. Resolved by keeping **both** verbatim — they are
  separate scopes (`anon` 300/min for public reads, `otp` 20/min for sends), git
  had already merged the dict itself correctly, and `RequestOTPView` sets
  `throttle_classes = [OTPRateThrottle]`, which *replaces* the defaults rather
  than adding to them, so the raised anon rate never reaches the OTP path.
  Only the comment blocks collided, so neither author's reasoning was rewritten.
- **2026-08-13 (session 3)** — **Most-viewed doctors rank first.** Patients had
  no signal about which doctor other patients actually pick, and the website
  did not sort its list *at all* — it rendered in database id order, so whoever
  registered first sat at the top forever. The app already ranked (available
  +100, city +50, experience, slots×2); the website now uses the same weights,
  with a popularity term added to both. `Doctor.view_count` plus
  `POST /api/doctors/<id>/view/`, fired once per session from the doctor page.
  **Popularity is capped and log-scaled on purpose** — `12·log10(1+views)`, max
  +30. Ordering by raw clicks makes the top spot self-reinforcing (first place
  earns clicks *because* it is first) and nobody new can climb; the log makes
  the 10th view worth as much as the next ninety, and the cap sits below the
  availability weight so an off-duty doctor never leads. Verified: a 120-view
  doctor marked unavailable drops to **last**.
  Counting is a separate POST rather than folded into `retrieve()`, because the
  hospital dashboard and admin poll that endpoint and would rank whichever
  doctor *staff* open most. One atomic `UPDATE … F()` — read-modify-write loses
  counts when two patients open a page at once (`assertNumQueries(1)`).
  Bookings would be the stronger signal, but there have been **four in the
  product's lifetime** — too sparse to rank anything. Revisit at volume.
  Only a counter is stored, never who viewed. 10 new tests.
  **Pushed, no PR opened — see item 1.**
- **2026-08-13 (session 3)** — **Bootstrap Icons site-wide + a shared polish
  layer** (PR #18, merged). 175 emoji in JSX became icons, 74 were stripped from
  label strings that cannot hold an `<i>`, and 25 `{ icon: '…' }` data fields
  became icon classes. `theme.css` collapses five shadow strengths, radii from
  4px to 18px and three greys-for-muted into one radius, two shadows, one blue,
  one ink — surface treatment only, no spacing or layout changes, because those
  are what break pages. Icon CSS moved from per-page dynamic imports to one
  eager import now that every surface uses it: patient CSS 33.74 → 48.35 kB,
  the deliberate trade.
  **Two things this cost, worth not repeating.** The first attempt was a regex
  sweep, which cannot tell JSX text from a string literal — it injected markup
  into a WhatsApp share message and ate the space in `target="_blank" rel=`.
  Reverted wholesale and redone as a babel codemod walking `JSXText` nodes only.
  And the codemod only walked `.js`, so three UI strings kept their emoji in
  **all four locale JSON files** — caught only by looking at the rendered page.
  A bulk edit that looks mechanical usually is not.
- **2026-08-13 (session 2)** — **The hospital dashboard and profile made
  usable on a phone.** Reception staff run these one-handed at a desk, so the
  phone layout is the real one. Measured at 375px before touching anything
  rather than eyeballing it: **90 tap targets under the 44px finger minimum on
  the dashboard** (71 of them 31px) and **26 on the profile**, and both long
  forms put Save at the very bottom — 2,262px down on the dashboard, 2,258px on
  the profile. Both are now 0 undersized, with the save bar sticky at the
  viewport bottom. The slot picker was the worst single offender: 48 chips at
  79×31, now a 3-column grid at 44px. Tabs became a 2×2 grid and the day filter
  a 3-column row so neither wraps raggedly once the pills are finger-sized. The
  header now shows the hospital name on mobile — it was hidden below 576px, but
  on a shared phone which *account* you are in matters more than the wordmark.
  Detail rows stack label-above-value, because a pasted Maps URL is one long
  unbreakable token that was crushing the value column to a sliver.
  **Desktop and tablet are untouched** — verified at 1280 and 768.
  Two things worth remembering. Bootstrap's `.d-flex` carries `!important`, so
  a `display:grid` override loses silently; the slot picker got its own class
  rather than an `!important` fight. And the icon swap (emoji → Bootstrap
  Icons, matching the Ionicons the app already uses) **nearly repeated the
  Leaflet mistake**: a static stylesheet import put **13.82 kB gzip** of
  icon definitions into the bundle every patient downloads, for a staff-only
  screen. A dynamic import gives it its own chunk — main CSS back to its 33.74 kB
  baseline. `bootstrap-icons` was already a dependency; nothing new installed.
- **2026-08-13 (session 2)** — **Dashboard icons brought in line with the
  profile page.** All 40-odd emoji in `Hdashboard.js` replaced with Bootstrap
  Icons, so the two hospital screens finally match each other and the app. The
  icon stylesheet is imported dynamically here too and webpack shares the one
  chunk between both pages — main CSS stayed at its 33.74 kB baseline, main JS
  +434 B. Tab labels shortened to Queue / Doctors / Payments / Scanner, which
  an icon plus a short word fits the 2×2 mobile grid far better than the old
  full phrases did.
- **2026-08-13 (session 2)** — **Two landline gaps closed that the original
  feature missed.** The web doctor card rendered `doc.mobile` alone, so a
  landline-only doctor showed a bare phone icon and no number at all — the app
  card already had the fallback, the web one did not. And the app's hospital
  profile never showed the announcement back in its read view, so a hospital
  could save a holiday notice and see nothing, then have it silently stop
  reaching patients when the expiry passed. Both are the same shape of bug:
  building a feature across two repos and finishing it in only one.
- **2026-08-13** — **Walk-in doctors, landline contacts, expiring notices.**
  A one-doctor clinic signed that day could not use TokenWalla at all: the
  doctor runs the whole hospital and cannot commit to fixed slot times, and the
  clinic has a landline rather than a mobile. Both were **hard blocks in the
  upload form**, not preferences. Three changes, merged as PR #13 (web/backend,
  live) with the app half still pending.
  **Zero slots is now a valid doctor.** The "select at least one time slot" rule
  is gone from both dashboards. Both patient screens already handled an empty
  slot list, so they now show the hospital's hours, the doctor's days and a call
  button where the grid would be — and **no booking CTA at all**, because the
  payment path needs a slot and charging without one would take money for
  nothing. Days stay required: which days the doctor sits is still real
  information.
  **Landline is a new column on Hospital and Doctor, deliberately not a
  loosening of `mobile`.** `mobile` is the hospital's login identity, the OTP
  destination and the only number `send_doctor_payout_paid` ever texts — a
  landline in that field would break login and send WhatsApp into the void. A
  doctor now needs a mobile **or** a landline, each validated by its own
  pattern in `tokenwalla/utils.py`.
  **Announcements take an optional expiry date.** `announcement_active` is
  computed server-side, so the website and the app cannot disagree about when a
  holiday notice stops showing, and an app build that predates the flag behaves
  exactly as before. This is the "communicate holidays and offers" the hospital
  actually asked for — it did not need a new holiday calendar.
  All API changes additive; installed 1.1.3 apps are unaffected. Both migrations
  add nullable/blank columns only. 14 new tests (113 on `main`, 181 on the
  merged docs branch). Verified end to end against a local server: a doctor with
  no mobile, a landline and zero slots was created through the real dashboard,
  and the patient page rendered the walk-in view.
- **2026-08-11 (session 3)** — **Play Store release gate run, and it failed.**
  Asked whether the app was ready to push today; it was not, for three reasons
  now recorded in item 5. The one that mattered most was structural: no branch
  contained a shippable app, and `main` was still versioned 1.1.3 while the
  1.2.0 bump sat on the unmerged release branch — so a build from `main` would
  have shipped the picker *and* the broken checkout, under a version number the
  Play Store would have rejected as not new.
- **2026-08-11 (session 3)** — **`.easignore` so Android push survives the
  build** (app PR #2, merged). `google-services.json` is gitignored, so EAS
  never received it and push would have been silently dead in the shipped APK.
  The subtlety worth keeping: `.easignore` **replaces** `.gitignore` for EAS, it
  does not extend it — so it must be a complete mirror. Verified by diffing both
  rule sets across the working tree: exactly one path changes state
  (`google-services.json`), nothing becomes newly excluded, and the keystore,
  service-account keys and `.env.local` all stay out.
- **2026-08-11 (session 3)** — **The map picker no longer spins forever**
  (`fix/map-load-timeout`, unmerged). Leaflet loads from a CDN inside the
  WebView; a hard failure was already caught, but a *slow or hanging* CDN posted
  nothing and left the spinner up indefinitely. `onError` cannot help — with
  `source={{html}}` the page always loads, so a failed subresource is invisible
  — so readiness is now proved by the map's own first message against a 12s
  deadline, with a Try again that remounts the WebView. Search still works when
  the map is down, so a hospital can still set its city.
- **2026-08-11 (session 3)** — **Rescued the two production bug fixes from a
  merged branch.** They were complete but uncommitted on
  `docs/wrap-2026-08-11`, which had already been merged, and the stale
  `.git/index.lock` had blocked the commit twice. Lock cleared, work verified
  (167 tests, migrations clean) and pushed as `fix/hide-test-hospitals`.

- **2026-08-11 (session 2)** — **Hospital location picker, all three surfaces.**
  Hospitals could save a city and a free-text landmark but never an accurate
  pin. Now a modal on the web profile editor, the web signup page and the app
  hospital profile: drag the map under a fixed centre pin, "use my location",
  search to jump, address reverse-geocoded live under the pin.
  **Stayed on the free key-less rail `LocationSearch` already used** —
  OpenStreetMap tiles + Photon — rather than a Google Maps key and a billing
  account. On the app that mattered twice over: `react-native-maps` is a native
  module, so it would have forced an EAS rebuild *and* an Android Maps API key;
  Leaflet inside the WebView already shipped for Razorpay checkout, plus
  `expo-location` (already installed, permission strings already in `app.json`),
  meant **zero new dependencies, native or JS**.
  Two things worth remembering: Leaflet latches container size at build time and
  renders half a grey panel inside a modal — a `ResizeObserver` fixes it and also
  covers rotation; and the static import put 47 kB gzip of Leaflet in the bundle
  *every patient* downloads for a hospital-only screen, so it is `lazy()` behind
  the button (main back to baseline, Leaflet an on-demand chunk).
- **2026-08-11 (session 2)** — **Refused a pin set too far out.** Found while
  testing signup: with no saved location the map opens at state zoom and Confirm
  was enabled there. One click would have pinned the middle of Telangana and
  routed every patient tens of km wrong — worse than no pin, because it looks
  deliberate. Confirm is now disabled below zoom 14 on web and app, with the
  reason shown. Existing pins open at zoom 16 and are unaffected.
- **2026-08-11 (session 2)** — **132 orphaned `react-native-*` entries pruned
  from the web `package-lock.json`**, left behind when `react-native-razorpay`
  was removed. Nothing in `package.json` referenced them; the prune was a side
  effect of installing `leaflet` and the production build passes. It makes that
  PR's diff look far bigger than it is.

- **2026-08-11** — **Back navigation fixed properly, after one wrong diagnosis.**
  The real cause was never the buttons: `doctor/[id]`, `payment`, `my-qr`,
  `edit-profile` and `booking-token` are all `Tabs.Screen`s with `href: null`,
  and React Navigation 7's tab router defaults to `backBehavior='firstRoute'` —
  "return to the first defined route", which is Home. The first fix (`d9b0420`,
  `safeBack` on 8 buttons) only helped when `canGoBack()` was false, and under
  `firstRoute` it is true, so the fallback never ran. `411c311` sets
  `backBehavior="history"` on the patient Tabs and fixes every hidden screen at
  once. `843e76a` separately wired Android hardware back on 21 screens
  (`hooks/useAndroidBack.ts`), with `payment` swallowing back while money is in
  flight and `booking-token` going *forward* to my-bookings rather than back
  into the funnel.
- **2026-08-11** — **App update gate, both halves.** `GET /api/app-version/`
  (public, env-driven, blank = no prompt) plus a launch-time check that nags
  below `latest_version` and blocks below `min_version`. Caught in review: the
  route had to join `PUBLIC_ROUTES`, or a stale token would 401 it and drag the
  launch path into the refresh-retry flow — logging a patient out over a version
  check. **Only reaches builds that contain it**: everyone on ≤1.1.3 will never
  call it, so this protects from 1.2.0 onward.
- **2026-08-11** — **OTP throttle: looser burst, tighter day.** The per-IP send
  bucket was 5/min, which 429s real signups behind carrier-grade NAT — the same
  lesson `OTPVerifyRateThrottle` already recorded, never applied to sends.
  Burst 5→20/min, plus a per-IP daily ceiling that did not exist (200/day).
  5/min allowed ~7,200 sends a day from one address; this is ~36× tighter on
  sustained abuse while friendlier to real bursts. Catches what the per-number
  cap cannot see: one host walking a thousand numbers.
- **2026-08-11** — **`/health/` now probes the cache**, so the Redis cutover can
  be confirmed rather than inferred from Postgres metrics. Stays 200 and
  `status: ok` when the cache is down, deliberately — Railway restarts on a
  failed healthcheck and restarting does not fix an unreachable Redis.
- **2026-08-11** — **Hospital dashboard stops polling on a hidden tab**
  (`aa707e2`, web). One line wiring the existing `useVisiblePolling`, which the
  patient pages already used; the dashboard was the caller left out. Plus the
  hook's first tests — it is now the polling control on three surfaces.
- **2026-08-11** — **₹15 → ₹20 corrected in all four languages.** Verified
  against `payments/fees.py` (`PLATFORM_FEE = 20.00`); the app had been quoting
  a price the backend stopped charging. Note the card shows the platform fee
  alone — a service-only booking settles at ₹25.37.
- **2026-08-11** — Search typeahead (`constants/searchKeywords.ts`, tested),
  specialty chip icons, hospital-only dashboard row on Profile, refreshed icons,
  the Android notification small icon finally wired into the plugin, push-test
  script, expo 54.0.36, app bumped to **1.2.0**.
- **2026-08-10** — **PR #10 shipped.** `b719378` on `main`, 23 commits,
  +3,985/−99. Vercel production READY; Railway confirmed live via
  `/api/payment/daily-summary/` returning 200 and the Today's check card
  rendering on `/Adashboard`. All three migrations applied.
- **2026-08-10** — **The CI flake, diagnosed and fixed** (`dcd4c16`).
  `database table is locked` was a leaking notification thread — but
  `_dispatch_booking_notifications` was only the **first of three** sources.
  `_notify_doctor_payout_async` (mark-paid) and `_notify_doctor_unavailable`
  (availability toggle) were never patched, and were making real outbound
  WhatsApp calls during the suite. Reproduced ~1 run in 4; 57 consecutive green
  runs after. The generalisation is now in `CLAUDE.md`: every `threading.Thread`
  in a view is a test-isolation hazard, and a verbose run with zero
  `graph.facebook.com` lines is the check that proves it.
- **2026-08-10** — **Mobile app checkout fixed** (`5b11bd7`, app repo). Three
  fixes: `create-order/` now sends `date`/`slot` top-level so a full slot is
  refused *before* charging; the error handler reads the server's message rather
  than axios's `"Request failed with status code 409"`; `/verify/` no longer
  retries a 4xx. `tsc` clean, jest 100/100. **Not shipped — needs an EAS build.**
- **2026-08-10** — **Two roadmap items deleted as non-issues.** The app is fully
  on Razorpay (WORKLOG line 7 was stale) and never calls `/api/bookings/upgrade/`.
- **2026-08-09** — **Slot capacity enforced on the money paths.**
  `bookings/capacity.py` is now the single definition; `CreateOrderView` rejects
  before payment, `_handle_new_booking` re-checks under a doctor-row lock and
  auto-refunds in full if the money was already captured. `BOOKING_CUTOFF_HOURS`
  is server-side too. Also fixed a money leak: an unknown slot used to reject
  after capture and keep the payment. 19 tests.
- **2026-08-09** — **Hospital queue bounded** to a −7/+30 day window. It had no
  date filter and no pagination while being polled every 10s. Not today-only as
  the audit suggested — that would have emptied the dashboard's Tomorrow and All
  tabs. 9 tests.
- **2026-08-09** — **Throughput:** gunicorn `--workers 3 --threads 4
  --timeout 60` in both `Procfile` and `railway.json` (was one sync worker
  blocking on Razorpay), and a real Redis cache backend behind `USE_REDIS_CACHE`.
- **2026-08-09** — **Cron setup documented** for `run_daily_payouts`; the
  service was never created, which is why no doctor ever reaches the payouts page.
- **2026-08-09** — **Daily ops check** on `/Adashboard`. `payments/daily_ops.py`
  + `GET /api/payment/daily-summary/` (admin-only, read-only) + `src/ADMIN/DailyOps.js`.
  Today's bookings, gross collected, our actual revenue (service fee — doctor
  fees and GST shown separately so gross is never misread as earnings), total
  owed to doctors, and five alerts: cron stopped, doctors waiting >3 days,
  owed-but-no-payout-details, queue left open, negative ledger balance.
  18 new backend tests + 6 frontend. Payouts stay manual — this supports the
  human in the loop, it doesn't replace him.
- **2026-08-09** — Claude Code setup: `.claude/settings.json`, production guard
  hook, `/start` `/ship` `/wrap` `/daily`, this ROADMAP. RazorpayX cancelled.
- **2026-08-08** — `CAPACITY.md`: full audit of booking capacity and infra
  ceiling, traced to code rather than estimated. Source for items 1–3 above.
- **2026-08-07** — cancellation / hold / no-show / payout notifications
- **2026-08-07** — bulk-transfer CSV export on the admin payouts page
- **2026-08-06** — WhatsApp the doctor when a payout is marked paid
- **2026-08-05** — reverted Cashfree → Razorpay; manual doctor payout flow
- **2026-08-05** — service-fee-only default; checkout repriced server-side
- **2026-07-27** — the first 4 Meta WhatsApp templates approved and delivering.
  (**There are seven now** — cancel/no-show/payout were added 2026-08-06/07 and
  all seven were verified delivering on 2026-08-16. This line used to read "all
  4", which quietly became wrong the moment the later three shipped.)
- **2026-07-26** — security review: 15 findings + 2 hardening items closed

---

### 82. Offer prices: booking ₹26 (shown ₹35), pass ₹40 (shown ₹55) 🟢 — LIVE: merged 2026-11-20 (#309 → `c3613b4`); app half #129 in vc64 (1.13.0, built, pending upload)
Asked by Vishnu 2026-11-20. **What the patient pays goes UP a little:** the service fee ₹25.37 → **₹26.00** and the pass ₹35 → **₹40**.
The struck-out ₹35 / ₹55 are **display only** (`SERVICE_FEE_WAS`, `PASS_PRICE_WAS`, never in money math) and read "Offer price", not "% off" —
those two amounts were never charged, so we don't claim a saving.
- ₹26 = platform fee ₹20.53 + gateway ₹1.50 + 18% GST (3.97). Shop discount ₹4.24 → ₹4.23 so a shop still pays exactly ₹5.00 less (₹21.00);
  the shop's "saved" figure is now worked out from the stored row (`shops/views._shop_saving`), so older rows still say ₹5.00.
- Pass ₹40: GST-inclusive split is 32.40 + 1.50 + 6.10. Migration `0022` only changes the model default (no SQL). Existing passes keep the price they paid.
- API: `/api/payment/pass/` gains `original_price` (additive; installed apps ignore it). App reads `price` from the API, so it follows by itself.
  **App still to do (its own repo, own release):** show the struck-out `original_price`; its comment and tests still say ₹35.
- Web: struck-out price on checkout, the pass row, and the home page; the home "Booking Fee" note now says gateway and GST are included.
- **Open:** no Railway flag for the offer (Vishnu chose one for the earlier ₹35→₹26 idea, then changed the request). Reverting is a PR.
- **Seen 2026-11-20** locally (phone 375px and a narrow desktop pane): home fee cards, checkout offer row, pass row. No horizontal scroll. Not seen on a wide desktop or in the app.

### 83. Money-path walk as a patient, 2026-11-20 🟢 — LIVE (web #314 → `a6286ee`, `/health/` checked)

Walked locally with Razorpay **test** keys (WhatsApp/SMS blanked for the run): a ₹26 booking with a promo code (₹21.00 = 16.30 + 1.50 + 3.20, influencer bound), a FULL ₹500 doctor plus the pass (₹540), the pass's paid second visit (₹500, service fee ₹0), and two cancels (50% → ₹8.15; pass purchase 60% → ₹309.72 with the unused half of the pass). Every Booking, Payment, PaymentClaim, Refund and AppointmentPass row matched the fee rules.

**Bug fixed:** My Bookings' cancel toast always said "Refund will be processed in 5–7 days" (and "the payment is refunded" for a pass), even when nothing or only part was refunded. It now says the server's amount, or "No refund was due", plus the pass line, as the push already did. Web only; no API change.

**Not walked:** priority, shop, scan and paid-reschedule checkouts in a browser (tests cover them), the webhook against real Razorpay, admin Mark paid. **Question for Vishnu, ANSWERED 2026-11-20: yes, wait until near the slot** (suggested: last ~30 minutes; before that a plain "Your slot is at <time>"). **Web LIVE** (#320 → `bde7bb5`; built 2026-11-20 on `feat/clinic-text-near-slot`; `src/services/nearSlot.js`, 30-minute window, My Bookings and the token page; an unreadable slot keeps the old text; backend 1452, web 667; red-checked: the two "hours before" tests fail on the old source). **Not seen in a browser.** **App half merged 2026-11-21** (app #134 → `0d17fec`, `nearSlot()` in `utils/booking.ts`, the web's tests copied; display only, no API change): in no build yet, ships in the first December build.

### 84. Share my queue: a WhatsApp link family can watch without logging in 🟡 — LIVE (#341 → `b1172aa`), unparked by Vishnu

**Built 2026-11-24 as specced below** ("build it all now"; Vishnu picked "number only once the desk is live"). My Bookings rows carry
`live_key` (signed booking + date + slot; the payer's own active visit only, never shop, book-for-someone-else, shared-viewer or hospital
rows). `GET /api/bookings/live/<key>/` is public, own throttle `queue_live` 60/min, `no-store`, hand-built fields only. `/q/<key>` page
(noindex: `<SEO noIndex>` and `X-Robots-Tag` in `vercel.json`), polls 15 s. Share on WhatsApp + Copy link on My Bookings and the token
page, en/hi/te/kn. **App:** Share button in the next build.


> **Parked by Vishnu, 2026-11-20:** no hospital desk runs its whole queue through TokenWalla yet ("No, paper tokens"), so the live
> position would be wrong. Unpark when one pilot desk does; the spec below is ready for that session.
>
> **Then, same day:** Vishnu first kept the front-desk *Add walk-in* button off, then asked for it behind a Railway variable. It is
> back as `WALK_IN_ENABLED` (#315, item 50), switched **ON** by Vishnu 2026-11-20 and seen on a live hospital dashboard. So a desk
> can now put paper walk-ins into TokenWalla. Pilot: Sri Sarwodhaya (one doctor, one completed visit), Jathin as backup. Unpark
> this item once that desk runs a whole day on TokenWalla tokens.

**The loop.** A patient books → taps **Share my queue** → WhatsApps a link to family → a relative opens a live page on
tokenwalla.com ("3 people ahead · Dr. Rao is running 20 min late") → the page offers TokenWalla for next time → some book → they share.
Mapped by three code readers, then attacked by three reviewers (privacy, correctness, demand); every fix below survived review.

**Why ASK, not BUILD (two real blockers, both from the demand review, checked in code):**
1. **The position would be wrong in Hindupur today.** It counts only CONFIRMED TokenWalla rows for that provider and day
   (`bookings/serializers.py:185-193`); paper-token walk-ins are invisible and it moves only when the desk presses Call/Complete/Scan.
   At a desk that doesn't run its whole queue through TokenWalla, family would see "You're next" behind 30 people.
2. **Nothing to multiply yet.** Bookings are near zero and mostly our own phones; item 58(d) (one poster on one real wall) is still
   untried. A sharing loop multiplies bookings; the front desk creates them.
→ Build when **one pilot desk runs its whole day through TokenWalla** (or ~10 real third-party bookings/week). Until then, the cheap
   test is to ask the next 5 real bookers "would you send your family a live queue link?".

**/idea check (for when it is built)**
1. Demand — maybe; see above.
2. Web + app — web button + public page; backend one NEW public path and one NEW nullable field, additive only; `/api/payment/*`
   untouched. App button waits for December (November already has 3 uploaded releases, vc62 built). Links always open the browser
   (no app links exist), which suits relatives without the app.
3. Money/safety — no money, no migration. Exposes one visit's doctor, hospital, date, slot and position to the link holder; the rules
   below keep it to exactly that.
4. Smallest slice (one session, web + backend):
   - **Key:** `signing.dumps({'b': pk, 'd': str(date), 's': slot}, salt='booking-live')` (the `hospitals/desk_staff.py:38` pattern),
     no `max_age`. The pk and issue time are *readable* in the key and that is accepted — its job is unforgeability. NEVER
     `Booking.token` (the reception QR credential, ~24 random bits). Signing date+slot means **any reschedule kills old links**, which
     is also the patient's "stop sharing" without a migration.
   - **Issue:** My Bookings rows gain `live_key`, gated like `offline_doctor_fee` (`serializers.py:130-132`): only with
     `context['my_bookings']`, only when `obj.user_id == request.user.id`, status CONFIRMED/IN_PROGRESS/ON_HOLD, `queue_access`
     true, not a shop booking, and **not a book-for-someone-else row** (`booked_for_name`/`booked_for_mobile` set — the payer must not
     broadcast another adult's visit). Never on the hospital queue or staff responses. Installed apps ignore the field.
   - **Read:** `GET /api/bookings/live/<key>/`, `AllowAny`, `authentication_classes = []`, own `AnonRateThrottle` scope `queue_live`
     (60/minute, added to `DEFAULT_THROTTLE_RATES`). Bad signature, or date/slot no longer matching the row → `done`. Hand-built dict,
     never a serializer: `provider_name`, `provider_kind`, `hospital_name`, `date`, `slot`, `state`, `queue_position`, `delay_minutes`,
     `delay_reason`, `doctor_id`, `scan_id`. No patient name, mobile, token, amount, or anyone else's data.
     States: `waiting` (CONFIRMED, today), `with_doctor` (IN_PROGRESS), `on_hold` (ON_HOLD: "the desk has paused this token"),
     `upcoming` (future date: "Starts on 24 Nov, 10:30 AM", no position, no delay), `done` (COMPLETED/CANCELLED/NO_SHOW, **or any
     date before today whatever the status** — stale CONFIRMED/ON_HOLD rows exist). Position (lift `get_queue_position`'s slow path so
     both use one function) **only when the desk is live today** — at least one IN_PROGRESS or COMPLETED booking for that provider
     today; otherwise "Booked for 10:30 AM" with no number. Delay only for a doctor, today, `waiting`, reusing
     `DoctorSerializer.get_delay_reason`. `Cache-Control: no-store`.
   - **Page:** `/q/:key?lang=<sender's language>` (calls `i18n.changeLanguage`), public, in `STANDALONE_PATHS`, `<SEO noIndex />`,
     `X-Robots-Tag: noindex` for `/q/(.*)` in `vercel.json` (robots.txt alone doesn't stop a bare URL being indexed). Plain axios, no
     auth interceptor. `useVisiblePolling` 15 s; only a 404 says "link not valid" — a 429 or network error keeps the last answer.
     Footer: things a not-sick relative can keep — **See doctors in <city>** (item 74 pages) and **Get the app** — plus the doctor or
     scan-centre page.
   - **Buttons:** **Share on WhatsApp** + **Copy link** on the web My Bookings card and the post-payment token page, copying
     `Poster.js:58-73`. Text through `t()` with `providerLabel` (no "Dr. Dr. Rao", no "Dr. MRI Centre"), two strings by date: today
     "I'm at {hospital} with {provider}. Follow my place in the queue: {link}"; later "I have a token with {provider} on {date},
     {slot}: {link}". en/hi/te/kn (`src/i18n/keys.test.js`).
   - **Red-checked tests:** only the listed fields come back (patient name/mobile/token absent); a tampered key → `done`;
     reschedule → old key `done`; held → `on_hold`; past-dated CONFIRMED → `done`; future → `upcoming` with no delay; no position when
     the desk has nothing IN_PROGRESS/COMPLETED today; `live_key` null on `?shared=1` viewer rows, book-for-someone-else rows, shop rows
     and the hospital queue; `loads(live_key)` round-trips (keys differ per fetch — never compare strings); throttle scope set
     (`cache.clear()` in setup). Dates from `timezone.localdate()`, clock pinned.
   - **Left out:** the app button (December), the patient's name on the page, a stored "doctor arrived" state, desk walk-in sharing,
     reading `?src=` for conversion (needs src in order tags — its own money-path slice).
5. UI check: `/q/:key` logged out in a second browser, and My Bookings, at desktop and 375 px.

**Measure:** first, do patients press Share at all (ask 5 bookers; later a count). Then opens per booking. Bookings from it need
`src` carried into the order tags (item 80's `booked_via` is the model).

### 85. Hospital staff: the reward card, no "main desk", and slots that earn 🟢 — card LIVE in the app's next build and on the web (`feat/nov24-batch`); main desk removed behind `STAFF_NAMED_ONLY` (ON since 2026-11-24); slots CLOSED; rewards show at once (85d) LIVE

**2026-11-24:** (a) the website got the same card (`src/hospital/RewardCard.js`) on the queue and the scanner. (b) built (web #338, app
#140) and switched ON. (c) **closed, nothing to build:** Vishnu's answer is "staff earn for every token they scan and accept", and asked
which tokens, kept today's rule: **paid tokens only, in every slot** (free walk-ins, pass visits and self check-ins earn ₹0).


Asked by Vishnu 2026-11-23 while testing the hospital app. Three parts, decided in session:

**(a) The reward card, IN REVIEW (app #138).** After Done or a QR scan, "Lata +₹7 · 5 today · ₹35" + Change was one line with no
width limit and ran off a phone screen. Now a green card bounces in: 🎉 **+₹7** big, the name, "5 patients today · ₹35", Change.
No ₹ while the incentive is off. Vishnu picked: bottom card + pop/bounce (not confetti, vibration or milestone lines). App only, no
server change. **Web follow-up:** `src/hospital` shows the same one-line toast; give it the card if Vishnu wants parity.

**(b) Remove the main desk, SPEC, not built. Vishnu's call: "held until someone is named".**
Today the "Who handled this patient?" picker lists "<hospital> (main desk)" first; a booking with no pick (`completed_by_staff_id`
null), or at a hospital with no staff added, is ledgered by `run_daily_payouts` (staff incentive step) to the hospital's own UPI.
The ₹7 is TokenWalla's money (`fees.STAFF_INCENTIVE`, out of the platform fee).
- **Picker:** only named staff; "Front-desk staff" is renamed **Staff** (any role) on web and app.
- **Server:** an earning booking with no named person is **held**: the nightly step writes no `StaffIncentive` row for it. Naming a
  person later (`PATCH /bookings/handled-by/<id>/`, already there) releases it to the next nightly run. No migration: held = no row.
- **Dashboard:** a "Needs a name" list of held bookings with the picker, web and app; a hospital with no staff sees "Add your staff
  to reward them" instead of the picker.
- **Already paid / already ledgered** main-desk rows stay as they are; the hospital UPI field stays for them.
- **Installed apps** still show the main-desk row until they update and send `staff_id: null`, so those bookings are held and named
  on the new list. The request and response shapes don't change, but what null MEANS does: call it out in the PR (`/ship`).
- **Open questions for Vishnu before building:** (1) a cut-off: after how many days is a held ₹7 never paid? (2) behind a flag, so
  the switch from "pays the hospital UPI" to "held" is a Railway variable, not a deploy? (3) tell the hospitals that rely on the
  main desk today (count them first, admin incentive page) before it lands.
- **/idea:** demand: weak (keeps desk staff motivated, doesn't bring hospitals). Money: changes who is paid, `run_daily_payouts`
  and the payout pages; red-check the ledger. Web + app + backend.

**(d) Rewards show the moment a token is completed, LIVE 2026-11-24 (web #343, #345, #348 → `28a3f2c`; app #143 merged, rides vc65).** Vishnu: staff saw no earnings
and the admin page showed nothing for named staff after Complete. Cause: both screens read only `StaffIncentive` rows, which
`run_daily_payouts` writes at 20:30 IST, so a reward stayed invisible until then (and for days if a run is missed, e.g. while
Railway was unpaid 21–24 Nov). Now `incentive_utils.waiting_rewards()` (completed, earning, credited, not yet ledgered) is
**display only**: the admin Hospital Staff page shows "+₹X just completed (n) · added to Owed after 8:30 pm" per person
(`waiting_count` / `waiting_amount`, additive), and My earnings' week / month / all chips count earlier un-ledgered days. Earned,
paid and owed still come from the ledger alone, so they match Payouts; no payout path, migration or API shape changed. Merged
as #343. Follow-up (`feat/incentive-live-2`): the hospital's own card (web Payments tab, the app's card, same endpoint
`/hospitals/<pk>/incentive/`) adds them to This month and Waiting to be paid, per person too, and My earnings' Waiting to be
paid does the same. Also on it: admin Hospital Staff shows each hospital's rewards held for a name (`STAFF_NAMED_ONLY`) with
the last day the oldest can be named, whatever the period ("add staff and name…" when the hospital has nobody), and people and
hospitals rank by ledger + just completed, with the just-completed total in the header. Then (Vishnu, same day): the
day-by-day lists on the hospital card and My earnings include today at once (`merge_daily`); admin's incentive detail lists
waiting rewards as "Completed, added tonight" with Move to (reassign already accepted an unrecorded booking), opened from a
Bookings button per person on Hospital Staff; and the needs-a-name warning has "Name them", reusing the hospital's own
`UnnamedRewards` list (handled-by already allowed admin), so admin can name a held reward. Last: My earnings' Today chip, its
period chips and the desk toast price each visit at its saved rate (`saved_rate()`: stamped at completion, today's rate for one
only scanned), not count × the flag now; scanned visits still count, as 85c decided ("earn for every token they scan and
accept"), and drop out if cancelled. The page says "added to Owed tonight" (no fixed time), and admin Hospital Staff warns
"Rewards from <day> are still not recorded… check payouts.cron" when one from before yesterday is still unrecorded
(`run_missed`). Daily Ops (the screen checked every morning) raises the same thing as a high attention item,
`staff_rewards_not_recorded`, from the shared `missed_run()`: its doctor-ledger check (`ledger_not_running`) can stay quiet
because most bookings owe a doctor nothing. **Left as they are (small, Vishnu's call 2026-11-24):** staff "This month" counts
scanned-not-completed tokens while the hospital card counts completed only; the Monday WhatsApp summary is skipped if
Monday's run is missed; Hospital Staff's Bookings button follows the period picked. **Wording:** My earnings said "Waiting and
Paid update overnight"; the website now says "Updates as soon as a patient is done. Paid goes up when TokenWalla sends the
money." (its own PR: #345's squash merge missed this last commit). The app's three screens get the same in app #143 (text
only, merged 2026-11-24), riding the next app build (vc65). Until then, installed apps say "overnight" over corrected
numbers. #348 also re-reads My earnings every 30 s while it's open (Codex review), so another desk's patient shows without
reopening. **Left (small, optional):** the app's My earnings loads once when opened; give it the same 30 s refresh in a later
app build if a multi-desk hospital asks. **To check on real data** (nobody has yet): after a 20:30 IST run, admin Daily Ops
has no `staff_rewards_not_recorded`, admin Hospital Staff matches each hospital's own Payments tab, and a staff member's Today
matches the desk's "+₹7 · N today".

**(c) "Which slots earn", PARKED.** A hospital choosing the time slots where staff earn ₹7. It only lowers staff earnings and is
unlikely to bring hospitals or bookings. Build when a hospital asks for it, and ask that hospital what problem it solves.

### 86. Priority seat: TokenWalla's 5%, paid by the patient, rounded to the rupee 🟢 — LIVE 2026-11-26 (#356 → `deac158`, `/health/` 13:50 UTC); app form #149 open

Vishnu, 2026-11-26: TokenWalla keeps about 5% of a priority fee. His calls in the session: the **patient** pays it on top (the hospital
still gets all of its fee, so "we only charge the patient" holds), and the seat's whole add-on is **rounded to a whole rupee**.

- `payments/fees.py`: add-on = fee × 1.05 × 1.18, rounded half-up to ₹1, split back like the pass price (GST is the remainder). Our part
  joins `platform_fee`; `doctor_fee` (the payout) is unchanged. ₹20 → ₹25 (was ₹23.60), ₹50 → ₹62 (₹59), ₹100 → ₹124 (₹118),
  ₹200 → ₹248 (₹236). Rounding to the nearest rupee means our part is 5% ± up to 42 paise.
- **Web and app: no change.** Both show the server's `priority_fee_breakdown − fee_breakdown`, so they pick up the new price on deploy.
  No new field, no contract change.
- **In-flight orders:** verify tries the old fee + GST price when the new one does not match a priority order, so a checkout opened before
  the deploy is still booked (no new order tag: a shop order already uses all 15 Razorpay notes). Drop that fallback after a day.
- **Known edge, left alone:** buying a pass AND a priority seat in one checkout puts our 5% inside that booking's platform fee, so the
  receipt's pass line includes it and a pass refund scales it by the unused share (under ₹5 either way).
- **Gaps reviewed with Vishnu (2026-11-26), his answers:** round to the NEAREST rupee (not up); our 5% is refunded like the rest of the
  platform fee (no new column); the patient's checkout keeps one "Priority +₹62 · incl. GST" number (no web or app change, no app
  release); the hospital IS told, on the website's Edit Doctor form: "You get ₹50. The patient pays ₹62." for the saved fee, from the
  server's breakdowns. The app's own doctor form (if a hospital edits there) still shows only the fee.
- **Gap check (Vishnu asked, 2026-11-26), his answers:** (1) a pass visit at a FULL doctor with a priority seat would have put our 5% in
  `platform_fee`, and `platform_fee > 0` is the staff ₹7 rule, so a pass visit would have started earning the reward: **pass visits skip
  the 5%** (seat stays fee + GST, ₹59 for ₹50). (2) **The app's** hospital doctor form gets the same "You get ₹50. The patient pays ₹62."
  line (app `feat/priority-patient-price`, ships in the next store release). (3) The receipt keeps the 5% inside Platform Fee.
  Not reachable, left alone: a shop booking with a priority seat would show its saving 1 paisa off (₹4.99), but the shop screens never
  offer priority.
- ~~**Follow-up:** remove verify's old-price fallback~~ ✅ 2026-11-26 (`chore/drop-priority-old-price-fallback`): no live doctor
  sold priority at the deploy (0 of 26), so no old-price order can exist; the `priority_service` switch went with it.

### 87. Admin panel gaps: mobile on Reports, a way back to Overview, honest money and Settings 🟡 — LIVE (#357 → `3b9a0d3`)

Asked by Vishnu 2026-11-26: "in reports add user mobile number", "a button missing" on the admin dashboard, and "find the gaps in
the admin panel and fix them". Agreed in the session (his answers to the questions):

- **Reports: Mobile column.** The patient's number; when someone else paid (book-for-someone-else), "Paid by <payer's number>"
  under it. Search finds a booking by either number. Nothing new from the server: `patient_mobile` and `user_mobile` were already
  in every booking row.
- **The missing button: Overview.** The sidebar and the phone strip had no link back to the Overview page (stats, Daily check,
  Paid-no-token), so leaving it meant typing the URL. Now first in both, lit only on the Overview itself.
- **Money card counted refunds.** "Revenue" added up `Booking.amount` over the 500 rows the page had, cancelled and refunded ones
  included. `/api/payment/reports/` now also returns `collected` (additive): booking payments taken online (`Payment` PAID,
  `final_amount`) minus every `Refund`, over the whole table. Shown as "Paid online, after refunds" (whole rupees on Overview, so
  it fits the card). Paid reschedules (`ReschedulePayment`) are not in it. An older server without the field shows "—".
- **Reports:** an On Hold filter, and "showing the latest 500 of N" when the list is cut off.
- **Settings was fake.** "Save Changes" said saved and saved nothing, "Update Password" did nothing, "Clear Cache" / "Export Data"
  said "coming soon", and the version "v1.0.0" was made up. All removed; name and mobile are read-only (the mobile showed blank
  before, a `defaultValue` read before the user loaded).

**Left out:** Overview's "Total Users" / Patients / Hospitals count at most 500 users (`page_size=500`); fine at today's numbers.
A real admin password change. No app change (the app has no admin screens).

#### 87b. User Management: who signed up when, who booked, who used a promo code 🟡 — BUILT 2026-11-26 (`feat/admin-user-signups`, stacked on 87)

Asked by Vishnu 2026-11-26: see how many registered today, yesterday and so on, how many of them booked, and how many used
a promo code with their count. His answers: quick buttons (Today, Yesterday, Last 7 days, This month, All time; Indian dates);
"booked" = any booking, any status (like the Bookings column); promo as a count, no code names.

- **`GET /api/auth/users/`** (admin only, additive): `?joined=today|yesterday|7d|month` and `?role=` narrow the list and a new
  `summary` {registered, booked, promo_users, promo_bookings, by_role}, counted over every matching account, not the page.
  Each row gains `date_joined` and `promo_count` (bookings paid with an influencer code, `Payment.influencer`, any status).
- **Page:** period buttons, four cards (Signed up, Booked at least once with %, Used a promo code, Bookings with a promo code),
  Joined and Promo columns, the role buttons now go to the server (so the cards follow them) and include **Shop**.
- **Gaps fixed (his picks):** an admin account can't be blocked (server 400, no Block button; blocking signs out everywhere,
  so blocking yourself locked the panel out; one blocked before can still be activated); "showing the newest 500 of N";
  Overview's Total Users / Patients / Hospitals read the server's totals (`by_role`) instead of counting 500 loaded rows.

### 90. Search Console + Play Console check, 2026-11-28 🟡 — Search Console traced (74c, live); app on Expo SDK 55 (app #152 merged), 1.15.0 preview build on EAS 2026-11-30 for the device test; December's 1st release left

Asked by Vishnu 2026-11-28: look at both consoles and say what needs updating in the new versions.

**Search Console** (`tokenwalla.com`): 85 indexed, 35 not. Sitemap `https://www.tokenwalla.com/sitemap.xml` read 27 Nov, Success, 65 pages.
Not-indexed reasons: alternative page with proper canonical 16 (validation Failed), page with redirect 5 (Failed), discovered not
indexed 10, blocked by robots.txt 2, crawled not indexed 2 (those three not started).
- To do: list the URLs in the canonical and redirect groups (likely old `/doctor/<id>` links and the non-www host, harmless);
  take any of them out of the sitemap if it lists them; confirm the 2 robots.txt URLs are meant to be blocked (e.g. `/partner`);
  re-request indexing on the 10 "discovered" pages after the next web release (same step as 2026-11-26).
- **Done same day: see 74c.** All 35 traced to by-design causes or Google's crawl queue; the one change, home hospital tiles
  opening `/hospital/<id>`, is live (#367, `538cf42`). Re-requesting indexing on the "discovered" pages is still Vishnu's.

**Play Console** (`com.vishnu2004.Tokenwalla`): release 65 (1.14.0) at 100%, 152 installs, rating 5.0, no pending App content
declarations, no unpublished changes. Two recommended actions on that release:
1. **Deprecated edge-to-edge APIs (Android 15):** `Window.get/setStatusBarColor`, `Window.get/setNavigationBarColor`,
   `LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES`. The callers Google names are libraries, not our code: React Native's
   `StatusBarModule` and `WindowUtilKt.enableEdgeToEdge`, the Material date picker, `expo.modules.imagepicker.ExpoCropImageUtils`
   (and `B4.e.runGuarded`, obfuscated). App is on Expo SDK 54 (~54.0.37), RN 0.81.5, expo-image-picker ~17.0.11, no
   `react-native-edge-to-edge`. Likely cleared by the next Expo SDK bump (not confirmed); do it in that release, not on its own.
   Checked 2026-11-28 on app `origin/main` `92dd394`: our only call is `<StatusBar style="dark" />` (`expo-status-bar`,
   `app/_layout.tsx`), style only, no colour, so the warning is all library code. Latest Expo is **SDK 58** (58.1.0, RN 0.88);
   we are four SDKs behind (54 → 55 → 56 → 57 → 58). November already has **5** production releases (vc55, vc59, vc60,
   vc64, vc65), so the bump ships as **December's 1st**. **SDK 55 merged, app #152** (2026-11-28: RN 0.83.10, React 19.2,
   jest 873/873, tsc, lint, Android export, expo-doctor 20/20; no app code changed), with #150 (Dr. prefix) and #151 (cleanup,
   conflict with #152 resolved) after it; app `main` `76194d8`. A `preview` APK of that commit was built for Vishnu's phone
   (EAS `131735b3`). Stopped at 55 on purpose; 56–58 later. **Phone run done 2026-11-28 over USB** (OPPO CPH2213, Android 13):
   no crash, no JS error; status bar and bottom bar clear of content, photos load (R8/expo-image fine), Detect My Location works,
   Download Ticket opens the share sheet with the QR PNG, My Documents loads. Not tried: camera/QR scan, photo and file pick
   (staff screens), push delivery. **Release PR app #153 merged** (`4b3f9de`, 1.15.0); build vc66 on or after 2026-12-01.
   Still not known: whether Play's warning clears after the upload.
2. **R8 optimisation:** flagged again. Parked on purpose (see the R8 / expo-image note; image check before turning it on).

**Vishnu:** declare **trader status in Play Console by 1 Feb 2027**. Before the next app release, count this month's production
releases in the app repo's `RELEASING.md` (cap: two a month).

### 91. Staff and admin reschedule a waiting patient, free 🟡 — web LIVE (#372, #373 → `db18675`); app MERGED (app #154, #155), ships in 1.15.0; the refund-tier question below is Vishnu's

- **What:** `PATCH /api/bookings/staff-reschedule/<id>/` `{date, slot}`. The hospital (own bookings) or admin moves a CONFIRMED
  booking, doctor or scan. No fee; the patient's own free-reschedule waiver is left alone. Same rules as the patient's reschedule
  (slot, leave, cutoff, booking window, capacity, priority seat) plus the provider's **working days** (`days`; empty = no rule).
- **Who moved it:** `Booking.moved_by` ('hospital'/'admin') and `moved_at` (migration `0022`, additive). Admin Reports shows
  "Moved by …" under the slot.
- **The patient is told:** after commit, a push ("Appointment moved") and the **booking confirmation WhatsApp** (already approved
  template) carrying the new date and slot. No new Meta template.
- **Where:** website hospital queue (waiting cards) and admin Reports (CONFIRMED rows from today on); app hospital queue (closed days
  greyed out). The app has no admin screens.
- **Merged** 2026-11-29: web #372 + #373 (live), app #154 + #155 (in 1.15.0, December's 1st release).
- **Left open, Vishnu's call:**
  - A patient moved to a later date can then cancel under a better refund tier. Unchanged on purpose: a money rule.
  - The working-days rule is enforced only here. New bookings and the patient's own reschedules still rely on the client calendar.

### 92. The staff incentive pays staff only: the front-desk person's boxes are gone 🟢 — LIVE 2026-11-30: web #378 (`6f7a0b8`) and #379 (`2eb983f`, migration `0023`); app #156 merged, ships in 1.15.0 (vc66)
- **Asked:** Vishnu, 2026-11-30: remove the front-desk person only, so only staff are needed; keep how often they are paid.
- **Done (website and app):** the Payments screen no longer has the front-desk person's boxes (staff name, UPI, WhatsApp number). "How often staff are paid" stays (Weekly / Every 15 days / Monthly) with its own **Save payout cycle**, which sends `incentive_frequency` alone: a partial save of `payment-details` that leaves the saved payee untouched and stamps nothing. The queue card, the Payments dashboard and Staff now ask the hospital to add staff and say the ₹7 goes to each person's own UPI. No backend or API change.
- **Saved front-desk people become staff** (Vishnu, 2026-11-30: "add them into staff"). Data migration `hospitals/0023_front_desk_payee_to_staff` adds each hospital's saved payee (non-blank `incentive_upi`) to its Staff list: same name (blank → "Front desk"), UPI, `upi_changed_at` and phone (blank if invalid or another live staff member has it), a random 4-digit PIN stored hashed (the hospital taps Reset PIN for "My earnings"). It skips a hospital that already has a live staff member on that UPI, so it is safe to run twice; it changes no hospital field; reverse does nothing (a copied person may already be credited bookings). The staff form no longer refuses the old payee's phone number.
- **What it means for money:** `STAFF_NAMED_ONLY` has been ON since 2026-11-24 (WORKLOG), so an unnamed reward is held 30 days, then dropped: what Vishnu chose 2026-11-30, no flag change needed. Without the copy, a saved front-desk person could no longer be picked at the desk and earned nothing; after it they are a named staff member, paid at the same UPI. The hospital's own `incentive_*` fields stay untouched (no screen edits them any more), so nothing already ledgered moves.
- **App release:** app #156 ships in the next production release (at most two a month), not on its own.

### 93. Fixes from a check on a real phone ✅ — web LIVE 2026-11-30 (#380 → `eb4b0b1`); app merged (#157 → `2779390`), ships in vc66
- **How found:** Vishnu, 2026-11-30: check the app and the website on his phone (Oppo CPH2213, Android 13) over USB, the 1.15.0 preview APK and tokenwalla.com in Chrome.
- **App:** the bottom tab icons were faint, and the bookings (ticket) icon was nearly invisible. Its outline shape used SVG `opacity`, which fades the stroke with the fill, so the outline was drawn at 12% (the doctor and profile heads at 15%). They use `fillOpacity` now, and an unselected tab is `gray500` instead of the paler `gray400`, in the patient and the hospital tab bars.
- **Website home, "Available Near You":** a three-line specialization stretched every card in the swipe row and left an empty gap above Book Now in the others. Every card gets the same two lines; longer ends in "…", with the full text as the tooltip.
- **Website footer:** the Google Play badge sat beside the "Live in Andhra Pradesh" pill at a different height; it is on its own line now.
- **Checked fine on the phone:** website home, doctor list, hospital list, footer; app patient (home, doctors, doctor page, slots, Pay screen up to paying, My Bookings, ticket, receipt, profile) and hospital (queue, services, doctor form, payments, scanner) screens. The rest of the website cleanup is ROADMAP 89's open PRs #374–#377.

### 94. A new hospital hears back: approval WhatsApp + "waiting for approval" on Daily Ops 🟡 — merged 2026-11-30 (#386 → `1005225`); template In review
- **Why (Vishnu, 2026-11-30, via `/vishnu` on "self-serve hospital signup"):** sign-up from a phone already works (OTP, then admin approval), but nobody hears anything. The hospital is told "You will be notified once an admin approves your account" and approve sends nothing, and admin isn't told a hospital is waiting. A hospital in a new town signs up, hears nothing and gives up. The approval step itself stays (an unchecked account would hold patient records; ROADMAP 21).
- **Slice:** (1) approve sends the hospital a WhatsApp, template `hospital_approved` (`WHATSAPP_TEMPLATES.md` §25), inline after the save and wrapped, so a failed send never undoes the approval. **Nothing is sent while `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED` is blank**, the default until Meta approves it. Logged as `event_type='hospital_approved'` (choices-only migration `notifications/0019`). (2) Daily Ops lists `hospitals_waiting` (medium) for every pending registration, with the oldest date; the admin page renders it as-is. Admins have no push devices (`DeviceToken` roles are patient and hospital), so a push would reach nobody.
- **Left out:** auto-approval, a sign-up wizard, te/hi/kn sign-up wording, a WhatsApp to admin (another template). No `/api/payment/*` or `/api/bookings/*` change; the app needs nothing.
- **Template:** `hospital_approved` submitted to Meta 2026-11-30 by a session on Vishnu's go-ahead (Tokenwalla account, Utility, English, body exactly §25, footer TokenWalla); the Manage Templates row reads **In review**. Seen the same day: `influencer_payout_paid` is Active.
- **Vishnu's step once it is Active:** set `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED=hospital_approved` on the Railway `tokenwalla` service (not in the flag table, so his). Until then approvals send nothing, as before. Check after: the next approval writes a `sent` `WhatsAppLog` row, `event_type='hospital_approved'`.

### 95. Admin Reports by day, with tap-to-call and call notes ✅ — LIVE 2026-11-30 (#387 → `cc598ef`)
- **Why (Vishnu, 2026-11-30):** see today's and tomorrow's bookings in the admin panel and call those patients to find their problems. Demand: yes, talking to the few people who book is how we learn why others don't.
- **Built:** admin → Reports has All days / Yesterday / Today / Tomorrow buttons and a date box. A day asks the server (`GET /api/payment/reports/?date=YYYY-MM-DD`, additive, admin only, a bad date is a 400), so the 500-row cap never hides that day; the totals at the top stay all-time. Every patient and payer number is a `tel:` link, so a tap on a phone rings them.
- **Call notes (Vishnu, same day: "add call notes too"):** each row has Add note / Edit note; the note is saved with `PATCH /api/payment/reports/<id>/note/ { note }` (admin only, blank clears, 1000 characters max) and search finds it. Stored on the booking (`call_note`, `call_note_at`, migration `bookings/0023`: `db_default=''` plus a nullable time, safe before the code). It rides only on the Reports rows, never on `BookingSerializer`, so patients and hospitals never see it.
- **App:** none. No money.
- **Left out:** a history of notes per booking (one note, overwritten) and who wrote it (only admins can).
- **Live check, 2026-11-30:** Railway deployed `cc598ef` on all three services; the API's deploy log shows `Applying bookings.0023_booking_call_note... OK`; `PATCH /api/payment/reports/1/note/` answers 401 live (a made-up sibling path 404s), `/health/` 200; the live admin chunk (`751.b18c45eb`) carries Add note, Edit note, Pick a day, Tomorrow and the `tel:` links; CI green on `cc598ef`. Not checked signed in: a session can't use the live admin account, so Vishnu's first note is the end-to-end proof.

### 96. The token's QR on WhatsApp 🟡 — web LIVE 2026-12-01 (#391 → `35994ff`); app MERGED (#158 → `daa7342`), ships in vc66; template `booking_confirmation_qr` In review
- **Why (Vishnu, 2026-12-01):** "can we share the booked token qr through whatsapp... so the users get better understanding". He chose: the QR auto-sent in the booking confirmation, plus a share button on the token page and My Bookings, on the website and the app. Demand: maybe. It makes a booking easier to understand and show at reception, but it won't bring a hospital or a booking by itself.
- **Built (server):** `send_booking_confirmation` can send `booking_confirmation_qr` (WHATSAPP_TEMPLATES.md §26: §3's six params with an IMAGE header). The server draws the same JSON the website's QR holds (`segno`, new pure-Python dependency) and uploads it to Meta's media store, never to a public link. **Inert until `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR` is set** (Vishnu, on Railway, once Meta shows it Active); a failed QR send falls back to today's message; a priority seat keeps §20; the shop's copy stays text.
- **Built (website):** "Send ticket on WhatsApp" on the token page, "WhatsApp" next to Download on My Bookings: the same ticket picture Download makes. A phone shares the picture through the share sheet; a computer saves it and opens WhatsApp with the words. No API change.
- **App (#158):** the app's Download already opened the share sheet with the ticket picture; it now also has a plainly named **Send Ticket on WhatsApp** on the token screen and My Bookings (upcoming only). Merged 2026-12-01 (#158 → `daa7342`); in no build yet. It ships in **vc66**, December's 1st release, if that is built from `main` after `daa7342`.
- **Vishnu's, after Meta shows it Active:** `send_test_whatsapp <mobile> --template booking_confirmation_qr` on Railway, then set `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR=booking_confirmation_qr` on the `tokenwalla` service.
- **Left out:** the QR on the shop's copy and on the priority / "Book again" templates; a QR in the reminder; a WhatsApp button on the app's My QR screen (it keeps Download).
- **Live check, 2026-12-01:** the API's `/health/` reports `35994ffa` (so `segno` installed on Railway); the live website's lazy chunk `279.f3d88233` carries "Send ticket on WhatsApp"; the #391 branch tip has no diff against `main`.
- **Not checked:** a real phone. On a computer the website saved the picture and opened `wa.me`; the phone path was proved with `navigator.share` stubbed, and the app button only in jest. Nothing has sent the QR template yet: it stays off until it is Active and the variable is set.

### 105. Booking history for hospitals, with a CSV download 🟡 — started 2026-12-04 on `claude/hospital-booking-history-41bedb`
- **Why (Vishnu, 2026-12-04):** a hospital sees only the last 7 days (`QUEUE_LOOKBACK_DAYS`), Completed is capped at 50, and nothing can be downloaded. A register the hospital can open for a day, a week, a month or its own dates, and save as a spreadsheet, replaces the paper register. Of four options offered he chose only this one (admin Reports ranges, the CA statement and the payout statement were NOT chosen).
- **Plan:** `GET /api/bookings/history/<hospital_id>/?from=&to=` (read-only, that hospital or an admin, at most 366 days, 5000 rows with `truncated`), every status, in date then slot order; patient, age, how it was booked (app / web / walk-in / self check-in), paid online, to collect at the clinic, who handled it, plus a summary. New **History** tab on the hospital dashboard: Today / This week / This month / Pick dates, summary tiles, table (phone: cards) and a **Download** button (CSV with a BOM so Excel shows Telugu).
- **Smallest slice / left out:** website only. No payment ids, order ids or call notes in the answer. No migration, no money logic, no app change, no new dependency, no thread. Not built: admin ranges, CA statement, payout statement.
- **Status:** BUILT 2026-12-04 on `claude/hospital-booking-history-41bedb`, PR open. Backend 1788 (3 skipped), web 948. Red-check: 24 of the 25 first backend tests and both dashboard tests fail on the pre-change source. Seen at desktop and phone width against a stub API (no real data, nothing sent).
- **Decisions in the build:** "paid online" is what the patient paid minus refunds (matches admin Reports' `collected`); a cancelled or no-show booking shows ₹0 to pay at the clinic; a walk-in has no Payment row so its to-pay is blank, not ₹0; "This week" is Monday to Sunday; patients in one slot stay in the order they booked.
- **Not done:** app untouched (website only); the Download is whatever is on screen (at most 5000 rows).

### 104. Hospital live queue: TV screen, free QR join, ₹11 live queue on the phone 🟡 — slice 1 BUILT and merged 2026-12-04 (#409); slice 2 merged 2026-12-04 (#411, live); slice 3 (app) LIVE in app 1.16.0 / vc67 on 2026-12-05 (app #164, #165)
**Why (Vishnu, 2026-12-04):** a hospital fills its queue three ways: TokenWalla online, the desk (paper token), and phone calls.
Callers pay nothing up front, so they are a loophole. A desk patient has two problems: they have to give their details at the counter,
and then they wait all day, listening for their number to be shouted. The fix is a free live queue for the hospital. Patients join by
scanning a QR in the hospital, watch their place on a TV, and pay ₹11 to follow the queue on their own phone from outside.
**Demand check:** no hospital has agreed to run its whole queue on TokenWalla yet ("None agreed yet"). Vishnu chose to build anyway
("Build full plan now"). Each slice below must be safe to ship to a hospital that never uses it.

**Decided by Vishnu in session, 2026-12-04 (each answer below is his):**
- **Only TokenWalla tokens** drive the queue. The TV and the phone show the hospital's TokenWalla queue, not paper numbers.
- **Joining by QR is free.** It is the existing self check-in (item 59): `SELF_CHECKIN`, a ₹0 token, name + mobile + OTP. New: an
  optional **age** box, and a **location check**. The phone must be within about **200 m** of the hospital's map pin
  (`Hospital.latitude/longitude`). Otherwise, or if location is denied, the page says "Please scan this at the hospital." A hospital
  with no map pin cannot open self check-in.
- **₹11 buys the live queue on the phone** for that one token, that day: the patient's position and the "now calling" number, updating
  by itself, plus the existing "you're next" WhatsApp (`send_queue_advance`, already approved, so no new template).
- **Online bookings and Pass visits keep the live queue free**, as today. Only ₹0 tokens (self check-in, desk walk-in) pay ₹11.
- **₹11 split: ₹5 to the hospital, the rest to TokenWalla.** No staff ₹7 on these. The ₹5 goes to the hospital's payout account and
  is paid **by hand** on admin Payouts, like doctor payouts. **No payout account on file: hold the ₹5 for 30 days, then drop it at ₹0**,
  the way `STAFF_NAMED_ONLY` does.
- **₹11 is never refunded** once the live queue is unlocked. (Money taken with nothing delivered is a failure path, not a refund policy.
  See the money rules below.)
- **Cash:** the patient pays the doctor's fee at the desk, as today. TokenWalla never bills or deducts from a hospital. The ₹11 is the
  patient's, online. Collecting the doctor's fee online stays the hospital's per-doctor `FULL` setting, unchanged.
- **Phone callers:** the desk gets a **Send booking link** button. It opens WhatsApp **on the desk's own phone** (`wa.me`), with the
  message and the doctor's booking link filled in. No Meta template and no cost. The caller then books online like anyone else.
- **TV:** one screen per **hospital**, a column per doctor available today, showing **now calling + the next 3–5 numbers, numbers only,
  never names or phone numbers**, plus the self check-in QR while self check-in is open. It opens from a **secret link, no login**
  (`/tv/<key>`). Free for every hospital.
- **Switches:** the TV, Send link, age and location check need no flag (no money). Free QR join stays under `SELF_CHECKIN`. A **new
  Railway flag `LIVE_QUEUE_PAID`** (boolean, default off) sells the ₹11 and, while on, takes the free live view away from ₹0 tokens.
- **Website first.** The app mirror comes in a later release (max 2 a month).

**Rules for the session that builds this (read CLAUDE.md first; these are on top of it):**
1. **One slice per session**, in the order below. Each slice is its own branch and PR off `main`, with `/red-check` and `/see-it`
   (desktop + phone width), and the full backend + web suites before every commit. Bump the test-count line in CLAUDE.md.
2. **API contract:** additive only. Don't change the shape of `/api/bookings/walk-in/`, `/api/bookings/self-checkin/`, `/api/payment/*`
   or `/api/bookings/*` responses. New fields are optional, new endpoints are new paths. Before relying on "the app doesn't call X",
   check with `git show origin/main:` in the app repo (`~/Desktop/app/Tokenwalla`, often on a stale branch).
3. **The live-queue gate already exists. Reuse it:** `Booking.queue_access` (False by default; walk-in and self check-in set it True
   today, `bookings/views.py` ~1200 and ~1366). The web already hides the live view when it is False (`MyBookings.js`,
   `BookingToken.js`). With `LIVE_QUEUE_PAID` on, new ₹0 tokens are created with `queue_access=False`, and a paid ₹11 flips it to
   True. With the flag off, behaviour is exactly today's. Existing rows are never rewritten.
4. **Money (slice 2):** the price comes from constants in `payments/fees.py` (`LIVE_QUEUE_PRICE = 11.00`,
   `LIVE_QUEUE_HOSPITAL_SHARE = 5.00`), never from the client. Use Razorpay through `razorpay_utils.py` only. Follow the **paid
   reschedule pattern**: its own order tag (e.g. `live_queue: <booking_id>`), settled by the same `/api/payment/verify/` and by the
   webhook. **The webhook must never treat a live-queue order as a new booking.** Verify re-checks under `select_for_update()`:
   - the token belongs to the payer, is today, and is still CONFIRMED or IN_PROGRESS;
   - it has no `queue_access` yet;
   - the flag is on.
   If any check fails after capture, **refund the full ₹11** (nothing was delivered), the way item 101 handles a second payment. One
   unlock per booking, idempotent. A retried verify returns the same result and never calls the gateway twice.
5. **The ₹11 must not earn the staff ₹7** and must not change any existing booking `Payment` row or total. `incentive_utils.py` keys on
   `payment__platform_fee__gt=0`, so test both: a ₹11 unlock leaves the incentive and admin Reports' `collected` unchanged.
6. **Hospital ₹5:** one ledger row per unlock, written by `run_daily_payouts` (idempotent, one per purchase), payable to the
   **hospital's** payout account (`Hospital.payment_method`/`upi_vpa`/bank), never to a doctor or a staff member. It appears on admin
   Payouts and settles through the existing mark-paid flow (`select_for_update`, amount re-check, UTR). No payout account: held, then
   dropped at ₹0 after 30 days. Reuse the `STAFF_NAMED_ONLY` hold/drop code; don't write a second one. GST is charged only on
   TokenWalla's part (₹6 → platform + gateway + 18% GST, rounded so the patient's total is exactly ₹11.00).
7. **"You're next" WhatsApp:** with the flag on, `send_queue_advance` skips a booking whose `queue_access` is False. Patch
   `bookings.views._whatsapp_async` in every test that reaches call or scan (trap 1).
8. **Privacy:** the TV endpoint returns numbers and doctor names only: no patient name, mobile or age, no booking id. Make it
   throttled and noindex. The TV key is random, unguessable and regenerable ("New TV link" stops the old one).
9. **Plain English** on every screen. No jargon or error codes. Phone width first.
10. **Adding `LIVE_QUEUE_PAID` to the CLAUDE.md flag table is its own commit**, the first commit of slice 2. Vishnu decided the row on
    2026-12-04: "Off means no ₹11 is sold and every ₹0 token keeps the free live view, as today."

**Slice 1: TV screen, Send link, age, location check (no money, no flag). ✅ BUILT 2026-12-04.**
- **As built:** `Hospital.tv_key` and `Booking.patient_age` (two additive migrations, `0024_live_queue_slice1` in `hospitals` and `bookings`).
  `GET /api/hospitals/tv/<key>/` (throttled `tv_screen` 30/min, `Cache-Control: no-store`, 404 "This TV link is no longer active."),
  `GET`/`POST /api/hospitals/<pk>/tv-key/` (the hospital or an admin; POST is "New TV link"). Web: `/tv/:key` (`TvScreen.js`, no site menu,
  noindex, not in the sitemap or robots.txt), a **TV screen** card and **Send booking link** on the Queue tab, an optional age on self check-in
  and the walk-in form (shown in the queue as ", 42 yrs"), and self check-in asks the browser for location at Get my token.
- **Hospital token = a day number, 1 to 500 (Vishnu, 2026-12-04, after the first PR):** `Booking.day_number` (additive migration
  `bookings/0025`), given only to desk walk-ins and self check-ins, **per doctor, restarting each day**, never reusing a cancelled number,
  and none past 500 (the TV then falls back to the TW- ending). Online bookings keep their `TW-` token and get no day number. Shown on the TV,
  the hospital queue chip and popup, the walk-in confirmation, My Bookings and the self check-in token page ("Your Number Today"); `day_number`
  is additive on `BookingSerializer`. Left as is: the downloaded ticket, its QR and the WhatsApp confirmation still carry the TW- token.
  An online booking on the TV shows the last six characters of its token (`TW-143205-A1B2C3` → `A1B2C3`), since it has no day number.
- **`self_checkin_open` now needs a map pin** (`Hospital.latitude/longitude`), everywhere it is read: the info page, the TV's QR, Profile.
  A hospital with `SELF_CHECKIN` on or optional but no pin shows self check-in as off. **Check the live hospitals' pins before this ships:**
  any hospital already using self check-in without a pin stops taking check-ins on merge.
- Self check-in (`POST /api/bookings/self-checkin/`) now needs `lat` and `lng`; without them or beyond 200 m it answers 403 `too_far`,
  "Please scan this at the hospital." The OTP is not spent by a refusal. The app has no patient self check-in page (only the Profile switch), so
  no installed app is affected; new optional fields only (`patient_age` in, `patient_age` out on `BookingSerializer`).
- **Profile pin hint (built 2026-12-04, `feat/profile-pin-hint`):** the Self check-in card on Profile says "Patients can't check in yet. Your hospital has no map pin…" when it is on and there is no pin, and clears when the pin is saved. Web only.
- **Left for later:** the TV's own flag (none: no money). The app's age box and day number shipped in slice 3 (vc67).
- `Hospital.tv_key` (nullable, unique, additive migration). A **TV screen** button on the hospital dashboard shows `/tv/<key>`,
  with copy, open and **New TV link**.
- Public `GET /api/hospitals/tv/<key>/`: for each doctor available today, the now-calling number and the next 3–5 waiting numbers
  (the same short number the hospital queue shows), plus `self_checkin_open`.
- Web `/tv/:key`: a full-screen landscape page with big numbers that polls every 15 s (no websockets). It shows the QR to the
  hospital's self check-in page only while self check-in is open. Unknown key: "This TV link is no longer active."
- **Send booking link** on the hospital queue: a mobile box (reuse the phone-cleaning helper in `src/services`) and a doctor picker,
  which opens `https://wa.me/91<mobile>?text=…` with the doctor's page link (`doctorPath`). Frontend only.
- `Booking.patient_age` (nullable small int, 0–120, additive migration). An optional box on self check-in and the desk walk-in form,
  shown in the hospital queue.
- Self check-in location: the page asks for browser location and sends `lat`/`lng`, and the server refuses beyond 200 m (haversine,
  stdlib `math`) with plain words. `self_checkin_open` is False for a hospital with no map pin.
- **Tests:** a TV key shows only that hospital, with no names or mobiles in the response. A regenerated key kills the old one. The
  next-numbers order matches the queue. Age is saved, optional and refused out of range. Self check-in is refused beyond 200 m, with no
  location, or for a hospital with no pin, and passes at 150 m. Web: the TV page renders numbers and hides the QR when closed; Send link
  builds the right `wa.me` URL.

**Slice 2: ₹11 live queue (`LIVE_QUEUE_PAID`). ✅ BUILT 2026-12-04, off by default.**
- **As built:** `payments` migration `0024_live_queue_purchase` (new table `LiveQueuePurchase` + a `DoctorLedger` reason; nothing in `bookings`
  or `hospitals`). `fees.compute_live_queue_split()`: ₹5.00 hospital, ₹6.00 ours = platform 3.58 + gateway 1.50 + GST 0.92, total exactly ₹11.00.
  Order tag `plan: 'live_queue'`, settled in `verify_order` and by the webhook (which unlocks, never books). The `bookings` serializer sends
  `live_queue_price` only when the token can buy it today, so the web never guesses at the flag. `run_daily_payouts` step 6 writes the hospital's
  ₹5 as a `LIVE_QUEUE_SHARE` ledger row (held, then dropped at ₹0 after 30 days with no payout account); mark-paid settles it; Payouts shows
  the held ones. Walk-in and self check-in tokens start with `queue_access=False` only while the flag is on.
- **Not checked:** a real Razorpay payment (the checkout is proved only in jest with Razorpay stubbed, and the order/verify/refund paths in
  backend tests with the gateway mocked). **Before switching the flag on:** the CA answer on GST for the ₹5 share (open risk below), and
  that no installed app needs the ₹11 button yet (slice 3).
- New endpoint `POST /api/payment/live-queue/create-order/` `{booking_id}` → a Razorpay order for ₹11 (refused when the flag is off,
  the token isn't today, isn't the payer's, is already unlocked, or isn't active). Settled by `/verify/` and the webhook as in rule 4.
- On My Bookings and the token page, a ₹0 token with no `queue_access` shows **"See your place in the queue live — ₹11"** instead of the
  live view. Paying unlocks it in place.
- Rules 3, 5, 6 and 7 above. Admin Payouts shows each hospital's ₹5 owed and held.
- **Tests (written first):** a ₹11 unlock is exactly ₹11.00, the hospital share is exactly ₹5.00, and GST applies to our part only.
  The flag off means no sale and today's free view. Flag on: a new ₹0 token has no live view and an online booking or Pass visit still
  has it. A second unlock is refused at create-order and refunded at verify. A token cancelled or finished during payment is refunded
  ₹11. The webhook unlocks and never books. No staff ₹7 and no change to `collected`. One ledger row per unlock to the hospital, held
  without payout details and dropped after 30 days. Mark-paid settles it once. `send_queue_advance` is skipped for a locked token.

**Slice 3 (app repo). ✅ LIVE in 1.16.0 / vc67, 2026-12-05.** App #164: the ₹11 unlock on My Bookings (shown only when the server sends `live_queue_price`), the walk-in age box, the day number. App #165 (asked for by Vishnu 2026-12-04, "All three"): the TV screen card and Send booking link on the Queue tab, and Profile's self check-in map-pin warning, all on existing endpoints (the app's link is `/doctor/<id>`, which the website redirects to the name address). Not tried on a phone: a real ₹11 payment, WhatsApp from Send booking link. Was: the ₹11 button and the age box in `tokenwalla.app`, batched into one of the two monthly releases. Until
then, an app user with a ₹0 token simply has no live view while the flag is on. Nothing breaks.

**Left out on purpose:** paper-token numbers on the TV; names on the TV; cash for the ₹11; billing hospitals; a staff share of the ₹11;
refunds of the ₹11 after unlock; websockets; a TokenWalla-sent WhatsApp or SMS for Send link; scans and tests (doctors only, like
item 59).

**Open risks (Vishnu's, recorded, not blocking the build):**
- No pilot hospital. "Only TokenWalla tokens" means a hospital must drop paper tokens to get any value.
- Browser location can be faked. The 200 m check stops casual home bookings, not a determined one.
- "Never refund" means a patient who paid ₹11 keeps no refund if the doctor doesn't come.
- GST on the hospital's ₹5 share: ask the CA before switching `LIVE_QUEUE_PAID` on.

### 103. Admin changes a hospital's password 🟡 — built 2026-12-02 on `feat/admin-hospital-password`, PR open
- **Why (Vishnu, 2026-12-02):** a hospital that forgets its password and never gets the OTP SMS can't reset it, so it can't open its queue. Demand: yes. A locked-out hospital takes no bookings.
- **Vishnu chose:** admin types the new password (same strength check as sign-up); every signed-in device is signed out and linked Google accounts removed, like the OTP reset; **no message** to the hospital, admin tells them on the call.
- **Built:** `POST /api/hospitals/<pk>/set-password/` (admin only), sharing `_set_hospital_password` with the OTP reset so both cut access the same way; it also lifts a password lockout. Admin Hospitals: a **Password** button on every hospital card opens a box with the new password; a refusal shows the server's words and keeps the text.
- **Web + app:** website only. New endpoint; `/api/payment/*` and `/api/bookings/*` untouched. No money, no migration.
- **Left out:** a WhatsApp to the hospital (needs a Meta template); a log of which admin changed it beyond the server log line; the same for patients.

### 102. Search and sign-up take what people really type 🟢 — LIVE 2026-12-02 (#400 → `6e23702`, seen in the live bundle); app half LIVE in 1.16.0 / vc67 (app #163, 2026-12-05)
- **Why (found 2026-12-02 checking real typing; Vishnu: "build both"):** run through the website's own matching, `skin doctor`, `dentist`, `teeth`, `gynic`, `child specialist`, `dermatologist near me` and `కంటి డాక్టర్` all found **nothing**: every word had to match, so one filler word (doctor, specialist, near me) emptied the list, and everyday or Telugu words had no synonym. Web sign-up (both forms) refused "K. Ramesh", "B.Sai Kumar" and Telugu names ("letters only"); the app and the server accept them.
- **Built:** `src/services/doctorSearch.js`: filler words are ignored (doctor, dr, specialist, near, me, hospital, clinic, best, in…, and their Telugu / Hindi forms); everyday, Telugu and Hindi words map to the specialty groups (dentist/teeth/పళ్ళు/दांत → dental, gynic/lady → women, children/kids/పిల్లల → child, sugar → diabetes + general, BP → heart + general, fever → general…). Used by the doctor list and the test-centre list. Sign-up names accept any language's letters, dots, apostrophes and hyphens.
- **Then (Vishnu: "fix all that"):** Telugu and Hindi typed in English letters (kanti, pillala, pallu, gunde, jwaram, daant, bachon…); a specialty word now matches only the doctor's specialization and keywords, at a word start, so `ent` no longer finds "Dental" or an address "near…" and `sugar` no longer finds every doctor at a "General Hospital"; a phone number typed with a leading 0 is cleaned like +91 (`tenDigitMobile`).
- **App (Vishnu: "build the app too"):** the same search (`utils/doctorSearch.ts`, same test cases), the leading 0, "Send ticket to <name>" (101 #5) and "Not checked in" (101 #2): separate app PR, ships in December's 2nd release.
- **Left out:** fuzzy spelling beyond the listed words; Kannada words; Telugu words with other spellings than the ones listed.

### 97. Checkout shows only the UPI app buttons 🟢 — web LIVE (#393 → `99ab88b`, #394 → `eafc966`); app in vc66 (1.15.0, live on Play 2026-12-01)
- **Why (Vishnu, 2026-12-01):** the Razorpay dashboard showed ~48% of payments failing. 24 Nov – 1 Dec: 23 captured, 25 failed, almost all `payment_timed_out` with no UPI app recorded; 13 of them one patient (user 225) on the app.
- **Found on a real phone (Oppo, only Google Pay installed):** phone Checkout opened as a single "Pay ₹26 · PhonePe" button, PhonePe not installed. Pay did nothing until it timed out, then Checkout offered PhonePe again. Google Pay picked from a list opened at once. Razorpay can't see which apps a phone has; its "Recommended" row also offered PhonePe and CRED.
- **Built:** `CHECKOUT_CONFIG` (web `src/services/razorpay.js`, app `utils/payment.ts`, same literal pinned in both repos' tests): our own block, Razorpay's defaults off. A phone sees four buttons at once, none picked: Google Pay, PhonePe, PayTM, CRED (Razorpay drew only these of the apps tried). A computer gets the UPI QR. **Cards, net banking and wallets are no longer offered** (Vishnu: "show only UPI apps"); the payment page says "Pay with your UPI app", the app's chips name the four apps. Every website checkout (booking, reschedule fee, shop) and both app checkouts pass it; a test fails if a new one doesn't. Tried by injecting the exact object into the live checkout: phone (buttons, Google Pay opened, a back-out returns to the same list) and computer (QR).
- **Reschedule fee:** its checkout now fills in the patient's number; without it Razorpay first asked them to type it, a screen before the apps (found running the branch locally on the phone). The shop checkout still leaves it blank, since the shop pays.
- **Checked 1 Dec on the branch itself (local site on the Oppo, Razorpay test mode):** booking and reschedule send the setting and show the four buttons; Google Pay opened; Daily Ops' call works against Razorpay's API and counted its test data right (2 tried, 1 never paid). The app's exact options in phone Chrome posing as a WebView show the same four buttons.
- **Daily Ops alarm:** the fix leans on undocumented Razorpay behaviour, so `checkout_dropoffs` (high) fires when at least 5 people tried to pay in 7 days and more than half never got through. It asks Razorpay (failed attempts never reach our DB), only from the admin page, and stays quiet if Razorpay can't be reached. This week's real shape (~7 of 26) stays quiet.
- **Left out:** a patient whose only app is BHIM, Amazon Pay or another not on the four has no way to pay on a phone (no UPI ID / QR there); a phone still can't tell which of the four are installed, so tapping a missing one still hangs until Razorpay times out, but no longer loops on a pre-picked one.
- **Not checked:** the app's WebView (the phone's app is signed in as a hospital, and release builds can't be inspected); iPhone at all (this Mac's iOS 26.5 simulator runtime is missing). App ships in vc66 if built after #159 merges.

### 101. Three more from the "where do we get stuck" list (#4, #5, #2) 🟢 — LIVE 2026-12-02 (#400 → `6e23702`; #399 closed, carried by #400); app half of #5 and #2 LIVE in 1.16.0 / vc67 (app #163, 2026-12-05)
- **Why (Vishnu, 2026-12-02: "build every thing 5 and 4,2"):**
  **#4 Paying twice.** UPI looks failed, the patient taps Pay again, and the first payment completes through the webhook: two tokens, two charges. Only pass redemptions had a repeat guard.
  **#5 Booking for family.** A son pays from Hyderabad for his mother; every WhatsApp goes to his number, by design (`booked_for_mobile` is unverified). She arrives with nothing.
  **#2 left over from item 100.** A patient who came still sees a red "No Show" in My Bookings when the desk never tapped Call.
- **Built:** #4 create-order refuses a second token for the same person (the patient, or the same "someone else" name) with the same doctor or test, date and slot while the first is still active: a 409 before any money moves. #5 the token page's WhatsApp button becomes "Send ticket to <name>" and, on a computer, opens WhatsApp on that person's number; a phone's share sheet lets the payer pick them. #2 the My Bookings badge says "Not checked in" instead of "No Show".
- **#4 at verify too (gap 1, Vishnu: "fix gap 1"):** create-order alone missed the likeliest double payment. Checkout times out, the patient pays again and gets a token, then the bank approves the first payment late, and since item 76 verify captured any authorized payment, so the webhook booked a second token. Two quick Pay taps slipped past the same way. Now: (a) an authorized-only payment for a slot this person already holds is **not captured and not booked** (`confirm_order_paid(hold=…)`), so Razorpay returns it by itself, which works even while our refunds are blocked; (b) a payment already captured is caught under the provider lock and refunded in full (`reason='duplicate'`).
- **Left out:** an app build older than 76f sends no beneficiary name, so a family booking in the payer's own slot is refused at create-order, and on the webhook path it can be held or refunded as a duplicate. #5 a TokenWalla WhatsApp to the family member's number (unverified, and Meta wants their opt-in). #2 the staff ₹7 / influencer ₹5 for unrecorded visits (Vishnu's money call). App halves of #5 and #2 go in December's 2nd release.

### 98. A slot that closes while the patient is paying is still booked 🟢 — LIVE 2026-12-01 (#395 → `ced4ca7`, `/health/` checked 2026-12-02); app slot refresh merged (app #161), ships in December's 2nd release
- **Why (Vishnu, 2026-12-01):** he picked a slot close to its closing time, paid, and was told the slot was gone and "our team will refund you within 24 hours". The doctor page loads its slots once, so a slot crossing its booking cutoff (2h by default) still looks open; create-order let it through, then the cutoff passed while he was in the UPI app and verify refused and refunded it. The 24-hour line is the refund-failed branch, so that refund also failed (his own test payment, checked by him in Razorpay).
- **Decided (Vishnu):** book it anyway. Verify uses the Razorpay order's `created_at` (when Pay was tapped), not now, for the cutoff, until the slot actually starts. Capacity, leave and the booking window still apply. Server only, so installed apps get it with no release. An order with no `created_at` keeps the old rule.
- **Slots grey out as they close (Vishnu, same day):** the doctor, scan-centre and shop booking pages ask for their slots again every minute (`useVisiblePolling`, paused while the tab is hidden) and drop a picked slot that has closed. Only the doctor page has a test; the scan and shop pages copy its pattern.
- **Left out:** the paid reschedule fee keeps the old rule; the app's slot picker doesn't refresh yet (separate repo).

### 100. A patient who came is not told "no-show, no refund" because the desk never tapped Call 🟢 — LIVE 2026-12-02 (#400 → `6e23702`; #398 closed, carried by #400; backend only)
- **Why (found 2026-12-02, `/vishnu` "where do we get stuck"; Vishnu: "Build #2 now"):** most desks don't tap Call or Complete. At night `mark_daily_no_shows` turns every never-called token of the finished day into NO_SHOW and sends `booking_no_show`: "marked as a no-show because the token was not presented… No refund applies." A patient who paid, came and saw the doctor is told they didn't come.
- **Fix:** the sweep still marks the token NO_SHOW (payouts, pass credits and reports unchanged), but sends the push and WhatsApp only when that hospital used the queue that day: someone was called, completed or put on hold. A hospital that recorded nobody that day gets no message sent to its patients, and one log line per token.
- **Left out:** the status itself (a FULL doctor's payout reads NO_SHOW; changing it is a money decision); the staff ₹7 and influencer ₹5, which still need COMPLETED; a desk whose only action that day was tapping No-show by hand (it can't be told apart from the sweep's own rows, so it counts as quiet).

### 99. A paid reschedule fee is never kept for nothing 🟢 — LIVE 2026-12-02 (#396 → `87bafc6`, `/health/` → `87bafc69`; backend only, no app release)
- **Why (found 2026-12-02 hunting more "paid, then refused" bugs like 98):** two ways the ₹12 reschedule fee was taken and the patient got nothing.
  **A.** The booking stopped being Confirmed while the patient was in the UPI app (the desk called, completed or held it, or it was cancelled): verify answered 400 and kept the ₹12, no refund, no retry. The status was also read before the booking lock, so a change in between was missed.
  **B.** 98's rule (the cutoff is judged at the moment Pay was tapped) covered new bookings only. A reschedule slot that crossed its cutoff during payment was refused; the fee stays unused for a retry, but a patient who closes the page leaves it stuck, and the admin card's **Move token** retries the same closed slot.
- **Fix:** the status is checked once, under the booking lock; not Confirmed = refunded in full through `_refund_unfulfillable_booking` (same claim, idempotent on retry; still HTTP 400 so installed apps see what they saw). The reschedule's slot check gets the order's `created_at`, like 98. No API shape change beyond the additive `refunded` key, no migration, no app release.
- **Left out:** a slot that is full (not closed) still keeps the fee for a retry on another slot, as designed in item 15.
- **Proof:** `payments/tests_reschedule_refund_gaps.py` (+4), 3 red on `HEAD~1`; backend 1646 OK (3 skipped, zero `graph.facebook.com`), web 838.
- **Not seen:** a real refused reschedule. Like every refund path it only helps if Razorpay refunds work (see Now, 2 Dec block).
- **Also checked, nothing to do:** every refusal in `_handle_new_booking` after capture refunds; the one that doesn't, "Payment amount mismatch" (a price changed mid-checkout), shows on the admin Paid, no token card. Left as is.

