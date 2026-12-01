# WhatsApp Message Templates — submission guide

TokenWalla sends business-initiated WhatsApp messages through Meta's **WhatsApp
Cloud API**. Every such message must use a **pre-approved template**. This file
is the source of truth for the exact text to submit in **Meta Business Manager →
WhatsApp Manager → Message templates → Create template**.

The template **name** and **language** must match the values the backend sends
(see `tokenwalla/settings.py` → `WHATSAPP_TEMPLATE_*` and
`WHATSAPP_TEMPLATE_LANG`). Body variables `{{1}}`, `{{2}}`, … are filled **in
order** by the `params` list in `notifications/whatsapp.py`.

> After a template is approved, no code change is needed — the backend already
> references it by name. If you submit under a different name, set the matching
> `WHATSAPP_TEMPLATE_*` env var to that name.

> ## Status: read the marker on each section, not this block.
> **Sections 1–7 were verified on 2026-08-16** — each was sent through
> `send_test_whatsapp` against the **live Railway service** and **arrived on a
> real handset**, so their names, language, approval state and param counts are
> all confirmed to match what `notifications/whatsapp.py` sends. Those seven need
> **no** submitting; treat them as a record of what was approved.
>
> **This block no longer lists which templates are approved — it kept rotting.**
> It named §11 as "In review" five weeks after Meta activated it and §12–15 as
> "not submitted" after three were submitted and one approved, and PR #112 nearly
> reasoned from one of those wrong markers. **Live status lives in `ROADMAP.md`
> item 9** (plus 9a for §11, 14c for §15, 22 for §16) — that is where a session
> records what it actually saw in WhatsApp Manager. The per-section markers below
> are a cache of it, dated so you can tell how old the cache is; where they
> disagree with ROADMAP, ROADMAP wins and the marker is the bug.
>
> Any section marked ⏳ is NOT approved yet. Templates get added whenever a new
> sender is written, so this block deliberately does not name a total.
>
> **✅ means approved by Meta. It does not mean proven.** §1–7 carry a *verified*
> date because each actually arrived on a handset; §8–10 have approval only. An
> approved template with mismatched params fails at send time, in production —
> see ROADMAP item 4b.
>
> **An unapproved template is inert, not broken:** `send_template` logs a warning
> and returns, so the paired push still fires and nothing fails.
>
> Verify any one of them with (inside the Railway container, where `/app` *is*
> the backend root — a local run reads the local `.env` token and proves nothing
> about production):
>
> ```bash
> python manage.py send_test_whatsapp <mobile> --template booking_confirmation
> ```
>
> If the command errors with `No built-in sample params`, pass them explicitly
> with `--params` in the order documented in that section.

---

## 1. `doctor_unavailable`  ✅ approved & delivering (verified 2026-08-16)

Sent when a hospital marks a doctor **unavailable** and the patient has an active
booking for that day. Offers a **free** reschedule.
Sender: `notifications.whatsapp.send_doctor_unavailable(booking)`.

| Field | Value |
|-------|-------|
| **Name** | `doctor_unavailable` |
| **Category** | **Utility** (transactional — do **not** pick Marketing; Utility approves faster and is cheaper) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None (optional: a "Quick reply" button — not required; the app handles rescheduling) |

**Body** (paste exactly):

```
Hi {{1}}, we're sorry — {{2}} at {{3}} is unavailable for your appointment on {{4}} ({{5}}).

Your token {{6}} can be rescheduled at no charge. Open the TokenWalla app, go to My Bookings and tap Reschedule (free) to pick a new time.

Thank you for your patience.
```

**Variable mapping** (order matters — matches the `params` list in code):

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name   | Rahul |
| `{{2}}` | Doctor name    | Anita Rao |
| `{{3}}` | Hospital name  | City Care Clinic |
| `{{4}}` | Appointment date | 2026-07-22 |
| `{{5}}` | Slot           | 10:30 AM |
| `{{6}}` | Booking token  | TW-024607-E90BC0 |

> Meta requires sample values for every variable at submission, and the body must
> not start or end with a variable — the text above satisfies both.

---

## 2. `hospital_new_booking`  ✅ approved & delivering (verified 2026-08-16)

Sent to the **hospital team** (the hospital's own WhatsApp number,
`hospital.mobile`) the moment a patient's booking is paid and confirmed. This
runs alongside the Expo push the hospital app already receives — WhatsApp lands
even when the hospital app is closed or its push token is stale.
Sender: `notifications.whatsapp.send_hospital_new_booking(booking)`.

| Field | Value |
|-------|-------|
| **Name** | `hospital_new_booking` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
New appointment at {{1}}.

Patient {{2}} (mobile {{3}}) has booked an appointment with {{4}} on {{5}} at {{6}}. Booking reference {{7}}.

Open the TokenWalla hospital app to view the queue.
```

> **Why sentence form, not a `Label: {{n}}` list:** Meta's automated review
> flags variable-heavy, form-like bodies ("This message template will be
> rejected"), and the word **Token** next to a code-like value trips the
> **Authentication/OTP** classifier. Keep the copy conversational and avoid
> "token"/"OTP"/"code" — the variable order below is unchanged, so no code change
> is needed.

**Variable mapping** (order matters — matches the `params` list in code):

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Hospital name  | City Care Clinic |
| `{{2}}` | Patient name   | Rahul |
| `{{3}}` | Patient mobile | 9876543210 |
| `{{4}}` | Doctor name    | Anita Rao |
| `{{5}}` | Appointment date | 2026-07-22 |
| `{{6}}` | Slot           | 10:30 AM |
| `{{7}}` | Booking reference (booking token) | TW-024607-E90BC0 |

> This message is NOT gated on `whatsapp_opt_in` (that flag belongs to the
> patient) — the hospital always wants to hear about a new booking. If the
> hospital has no `mobile` on file the sender simply no-ops.

> Set `WHATSAPP_TEMPLATE_HOSPITAL_NEW_BOOKING` (default `hospital_new_booking`)
> only if you submit the template under a different name.

---

## 3. `booking_confirmation`  ✅ approved & delivering (verified 2026-08-16)

Sender: `send_booking_confirmation(booking)`. Category: **Utility**, lang `en`.
Params, in order: `{{1}}` patient, `{{2}}` doctor, `{{3}}` hospital,
`{{4}}` date, `{{5}}` slot, `{{6}}` token.

## 4. `appointment_reminder`  ✅ approved & delivering (verified 2026-08-16)

Sent ~2 hours before the slot by the cron command `send_appointment_reminders`
(see `notifications/CRON_SETUP.md`). Sender: `send_appointment_reminder(booking)`.

| Field | Value |
|-------|-------|
| **Name** | `appointment_reminder` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (sentence form — paste exactly; avoids the "form-like"/"token" flags):

```
Hi {{1}}, this is a reminder for your appointment with {{2}} at {{3}} on {{4}} at {{5}}.

