# TokenWalla

Doctor-appointment booking with a live hospital queue. Django REST backend
(`backend/`) + Create React App frontend (`src/`). The mobile app is a
**separate repo** — any change to the `/api/payment/*` contract must be mirrored
there.

## ⚠️ This product is LIVE

Real patients hold tokens. Real money moves through Razorpay. Traffic is low
today, which buys room to make mistakes — it does not make them free. From
2026-08-09 onward this repo is in **production-ready mode**, and the rules below
are not suggestions.

**Never, from a session:**

- Touch the production database. No `railway run`, no `railway connect`, no
  `psql`. If something can only be diagnosed against prod, say so and hand it to
  Vishnu — don't improvise.
- Push to `main` or `develop`. Both deploy. Work on a feature branch, open a
  PR, let CI run the tests.
- Deploy. No `vercel --prod`, no deploy hooks. Merging is the deploy.

**Deployment is Railway + Vercel only. Render is gone** — don't reintroduce it,
and treat any older note mentioning a Render deploy hook as stale.
`.github/workflows/deploy.yml` is named for history but runs **tests only**;
Railway and Vercel each deploy off their own GitHub integration on a push to
`main`. Keep CI green — Railway's "Wait for CI" will hold a deploy back on a
red run.
- Put an `rzp_live_` key anywhere near local dev — it charges a real card on
  every test payment. Razorpay has no sandbox for live credentials.

`.claude/hooks/guard-production.py` blocks all of the above. If it fires, that's
the system working: surface it, don't route around it.

**The one carve-out: feature flags on Railway.** A session MAY set a variable
from the table below — and nothing else — when Vishnu says so **in the session,
naming the variable and the value**. It exists because these flags are the
product's off switches: the whole point of one is that flipping it is not a
deploy, and routing a kill switch through a PR is slower than the incident it's
there to stop.

