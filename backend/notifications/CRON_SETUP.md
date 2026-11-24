# The two cron services (Railway)

Both are Railway services built from this repo with **Root Directory `backend`**.
Since ROADMAP 14b (2026-11-21) there are **no config files**: every setting lives
in the Railway dashboard. Never add a `railway.json` back to `backend/`: Railway
reads one in the service folder even with the Config File path cleared.

| Service | Start command | Schedule (UTC) | Restart |
|---|---|---|---|
| `send_appointment_reminders` | `python manage.py send_appointment_reminders; python manage.py send_pass_expiry_reminders; python manage.py close_stale_bookings; python manage.py mark_daily_no_shows` | `*/10 * * * *` | Never |
| `payouts.cron` | `python manage.py run_daily_payouts` | `0 15 * * *` (20:30 IST) | Never |

## Variables: each service has its own

A cron does not see the API's variables. Anything the cron's code reads must be
set on that cron too, best as a reference to the API's value, e.g.
`${{tokenwalla.STAFF_INCENTIVE_ENABLED}}`. Missing, the cron silently reads the
default. Today:

- both: `DATABASE_URL`, `SECRET_KEY`, `DEBUG`, `STAFF_INCENTIVE_ENABLED`, the `WHATSAPP_*` set
- `payouts.cron` also: `STAFF_NAMED_ONLY` (the nightly step holds or pays unnamed visits)

## The reminder

`send_appointment_reminders` finds `CONFIRMED` bookings whose slot starts in
~1h50m–2h10m and sends one WhatsApp reminder each (`reminder_sent` stops repeats).

Gotchas that silently block real sends:
- The Meta template `appointment_reminder` must be approved with exactly 6 body
  params: patient name, doctor, hospital, date, slot, token.
- `WHATSAPP_TEMPLATE_REMINDER` must be the template NAME, not an id. Unset uses
  the code default.
- `WHATSAPP_ACCESS_TOKEN` must be the permanent System-User token.

## The nightly ledger

`run_daily_payouts` writes `DoctorLedger` rows (and the staff-incentive and
influencer rows) for completed bookings. **It moves no money**: payouts are
manual, marked paid at `/Adashboard/payouts`. Idempotent; a second run writes
nothing new.

`0 15 * * *` is UTC, so 20:30 IST, after the day's Razorpay settlement. Don't
"fix" it to an IST-looking time.

## Verify

- Railway → the service → Logs: `Reminder run complete. Sent N reminder(s).` /
  `Ledgered N booking(s).`
- Django admin → Notifications → WhatsApp logs: `appointment_reminder`, `sent`.
- Admin dashboard → Today's check: `ledger_not_running` stays clear.