Please arrive a few minutes early. Booking reference {{6}}. Track your live queue position in the TokenWalla app.
```

**Variable mapping** (order matters — matches the `params` list in code):

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name   | Rahul |
| `{{2}}` | Doctor name    | Anita Rao |
| `{{3}}` | Hospital name  | City Care Clinic |
| `{{4}}` | Appointment date | 2026-07-26 |
| `{{5}}` | Slot           | 10:30 AM |
| `{{6}}` | Booking reference (booking token) | TW-024607-E90BC0 |

---

## 5. `doctor_payout`  ✅ approved & delivering (verified 2026-08-16)

Sent when an admin marks a doctor's pending balance as paid on
`/Adashboard/payouts` (`payments.views.MarkPayoutPaidView`). Sender:
`send_doctor_payout_paid(batch)`.

Doctors have **no TokenWalla login** — the `Doctor` model carries a `mobile`,
not a `User` — so there is no push token to send to and WhatsApp is the only
channel that reaches them. Goes to `doctor.mobile`, so no patient
`whatsapp_opt_in` gate applies.

| Field | Value |
|-------|-------|
| **Name** | `doctor_payout` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (sentence form — paste exactly):

```
Hi {{1}}, your TokenWalla payout of ₹{{2}} for consultations at {{3}} has been transferred.

Reference {{4}}. Please allow a few hours for it to reflect in your account.
```

**Variable mapping** (order matters — matches the `params` list in code):

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Doctor name | Anita Rao |
| `{{2}}` | Amount paid, 2 decimals | 1250.00 |
| `{{3}}` | Hospital name | City Care Clinic |
| `{{4}}` | Payment reference / UTR (`NA` when the admin left it blank) | UTR123456789 |

> Meta rejects blank template params, so an empty reference is sent as `NA`
> rather than `''`.

Env var: `WHATSAPP_TEMPLATE_DOCTOR_PAYOUT` (default `doctor_payout`).

---

## 6. `booking_cancelled`  ✅ approved & delivering (verified 2026-08-16)

Sent when a patient cancels their own booking (`bookings.views.CancelBookingView`).
Sender: `send_booking_cancelled(booking, refund_info)`.

Money moves on this one and the tiered refund is rarely 100%, so the patient
needs a durable record — this is the event most likely to become a support
conversation. Also pushed in-app; WhatsApp is the copy that survives.

| Field | Value |
|-------|-------|
| **Name** | `booking_cancelled` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (sentence form — paste exactly):

```
Hi {{1}}, your appointment with {{2}} at {{3}} on {{4}} has been cancelled.

Booking reference {{5}}. {{6}}.
```

**Variable mapping** (order matters — matches the `params` list in code):

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Doctor name | Anita Rao |
| `{{3}}` | Hospital name | City Care Clinic |
| `{{4}}` | Appointment date | 2026-08-12 |
| `{{5}}` | Booking reference (token) | TW-024607-E90BC0 |
| `{{6}}` | Refund line | A refund of ₹112.50 will reach you in 5-7 working days |

> `{{6}}` is a **pre-rendered sentence**, not just an amount — Meta templates are
> fixed text, so the refunded / not-refunded wording has to be chosen in code.
> The other value it takes is `No refund was due on this booking`.

Env var: `WHATSAPP_TEMPLATE_BOOKING_CANCELLED` (default `booking_cancelled`).

---

## 7. `booking_no_show`  ✅ approved & delivering (verified 2026-08-16)

Sent when hospital staff mark a patient as a no-show (`bookings.views.NoShowView`).
Sender: `send_booking_no_show(booking)`.

Terminal and non-refundable, and the patient was by definition not there to be
told — so this is the status most often disputed afterwards. The timestamped
WhatsApp record is what settles it.

| Field | Value |
|-------|-------|
| **Name** | `booking_no_show` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (sentence form — paste exactly):

```
Hi {{1}}, your appointment with {{2}} at {{3}} on {{4}} was marked as a no-show because the token was not presented.

Booking reference {{5}}. No refund applies to a no-show. You can book again any time in the TokenWalla app.
```

**Variable mapping** (order matters — matches the `params` list in code):

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Doctor name | Anita Rao |
| `{{3}}` | Hospital name | City Care Clinic |
| `{{4}}` | Appointment date | 2026-08-12 |
| `{{5}}` | Booking reference (token) | TW-024607-E90BC0 |

Env var: `WHATSAPP_TEMPLATE_NO_SHOW` (default `booking_no_show`).

---

## 8. `queue_advance`  ✅ approved & delivering (verified 2026-08-18)

Sent when hospital staff call the patient in (`CONFIRMED/WAITING → IN_PROGRESS`),
from both the dashboard Call button and the QR scanner. Push already covers this;
WhatsApp reaches the patient who booked from the **website** or never installed
the app.

**Time-critical** — the patient has to walk in now, so keep the body short.

```
Hi {{1}}, you're next! {{2}} at {{3}} is ready to see you now.

