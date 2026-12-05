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
react-scripts test --watchAll=false` (1039). Web re-measured 2026-12-05 on `fix/refunds-owed` again: +4 (`HospitalStaff.search.test.js`: admin Hospital Staff's search finds a hospital by name, a person by name at their real rank, a phone typed with +91, and says when nothing matches), backend unchanged (no Python touched). Before that, both re-measured 2026-12-05 on `fix/refunds-owed` off `main` `036f6be` (ROADMAP 114): backend +21 (`payments/tests_refunds_owed.py` +11: Daily Ops flags only refunds Razorpay refused that are still owed, the admin list, Mark refunded adopts Razorpay's id or needs a note, is idempotent, never calls the gateway's refund, and a later retry refunds nothing; `payments/tests_daily_ops_health.py` +10: a stopped reminders cron (the no-show sweep's leftovers, quiet in the first hour after midnight) and WhatsApp failing for most sends in 24 hours) and web +5 (`PaidNoToken.refundsOwed.test.js`: the Refunds we owe section, Mark refunded with a note, a refusal keeps the row, Cancel sends nothing). Before that, both re-measured 2026-12-05 on `fix/practical-gaps` (`main` `88a7fd6` with #424 and #426 merged in, main then standing at 1831 and 1004): backend +69 over those (+3 and +7 are theirs; `bookings/tests_desk_remove.py` and `notifications/tests_reminder_walk_in.py`: the desk removes a wrongly added walk-in or self check-in token that is waiting, in progress or on hold, never an online booking, a finished one or one with a payment, pass, live-view purchase or paid move on it, a lost race is a 409, no message is sent, `can_remove` is on the desk queue only, reminders skip walk-ins; `doctors/tests_timing_change.py`: removing a slot or working day tells each future CONFIRMED or ON_HOLD booking on it once and lets it move free, never a walk-in, a past, cancelled or already-free one, the admin save does the same, `patients_told` is in the answer, garbled slots or days are refused and saved as nothing; `bookings/tests_admin_cancel.py`: the admin cancels any CONFIRMED booking with the patient's refund tiers, pass credit and race guard, a patient still can't cancel another's; ROADMAP 113) and web +23 (`Hdashboard.remove.test.js`, `Hdashboard.timingChange.test.js`, `Reports.cancel.test.js`: the Remove button and its refusal words, the "patients were told" toast, Cancel booking with its confirm, pass warning and the server's refund words). Before that, Backend re-measured 2026-12-05 on `fix/walkin-queue-arrival-order` off `main` `4859b6f`: +3 (`bookings/tests_walk_in_number.py` `QueueOrderTests`: a walk-in sits between the slots around the minute it was added, one added before the first slot is first in line, one added on a slot minute waits after that slot's patients; ROADMAP 111), web unchanged (no JS touched). Before that, both re-measured 2026-12-05 on `fix/closed-weekday-bookings` off `main` `4859b6f` (main then stood at 1831 after #427): backend +7 (`payments/tests_closed_day.py`: a doctor's or scan's closed weekday is refused at checkout before any money, refunded at verify, refused by the free reschedule, and marked `closed_day` + `full` by both slot-availability endpoints; empty `days` stays open every day; ROADMAP 112) and web +3 (main stood at 1004 after #425; `DoctorsDetails.closedDay.test.js`: the closed day is greyed out and can't be picked, no working days set means every day is open, the server's `closed_day` shows "Closed on this day"). Before that, Backend re-measured 2026-12-05 on `fix/name-rule-server` off `main`: +4 (`users/tests_name_rule.py`: sign-up refuses a name that is a number or starts with one, in plain words, and still takes "K. Ramesh", Telugu and Hindi names; Profile refuses changing a name to a number but never blocks an old one resent unchanged), web unchanged (no JS touched). Web re-measured 2026-12-05 on `fix/patient-google-back` off `main`: +2 (`hospital/Hlogin.google.test.js`: the patient Login page's Continue with Google is back, a patient lands on doctors and a hospital-linked account on the dashboard; #407 had removed it), backend unchanged (no Python touched). Both re-measured 2026-12-05 on `feat/insurance-gov-only` after merging `main` `1505a16` (follow-up to #420, which merged before its last commits): backend +1 (`hospitals/tests_insurance.py`: CMCHIS is accepted; the fixed list is the six government schemes) and web −1 (`insurance.test.js`: the private-insurer alias rows went and a hospital that types "Star Health, HDFC Ergo" in Other is found by "star health", "hdfc" and "star"; `InsuranceCard.test.js`: a private code saved earlier is not shown or sent back; ROADMAP 109). Before that, both re-measured 2026-12-05 on `feat/admin-called-tick` off `main` `ac2b5ba`: backend +4 (`payments/tests_admin_reports.py` `AdminCalledTickTests`: the admin's Called tick is saved with who and when and shown on Reports, untick clears, anything but true/false is a 400, a patient or hospital can neither set nor read it and it is never on `BookingSerializer` or My Bookings; ROADMAP 110) and web +4 (`Reports.called.test.js`: ticking saves at once and shows when and who, untick clears, a refused save unticks and shows the server's words, the All / Called / Not called filter with search). Before that, both re-measured 2026-12-05 on `claude/hospital-insurance-37e240` off `main` `d1f807f`: backend +11 (`hospitals/tests_insurance.py`: a hospital's insurance list defaults empty, is saved through the existing profile PATCH and `insurance_other` trimmed, an unknown or repeated code or a non-list is a plain 400 that saves nothing, an admin may edit it while another hospital, a patient and a stranger may not, it rides on the hospital and on every doctor as `hospital_insurance_*`, and the doctor list's query count does not grow; ROADMAP 109) and web +49 (`insurance.test.js`: the fifteen codes and plain labels, aliases incl. Telugu, Hindi, Kannada and Tamil Aarogyasri spellings, "star health" as one term; `Insurance.surfaces.test.js`: the search finds "aarogyasri", "ayushman", "star health", "aarogyasri kanti doctor" and the Other text, the Insurance filter lists only ticked schemes, the line on the doctor and hospital pages and nothing when empty; `InsuranceCard.test.js`, `Hospitals.insurance.test.js`: tick boxes save and show the server's refusal). Before that, backend re-measured 2026-12-05 on `feat/walkin-telugu-message` off `main` `017a7cf`: +7 (`notifications/tests_message_language.py`: a desk walk-in or self check-in WhatsApp goes in the hospital's `message_language`, default `en` sends as today, an online booking stays English, a failed translation is retried in English and logged sent, the code reaches Meta; ROADMAP 108), web unchanged (950, no JS touched). Before that, both re-measured 2026-12-05 on `feat/walkin-token-number`: backend +13 (`bookings/tests_walk_in_number.py`: a walk-in sent with no slot goes in the Walk-in line and is never full, a slot sent behaves as before incl. 409, a typed token number is saved and a blank one after a typed 15 gets 16, a number already given today (even a cancelled one) is 400 `number_taken`, a bad number is 400, walk-ins queue by day number and online order is unchanged; ROADMAP 107) and web ±0 (`WalkInForm.test.js`: no slot box, the optional Token number box sends `day_number` only when filled, blank sends no `slot`, the server's words show; the three slot / Add anyway tests went). Before that, both re-measured 2026-12-05 on `feat/admin-reports-walkins` off `main` `0bf7a6d`: backend +3 (`payments/tests_admin_reports.py` `AdminReportsWalkInTests`: walk-ins and self check-ins are left out of the list and the cards, `?kind=walkin` lists only them with a count per hospital, the day narrows those counts; ROADMAP 106) and web +2 (`Reports.walkin.test.js`: the Walk-ins button, the count, each hospital, who, the day buttons). Before that, both re-measured 2026-12-04 on `claude/hospital-booking-history-41bedb` off `main` `baa7e7d`: backend +26 (`bookings/tests_booking_history.py`: the hospital's booking history for any dates is read only by that hospital or an admin, a bad or over-a-year range is a plain 400, rows come in date then clock order, carry the register fields and never a payment id, order id or call note, the summary and refund-adjusted paid total, the 5000-row cap says `truncated`, and the query count does not grow with rows; ROADMAP 105) and web +14 (`BookingHistory.test.js`: Today / This week / This month / Pick dates ask the server for the right dates, the CSV is named for the dates with a BOM and quoting, a formula typed as a name is neutralised, Download is off when empty, a refusal shows the server's words; `Hdashboard.history.test.js`: the History tab). Before that, both re-measured 2026-12-04 on `claude/live-queue-slice2-c38752` after merging `main` `3e1d79f` (slice 1): backend +66 (`payments/tests_live_queue.py`: the ₹11 split is exactly ₹5.00 + ₹6.00, the flag off changes nothing, flag on a new ₹0 walk-in or self check-in has no live view while an online or Pass booking keeps it, one unlock per booking, a token cancelled or finished while paying is refunded ₹11, the webhook unlocks and never books, no staff ₹7 and `collected` unchanged, the hospital's ₹5 ledgered once then held and dropped after 30 days, `send_queue_advance` skips a locked token; ROADMAP 104 slice 2) and web +19 (`LiveQueueUnlock.test.js`, `Payouts.liveQueue.test.js`: the ₹11 card on My Bookings and the token page, Checkout on the server's order, a refusal shows the server's words). Before that, web re-measured 2026-12-04 on `feat/profile-pin-hint` off `main` `3e1d79f`: +4 (`SelfCheckinCard.test.js`: Profile warns when self check-in is on and the hospital has no map pin, for `on` and for an optional switch that is on, not when it is off or pinned, and clears when the pin is saved), backend unchanged (no Python touched). Before that, both re-measured 2026-12-04 on `claude/live-queue-slice1-bc2b25`, after the day number (ROADMAP 104): backend +7 (`bookings/tests_live_queue_slice1.py` `DayNumberTests`: walk-ins and self check-ins count 1, 2, 3 per doctor, restart each day, never reuse a cancelled number, stop at 500, online bookings get none, the TV shows the number) and web +7 (`DayNumber.test.js`, and one each in `Hdashboard.liveQueue`, `SelfCheckin` and `WalkInForm`). Before that, both re-measured 2026-12-04 on `claude/live-queue-slice1-bc2b25` off `main` `c9a036c`, with `main` `e07cfe8` (#408, the plan) merged in, backend 1689 and web 904: backend +26 (`hospitals/tests_tv.py`: a TV key shows only its own hospital with no name, mobile, age or booking id, the next numbers follow the queue's order, a new key kills the old one, a bad key is a 404, only the hospital or an admin manages its key, the QR target only while self check-in is open; `bookings/tests_live_queue_slice1.py`: a patient's age is saved, optional and refused out of range on self check-in and the walk-in, self check-in is refused beyond 200 m or with no location and passes at 150 m, no map pin means no self check-in; ROADMAP 104 slice 1) and web +20 (`TvScreen.test.js`, `TvLinkCard.test.js`, `SendBookingLink.test.js`: the `wa.me` address, `Hdashboard.liveQueue.test.js`, and the age and location cases in `SelfCheckin.test.js` and `WalkInForm.test.js`). Before that, backend re-measured 2026-12-03 on `chore/log-razorpay-http-errors` off `main` `0794cd7`: +2 (`payments/tests_http_error_log.py`: a failed Razorpay call logs its status, `x-request-id` and body and never the secret, a good call logs nothing; Razorpay ticket #22195552), web unchanged (no JS touched). Before that, both re-measured 2026-12-02 on `feat/admin-hospital-password` off `main` `1c079f8`: backend +6 (`hospitals/tests_admin_set_password.py`: an admin sets a hospital's password, the new one logs in and the old one doesn't, every device is signed out and Google unlinked, a lockout is lifted, a weak or blank one is refused, a hospital or patient can't; ROADMAP 103) and web +3 (`Hospitals.password.test.js`: the Password box sends only the password, a refusal keeps the text, Cancel sends nothing). Before that, backend re-measured Backend re-measured 2026-12-02 on `fix/hospital-staff-count-zero-rows` off `main` `f14c08d`: +1 (`payments/tests_incentive_leaderboard.py`: admin Hospital Staff no longer counts a ₹0 incentive row, so its bookings match Payouts), web unchanged (no JS touched). Before that, web re-measured 2026-12-02 on `fix/search-and-signup-typing` off `main` `87bafc6`, with `fix/stuck-list-4-5-2` (and `fix/no-show-message-quiet-desks`) merged in: +36 (`src/services/doctorSearch.test.js`: "skin doctor", "dentist", "gynic", "kanti doctor", "కంటి డాక్టర్", "दांत डॉक्टर" find their doctors, "ent" never finds "Dental" or an address "near…", "sugar" never a "General Hospital"; `src/services/personName.test.js`: "K. Ramesh" and Telugu names sign up; `phone.test.js`: a leading 0 is dropped; ROADMAP 102), backend 1654 as below (no Python touched here). Before that, both re-measured 2026-12-02 on `fix/stuck-list-4-5-2` off `main` `87bafc6`, with `fix/no-show-message-quiet-desks` merged in: backend +6 (`payments/tests_already_booked.py`: create-order refuses a second token for the same person in a slot they hold, the same family name too, not another person or a cancelled or finished token; `payments/tests_second_payment.py`: at verify a late-approved second payment is not captured or booked, a captured one is refunded in full, someone else's still books; ROADMAP 101 #4 and gap 1) and web +7 (`BookingToken.family.test.js`, two in `downloadTicket.share.test.js` and three in `MyBookings.shared.test.js`: a family booking's ticket goes to that person's WhatsApp, and a no-show reads Not checked in; #5, #2). Before that, backend re-measured 2026-12-02 on `fix/no-show-message-quiet-desks` off `main` `87bafc6`: +2 (`bookings/tests_mark_daily_no_shows.py` `QuietDeskTests`: the nightly sweep still marks a never-called token NO_SHOW but sends no message when that hospital called, completed or held nobody that day, and another hospital's or another day's activity doesn't count; ROADMAP 100), web unchanged. Before that, backend re-measured 2026-12-02 on `fix/reschedule-refund-gaps` off `main` `ced4ca7`: +4 (`payments/tests_reschedule_refund_gaps.py`: a paid reschedule of a booking completed or cancelled while the patient paid refunds the ₹12 once, and a reschedule slot that closed after Pay was tapped is still moved to; ROADMAP 99), web unchanged (no JS touched). Before that, both re-measured 2026-12-01 on `fix/book-slot-open-at-pay` off `main` `eafc966`: backend +4 (`payments/tests_slot_open_at_pay.py`: a slot that closed while the patient was paying is booked if it was open when they tapped Pay, refunded if Pay came after the cutoff or the slot has started, and an order with no creation time keeps the old rule; ROADMAP 98) and web +1 (`DoctorsDetails.refresh.test.js`: the doctor page asks for its slots again each minute, so a picked slot that closed greys out and is dropped). Before that, Both re-measured 2026-12-01 on `fix/upi-checkout-list` off `main`: backend +5 (`payments/tests_daily_ops.py` `CheckoutDropoffTests`: Daily Ops flags `checkout_dropoffs` when more than half of 5+ people who tried to pay this week never got through, quiet in an ordinary week, with too few people or Razorpay down, and only the admin page asks Razorpay) and web +4 (`Payment.bookedForOrder.test.js`: Checkout opens on the UPI app buttons, not one pre-picked app; `services/razorpay.test.js`: the setting is the app's same literal, every file that opens Razorpay passes it, and the booking and reschedule checkouts fill in the patient's number; ROADMAP 97). Before that, both re-measured 2026-12-01 on `feat/token-qr-whatsapp` off `main` `b3dfa9d`, then merged with `main` `7dc419b` (#390): backend +7 (`notifications/tests_confirmation_qr.py`: blank `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR` sends today's message, set it sends the scanner's JSON as the image, a failed QR send falls back, a priority seat keeps its wording, the PNG goes to Meta's media store by id, a failed upload or dev mode sends nothing; ROADMAP 96) and web +7 (`downloadTicket.share.test.js`: a phone shares the picture, a computer saves it and opens WhatsApp, the words; one each in `MyBookings.note.test.js` and `BookingToken.instructions.test.js`). Before that, both re-measured 2026-12-01 on `feat/influencer-coming-and-menu` off `main` `b3dfa9d`: backend +2 (`influencers/tests_onboarding.py`: `stats.coming` is ₹5 for each visit that can still earn and has no commission row, never a no-show, cancelled, refunded or ledgered one; login says `is_influencer`; and `users/tests_user_signups.py` plus `MyEarningsTests` now pin the clock to the 15th, since they failed every 1st of the month and the latter only ever passed in November) and web +5 (`Navbar.influencer.test.js`: Partner Dashboard in the menu; `Partner.test.js`: the Coming box, the user remembered as an influencer; `Influencers.test.js`: Coming ₹ on the admin card). Before that, both re-measured 2026-11-30 on `feat/admin-bookings-by-day` off `main` `7abeaf9`, then merged with `main` `9b0c65c`: backend +3 here and +7 from ROADMAP 94 (#386, whose count bump missed its squash: `hospitals/tests_approved_notice.py`, approve WhatsApps the hospital once, nothing while the template is blank, Daily Ops lists pending sign-ups), then +4 for call notes (`AdminCallNoteTests`: saved and shown on Reports, blank clears, too long or not text refused, a patient can neither write nor read it), so 1610 → 1624 (`payments/tests_admin_reports.py` `AdminReportsByDayTests`: `?date=` lists only that day and keeps the totals, a bad date is a 400, a patient is refused) and web +4 (`Reports.byDay.test.js`: Today / Tomorrow / Yesterday / All days and the date box ask the server, an empty day says so, both numbers are `tel:` links; `Reports.callNote.test.js` +4: Add note saves and shows it, Edit starts from the saved note and Cancel sends nothing, a failed save keeps the text with the server's words, search finds a note; ROADMAP 95). Before that, web re-measured 2026-11-30 on `feat/ui-clean-slice5` after merging `main` `8296241`: +5 for ROADMAP 89 slice 5 (`ADMIN/adminCleanLook.test.js`: Support lists admins from the paginated users answer, Hospital Staff and the incentive detail load the `po-*` styles, Hospitals shows the pending count without repeating it, the doctors and Shops tables are phone cards, no admin border on the old blue or graph paper), backend unchanged (no Python touched). Before that, web re-measured 2026-11-30 on `feat/ui-clean-slice4b` after merging `main` `68351a9`: +3 for ROADMAP 89 slice 4b (`DoctorsDetails.heading.test.js`: no hospital photo makes a short band and View on Map is an outline; `Payment.cleanLook.test.js`: Secured by Razorpay is one quiet line; `MyBookings.cleanLook.test.js`: Show / Download Token has a QR icon; `Payment.pass.test.js` now reads the FULL pass price in plain words), backend unchanged (no Python touched). Before that, web re-measured 2026-11-30 on `fix/phone-ui-home` after merging `main` `c0bbbe7`: +2 (`phoneLayout.home.test.js`: home's doctor cards cap the specialization at two lines with the full text as a tooltip, the footer's Google Play badge is its own line; ROADMAP 93), backend unchanged (no Python touched). Before that, web re-measured 2026-11-30 on `feat/ui-clean-slice4` after merging `main` `cc16a3b`: +5 for ROADMAP 89 slice 4a (`cleanLook4.test.js`: no public border on the old blue #B5D4F4, no graph-paper backgrounds, About and Contact draw icons not emoji, Terms and Refund wear the Privacy design), backend unchanged (no Python touched). Before that, web re-measured 2026-11-30 on `feat/ui-clean-slice3` after merging `main` `2eb983f`: +7 for ROADMAP 89 slice 3 (`hospital/queueScanner.cleanLook.test.js`: tinted queue headers, one blue day filter, no per-card Scan button, the reward pop never animates `transform`, 44px taps in the "Who handled" popup, StaffManager its own card with a scrolling table, no emoji in the scanner), backend unchanged (no Python touched). Before that, backend re-measured 2026-11-30 on `feat/front-desk-to-staff` off `main` `6f7a0b8`: +11 (`hospitals/tests_payee_to_staff.py`: migration 0023 copies a hospital's saved front-desk payee into Staff with the same name, UPI and phone, a hashed random PIN, the hospital's own fields untouched, nobody without a UPI, "Front desk" for no name, a bad or taken phone left blank, nobody added twice or run twice, each hospital only its own; `payments/tests_staff_pick.py`: the old payee's number is now allowed on a staff row, ROADMAP 92), web unchanged (no JS touched). Web re-measured 2026-11-30 on `feat/staff-only-incentive` off `main` `db18675`: −4 (the front-desk person's boxes left Payments and only the payout cycle stayed, ROADMAP 92: `HPayments.incentive.test.js`'s ten form tests became five: no name, UPI or WhatsApp box, the three cycles with the saved one pressed, Save payout cycle sends `incentive_frequency` alone, a failed save says so, nothing written until Save; `StaffIncentiveCard.test.js` +1: with staff added and no hospital UPI the card shows the figures; the queue card and Payments dashboard ask for staff, never a UPI), backend unchanged (no Python touched). Before that, both re-measured 2026-11-29 on `feat/staff-reschedule` off `main` `46085b9`: backend +14 (`bookings/tests_staff_reschedule.py`: the desk or admin moves a waiting patient free, the patient's waiver untouched, another hospital and a patient refused, the slot rules, a closed day refused, `moved_by`/`moved_at`, the patient told once after commit and never on a refusal; ROADMAP 91) and web +6 (`StaffRescheduleModal.test.js`, `Reports.reschedule.test.js`: only from today on, scans too, Moved by, a refusal clears on a new pick). Before that, Web re-measured 2026-11-28 on `feat/ui-clean-slice2` off `main` `f4d6fbe`: +12 for ROADMAP 89 slice 2 (`DoctorsDetails.cleanLook.test.js`: no slot legend or fill bars, no stats row, no font under 11px; `Payment.cleanLook.test.js`: fee parts as sub-rows, the clinic fee after the total, a real Apply button; `BookingToken.cleanLook.test.js`: Pay at the hospital as a main line, none when nothing is owed, no developer wording, no Basic Token row, the QR card without repeated details, and My Bookings' QR card still giving the full token to type), backend unchanged (no Python touched). Before that, web re-measured 2026-11-28 on `feat/ui-clean-slice1` (stacked on the 27 Nov wrap #365, off `main` `33824b7`): +13 for ROADMAP 89 slice 1 (`designTokens.test.js`: every `var()` used without a fallback is defined, DM Sans 600/700 loaded, every phone menu icon draws; `numberKeyboard.test.js`: the number pad on the login, sign-up and forgot-password mobile and OTP boxes; `AllDoctor.faces.test.js`: initials instead of an empty photo box, a ₹0 fee shown as ₹0 not ₹15, the shorter phone header; `AllDoctor.testResults.test.js`: a centre with no photo keeps its placeholder; `MyBookings.cleanLook.test.js`: a still green Confirmed, the toast wraps; `Partner.test.js`: no first-booking promise), backend unchanged (no Python touched). Before that, backend re-measured 2026-11-27 on `feat/influencer-paid-whatsapp` off `main` `95596e1`: +4 (`influencers/tests_admin.py` `PaidWhatsAppTests`: Mark paid WhatsApps the influencer even if opted out, with amount, visits, code, UPI or the bank account's last 4 and the UTR; a refused payment sends nothing; a failed or crashing send never undoes it), web unchanged (no JS touched). Before that, Web re-measured 2026-11-26 on `fix/dr-prefix-no-space` off `main` `8decf06`: +2 (`providerLabel.test.js`: a name typed "Dr.Keerthi S" is not prefixed again, "Drishti Rao" still is; the live site showed "Dr. Dr.Keerthi S"; `Hero.home.test.js`: its home-page card says "Dr.Keerthi S" with initials KS), backend unchanged (no Python touched). Before that, both re-measured 2026-11-26 on `feat/admin-user-signups` after merging `main` `9e8c654`: backend +11 (`users/tests_user_signups.py`: User Management's `joined` periods in Indian dates, `role`, the summary of who signed up, booked and used a promo code over every matching account not the page, `promo_count` and `date_joined` per row; an admin can't be blocked, not even yourself; ROADMAP 87b) and web +8 (`UserManagement.signups.test.js`: the cards, the period and Shop buttons asking the server, Joined and Promo, no Block on an admin, the 500 note, an older server without counts; one in `Adashboard.overview.test.js`: Overview's user cards are the server's totals). Before that, backend re-measured 2026-11-26 on `chore/drop-priority-old-price-fallback` off `main` `3b9a0d3`: −2 (`payments/tests_priority.py`: the old-price math test and the "neither price" verify test went with the fallback; the old-price verify test now says ₹85 is refused), web unchanged (no JS touched). Before that, both re-measured 2026-11-26 on `feat/admin-gaps` after merging `main` `deac158`: backend +2 (`payments/tests_admin_reports.py`: admin Reports' `collected` is booking payments taken online minus refunds, over the whole table, never an unpaid or failed one; ROADMAP 87) and web +10 (`Reports.mobile.test.js`: the patient's mobile and the payer's when someone else paid, search by either, the On Hold filter, the latest-500 note, the paid-after-refunds card and a dash from an older server; `Adashboard.overview.test.js`: an Overview link on every admin page, lit only there; `Settings.test.js`: no buttons that do nothing). Before that, both re-measured 2026-11-26 on `feat/priority-service-fee` off `main` `ee11189`: backend +6 (`payments/tests_priority.py`: every allowed priority fee adds a whole rupee and the hospital keeps all of it, the old fee + GST price, a pass visit skips the 5% so it never earns the staff ₹7, a shop still saves exactly ₹5, verify books an order opened at the old price and refuses a sum neither price explains; ROADMAP 86) and web +3 (`Hdashboard.priorityPrice.test.js`: the doctor form says what the hospital gets and what the patient pays for the saved fee, hidden while it is changed or off). Before that, web re-measured 2026-11-25 on `fix/doctor-available-label` after merging `main` `7782971`: +1 (`DoctorsDetails.heading.test.js`: an available doctor's pill says Available, never Available Today), backend unchanged (no Python touched). Before that, both re-measured 2026-11-25 on `feat/influencer-edit-code` off `main` `614d5b6`: backend +11 (`influencers/tests_change_code.py`: an influencer changes their code any time, live at once; the old code still gives ₹5 off and credits them, is never anyone else's, and can be taken back; uses carry over; format, blocked words and taken codes refused; pending may, rejected may not) and web +4 (`Partner.test.js`: Change code, its refusal, pending sees the code; `Influencers.test.js`: "Changed from"). Before that, Both re-measured 2026-11-24 on `fix/named-only-incentive-banner` off `main` `28a3f2c`: backend +1 (`payments/tests_staff_incentive.py`: `/hospitals/<pk>/incentive/` says `named_only`, following `STAFF_NAMED_ONLY`) and web +4 (`StaffIncentiveCard.test.js`: with named-only on, the queue card shows the figures when staff are added and asks for staff when nobody is, never for the hospital UPI; still asks for the UPI with the switch off; one in `StaffIncentiveDashboard.test.js`). Before that, both re-measured 2026-11-24 on `feat/nov24-gaps` after merging `main` `6aa7318`: backend +4 (`bookings/tests_queue_live.py`: a token booked for family gets a live link and the page shows no name; `bookings/tests_self_checkin.py`: each self check-in pushes the hospital, "Self check-in"; `influencers/tests.py`: the code check says how many bookings are left, nothing under the first-booking rule) and web +1 (`ShareQueue.test.js`: a family token's message names that person). Before that, both re-measured 2026-11-24 on `feat/incentive-live-2` off `main` `7f12338`: backend +23 (`DailyOpsMissedRunTests`: Daily Ops flags `staff_rewards_not_recorded` for a reward a nightly run should already have recorded, even with the doctor-ledger check quiet, not today's or last night's, and clears once recorded; `SavedRateAndMissedRunTests`: today's live figures and the desk toast price each visit at its saved rate, not the flag now, and are not counted twice once ledgered; the leaderboard says `run_missed` when a reward from before yesterday is still unrecorded, not for last night's late completions; `DailyListsAndAdminActionTests`: the hospital card's and My earnings' day lists include today at once, admin's incentive detail lists a waiting reward as WAITING outside the Payouts total, admin moves it before the nightly run, admin names a held reward through handled-by; `payments/tests_incentive_waiting.py`: a waiting reward gets the hospital card's next payout date while admin Payouts' due stays ledger-only; `LeaderboardHeldAndRankTests`: admin Hospital Staff shows rewards held for a name under `STAFF_NAMED_ONLY` with the last day to name them, whatever the period, naming one moves it to that person, nothing held while the switch is off, and just-completed rewards count in the ranking and the hospital header; and before that +4 (`payments/tests_incentive_waiting.py` `WaitingOnHospitalCardTests`: the hospital's incentive card counts a just-completed reward in This month and Waiting to be paid, per person too, and not twice after the nightly run; My earnings' Waiting to be paid does the same) and web +3 (`HospitalStaff.test.js`: the header's just-completed total, the needs-a-name warning, with "add staff" when there is nobody to name; Bookings and Name them open their lists; `IncentiveDetail.test.js`: a WAITING row can be moved; `UnnamedRewards.test.js`: `onNamed` after a save; the missed-run warning and its absence). Before that, both re-measured 2026-11-24 on `feat/incentive-live` after merging `main` `886a112`: backend +6 (`payments/tests_incentive_waiting.py`: a completed, credited reward shows on the admin Hospital Staff page and the person's My earnings before the nightly run, never one that will pay ₹0, a refunded or unfinished one, or an unnamed one while `STAFF_NAMED_ONLY` is on; Payouts' figures unchanged; ROADMAP 85d) and web +1 (`HospitalStaff.test.js`: the "just completed" line). Before that, backend re-measured 2026-11-24 on `feat/promo-five-uses` off `main` `b1172aa`: +1 (`users/tests_google_auth.py`: a shop's number linking Google is told it is a shop account, not a hospital one), web unchanged. Before that, both re-measured 2026-11-24 on `feat/nov24-batch` off `main` `8e138af`: backend +42 (`influencers/tests.py`: a code works on up to `INFLUENCER_CODE_USES` (5) bookings per patient per code, a cancelled one gives the use back, another code has its own five, booking for someone else counts their uses, each completed visit earns up to five commissions; the first-booking tests now pin it to 1; `SELF_CHECKIN` off / optional / on and an unknown value reading as off; `hospitals/tests_scan_center_visibility.py` `EmptyProviderHiddenTests`: the public list leaves out a hospital with no doctor or a centre with no test; `bookings/tests_self_checkin.py`: self check-in is off until switched on, offers only today's open slots, needs the OTP nonce, makes a password-less account and a login, one token per doctor per day, owes no payout; `bookings/tests_queue_live.py`: Share my queue's public page shows only the listed fields, a tampered or rescheduled link is done, the number only once the desk is live, a key only on the payer's own active visit) and web +32 (the partner dashboard's earning rule; the Profile card per `SELF_CHECKIN` mode; `RewardCard.test.js` and the queue/scanner reward card; `SelfCheckin.test.js`, `SelfCheckinCard.test.js`, the check-in poster and the Self check-in tag; `QueueLive.test.js`, `ShareQueue.test.js`, Share on My Bookings; "1 city"; no Create Admin tab). Before that, both re-measured 2026-11-23 on `feat/staff-named-only` after merging `feat/hide-promo-when-off` (itself on `main` with #335): backend +12 (`payments/tests_staff_named_only.py`: with `STAFF_NAMED_ONLY` off an unnamed booking still pays the hospital; on, it is held, listed at `/hospitals/<pk>/staff/unnamed/`, can be named on a later day, is paid to that person, and is dropped at ₹0 after 30 days; the queue and scan say the switch) and web +6 (`UnnamedRewards.test.js`: no main desk in the picker while on, the held list and naming one, the add-your-staff prompt; one in `Hdashboard.deskStaff.test.js`). Before that, both re-measured 2026-11-23 on `feat/hide-promo-when-off` after merging `main` (with #335): backend +2 (`influencers/tests.py` `PromoBoxFlagTests`: `/payment/pass/` says `promo_codes_enabled`, following `INFLUENCER_CODES_ENABLED`) and web +2 (`Payment.promo.test.js`: no promo box while codes are off, or from a server that doesn't say). Before that, both re-measured 2026-11-23 on `feat/otp-cooldown-ladder` off `main` `570ec0d`: backend +5 (`users/tests_otp_cooldown_ladder.py`: the wait between OTPs to one number goes 10s, 15s, 30s, then 60s, a correct code or an hour starts it over, a 429 says the seconds left as `retry_after`) and web +3 (`useOtpCooldown.test.js`: the Resend countdown shows the server's wait, 60s when an older server doesn't say). Before that, web re-measured 2026-11-21 on `feat/web-sentry` off `main` `9285f7f`: +10 (`src/services/sentry.test.js`: off without a DSN or outside a production build, no PII or tracing, no query string, Referer, user or console line leaves, a request that never reached the server is one grouped issue and a server answer is not; `errorReport.test.js`: the Sentry chunk loads only with a DSN and forwards nothing before it has; `api.sentry.test.js`: the API client hands every failure to it, a failed token refresh too), backend unchanged. Before that, backend re-measured 2026-11-21 on `feat/alert-on-every-5xx` off `main` `c6e3894`: +5 (`tokenwalla/tests_error_alerts.py`: every 5xx the API answers is logged where Sentry hears it, a 4xx is not, a crash is not sent twice, the query string never leaves), web unchanged (no JS touched). Before that, web re-measured 2026-11-21 on `fix/cross-check-refund-wording` off `main` `bde7bb5`: +2 (`src/ADMIN/Support.test.js`: the admin Support page shows the real support number, no made-up contacts; one in `MyBookings.cancelRefund.test.js`: the Cancel button never promises a refund), backend unchanged (an unused permission class deleted, no test touched it). Before that, web re-measured 2026-11-20 on `feat/clinic-text-near-slot` off `main` `718f94f`: +10 (`nearSlot.test.js` and `MyBookings.nearSlot.test.js`: "You're next! Head to the clinic" waits until the last 30 minutes before the slot, on My Bookings and the token page; ROADMAP 83), backend unchanged (no Python touched). Before that, web re-measured 2026-11-20 on `feat/doctor-name-urls` off `main` `7fc2d8a`: +8 (`doctorPath.test.js`: a doctor's page address is `/doctor/<name>-<id>`, the id comes off the end of an old or new link; `DoctorsDetails.nameUrl.test.js`: an old `/doctor/5` opens the doctor and moves to the name address, loading once; a drift test and an old-address-page test in `sitemapScript.test.js`), backend unchanged (no Python touched). Before that, backend re-measured 2026-11-20 on `fix/priority-on-message` off `main` `a6286ee`: +1 (`payments/tests_priority.py`: a refused doctor form's `message` says why, e.g. priority needs payout details, instead of a bare "Validation failed"), web unchanged (no JS touched). Before that, web re-measured 2026-11-20 on `fix/money-path-audit` after merging `main` `7e774bd`: +5 (`MyBookings.cancelRefund.test.js`: the cancel toast says the amount the server refunded, or that none was due, and joins the pass line; ROADMAP 83), backend unchanged at 1451. Before that, both re-measured 2026-11-20 on `feat/walk-in-flag` off `main` `32253b0`: backend +2 (`bookings/tests_walk_in.py` `WalkInFlagTests`: the queue's `walk_in_enabled` is false by default and true with `WALK_IN_ENABLED`; `tests_queue_window.py`'s helper now reads only the list values) and web +8 (`WalkInForm.test.js` restored from #202, `Hdashboard.walkInFlag.test.js`: Add walk-in shows only when the flag is on, never for an older server). Before that, backend re-measured 2026-11-20 on `fix/influencer-own-code` off `main` `36b310b`: +3 (`influencers/tests.py`: an influencer's own code, or a token booked for their number with it, is refused as `promo_own` at the code check and at create-order), web unchanged (no JS touched). Before that, Both re-measured 2026-11-20 on `feat/offer-prices` after merging `main` `63f17b9`: web +1 (`Payment.pass.test.js`: struck-out ₹35 and ₹55, ROADMAP 82), backend unchanged at 1446 (money numbers updated for ₹26, ₹40, shop and influencer ₹21). Before that, both re-measured 2026-11-20 on `feat/influencer-admin` (stacked on `feat/influencer-onboarding` on `feat/influencer-codes`): backend +22 (`influencers/tests_onboarding.py`: register and apply make a pending influencer with a code, a repeat mobile is refused, `me/` shows stats and no patient details, a patient can change only the payout details; `influencers/tests_admin.py`: admin only, approve and reject, a rejected code stops working, Mark paid settles every unpaid row once with the UTR, refuses an amount that changed (409), under ₹100 and a missing UTR) and web +14 (`src/influencer/Partner.test.js`: the private sign-up, login, apply and dashboard; `src/ADMIN/Influencers.test.js`: the cards, Approve, Reject asks first, Mark paid sends the amount on screen and the UTR). Before that, both re-measured 2026-11-20 on `feat/influencer-codes` off `main` `8213142`: backend +25 (`influencers/tests.py`: a first booking with a code is exactly ₹5.00 cheaper and never stacks with a shop or a pass, create-order refuses a bad, pending, repeat or flag-off code and tags only a good one, verify rebuilds the price from the tags and rejects a mismatch, the nightly step pays ₹5 once per patient and only for a completed, unrefunded visit; ROADMAP 82) and web +4 (`src/componets/Payment.promo.test.js`: the promo box, its saving, a refused code, removing it, a changed patient mobile voiding it). Before that, both re-measured 2026-11-19 on `fix/paid-patient-messages` off `main` `af2c3e2`: backend +10 (`payments/tests_refund_notice.py`: a refund made by the webhook or the admin Book button is pushed and WhatsApped to the patient once, a failed refund's "team will refund you" notice once a day however often the webhook retries, never when their own phone asked; the WhatsApp stays off until its template is approved; ROADMAP 76h) and web +4 (`src/componets/Payment.afterPay.test.js`: a slot-full 409 shows the server's refund words, any other failure after paying says payment received and not to pay again, with a My Bookings button; `PaidNoToken.test.js`: a row with no date says why there is no Book button). Before that, web re-measured 2026-11-19 on `feat/seo-doctor-fee-days` off `main` `92a4392`: +2 (`src/sitemapScript.test.js`: the pre-built doctor page shows the consultation fee and the days, hospital lines give each doctor's fee and days; ROADMAP 74b), backend unchanged at 1389 (no Python touched). Before that, both re-measured 2026-11-19 on `fix/webhook-gaps` off `main` `d4aa059`: backend +8 (+5 `WebhookRescheduleTests`: a reschedule order keeps what to move where, the webhook and the admin button move it, the phone's verify afterwards and at the same instant says already rescheduled; ROADMAP 76g) and web +3 (+1 `PaidNoToken.test.js`: Move token). Before 76g: backend +3 (`payments/tests_razorpay_webhook.py`: create-order saves book-for-someone-else in the notes, the webhook books and names that person, a phone verify landing at the same instant still fills in; ROADMAP 76f) and web +2 (`src/componets/Payment.bookedForOrder.test.js`: the other person rides on create-order, nobody when booking for yourself). Before that, backend re-measured 2026-11-19 on `feat/razorpay-webhook` off `main` `d277e30`: +13 (`payments/tests_razorpay_webhook.py`: a signed `order.paid` or `payment.authorized` books the payer's token from the order notes, the phone's verify before or after gets the same one token and fills in book-for-someone-else and booked_via once, a bad or missing signature and a blank secret do nothing, other events and reschedule orders are ignored, a gone slot is refunded, Razorpay down is a 502; ROADMAP 76e), web unchanged (no JS touched). Before that, both re-measured 2026-11-19 on `feat/paid-no-token-mark-done` off `main` `0f59aca`: backend +7 (`payments/tests_book_paid_no_token.py` `MarkDoneAndCountsTests`: Mark done takes a row off and counts it, twice counts once, admin only, Book token counts as done BOOKED or REFUNDED and a refused one doesn't, the open count leaves out an authorized payment; ROADMAP 76d) and web +3 (`src/ADMIN/PaidNoToken.test.js`: the open / done header, Mark done asks first and moves the count, Book token moves it too). Before that, both re-measured 2026-11-19 on `fix/admin-book-paid-no-token` after merging `main` `c6b6d64`: backend +9 (`payments/tests_book_paid_no_token.py`: create-order saves the date and slot in the order notes, the admin Book button makes the payer's token on them, a second press is idempotent, a passed slot is refunded, an order with no date is refused before any capture, admin only; verify logs its silent no-date refusal; ROADMAP 76c) and web +3 (`src/ADMIN/PaidNoToken.test.js`: the Book token button, its confirm, the server's answer). Before that, both re-measured 2026-11-19 on `feat/booked-via` off `main` `55c3ba2`: backend +6 (`bookings/tests_booked_via.py`: a token booked from the Android or iPhone app says app, a browser or no User-Agent says web, a front-desk walk-in says desk, admin Reports carries it; ROADMAP 80) and web +1 (`src/ADMIN/Reports.bookedVia.test.js`: the From column). Before that, backend re-measured 2026-11-18 on `fix/incentive-ledger-upi-recheck` after merging `main` `fcf57a4`: +8 (two in `payments/tests_staff_desk.py` `LedgerCreditsThePersonTests`: the payee's row, staff member or hospital, is locked before its UPI is re-read; `payments/tests_staff_desk.py` `RateStampedAtCompletionTests`: the staff incentive pays the rate stamped at completion, so a mid-day flag flip never re-prices finished visits, an earned booking with no UPI stays held, the auto-close cron stamps too, a pre-stamp booking follows the flag; and `payments/tests_staff_desk.py`: a UPI cleared between the nightly scan and the lock still holds the booking), web unchanged (no JS touched). Before that, both re-measured 2026-11-18 on `fix/my-bookings-queue-date-shop-cancel` off `main` `2a4fee9`: backend +4 (`bookings/tests_my_bookings_shop.py`: My Bookings names the shop that booked a token, null otherwise, no extra query per row) and web +5 (`src/componets/MyBookings.queueShop.test.js`: no queue position on a future token, a page left open past midnight moves to the new day, a shop booking says ask the shop instead of Cancel; ROADMAP 79). Before that, Both re-measured 2026-11-18 on `feat/doctor-note-on-ticket` off `main` `be428d5`: backend +1 (`shops/tests.py`: the shop slip's booking detail carries the doctor's note, read live) and web +9 (`src/services/downloadTicket.test.js`: the note is wrapped on the downloaded ticket, never cut; `MyBookings.note.test.js`: an upcoming token shows it and its Download carries it; one each in `BookingToken.instructions.test.js` and `shop.test.js`; ROADMAP 78). Before that, both re-measured 2026-11-17 on `feat/shared-family-bookings` off `main` `489be69`: backend +12 (`bookings/tests_my_bookings_offline_fee.py`: My Bookings carries `offline_doctor_fee`, "0.00" when paid in full online, null with no Payment row, no extra query per row; `bookings/tests_shared_bookings.py`: a token booked for someone else shows read-only on that number's My Bookings when asked with `?shared=1` (without it, installed apps see no change), a blank mobile matches nothing, only the payer can cancel/reschedule/see the receipt, the number is cleaned at booking; ROADMAP 77) and web +3 (`src/componets/MyBookings.shared.test.js`). Before that, both re-measured 2026-11-17 on `feat/admin-paid-no-token` off `main` `4380314`: backend +7 (`payments/tests_paid_no_token.py`: the admin list of payments Razorpay took with no token, admin only, booked/refunded/failed/just-paid left out, never writes; ROADMAP 76b) and web +3 (`src/ADMIN/PaidNoToken.test.js`). Before that, both re-measured 2026-11-17 on `fix/verify-captures-authorized` off `main` `13cc02e`: backend +6 (`payments/tests_verify_capture.py`: an authorized payment is captured at verify instead of refused, a lost race to auto-capture still counts, a failed capture raises so verify answers 502; ROADMAP 76) and web +4 (`src/services/verifyPayment.test.js`: verify is retried on a dropped connection or 5xx, never on a 4xx). Before that, backend re-measured 2026-11-17 on `claude/intelligent-pasteur-sdunup` off `main` `ce98a18`: +8 (`users/tests_otp_no_sms_numbers.py`: a store-review number in `OTP_NO_SMS_NUMBERS` is answered but never texted, spends no send cap and gets no code, so OTP verify and OTP login fail while its password works; every other number is still texted; ROADMAP 75), web unchanged (no JS touched). Before that, web re-measured 2026-11-17 on `feat/doctor-faces` off `main` `eed04a2`: +4 (`Hospitals.keywords.test.js`: the admin doctor form's keywords box and chips are saved; three in `searchKeywords.test.js`: a saved list with no trailing comma still gets chips, and a tap adds after it), before that +17 (`src/services/searchKeywords.test.js`, the app's keyword tests copied plus the specialization-first suggestions; `Hdashboard.keywords.test.js`: tap-to-add keyword chips on the doctor form are saved; one in `AllDoctor.faces.test.js`: hospitals' keywords in the search suggestions), before that +4 (`DoctorsDetails.mobileBar.test.js`: the phone bar's fee, Login / Select Time Slot / Pay & Book, the hospital's About after the booking card, the Closed tag under the time) and before that +1 (`AllDoctor.faces.test.js`: the doctor card's photo is framed on the face, the phone filter bar scrolls away), backend unchanged. Before that, web re-measured 2026-11-17 on `chore/bing-meta-tag`: +1 (`publicSeo.test.js`: the home page's `msvalidate.01` tag matches `BingSiteAuth.xml`), backend unchanged. Before that, web re-measured 2026-11-17 on `chore/bing-site-auth`: +1 (`publicSeo.test.js`: Bing's `BingSiteAuth.xml` ownership file), backend unchanged. Before that, web re-measured 2026-11-17 on `feat/crawlable-pages`, after ROADMAP 74's second half: +27 (`src/services/seoPages.test.js`: which specialty page each real specialization lands on, two doctors before a page; `CityDoctors.test.js`: specialty and hospital pages, the specialty chips, thin and unknown pages noindex; `sitemapScript.test.js`: specialty, hospital, static and scan-centre pages, no placeholder photo in the markup; `publicSeo.test.js`: the IndexNow key file, robots.txt). Before that, web re-measured 2026-11-16 on the same branch off `main` `faf0c0e`: +8 (`src/sitemapScript.test.js`: the pre-built doctor and city pages carry their own title, canonical, text and JSON-LD, none for test hospitals, a hospital's text can't inject markup, one `h1` each, the shell claims no canonical, `providerLabel` copy can't drift), backend unchanged (no Python touched). Before that, both re-measured 2026-11-16 on `feat/admin-hospital-staff` after merging `main` `6650f03`: backend +8 (`payments/tests_incentive_leaderboard.py`: admin only, staff ranked with paid and owed, hospitals ranked, refunded earns nothing, removed flagged, the week/month/all periods, a hospital with no staff still listed, rejected left out) and web +4 (`src/ADMIN/HospitalStaff.test.js`: the ranked cards, the period buttons, Manage staff opening the editor, the load error). Before that, both re-measured 2026-11-16 on `feat/medical-store` off `main` `9e4c104`: backend +2 (`shops/tests.py`: register stores the shop type, missing = stationery, a bad type refused; `me/` and the admin list return it) and web +4 (`shop.test.js`: the Stationery / Medical store picker sends it, the dashboard shows it, a medical store's Pay step says "Medical store discount"). Before that, both re-measured 2026-11-15 on `feat/shop-whatsapp` off `main` `394cbc1`: backend +18 (`shops/tests_whatsapp.py`: the shop's WhatsApp copy for Shop and Both and not Customer, sent even when the customer opted out, the custom number and the login fallback, the customer's refund line naming the shop, `whatsapp_to` bound in the order tags and read back at verify, the consent rules, the number's PATCH) and web +3 (`shop.test.js`: the Shop / Customer / Both radio and its consent gate, the dashboard's WhatsApp number card, the list's WhatsApp line). Before that, both re-measured 2026-11-14 on `feat/stationery-shop` off `main` `62bb939`: backend +27 (`shops/tests.py`: the exact ₹5.00 drop, flag off, pending shop refused, verify books on the customer, shop-only cancel) and web +12 (`src/shop/shop.test.js`, including a passed slot saying Closed). Before that, both re-measured 2026-11-14 on `fix/ui-audit-security-2026-11-14` off `main` `28fa6d8`: backend +12 (`tokenwalla/tests_slot_order.py`: slots come back in clock order; `tokenwalla/tests_admin_login_cap.py`: the Django admin login shares the five-try password cap; one counted tap per visitor per hour in `doctors/tests_popularity.py` and `scans/tests_scan_api.py`) and web +8 (`badgeColours.test.js`: the badge colour rules beat Bootstrap; `DoctorsDetails.heading.test.js`: the doctor's name is the `h1`, passed slots say Closed; one each in `PolicyPages.test.js` and `HPayments.incentive.test.js`). Before that, both re-measured 2026-11-13 on `feat/doctor-rank-bookings` off `main` `27004c6`: backend +1 (`doctors/tests_popularity.py`: `booking_count` counts completed visits only) and web +4 (`AllDoctor.ranking.test.js`: availability beats taps, taps break ties, a much-tapped doctor beats a new one with more experience, bookings lift a doctor). Before that, web re-measured 2026-11-12 on `docs/policy-pages-update` after merging `main`: +5 (`PolicyPages.test.js`: the About, Refund, Terms, Contact and Privacy pages state what the product really does and link the YouTube channel), backend unchanged (no Python touched). Before that, both re-measured 2026-11-12 on `feat/priority-amounts` after merging `main`: backend +2 (`payments/tests_priority.py`: the queue shows a priority seat's paid fee and the amount to collect, and the hospital push names both), web +2 (`Hdashboard.priorityMoney.test.js`). Before that, on `feat/earnings-periods`: backend +1 (`payments/tests_staff_desk.py`: My earnings period chips include today's live bookings), web +1 (`DeskStaffBar.test.js`: the period chips). Before that, backend re-measured 2026-11-11 on `fix/my-earnings-today` off `main`: +2 (`payments/tests_staff_desk.py`: My earnings counts today's started bookings live, and with the flag off counts them at ₹0), web unchanged (one existing test extended). Before that, backend re-measured 2026-11-11 on `feat/incentive-payout-days` off `main` `3a4966a`: −1 (`payments/tests_staff_incentive.py`: the four cycle-length tests became three for the fixed payout calendar — Thursday weekly, 1st + 15th, the 5th monthly), web unchanged. Before that, backend re-measured 2026-11-11 on `fix/doctor-list-leave-prefetch` off `main` `c22a46b`: +2 (`doctors/tests_list_queries.py`: the doctor list's query count no longer grows with doctors, leave days still future-only), web unchanged. Before that, re-measured 2026-11-10 after the 71c review fixes: +5 in `payments/tests_staff_pick.py`
(handled-by needs `staff_id`, a ₹4.75 rate isn't truncated, a staff number can't be the main payee's, a failed weekly send is retried, reassign refuses a payee with no UPI; Delete now always hides).
Before that, both re-measured 2026-11-10 on `feat/staff-pick-delete-payout-detail` after ROADMAP 71c: backend +9
(`payments/tests_staff_pick.py`: `earns_incentive` false while the flag is off and the ledger still writes ₹0 rows, `main_desk_name` on the queue and
scan GET, `PATCH /api/bookings/handled-by/<id>/`) and web +6 (the payee name and the 10 s Change in `Hdashboard.deskStaff` and `QRScanner`). Before that, both re-measured 2026-11-10 on the same branch after ROADMAP 71b: backend +9
(`payments/tests_staff_pick.py`: the desk's earns rule agrees with the nightly ledger, `earns_incentive`/`staff_picked`/`staff_today`,
reassign refuses a deleted person, the Monday WhatsApp summary) and web +3 (one-tap picker, no popup when already picked or not earning,
the toast). Before that, both re-measured 2026-11-10 on the same branch off `main`
`091a17b`: backend +17 (`payments/tests_staff_pick.py`: pick who handled a booking with no PIN, delete desk staff, the staff
mobile rule, admin incentive detail and reassign, ROADMAP 71) and web +12 (`Hdashboard.deskStaff`, `QRScanner`, `StaffManager`,
`IncentiveDetail`). Before that, both re-measured 2026-11-10 on `feat/staff-manage-everywhere` off `main`
`61653f0`: backend +5 (`payments/tests_staff_desk.py`: a desk staff mobile number is compulsory on add and edit, and
`MyEarningsTests` for `POST /hospitals/<pk>/staff/me/`) and web +5 (`StaffManager.test.js`: the PIN shown once and Reset
PIN; `DeskStaffBar.test.js`: the Manage / Add desk staff link and My earnings).
Before that, backend re-measured 2026-11-10 on
`feat/backend-sentry` after merging `main` `ae77e6d`: +1 for the Sentry privacy options
(`tokenwalla/tests_sentry.py`, ROADMAP 70), web unchanged (no JS touched). Before that, both re-measured 2026-11-10 on `feat/staff-incentive-multi` (stacked on `feat/staff-incentive-7`, after merging
`main` `32bc555`): backend +27 for ROADMAP 69 (`payments/tests_staff_desk.py`: staff management, PIN lockout, Complete stamps the
person, the ledger credits them, admin pays each person), web +13 (`DeskStaffBar`, `StaffManager`, `Hdashboard.deskStaff`,
`Payouts.staffPeople`). Before that, on `feat/staff-incentive-7`: backend +1 for the ₹7
rate (`payments/tests_staff_incentive.py`: a row written at the old ₹4.75 keeps it), web unchanged. Before that, on
`claude/reschedule-cap-12-image-cleanup-e3d96f` off `main` `206776f`: backend +21 for ROADMAP 68 (`payments/tests_reschedule_cap.py`: ₹12 and ₹5 accepted, the cap of 3 paid
reschedules at create-order and verify with its refund, `paid_reschedules_left`, My Bookings hiding tokens over 90 days;
`tokenwalla/tests_file_cleanup.py`: replaced or deleted doctor/scan photos leave storage), web +4
(`MyBookings.rescheduleCap.test.js`). Before that, web re-measured 2026-11-08 on `claude/vibrant-keller-xiv73a` off `main`
after #238: +1 (`HPayments.incentive.test.js`: the ₹4.75 line is conditional on the flag), backend unchanged (no Python
touched). Before that, both re-measured 2026-11-08 on `claude/vibrant-keller-xiv73a`
off `main` `0542a38`: backend +23 and web +11 for item 60's stranded follow-up landing (payout cycle, staff phone, the fuller
dashboard and "you've been paid" WhatsApp: `payments/tests_staff_incentive.py`, `StaffIncentiveDashboard.test.js`,
`HPayments.incentive.test.js`, `Payouts.incentives.test.js`). Before that, backend re-measured 2026-11-08 on `claude/vibrant-keller-xiv73a`
off `main` `12c6bb1`: +3 for ROADMAP 67 (`users/tests_login_otp_cap.py` `InactiveLoginTests`: a rejected hospital gets 403
and no session from `/api/auth/login/`), web unchanged (no JS touched). Before that, backend re-measured 2026-11-08 on `claude/vibrant-keller-xiv73a`
off `main` `1616250`: +3 in `payments/tests_staff_incentive.py` (the flag off writes the ₹0 row for a hospital with
no staff UPI too; with it on, no UPI still holds the money; 7 Nov never earns), web unchanged (no JS touched). Before that, both re-measured 2026-11-08 on `feat/doctor-photo-viewer` (#226)
after merging `main` `9891300`: backend +6 (`users/tests_booking_count.py`: the admin user list's
`booking_count`; `doctors/tests_hospital_mobile.py`: the read-only `hospital_mobile` on the doctor API) and
web +5 (`BookingToken.hospitalContact.test.js`, `DoctorPhoto.viewer.test.js`). Before that, backend re-measured 2026-11-08 on
`fix/notify-and-link-guards` (stacked on 66b and 66c) off `main` `586cb85`: +13 for ROADMAP 66d
(`notifications/tests_device_and_push_guards.py`: a rejected hospital's devices stop getting pushes,
register-device needs an Expo token and takes its role from the account;
`hospitals/tests_social_links.py`: social links must be http(s)), web unchanged (no JS touched).
Before that, both re-measured 2026-11-07 on
`claude/vibrant-keller-xiv73a` off `main` `3bbc846`: backend +14 for ROADMAP 65b
(`payments/tests_payout_change_flag.py`: payout account changes are stamped and reach the Payouts
row; `hospitals/tests_image_uploads.py`: hospital gallery, banner and logo must decode as images,
max 10 MB) and web +1 (`Payouts.changedBadge.test.js`). `hospitals/tests_photo_gallery.py`'s
`a_photo` now builds a real PNG. Before that, backend re-measured 2026-11-07 on
`claude/vibrant-keller-xiv73a` off `main` `dc80498`: +18 for ROADMAP 65a
(`doctors/tests_fee_validation.py`: no negative fee, slot size or experience, checkout refuses a
fee already saved negative, FULL collection needs a payout account on the doctor form and the
Payments screen; `scans/tests_full_needs_payout.py`: the same for scans), web unchanged (no JS touched).
Before that, both re-measured 2026-11-07 on
`claude/vibrant-keller-xiv73a` off `main` `a643352`: backend +18 for ROADMAP 64c
(`payments/tests_checkout_guards.py`: no booking a doctor away today or a provider at an inactive
facility, mark-paid refuses a changed amount, malformed verify bodies are 400s;
`bookings/tests_reschedule_absence_guards.py`: the absence refund is closed, and one Postgres-only
free-reschedule race test, skipped in CI — hence 3 skipped) and web +3 (`Payouts.markPaid.test.js`).
Before that, backend re-measured 2026-11-07 on
`claude/vibrant-keller-xiv73a` off `main` `7af5a1d`: +11 for ROADMAP 64b
(`bookings/tests_status_date_guards.py`: no-show and complete can't run ahead of the booking, and a
cancel racing a staff Complete ends cancelled with one refund; `payments/tests_pass.py`
`ConcurrentCancelTests` re-modelled for the status-first cancel, +1), web unchanged (no JS touched).
Before that, backend re-measured 2026-11-07 on
`claude/vibrant-keller-xiv73a` off `main` `ec0d863`: +6 for one outcome per payment, ROADMAP 64a
(`payments/tests_verify_claim.py`: a payment is booked or refunded, never both; a retried or failed
refund calls the gateway once), web unchanged (no JS touched). Before that, backend re-measured 2026-11-07 on
`claude/vibrant-keller-xiv73a` after merging `main` `46f296e`: +12 for auth hardening, ROADMAP 63
(`users/tests_login_otp_cap.py`: a wrong code through either login spends an OTP attempt, and the
user list's `page_size`; four more in `tokenwalla/tests_security.py` `AdminSetupTests`: create-admin
never touches an existing account and stops once an admin exists), web unchanged (no JS touched).
Before that, both re-measured 2026-11-07 on
`claude/festive-gates-vsq7s5` off `main` `05bd8cb`: backend +34 for Continue with
Google for hospital staff, ROADMAP 62 slice 2 (`users/tests_google_hospital.py`: adding a
link with the OTP, signing in, removing signs devices out, a reset unlinks) and web +18
(`GoogleStaffSignIn.test.js`, `Hlogin.google.test.js`, one more in `GoogleSignIn.test.js`).
Before that, both on `main` `41fd151`: backend +26 for Continue with
Google for patients, slice 1 (`users/tests_google_auth.py`: the ID-token gate, mobile + OTP
linking, the refusals) and web +10 (`GoogleSignIn.test.js`: the button, the
add-your-mobile popup). Before that, both on
`feat/doctor-leave-day` off `main` `448181f`: backend +18 for a doctor's leave day
(`doctors/tests_leave.py`: the endpoint, the day closed to booking and both reschedules, only that date flagged)
and web +8 (the On leave modal and chips in `Hdashboard.leave.test.js`, the patient-side text in
`DoctorsDetails.leave.test.js` and `MyBookings.leave.test.js`). Before that, on
`feat/staff-incentive` off `main` `1f7f8b5`: backend +38 (`payments/tests_staff_incentive.py`)
and web +18 (the dashboard card, the Payments payee fields, the admin Staff incentives
section) for the staff incentive, ROADMAP 60. Before that, backend re-measured 2026-10-30 on
`chore/failed-login-requester-log` off `main` `142a2e0`: +3 for the requester
IP and User-Agent on the patient and hospital failed-login lines
(`users/tests_otp_request_log.py`), web unchanged (no JS touched). Before
that, on `chore/otp-request-log-ip` off `main` `0d61ade`: +3 for the requester IP and
User-Agent on the OTP-sent log line (`users/tests_otp_request_log.py`), web
unchanged (no JS touched). Before that, on
`fix/otp-cooldown-eviction` off `main` `1b609e7`: +2 for the atomic OTP
cooldown claim (`users/tests_otp_cooldown_race.py`), web unchanged (no JS
touched). Before that, web re-measured 2026-10-29 on
`feat/clinic-qr-poster` off `main` `66979e2`: +11 for the clinic QR poster page
(`Poster.test.js` +8, `Hdashboard.poster.test.js` +3), backend unchanged (no
Python touched). Before that, backend re-measured 2026-10-27 on
`fix/free-reschedule-window` off `main` `4a09270`: +7 for the free reschedule's
date rules (`bookings/tests_free_reschedule.py`), web unchanged (no JS touched).
Before that, web re-measured 2026-10-26 on
`feat/city-intent-question` off `main` `8a0e04f`: +6 for the "what are you looking for"
question a city tap on the home page opens (`Hero.cityIntent.test.js`), backend
unchanged (no Python touched). Before that, on
`feat/remove-walkin-button` off `main` `f5aace8`: −5 for the front-desk "Add walk-in"
button and its form removed from the hospital queue (`WalkInForm.test.js`), backend
unchanged (no Python touched; `POST /api/bookings/walk-in/` stays for installed
apps). Before that, both re-measured 2026-10-26 on
`feat/book-ahead-window` after merging `main` `d8df857`: backend +21 and web +14
for the book-ahead window (`max_days_ahead`); main itself stood at 852 backend,
so the 847 here was already stale. Before that, web re-measured 2026-10-26 on
`feat/login-register-prompt` after merging `main` `928edb6`: +15 for the sign-up
popup on the login page (`Login.registerPrompt.test.js`), backend unchanged (no
Python touched). Before that, on `feat/home-redesign` off `main` `f075eab`: +8
for the redesigned home page (`Hero.home.test.js`: cities, hospitals, doctors,
and the claims it no longer makes), also with no Python touched. Before that,
re-measured 2026-10-25 on
`feat/city-doctor-pages` off `main` `c8a05f6`: +9 for the `/doctors/:city` page
(5) and the sitemap script (4), backend unchanged (no Python touched). Before
that, on `fix/seo-search-console` off `main` `9ee2a12`: +4 for the `public/`
search and share assets guard (`src/publicSeo.test.js`). Before that,
re-measured 2026-10-24 on
`fix/bulk-select-over-300` off `main` `1b506c5`: +5 for a selection over 300
sent in batches, backend unchanged (no Python touched). Before that, both
re-measured 2026-10-24 on
`feat/bulk-select-tests` off `main` `e56ea25`: backend +16 and web +15 for Select
mode on a centre's tests list (bulk edit, and bulk delete that hides what has
bookings). Before that, both re-measured 2026-10-24 on
`feat/doctor-instructions` off `main` `59c324c`: backend +8 and web +7 for the
doctor's instructions and a test's prep on the patient's token. Before that, both
measured on
`fix/delay-push-appid-dedupe` after merging `main` `0d65012`: backend 822 → 823
(+1 for the per-state delay panel id), web unchanged at 264. Before that, web
re-measured 2026-10-24 on
`feat/listing-test-results` off `main` `82307cd`: +9 (test results on the browse
page, and the centre page opening `?scan=`), backend unchanged (822, no Python
touched). Before that, on `feat/test-search-centre-page` off `main` `98d3e75`:
+10 (the test search box and synonyms field), backend unchanged. Before that, both
re-measured 2026-10-24 on `feat/dashboard-presets-queue-layout` off `main` `a6d047d`: web +10 here (the
All days / quick-hours buttons and the queue layout), backend unchanged (no Python
touched). Both lines had gone stale: main stood at 822 backend / 235 web, because
#179 and #180 (the CSV import is +66 backend) never bumped them. Before that they
were measured 2026-10-20 on
`feat/delay-reason-on-banner` off `main` `da2ef30` (756 backend: +5 for the stored
delay reason; web 205 → 206, +1 for the banner reason; before that web 204 → 205, +1 for the
Arrived-with-nobody-booked toast; #174 itself was +13 backend, +5 web:
the doctor-late timer, reason and Arrived; before that 738 / 199 on 2026-10-16, +11
backend and +5 web for the front-desk walk-in token, +3 web for scan auto-confirm).
The web number went 74 → 132 across #114, #116 and #118, none of which updated
this line; `/ship` says to bump it in the same PR precisely so it can't rot.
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