| Flag | Off means |
|---|---|
| `PASS_ENABLED` | the Appointment Pass stops selling and stops redeeming |
| `STAFF_INCENTIVE_ENABLED` | no new incentive is earned; bookings completed while off are recorded at ₹0 |
| `SHOP_DISCOUNT_ENABLED` | shops pay the normal price; shop bookings still work |
| `WALK_IN_ENABLED` | the website's hospital queue hides *Add walk-in*; `POST /api/bookings/walk-in/` still answers installed apps. No money either way (a walk-in is ₹0) |
| `STAFF_NAMED_ONLY` | (off is today's behaviour) the desk picker offers "main desk" and a booking with nobody named pays the hospital's own UPI. ON holds that ₹7 until someone is named, up to 30 days, then drops it: every hospital with no staff added stops getting it (ROADMAP 85b) |
| `SELF_CHECKIN` | (`off`, the default) patients can't take a token at reception and Profile shows no switch. Not a boolean: `optional` lets each hospital switch it on in Profile, `on` gives it to every hospital with no switch. No money either way (a self check-in is a ₹0 token, ROADMAP 59) |
| `INFLUENCER_CODE_USES` | (a number, default `5`) how many bookings one patient may make with one influencer's code, ₹5 off each, and how many completed visits per patient earn that influencer ₹5. `1` is the original rule: a patient's first booking only, one commission per patient. Lower is the safe direction |
| `LIVE_QUEUE_PAID` | no ₹11 is sold and every ₹0 token keeps the free live view, as today. |

Every time, all four:

1. **One variable per change.** Read the current value back first and say what
   it is. If it already holds the target value, stop and say so.
2. **Show the change before applying it** — variable, old value, new value —
   and apply only on his go-ahead. Never a batch, never a second variable that
   may as well go along with it.
3. **Say which direction it is.** Off is the safe direction. Turning one ON
   starts real money moving, so name what that costs first, and if ROADMAP has
   an open question against the flag, quote it. Whether the budget is settled
   is his answer, not the session's.
4. **Record it in WORKLOG** with the timestamp and the value, the way
   2026-09-02 is recorded. A production change that exists only in a chat log
   didn't happen.

Everything outside that table is still a flat no from a session: secrets and
API keys, `DATABASE_URL`, `DEBUG`, `ALLOWED_HOSTS`, anything Razorpay, and
anything that triggers a deploy, a migration or a restart of its own accord.
Adding a row to the table is a deliberate edit to this file, as its own commit
— never something a session decides mid-task because a flag looked harmless.

The guard hook does **not** enforce this. It matches the three production
subcommands named above, not `railway variables`, so this section is the rule
and the hook is a backstop that happens not to cover it. (It matches command
*text*, so it also fires on prose that merely quotes those subcommands — a
false positive worth recognising rather than working around.)

**Migrations against live data.** Additive only — new nullable columns, new
tables. Never drop or rename a column that deployed code still reads. Railway
migrates and deploys as separate steps, so every migration must be safe to run
*before* the code that needs it. Real bookings, payments and ledger rows already
exist; a migration that assumes an empty table will corrupt them.

**The default is to do less.** When a change could be narrow or broad, take the
narrow one. When you're unsure whether something is safe, stop and ask — a
question costs a minute, a bad refund path costs a patient.

## The three repos

| Repo | Contains | Deploys to |
|---|---|---|
| **this one** (`tokenwalla`) | Django backend (`backend/`) + React website (`src/`) | Railway (API) + Vercel (web) |
| **mobile app** (`tokenwalla.app`) | Expo/React Native patient app | EAS build → stores |

The app is a **separate repo with its own release cycle**, and that asymmetry is
the single most common source of breakage: the website ships the moment a PR
merges, the app ships when someone builds and the stores approve it.

So: **the API is a contract, not an implementation detail.** Any change to
request shape, response shape, status values or error codes on `/api/payment/*`
or `/api/bookings/*` breaks installed apps that cannot be updated on your
schedule. Additive changes only; if a breaking change is unavoidable, version
the endpoint and keep the old one alive until the app release has rolled out.
Call it out explicitly in the PR — `/ship` checks for this.

**App release cadence (a rule, set by Vishnu 2026-10-10): build locally as
often as you like, release to production at most TWICE a calendar month.**
Local and test builds are unlimited: `expo start` / Expo web, the simulator,
`expo run:*`, and EAS `development` or `preview`. A production release is a
`production`-profile EAS build uploaded to the store. Never use that profile
to test, because its remote `autoIncrement` spends a versionCode even on a
failed build (vc48). Batch merged app fixes into the two releases. Before
starting one, count the month's releases in the tally in the app repo's
`RELEASING.md` and say the number. A third in the same month needs Vishnu's
explicit go-ahead in the session. Log every production build there, including
failed or unshipped ones.

## How we work

Sessions are ~3 hours. One slice per session, merged before it ends.

- `/start` — orient, pick the top ROADMAP item, agree the scope, cut a branch
- work the slice
- `/ship` — the pre-merge gate (tests, money paths, migrations, secrets, API contract)
- `/wrap` — update ROADMAP + WORKLOG, write tomorrow's first move
- `/red-check`, `/see-it` — the two building rules below, as steps; `/flag` — the
  Railway carve-out above; `/app-release` — a production app build
- `/fix <problem>` — root cause → fix → red-check → PR, reported in three lines
- `/vishnu <idea>` — decide it the way Vishnu would, plus whether it scales across India

### Building rules (set by Vishnu 2026-11-15)

Every new idea or change, before any code — `/idea` runs this on demand:

1. **Demand:** does it help get more hospitals or bookings? Say yes/no and why.
   A "no" is a nice-to-have, not a priority.
2. **Web + app:** does `tokenwalla.app` need a change too? Does the
   `/api/payment/*` or `/api/bookings/*` contract change?
3. **Money/safety:** does it touch payments, refunds, payouts, live data or a
   migration? Name the money rules above it goes near.
4. **Smallest slice:** the smallest version that proves the idea, and what is
   deliberately left out.

While building, before calling it done:

- **Red-check:** every fix or feature gets a test shown failing without the
  change and passing with it. Commit first, then red-check against `HEAD~1`
  — never swap old source in over uncommitted work.
- **See it:** any UI change is opened locally and screenshotted at desktop and
  phone width. Local backend has live WhatsApp/SMS creds: never press
  Call / Hold / No-show / Get OTP while checking.
- **Reuse before writing:** search the codebase for an existing helper or
  pattern first, and say what was reused.
- **Mobile-first UI:** every UI change works at phone width first — most
  patients and hospitals are on phones.
- **Plain-English text:** anything a patient or hospital sees is short, plain
  English, no jargon or error codes.
- **Small commits:** commit after each working step with a clear message, not
  one big commit at the end.
- **Full suite each time:** run the FULL backend and web suites before every
  commit, not just the touched tests.
- **Progress updates:** one line to Vishnu as each step finishes.
- **ROADMAP as you go:** update `ROADMAP.md` the moment the plan or scope
  changes, not only at `/wrap`.

**If a check fails, or an idea looks low value: stop and ask Vishnu.** Don't
warn-and-continue.

`ROADMAP.md` is the single source of truth for what's next. If a plan lives in a
chat message and not in ROADMAP.md, it doesn't exist — tomorrow's session won't
see it.

## Payments

**Gateway: Razorpay.** (The project ran on Cashfree from 2026-07-29 to
2026-08-05 and was reverted; Cashfree is fully removed. Don't reintroduce it.)

- `backend/payments/razorpay_utils.py` is the ONLY place that talks to the
  gateway. It imports no models, so it's safe to import anywhere.
- **Verification is server-side.** We deliberately ignore the signature Razorpay
  Checkout hands the browser: `confirm_order_paid(order_id)` re-fetches the order
  and its payments and looks for a `captured` one. `/api/payment/verify/` takes
  only `{ order_id }`. Never add client-signature trust back.
- **The Razorpay webhook also makes the token** (`/api/payment/razorpay-webhook/`, ROADMAP 76e),
  so a paid patient no longer depends on their phone calling `/verify/`. It is signed with
  `RAZORPAY_WEBHOOK_SECRET` (blank = it does nothing) and books only through `_book_from_notes`
  → `verify_order`, as the payer. Keep it that way: a second booking path would drift from verify.
- **The client is never trusted for an amount.** Prices come from
  `payments/fees.py`; `/verify/` recomputes the split and rejects a mismatch.
  The doctor and payer are bound to the server-written order tags, not to what
  the client re-sends.
- Money is **rupee `Decimal`** everywhere internally. Paise conversion happens
  only inside `razorpay_utils.py` at the API boundary.
- Razorpay refunds are keyed by **payment id**, not order id.

### Doctor payouts are MANUAL — and this is deliberate

**This is the chosen design, not a missing feature.** Do not propose automating
it, do not add a payout API, do not reintroduce RazorpayX. Any older note
calling automated payouts a priority is stale — it lost.

The money path is: patient pays → **Razorpay settles to TokenWalla** → Vishnu
pays each doctor from the **Slice current account** → the payment is recorded in
the admin. A human sits in the middle on purpose: at this stage Vishnu wants
eyes on every rupee daily — sales, who's owed, whether anything looks wrong —
and an automated payout removes the one checkpoint that catches a bad number
before it leaves the bank.

Revisit around **October 2026**, only once the daily numbers are boring and
Vishnu says so explicitly. Until then, treat automation as out of scope.

There is no payout API call anywhere, and no payout keys or webhooks to
configure. Staff wire the money from TokenWalla's own bank account, then record
it:

1. `manage.py run_daily_payouts` (cron) writes `DoctorLedger` rows for newly
   completed bookings. It does not move money.
2. Admin opens `/Adashboard/payouts` (`src/ADMIN/Payouts.js`) to see who is owed.
3. Mark Paid → `POST /api/payment/payouts/mark-paid/` batches that doctor's
   ledger rows into a `PayoutBatch(PROCESSED)` and flips the bookings to
   payout-PAID. `razorpay_payout_id` stores a hand-entered UTR, not a gateway id.

`payments/payout_utils.py` answers only *who* gets paid (`payout_target` — a
salaried doctor's money goes to their hospital) and *on which rail*
(`choose_mode`).

### Money rules that must not be broken

- **TokenWalla charges the PATIENT only.** Never bill or deduct from a hospital
  or doctor. Our revenue is the service fee (platform + gateway + GST); the
  doctor's payout is the full online consultation fee.
- The doctor's consultation fee is a healthcare service and is **GST-exempt** —
  GST applies only to (platform_fee + gateway_fee), plus a priority fee when
  one was bought (below).
- **Priority booking** (decided 2026-10-13, ROADMAP 46): a hospital may set
  `Doctor.priority_fee` (₹20–₹200, 0 = off) for a patient to be called first
  in their slot, capped at `priority_per_slot`. The fee is the **provider's**,
  paid out in full: `fees.py` folds it into `doctor_fee`, the amount owed to
  the provider, so payouts, refund tiers and `CANCELLATION_RETAINED` handle it
  untouched — which is also why a `SERVICE_ONLY` doctor selling priority is
  owed a payout and must have payout details to switch it on. Unlike the
  consultation fee it is **GST-taxable**: 18% on top, charged to the patient,
  filed by TokenWalla (`Payment.priority_fee` keeps the split for the
  receipt). A booking that paid for priority keeps it on reschedule and can
  always move, even after the hospital switches priority off. **TokenWalla adds
  5% on top** (`PRIORITY_SERVICE_RATE`, 2026-11-26, ROADMAP 86), charged to the
  patient, never taken from the provider's fee: the seat's add-on (fee + 5% +
  GST) is rounded to a whole rupee and our part joins `platform_fee`. **Not on
  a pass visit** (`PASS_REDEEM`): there it stays fee + GST, because the pass
  waives our service fee and `platform_fee > 0` is the staff ₹7 rule.
- **Collecting the consultation fee online is opt-in.** Only an explicit
  `Doctor.payment_collection_mode == 'FULL'` does it; blank, missing, unknown or
  never-chosen all price as `SERVICE_ONLY` (patient pays the service fee online,
  settles the consultation fee at the clinic, and no payout is owed). One place
  decides this — `payments/fees.py`: `service_only = (collection_mode != FULL)`.
  Never make `FULL` a default or a fallback: it would have us holding a doctor's
  money with no payout account on file. Migration `0011` reset every legacy row
  once, so a `FULL` row now means someone actually chose it. Test fixtures that
  mean "collect the full fee" must pass `payment_collection_mode='FULL'`.
  (Exception: `/verify/` still falls back to `FULL` for an order whose tags
  predate the field, so a legacy in-flight order reconciles instead of being
  rejected after capture.)
- **The Appointment Pass** (`PASS_ENABLED`, ₹40 / 2 visits / 30 days since 2026-11-20, was ₹35) waives the
  SERVICE fee only, never a consultation fee, and **`pass_eligible` is
  universal — every `collection_mode` qualifies** (changed 2026-09-07; a
  `FULL` doctor was refused in v1 because that made a redemption always a ₹0
  booking with no gateway call and no payout owed). At a `SERVICE_ONLY`
  provider it still is exactly that. At a `FULL` provider a redemption is a
  **second, paid redemption path**: the consultation fee is charged through
  the normal Razorpay checkout for `doctor_fee` alone (order tag `pass:
  'redeem'`, priced by `compute_fee_breakdown(..., PASS_REDEEM)`), never the
  ₹0 `RedeemPassView` — that endpoint still refuses a `FULL` doctor outright
  and points the client at checkout instead. Money already captured there
  means a pass that turns out to be gone by verify time (spent elsewhere,
  expired, voided) is refunded, not just refused — see the `PassUnavailable`
  branch in `_handle_new_booking` that checks `payment_id` before deciding
  which. A credit is taken inside the booking transaction under
  `select_for_update()`, never before it, in both paths. Cancelling a redeemed
  visit returns the credit; cancelling the booking that BOUGHT the pass voids
  the remaining credits, because that money is refunded — remove that and the
  pass is free money.
- **A pass purchase only refunds what nobody has spent** (`refunds.
  unused_pass_share`). ₹35 buys two visits' service fee, so refunding the whole
  tier while the free visit still stands pays back money for a visit we are
  still going to deliver — buy, redeem, cancel the paid one, keep the free one.
  The pool scales by `unused ÷ total_bookings`; a CANCELLED sibling is not
  consumed, a NO_SHOW is. Don't "simplify" this back to the flat platform fee.
- **A `SERVICE_ONLY` pass visit costs ₹0 — a `FULL` one still costs the
  consultation fee — so the refund line alone is never the whole story either
  way.** Cancellation push and WhatsApp both take `pass_result` and render
  `pass_utils.cancellation_line` alongside whatever `refund_info` says; without
  the pass line a `SERVICE_ONLY` cancellation is told "No refund was due on
  this booking" and nothing about the credit going back, and a `FULL` one is
  told about the consultation-fee refund but not that the visit is back on the
  pass. Both notification functions already combine the two lines when both
  apply — that generic handling is why the `FULL` paid-redemption path needed
  no changes here.
- **The stationery-shop discount** (ROADMAP 72, `SHOP_DISCOUNT_ENABLED`) is
  ₹5.00 off the TOTAL, taken from TokenWalla's own platform fee only
  (`SHOP_PLATFORM_DISCOUNT` ₹4.23 before GST) — never the doctor's fee or
  payout. Only an approved (`active`) shop gets it; the price is bound in the
  order tags (`shop: '1'`) and rebuilt at verify. A patient can't cancel a shop
  booking (`code: 'shop_booking'`) because the refund goes to the shop that paid.
  The shop picks per booking who gets WhatsApp (`wa_to` tag → `Booking.shop_whatsapp`,
  ROADMAP 72b): its copy of the confirmation and cancellation is sent whatever the
  customer's `whatsapp_opt_in` is, and the customer's cancellation line says the
  refund goes back to the shop.
- **Influencer promo codes** (ROADMAP 81, `INFLUENCER_CODES_ENABLED`, default off): a patient's booking with an
  approved influencer's code is ₹5.00 off the TOTAL, on up to `INFLUENCER_CODE_USES` (5) bookings per patient per code (2026-11-24; was the first booking only), taken from TokenWalla's own platform fee only
  (`INFLUENCER_PLATFORM_DISCOUNT` ₹4.24 before GST) — never the doctor's fee or payout. The code is judged on the
  server (`influencers/utils.py: promo_problem`) at create-order, written into the order tags (`influencer`) and
  rebuilt at verify; it never stacks with a shop discount or a pass, and an influencer can't use their own code (`promo_own`: they'd get ₹5 off and earn ₹5 on one visit). An influencer may change their code any time on `/partner` (`POST /api/influencers/me/code/`); the old code keeps working for them and is never given to anyone else (`InfluencerOldCode`), because everything keys on the influencer id, never the code text. The influencer earns `INFLUENCER_COMMISSION`
  (₹5) only when the visit is COMPLETED (`run_daily_payouts` step 5, one `InfluencerCommission` per booking, at most
  `INFLUENCER_CODE_USES` per patient per influencer), so a cancelled, no-show or refunded booking earns nothing and needs no clawback. Paid by hand, never
  through `DoctorLedger`.
  The influencer registers at the private `/partner` page (not linked anywhere, noindex, not in robots.txt), as an ordinary
  patient account plus an `Influencer` profile that stays `pending` until Vishnu approves it on the admin Influencers page.
  Payouts are by hand, minimum ₹100: **Mark paid** (`POST /api/influencers/payouts/mark-paid/`) re-sums the unpaid
  commissions under `select_for_update()`, refuses an amount that no longer matches (409) or a total under ₹100, needs a UTR,
  and stamps `paid_at` and `utr` on every row it settled, so a second tap pays nothing.
- Gateway fee and GST are **never refunded** (the gateway doesn't return them).
- **A late cancellation's unrefunded provider fee is the provider's**
  (decided 2026-10-10, ROADMAP 35). A `FULL` booking cancelled inside the
  refund tiers refunds `pct × fee`; the other `(1 − pct) × fee`, all of it
  under the 2h cutoff, is ledgered to the provider by `run_daily_payouts` as
  `CANCELLATION_RETAINED`, never kept by TokenWalla. Mark-paid settles a booking
  on any `DoctorLedger.EARNINGS` row.
- Idempotency and locking on the money paths are load-bearing. `Payment` has a
  partial unique index on non-blank `payment_id`; refunds, absence adjustments,
  ledger writes and mark-paid all re-check under `select_for_update()`. Preserve
  these when editing.

## Testing

`cd backend && python manage.py test` (1931 tests, 3 skipped) and `CI=true npx
react-scripts test --watchAll=false` (1040), as of #430 on 2026-12-05. When a PR
moves either number, change it here in the same PR — `/ship` checks, because a
stale baseline defeats the check. The per-PR history of how they got here lives
in `git log -p -- CLAUDE.md`; don't rebuild it in this file.

Payment changes must keep `payments/tests_payments.py`,
`payments/tests_pass.py` and `payments/tests_integration.py` green — they cover the fee math, refund
tiers, the manual-payout flow, and the order-binding/idempotency regressions.

CI (`.github/workflows/deploy.yml`) runs **tests only** and runs on
`pull_request`, so a PR is gated before it lands. It also gates on
`makemigrations --check`.

### Four traps that have already cost a session

**1. Every `threading.Thread` in a view is a test-isolation hazard.** Views fire
WhatsApp + push on a **background thread** that opens its own DB connection and
outlives the test. Against Django's shared-cache in-memory SQLite it then
collides with a LATER, UNRELATED test's first write and fails it with
`database table is locked`. It reproduces about one run in four, on a different
test each time, so a single green run proves nothing.

There are seven such threads. Any test that reaches one must patch it — and note
the `_whatsapp_async` row has grown twice. On 2026-08-16 the **call** and
**QR scan** endpoints started firing one (queue-advance WhatsApp), and on
2026-10-16 the front-desk **walk-in** endpoint did (its confirmation). A
test of any of them that previously needed no patch does now. The sender writes a `WhatsAppLog` row, so
the thread does a **DB write**, which is the flake, with or without a token:

| Fires on | Patch |
|---|---|
| booking through `/verify/`, the admin Book button or the Razorpay webhook | `payments.views._dispatch_booking_notifications` |
| a refund the webhook or admin Book button made (added 2026-11-19, ROADMAP 76h) | `payments.views._notify_payment_refunded` |
| `/api/payment/payouts/mark-paid/` | `payments.views._notify_doctor_payout_async` |
| doctor toggled to unavailable | `doctors.views._notify_doctor_unavailable` |
| booking cancel / hold / no-show / **call** / **QR scan** / **walk-in** (added 2026-10-16) / **staff reschedule** (2026-11-29, on commit) | `bookings.views._whatsapp_async` |
| **scan report upload** (added 2026-08-18) | `scans.views._notify_report_ready_async` |
| **doctor delay set** (added 2026-09-07, `set-delay`) and **doctor arrived** (2026-10-20, `arrived`, same function) | `doctors.views._dispatch_doctor_delay_notifications` |

```python
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
```

The tell in a verbose log is a `graph.facebook.com` proxy error, or a
`push_to_hospital(N) failed` line, attributed to a test that has nothing to do
with the feature — the thread's output lands on whichever test is running when
it finishes, so the *reported* test is never the offender. **The check that
actually proves it: `manage.py test -v 2` with zero `graph.facebook.com` lines.**
A live outbound call during the suite means a thread escaped.

**2. Never hard-code a date in a test.** `payments/tests_integration.py` had
`'2026-08-01'` literals that silently rotted into the past and then started
failing the 2h booking cutoff. Compute dates from `timezone.localdate()`.

**3. Never let a test depend on the time of day.** A cutoff test using today's
date with an `09:00 AM` slot passed at 23:00 and failed at 01:00. Pin the clock
instead: `@mock.patch('tokenwalla.utils.timezone.now')`.

**4b. The test suite must never touch Cloudinary.** With the Cloudinary backend
configured, ANY test that saves a `FileField`/`ImageField` makes a live outbound
upload — writing real files into the **production media store**, failing without
network, and failing again on Cloudinary's own content validation (a fake PDF
fixture comes back "Invalid PDF"). `settings.py` now forces
`FileSystemStorage` into a temp `MEDIA_ROOT` under `manage.py test`, the same
way it forces LocMemCache. Found 2026-08-18 building scan reports, the first
feature to upload a file from a test. Don't undo it, and don't add a storage
override that reads an env var.

**4. Don't add `TransactionTestCase` to this suite.** Its teardown truncates
every table, which is a lot of destructive machinery against the shared-cache
SQLite test DB. Simulate "outside a transaction" by patching the connection.
True-concurrency tests genuinely need Postgres and are `skipUnless`'d — they do
not run in CI, so a row-lock guarantee is code review plus a manual
`DATABASE_URL=postgres://...` run, not something CI proves.

## Rate limiting and the OTP caps

The OTP attempt cap and the daily SMS-send cap are counted in the **database**
(`users.RateCounter.bump()`, under `select_for_update()`), not the cache.

`cache.incr()` is only atomic on Redis — `DatabaseCache` inherits
`BaseCache.incr`, a read-modify-write. That was harmless when gunicorn ran one
sync worker and requests were strictly serialised, but the worker/thread change
(3 × 4) makes twelve requests concurrent, and parallel guesses could each read
the same count before any wrote back. These caps are a security control; they
must not weaken because an env var changed the cache backend. Don't move them
back into the cache, and don't assume `cache.incr` is atomic anywhere else.

Two behaviours that look like bugs and aren't: the window rolls from the FIRST
event (so hammering the endpoint can't hold your own counter open), and a
successful login clears the attempt counter but deliberately NOT the daily send
cap (resetting the spend ceiling on login would make flooding free again).

## Hospital sessions (signed-in devices)

Every hospital login opens a `users.LoginSession`, and its id rides in the
JWTs as the `sid` claim. `StatusAwareJWTAuthentication` refuses a token whose
session is revoked: one PK lookup per hospital request. Patients and admins
carry no `sid` and skip it. **Mint hospital tokens only through
`users.sessions.issue_tokens(user, request)`.** A hospital token from
`RefreshToken.for_user()` has no `sid`, and `/auth/token/refresh/` refuses
those on purpose (that's what forced the one-time re-login when this shipped,
#146), so that device would be thrown out every 24h. End sessions through
`revoke_sessions()`: it also deletes the device's `DeviceToken` rows, because
a signed-out device must stop getting pushes that carry patient names. Tests
may still put `RefreshToken.for_user(hospital).access_token` on a request,
because a no-`sid` *access* token is accepted.

## Local dev gotchas

`backend/.env` is gitignored and read by python-decouple, which keeps the **last**
value of a duplicated key. A stray second `DEBUG=False` therefore switches on
`SECURE_SSL_REDIRECT` and makes every `http://127.0.0.1:8000` call 301 to an
https:// the dev server can't answer — the site and the API both look broken for
reasons that aren't in the code. `DEBUG=False` belongs on Railway only. (The test
suite is insulated from this: `settings.py` forces the redirect off under
`manage.py test`.) runserver reloads on `.py` edits but **not** on `.env` ones —
`touch backend/tokenwalla/settings.py` to make it re-read.

Local checkout needs the `rzp_test_` key pair. An `rzp_live_` key in `.env`
charges a real card on every test payment — Razorpay has no sandbox for live
credentials.

**Redis is opt-in, and deliberately not switched on by `REDIS_URL`.** That
variable defaulted to `redis://localhost:6379/0` and was read but never used, so
the stale value is already sitting in local `.env` files pointing at a Redis
nobody runs. Keying the cache backend off it would send every throttled request
— which is all of them — at a dead connection, and the site would look broken
for a reason that isn't in the code. So the cache uses Redis only when
`USE_REDIS_CACHE=True` *and* `REDIS_URL` is set; otherwise it falls back to the
database cache table, which needs nothing running. Set the flag on Railway once
a Redis addon is attached, never locally. (The test suite forces LocMemCache
regardless, so a developer with Redis configured doesn't get cross-test bleed.)