Booking reference {{4}}. Please head to the reception desk.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Doctor name | Anita Rao |
| `{{3}}` | Hospital name | City Care Clinic |
| `{{4}}` | Booking reference (token) | TW-024607-E90BC0 |

Env var: `WHATSAPP_TEMPLATE_QUEUE_ADVANCE` (default `queue_advance`).

---

## 9. `booking_on_hold`  ✅ approved & delivering (verified 2026-08-18)

Sent when staff put a waiting patient on hold, so the queue visibly moves past
them. Must say they are **still in the queue** — a patient who thinks they were
dropped walks out.

```
Hi {{1}}, your place in the queue for {{2}} at {{3}} is on hold — the doctor has been called away briefly.

You have NOT lost your turn. Booking reference {{4}} is still active and staff will call you shortly.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Doctor name | Anita Rao |
| `{{3}}` | Hospital name | City Care Clinic |
| `{{4}}` | Booking reference (token) | TW-024607-E90BC0 |

Env var: `WHATSAPP_TEMPLATE_ON_HOLD` (default `booking_on_hold`).

---

## 10. `hospital_cancellation`  ✅ approved & delivering (verified 2026-08-18)

Goes to the **hospital**, not the patient — the other half of
`hospital_new_booking`. The hospital is told when a booking arrives, so it should
be told when one goes away and the slot can be reused. Never gated on the
patient's `whatsapp_opt_in`.

```
A booking at {{1}} has been cancelled.

Patient {{2}} with {{3}} on {{4}} at {{5}} is cancelled. Booking reference {{6}}. The slot is free again.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Hospital name | City Care Clinic |
| `{{2}}` | Patient name | Rahul |
| `{{3}}` | Doctor name | Anita Rao |
| `{{4}}` | Appointment date | 2026-08-12 |
| `{{5}}` | Slot | 10:30 AM |
| `{{6}}` | Booking reference (token) | TW-024607-E90BC0 |

Env var: `WHATSAPP_TEMPLATE_HOSPITAL_CANCELLED` (default `hospital_cancellation`).

> **Meta's two hard content rules, learned by being rejected on 2026-08-16.**
> These are enforced at submission — not review — so a body that breaks them
> never even reaches a reviewer:
>
> 1. **A body may not start OR end with a variable.** `queue_advance` was
>    rejected with *"Leading or trailing params not allowed"* because it ended
>    `Booking reference {{4}}.` — the trailing full stop does **not** count as
>    text. Fixed by moving the reference earlier so the message ends on a real
>    sentence. `hospital_cancellation` had the mirror-image problem: it opened
>    with `{{1}}:` and now opens `A booking at {{1}} …`.
> 2. **Pick Utility, not the default.** The wizard defaults to **Marketing**,
>    which costs more and needs marketing opt-in. Confirm the category shown
>    under the template name before submitting.
>
> The bodies below are the ones **actually submitted**, so they can be pasted
> as-is. Param order is unchanged throughout — no code change was needed.

> **Wording note, 2026-08-16:** all three bodies originally said "token {{n}}"
> and were reworded to **"Booking reference {{n}}"** before submission. §2 of
> this file already records why — the word *token* beside a code-like value trips
> Meta's **Authentication/OTP** classifier and gets the template rejected — and
> the two templates that sailed through review (§4, §7) both use "Booking
> reference". Only the copy changed; the param order is untouched, so no code
> change was needed.

> **Approved 2026-08-18 — all three cleared Meta review.** No code change was
> needed: the names already match the `WHATSAPP_TEMPLATE_*` defaults and the
> param order never moved. They are now live senders, not inert ones.
>
> **Still unproven on a handset.** §1–7 carry a "verified" date because each was
> actually delivered; these three have only Meta's approval. Send one of each to
> close that gap:
> `send_test_whatsapp <mobile> --template queue_advance` (sample params for all
> three are built into the command).

---

## 11. `scan_report_ready`  ✅ approved 2026-08-29 (not yet sent to a handset)

Sent when a scanning centre uploads a result file for a completed scan booking
(`POST /api/bookings/<id>/reports/`). The push half fires alongside it, so the
patient is told on both channels.

**Category: Utility.** Language: `en`.

**Carries NO link, deliberately.** The report is medical PII and is served only
behind an ownership check. A WhatsApp message is forwardable, so a URL in it
would hand the report to whoever the message reaches. The patient opens the app
or the site, where their session proves who they are.

Params, in the order `notifications.whatsapp.send_scan_report_ready` sends them:

| | |
|---|---|
| `{{1}}` | patient name |
| `{{2}}` | scan name (e.g. "MRI Brain") |
| `{{3}}` | centre name |
| `{{4}}` | booking reference |

Suggested body — note it opens and closes with text, never a variable, which is
the rule that got §8–10 rejected the first time:

```
Hello {{1}}, your report for {{2}} at {{3}} is ready. Booking reference {{4}}.
Open TokenWalla to view and download it. Please contact the centre if you have
any questions.
```

**"Booking reference", never "token"** — the word *token* beside a code-like
value trips Meta's Authentication/OTP classifier (see §2).

**Approval confirmed in WhatsApp Manager, delivery not.** ROADMAP item 9a:
status **Active**, last edited 28 Aug 2026, body matching these four params on
sight. Like §8–10 it has approval only — no handset arrival is recorded. Close
that gap on the next real report upload, or deliberately:

```bash
python manage.py send_test_whatsapp <mobile> --template scan_report_ready
```

Sample params are built into the command.

## 12. `centre_payout`  ✅ Active (seen in WhatsApp Manager 2026-10-10; body matches the sender)

Sent to a **scanning or blood centre** (`center.mobile`) when admin staff mark
its balance paid — the centre-shaped twin of §5. Sender:
`notifications.whatsapp.send_centre_payout_paid(batch)`.

**Why §5 cannot be reused.** `doctor_payout` reads "…your payout … at {{3}}",
where {{3}} is the doctor's hospital. A centre has no such third party — it is
the business being paid. Meta approves a template by its exact body, so sending
the doctor body with a centre's name in {{3}} would deliver a sentence that
names the payee twice. Until this is approved a centre payout is push-only, and
`send_doctor_payout_paid` returns early rather than faking it.

| Field | Value |
|-------|-------|
| **Name** | `centre_payout` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hello {{1}}, your TokenWalla payout of Rs {{2}} has been sent. Payment reference {{3}}.

Open the TokenWalla dashboard to see the bookings it covers.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Centre name | Vijaya Diagnostics |
| `{{2}}` | Amount paid | 4250.00 |
| `{{3}}` | UTR / reference, or `NA` | NA |

> **"Rs", not "₹".** The rupee sign is fine in a body, but keeping the currency
> in the static text (and out of the variable) is what stops the amount reading
> as a bare number to Meta's classifier.

> Three params, not four. Passing four to a three-variable template fails at
> send time, in production — that is ROADMAP item 4b's whole lesson.

---

## 13. `centre_new_booking`  ✅ Active (seen in WhatsApp Manager 2026-10-10; body matches the sender)

Sent to the **centre's own number** when a scan or blood-test booking is paid
and confirmed. The scan-shaped twin of §2, and it takes the **same seven params
in the same order** — only the sentence around them changes. Sender:
`notifications.whatsapp.send_hospital_new_booking(booking)`, which picks this
name when `booking.is_scan`.

**Why the split.** §2 says the patient "has booked an appointment with {{4}}",
which is right for a doctor and reads as nonsense for a lab: *"has booked an
appointment with Complete Blood Count"*. The params were already provider-
agnostic (`booking.provider_name`), so nothing but the wording had to change.

**The branch is on the BOOKING, not on `hospital.kind`** — a hospital with an
in-house scanning wing (`kind=HOSPITAL`, `svc_scans=True`) takes scan bookings
too, and it is the booking that decides whether {{4}} is a person or a test.

| Field | Value |
|-------|-------|
| **Name** | `centre_new_booking` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
New booking at {{1}}.

{{2}} (mobile {{3}}) has booked {{4}} on {{5}} at {{6}}. Booking reference {{7}}.

Open the TokenWalla dashboard to see the day's list.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Centre name | Vijaya Diagnostics |
| `{{2}}` | Patient name | Rahul |
| `{{3}}` | Patient mobile | 9876543210 |
| `{{4}}` | Test or scan name | Complete Blood Count |
| `{{5}}` | Appointment date | 2026-09-02 |
| `{{6}}` | Slot | 08:00 AM |
| `{{7}}` | Booking reference | TW-TEST-0001 |

> Not gated on `whatsapp_opt_in` — that flag is the patient's, and the centre
> always wants to hear about a booking. No `mobile` on file, no send.

---

## 14. `appointment_prep`  ✅ Active (seen in WhatsApp Manager 2026-10-10; body matches the sender)

Sends the centre's **own preparation instructions** to the patient at booking
time. Sender: `notifications.whatsapp.send_appointment_prep(booking)`.

**This closes a field that has never been delivered.** `Scan.prep_instructions`
has been captured, stored and serialised since scanning centres shipped, and no
channel has ever put it in front of a patient. For a blood centre it is the
message that matters most: somebody who eats breakfast before a fasting panel
loses the slot, the sample and the trip.

**Sent at booking time, not with the ~2h reminder.** "Fast for 8 hours" is
useless two hours out. The cost: a booking made three weeks ahead gets its prep
three weeks ahead. A day-before pass is the real fix and it needs a second cron
window, not a second template.

| Field | Value |
|-------|-------|
| **Name** | `appointment_prep` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hello {{1}}, your {{2}} at {{3}} is booked for {{4}}.

Please prepare: {{5}}

Booking reference {{6}}. Contact the centre if anything is unclear.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Test or scan name | Complete Blood Count |
| `{{3}}` | Centre name | Vijaya Diagnostics |
| `{{4}}` | Appointment date | 2026-09-02 |
| `{{5}}` | Prep instructions, flattened | Fast for 8 hours. Water is fine. |
| `{{6}}` | Booking reference | TW-TEST-0001 |

> **{{5}} is operator-typed free text and MUST be flattened before sending.**
> Meta rejects a body parameter containing a newline, a tab or four consecutive
> spaces, and `prep_instructions` is a `TextField` a centre fills in by hand —
> multi-line is the normal case there. `notifications.whatsapp.one_line()` does
> the squeeze, caps it at 220 characters and gives it a full stop, because the
> variable runs straight into the next sentence otherwise.

> The sender no-ops when prep is blank (most consultations, plenty of scans).
> An empty param would be rejected by Meta anyway.

> This one IS gated on the patient's `whatsapp_opt_in`, unlike §12 and §13.

---

## 15. `pass_expiring`  ✅ approved 2026-09-09 (test send accepted, no handset arrival recorded)

The 3-days-before Appointment Pass nudge — ~day 27 of the 30-day pass.
Sender: `notifications.whatsapp.send_pass_expiring(appointment_pass)`, called
by `manage.py send_pass_expiry_reminders` off the 10-minute reminders cron.

**Approved, but ROADMAP 14c still does not close.** Meta activated it
2026-09-09 (confirmed in the Manage Templates list) and a manual
`send_test_whatsapp --template pass_expiring` came back with a real `wamid`, so
the body sends. What is still missing is one `status='sent'` `WhatsAppLog` row
from the real cron: that direct test call goes through `send_template`, which
writes no row, and only the `send_pass_expiring` wrapper fired by
`send_pass_expiry_reminders` against a pass inside its 3-day window does. Push
reaches only a buyer with the app installed and notifications on, and WhatsApp
only one who has opted in (`whatsapp_opt_in`). A buyer with neither hears
nothing, and the cron still marks the pass reminded (`expiry_reminder_sent`).

**Category is Utility, and the wording is load-bearing for that.** It reports
the status of something the patient has already paid for, which is why it says
what is left and when it lapses and does not advertise the pass or offer a
discount. Written as a promotion it would be re-categorised Marketing, which
needs a separate opt-in we do not collect.

| Field | Value |
|-------|-------|
| **Name** | `pass_expiring` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body — as APPROVED and live** (read off WhatsApp Manager 2026-10-10; last
edited there 7 Sep 2026):

```
Hi {{1}}, your TokenWalla Appointment Pass expires in {{2}} days. You still have {{3}} visit(s) remaining.
```

| Placeholder | Meaning | Example sent |
|-------------|---------|--------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Whole days until it lapses, rounded up, at least 1 | 3 |
| `{{3}}` | Visits left on the pass | 1 |

> **⚠️ Corrected 2026-10-10.** This section used to give a different body
> (*"you still have {{2}} on your… Pass. It expires on {{3}}…"*), and
> `send_pass_expiring` was written against it, sending `"1 free visit"` and a
> date. The approved body takes a day count and a visit count, so every nudge
> would have read *"expires in 1 free visit days. You still have 12 Oct 2026
> visit(s) remaining."* **Check this file against WhatsApp Manager, not the
> other way round.** Meta renders what it approved.

> **{{2}} and {{3}} are bare numbers.** The approved body carries the words
> ("{{2}} days", "{{3}} visit(s)"), so the sender passes digits only: whole days
> left (rounded up, never 0) and visits remaining. Pre-rendering `1 free visit`
> here, as the first draft did (the §6 refund-line trick), is exactly what
> garbled it. See the correction above.

> **This is the only `WhatsAppLog` row with no booking.** A pass outlives the
> booking that bought it, so `event_type='pass_expiring'` rows have
> `booking=NULL`, like the payout notifications in §5.

> Gated on the patient's `whatsapp_opt_in`.

---

## 16. `doctor_running_late`  ✅ approved & delivering (confirmed on a real phone 2026-09-09)

Sent when hospital staff mark a doctor delayed via `POST
/api/doctors/<id>/set-delay/`, to every patient with a **today, CONFIRMED**
booking for that doctor. Sender:
`notifications.whatsapp.send_doctor_delay_alert(booking, delay_minutes,
updated_time)`.

**Only 4 params for now, not 5.** The original spec for this feature called
for a 5th variable — a live tracker URL — but there is no public token-tracker
page in the product yet (queue position is only visible inside the logged-in
app/site, on `MyBookings.js`). Sending a link to a page that doesn't exist
would be worse than not sending one. Add `{{5}}` here (and to the sender's
`params` list) once that page ships — this is deliberately NOT a placeholder
variable submitted early, because an approved template's variable count is
fixed and a param count mismatch fails every send at the API layer, not at
review time.

| Field | Value |
|-------|-------|
| **Name** | `doctor_running_late` |
| **Category** | **Utility** (transactional — reports status of an existing booking, not a promotion) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hi {{1}}, {{2}} is running about {{3}} minutes late.

Your appointment is now expected around {{4}}. Thank you for your patience.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Doctor name | Anita Rao |
| `{{3}}` | Delay in minutes | 15 |
| `{{4}}` | Updated slot time | 09:15 AM |

> **Idempotency guard, not a Meta setting.** `send_doctor_delay_alert` skips a
> booking that already got a delay alert (sent or failed) in the last 15
> minutes, so a receptionist nudging 10 → 15 → 20 as the doctor keeps slipping
> doesn't re-text the same patient on every click. See `WhatsAppLog` rows with
> `event_type='doctor_delay'`.

> Gated on the patient's `whatsapp_opt_in`, same as every other sender here.

---

## 17. The doctor's own new-booking alert — **no new template**

Sent to **`Doctor.whatsapp_number`** (the doctor's own handset, not the clinic's
public `mobile`) when a patient's booking is paid and confirmed. Sender:
`notifications.whatsapp.send_doctor_new_booking(booking)`. Opt-in is the
presence of the number — blank is the off switch, and there is no second
boolean.

**It reuses the approved `hospital_new_booking` body from §2 verbatim**, via
`WHATSAPP_TEMPLATE_DOCTOR_NEW_BOOKING` (default `hospital_new_booking`). Nothing
to submit, so this shipped delivering instead of joining the review queue.

That is legitimate here and nowhere else in this file: all seven params carry
the **same meaning** for a doctor as for the hospital team, so the rendered
sentence is true as written. The hazard the rest of this document warns about
(see §12) is reusing an approved body whose params would be *meaningless* —
which is a different thing from reusing one whose params are identical.

**Two known costs, both accepted deliberately:**

1. The body closes with *"Open the TokenWalla hospital app to view the queue."*
   A doctor has no login for it. Harmless, but wrong.
2. `{{3}}` is the **patient's mobile number**, and a 7-variable approved body
   cannot drop a variable. The hospital's own number already receives this exact
   content, and the recipient is the treating clinician, so this is a widening
   of who sees it rather than a new disclosure.

**To fix both, submit a doctor-worded body and point the setting at it** — the
param list is unchanged, so that is one line in `settings.py` (or one Railway
env var) and no code change. Suggested body, Utility / English / no
header-footer-buttons, same seven variables in the same order:

```
New appointment at {{1}}.

{{2}} (mobile {{3}}) has booked with {{4}} on {{5}} at {{6}}. Booking reference {{7}}. Please be ready for this visit.
```

*Corrected 2026-10-09 (ROADMAP 28, claim 6):* the version first written here
ended on `{{7}}.`, which §10's rule says Meta refuses at submission ("Leading
or trailing params not allowed"; the full stop doesn't count as text). The
closing sentence is the fix. The variables still appear in ascending order,
which the bare-`{{` auto-numbering in the checklist depends on.

Logged as `event_type='doctor_new_booking'`. Not gated on the patient's
`whatsapp_opt_in` — that flag governs messages to the patient; this is the
provider's operational alert, exactly like §2.

---

## 18. `centre_cancellation`  ✅ Active (seen in WhatsApp Manager 2026-10-16)

The centre-worded half of §10, the same way §13 is the centre-worded half of
§2. `send_hospital_cancellation` picks it on `booking.is_scan` and sends the
**same six params in the same order**, so only the name differs. §10's body
read *"Patient Rahul with Complete Blood Count on …"* to a lab (ROADMAP 28,
claim 7). Goes to the centre's own number, never gated on the patient's
`whatsapp_opt_in`. Logged as `event_type='centre_cancellation'`.

**Category: Utility.** Language: `en`. No header, footer or buttons.

```
A booking at {{1}} has been cancelled.

Patient {{2}}, booked for {{3}} on {{4}} at {{5}}, has cancelled. Booking reference {{6}}. The slot is free again.
```

It opens and closes with text, uses "Booking reference" rather than "token"
(§2), and its variables appear in ascending order.

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Centre name | Vijaya Diagnostics |
| `{{2}}` | Patient name | Rahul |
| `{{3}}` | Test / scan name | Complete Blood Count |
| `{{4}}` | Appointment date | 2026-09-02 |
| `{{5}}` | Slot | 08:00 AM |
| `{{6}}` | Booking reference (token) | TW-TEST-0001 |

Env var: `WHATSAPP_TEMPLATE_CENTRE_CANCELLED` (default `centre_cancellation`).
**Until it's approved, a centre gets no cancellation WhatsApp.** Meta refuses
the name, a `failed` row is written and the push still fires. That's the same
state `centre_new_booking` (§13) is in, so a centre is never WhatsApped about
a cancellation of a booking it was never WhatsApped about. Test send:
`send_test_whatsapp <mobile> --template centre_cancellation`.

---

## 19. `booking_confirmation_link`  ✅ Active, Utility (seen in WhatsApp Manager 2026-10-27; switch-on is Vishnu's, ROADMAP 49)

§3 plus a **Book again** button that opens the provider's public page, so the
message a patient already has is also the link they can forward to family.
Same sender (`send_booking_confirmation`), **same six params in the same
order** as §3; the button's URL suffix is the only addition:
`doctor/<id>` for a doctor, `scan-center/<centre id>` for a scan. Logged as
`event_type='booking_confirmation'`, like §3.

| Field | Value |
|-------|-------|
| **Name** | `booking_confirmation_link` |
| **Category** | **Utility.** If review moves it to Marketing, don't accept: drop the last sentence and resubmit |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Button** | Call to action → **Visit website** · text `Book again` · URL type **Dynamic** · `https://www.tokenwalla.com/{{1}}` · sample `https://www.tokenwalla.com/alldoctor` (a page that always exists) |

**Body** (type it by hand, per the checklist):

```
Hi {{1}}, your appointment with {{2}} at {{3}} is confirmed for {{4}} at {{5}}.

Booking reference {{6}}. Track your live queue position in the TokenWalla app. To book again, or for someone in your family, tap Book again below.
```

Samples: the same as §3 (`Rahul`, `Anita Rao`, `City Care Clinic`,
`2026-07-26`, `10:30 AM`, `TW-TEST-0001`).

## 20. `priority_booking_confirmation`  ✅ Active, Utility (seen in WhatsApp Manager 2026-10-27; switch-on is Vishnu's, ROADMAP 49)

What a patient who paid the priority fee (ROADMAP 46) receives instead of §19.
It's something they can **show at reception** as proof that they're called
ahead of regular patients in their slot. Same six params and the same button
as §19. A scan can't be booked with priority, so the suffix is always
`doctor/<id>`.

| Field | Value |
|-------|-------|
| **Name** | `priority_booking_confirmation` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Button** | Same as §19 |

**Body:**

```
Hi {{1}}, your priority appointment with {{2}} at {{3}} is confirmed for {{4}} at {{5}}. You will be called ahead of regular patients in your slot.

Booking reference {{6}}. Please show this message at the reception desk. To book again, or for someone in your family, tap Book again below.
```

### Switching §19 / §20 on

Both settings **default blank**: `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK` and
`WHATSAPP_TEMPLATE_PRIORITY_CONFIRM`. A blank setting keeps the approved §3
going out with no button. A name set **before** Meta approves it fails every
confirmation, so the order is:

1. WhatsApp Manager shows the row **Active**.
2. `send_test_whatsapp <mobile> --template booking_confirmation_link` (or
   `priority_booking_confirmation`) arrives on a real phone, and the button
   opens the site. `--button doctor/<id>` points it at a real doctor.
3. Vishnu sets the variable to the template name on Railway. It isn't in
   CLAUDE.md's flag table, so a session doesn't set it. Clearing it reverts.

The two are independent. If only §20 is approved, regular bookings keep §3. If
only §19 is approved, priority bookings get §19 until §20 is live.

---

## 21. `doctor_arrived`  ✅ Active at Meta (seen in WhatsApp Manager 2026-11-27); still no sender wired (ROADMAP 52)

Paired with §16. `POST /api/doctors/<id>/arrived/` clears a running-late flag
and today it announces that by **push only**. Submit this to give WhatsApp
users the same message, then add a `send_doctor_arrived_alert` beside
`send_doctor_delay_alert` and call it from the `arrived=True` branch of
`doctors.views._dispatch_doctor_delay_notifications`. Until both exist this
template is inert; do not set a `WHATSAPP_TEMPLATE_*` for it.

| Field | Value |
|-------|-------|
| **Name** | `doctor_arrived` |
| **Category** | **Utility** (status of an existing booking) |
| **Language** | English (`en`) |
| **Footer** | `TokenWalla` |

**Body** (paste exactly):

```
Hi {{1}}, {{2}} has arrived and is now seeing patients.

Your token is {{3}}. Thank you for your patience.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | Doctor name | Anita Rao |
| `{{3}}` | Token | TW-0421 |

---

## Submission checklist

1. WhatsApp Manager → **Message templates** → **Create template**.
2. Category **Utility**, language **English**, name exactly as above.
3. Paste the body; add the sample values from the table so review can render it.
   **Type the body by hand, do not paste `{{1}}` into the composer.** The editor
   auto-closes braces, so typing `{{1}}` yields `{{1}}1}}`. Type the **bare
   `{{`** — no digit, no closing braces — and let the field insert the whole
   correctly-numbered `{{N}}` itself; typing even the digit mangles it (verified
   character-by-character on 2026-09-09, ROADMAP item 9). Or use the **+ Add
   variable** button — but note that button trims the space before the variable.
   Either way, read the field back before moving to the next one, and check the
   preview reads `Hello {{1}}, ...` and not `Hello{{1}}, ...` before submitting.
4. Submit. Approval is usually minutes to a few hours. **Re-open the list and
   confirm the row is actually there** — a failed submit can return you to the
   list looking like it worked.
5. Confirm the approved name matches the `WHATSAPP_TEMPLATE_*` setting that the
   sender reads — they are listed in `settings.py` around line 318. For §11 that
   is `WHATSAPP_TEMPLATE_SCAN_REPORT` (default `scan_report_ready`); for §1–10
   the name is the section heading. Override via env var only if you renamed it.
6. Ensure these env vars are set on the server (see `settings.py`):
   `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_API_VERSION`.
   Without a token the sender no-ops in dev and logs a warning (never crashes).

---

## 18. `staff_incentive_paid`  ✅ Active (seen in WhatsApp Manager 2026-11-27; ROADMAP 60)

Sent to a hospital's **staff-incentive payee** (`Hospital.incentive_phone`) when
admin staff mark that hospital's incentive paid. Sender:
`notifications.whatsapp.send_staff_incentive_paid(hospital, amount, count, utr)`,
called by `MarkIncentivesPaidView`. No phone on file means nothing is sent.

Vishnu added it in WhatsApp Manager himself on 2026-11-07; a session has not seen it there, so confirm the exact name, language and body match this section, and that its status is Active, before turning the flag on. Until it is approved a send logs a `failed` `WhatsAppLog` row
(`event_type='staff_incentive_paid'`, Meta error `132001`) and the payment itself
is unaffected: the sender runs after the commit and is wrapped.

| Field | Value |
|-------|-------|
| **Name** | `staff_incentive_paid` |
| **Category** | **Utility** (transactional) |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hello {{1}}, TokenWalla has sent you Rs {{2}} as your staff incentive for {{3}} completed bookings at {{4}}. Payment reference {{5}}.

Thank you for helping patients book with TokenWalla.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Staff name (`Team` if the hospital left it blank) | Ravi |
| `{{2}}` | Amount paid | 47.50 |
| `{{3}}` | Number of bookings it covers | 10 |
| `{{4}}` | Hospital name | City Hospital |
| `{{5}}` | UTR / reference, or `NA` | 412345678901 |

> Five params. The body ends on a sentence, not a variable, and the variables
> ascend in order (see §10 / §17 on why both matter at submission).

> Utility, not Marketing: it reports a payment that already happened. Do not
> add a call to action or "refer more" wording, which is what gets a template
> reclassified.

If you submit under another name, set `WHATSAPP_TEMPLATE_STAFF_INCENTIVE` to it.
Record the status in ROADMAP item 9 once seen in WhatsApp Manager.

---

## 22. `staff_incentive_weekly`  ✅ Active (seen in WhatsApp Manager 2026-11-27); the payouts cron still needs the variable (ROADMAP 71b)

Sent every **Monday** by `run_daily_payouts` to each front-desk person (and the
hospital's main payee) who earned an incentive last Mon-Sun. Sender:
`notifications.whatsapp.send_staff_weekly_summary`. **Nothing is sent while
`WHATSAPP_TEMPLATE_STAFF_WEEKLY` is blank**; once Meta approves, set it to the
template name below.

| Field | Value |
|-------|-------|
| **Name** | `staff_incentive_weekly` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hello {{1}}, you earned Rs {{2}} as staff incentive for {{3}} completed bookings at {{4}} during {{5}}.

Thank you for helping patients book with TokenWalla.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Staff name (`Team` if blank) | Lata |
| `{{2}}` | Amount earned last week | 49.00 |
| `{{3}}` | Number of bookings | 7 |
| `{{4}}` | Hospital name | City Hospital |
| `{{5}}` | Date range | 03 Nov to 09 Nov |

---

## 23. `payment_refunded`  📝 DRAFT — Vishnu submits to Meta (ROADMAP 76h)

Sent when a payment is refunded while the patient's phone is not the one being
answered: the Razorpay webhook (or the admin Book button) found the slot gone
and refunded in full. The same words go out as a push to the app. Sender:
`notifications.whatsapp.send_payment_refunded`. **Nothing is sent while
`WHATSAPP_TEMPLATE_PAYMENT_REFUND` is blank**; once Meta approves, set it to the
template name below. Logged as `event_type='payment_refunded'`.

| Field | Value |
|-------|-------|
| **Name** | `payment_refunded` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hi {{1}}, we received your payment on TokenWalla but could not complete your booking. {{2}}

You do not need to pay again. Please open the TokenWalla app or website and choose another time.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Patient name | Rahul |
| `{{2}}` | What happened and the refund, one line | This slot just filled up. Your payment of Rs 225.37 has been refunded in full and should reach your account in 5-7 working days. |

---

## 24. `influencer_payout_paid`  ✅ Active (seen in WhatsApp Manager 2026-11-30; submitted 2026-11-27; ROADMAP 81)

Sent to an influencer (`Influencer.user.mobile`) when admin taps **Mark paid** on
the admin Influencers → Payouts tab. Sender:
`notifications.whatsapp.send_influencer_paid`, called by `AdminMarkPaidView`
after the rows are stamped, wrapped, so a failed send never undoes the payment.
It is their own money, so it goes whatever their patient `whatsapp_opt_in` says.
**It tries to send from the day it merges** (Vishnu, 2026-11-27): until Meta
approves the name, each payout logs a `failed` row
(`event_type='influencer_payout'`). Env var `WHATSAPP_TEMPLATE_INFLUENCER_PAYOUT`
(default `influencer_payout_paid`).

| Field | Value |
|-------|-------|
| **Name** | `influencer_payout_paid` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hello {{1}}, TokenWalla has sent you Rs {{2}} for {{3}} completed visits booked with your code {{4}}. It was sent to {{5}}. Payment reference {{6}}.

Thank you for helping patients find TokenWalla.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Influencer's first name (`there` if blank) | Ravi |
| `{{2}}` | Amount paid | 100.00 |
| `{{3}}` | Completed visits it covers (₹5 each) | 20 |
| `{{4}}` | Their promo code (current one) | RAVI5 |
| `{{5}}` | `UPI <id>` if a UPI ID is on file, else `bank account ending <last 4>`, else `your bank account` | UPI ravi@okaxis |
| `{{6}}` | UTR / reference, or `NA` | 412345678901 |

> Utility, not Marketing: it reports a payment that already happened. No
> "share your code" or "earn more" wording: that gets it reclassified.

> `{{5}}` says UPI whenever a UPI ID is on file, because the admin row lists
> UPI first. If you paid an influencer who has both by bank, the message will
> still say UPI.

---

## Testing

- Templates only send to numbers that have opted in (`user.whatsapp_opt_in`).
- Every send is recorded in `WhatsAppLog` (`event_type` matches the sender —
  e.g. `'scan_report_ready'`, `'doctor_unavailable'`; `status='sent'|'failed'`),
  so you can verify delivery in Django admin. A `failed` row's `error` field
  carries Meta's reason — `132001` means the template is not approved under that
  exact name.

---

## 25. `hospital_approved`  🟡 Submitted 2026-11-30 (a session, on Vishnu's go-ahead), In review on the Tokenwalla account (ROADMAP 94)

Sent to a hospital's login mobile (`Hospital.mobile`) the first time admin taps
**Approve** on its sign-up. Sender: `notifications.whatsapp.send_hospital_approved`,
called by `HospitalApproveView` after the status is saved, wrapped, so a failed
send never undoes the approval. It is the hospital's own account, so no patient
opt-in applies. **Nothing is sent while `WHATSAPP_TEMPLATE_HOSPITAL_APPROVED` is
blank**; once Meta approves, set it to the name below on the Railway `tokenwalla`
service. Logged as `event_type='hospital_approved'`.

| Field | Value |
|-------|-------|
| **Name** | `hospital_approved` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | None |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (paste exactly):

```
Hello {{1}}, your TokenWalla account is approved and live.

Log in at tokenwalla.com with your mobile number, then add your doctors or tests so patients can book tokens.
```

| Placeholder | Meaning | Sample value for review |
|-------------|---------|-------------------------|
| `{{1}}` | Hospital or centre name (`there` if blank) | Sri Sarwodhaya Hospital |

> Utility, not Marketing: it reports that an account the hospital asked for is
> now open. No "grow your practice" wording: that gets it reclassified.

---

## 26. `booking_confirmation_qr`  🟡 Submitted 2026-12-01 (a session, on Vishnu's go-ahead), In review, Utility, on the Tokenwalla account (ROADMAP 96)

§3 with the booked token's **QR code as the picture on top**, so the patient
has the code reception scans in the chat they already open, and can forward it
to whoever brings the patient in. Same sender (`send_booking_confirmation`),
**same six params in the same order** as §3. The picture is drawn per booking
by the server (`whatsapp.qr_png(booking_qr_value(booking))`, the same JSON the
website's QR holds) and uploaded to Meta's media store, never to a public link.
Logged as `event_type='booking_confirmation'`, like §3.

| Field | Value |
|-------|-------|
| **Name** | `booking_confirmation_qr` |
| **Category** | **Utility** |
| **Language** | English (`en`) |
| **Header** | **Media → Image.** Sample: any QR PNG (`python manage.py shell -c "from notifications.whatsapp import qr_png; open('qr.png','wb').write(qr_png('TW-TEST-0001'))"`) |
| **Footer** | `TokenWalla` |
| **Buttons** | None |

**Body** (type it by hand, per the checklist):

```
Hi {{1}}, your appointment with {{2}} at {{3}} is confirmed for {{4}} at {{5}}.

Booking reference {{6}}. Please show this message at the reception desk when you arrive.
```

> The first wording ("Your token is {{6}}. Show the QR code above…") made
> Meta's checker call it **Authentication** and say a Utility submission would
> be rejected, almost certainly over "token" and "code". The submitted wording
> borrows §19/§20's approved phrases instead. Keep those two words out of any
> resubmission.

Samples: the same as §3 (`Rahul`, `Anita Rao`, `City Care Clinic`,
`2026-07-26`, `10:30 AM`, `TW-TEST-0001`).

**Switching it on.** `WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR` defaults **blank**,
and blank sends exactly what goes today. Once WhatsApp Manager shows it
**Active**, check it on a real phone with
`send_test_whatsapp <mobile> --template booking_confirmation_qr` (it attaches a
sample QR), then Vishnu sets the variable on the Railway `tokenwalla` service.
It is not in CLAUDE.md's flag table, so a session doesn't set it.

- It replaces §3 and §19 (the "Book again" button is lost while it is on), but
  **never §20**: a priority seat keeps its PRIORITY wording.
- If the image upload or the send fails, the same booking gets the message it
  would have had without it (§3, or §19 when that is on), so nobody loses a
  confirmation to a QR.
- The shop's copy (ROADMAP 72b) stays the text one.
