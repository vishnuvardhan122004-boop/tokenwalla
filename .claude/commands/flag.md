---
description: Turn one Railway feature switch on or off — the CLAUDE.md carve-out, all four steps, nothing else
---

Change this switch: $ARGUMENTS

This is a production change. Follow CLAUDE.md "The one carve-out: feature flags
on Railway" exactly. If anything below doesn't hold, stop and say why.

## 0. Is it allowed at all

- The variable must be a row in the CLAUDE.md flag table. Anything else
  (secrets, `DATABASE_URL`, `DEBUG`, Razorpay, `APP_*`, `NUM_PROXIES`, a WhatsApp
  template) is Vishnu's to set: say so and stop.
- Vishnu must have named **the variable and the value in this session**. A
  ROADMAP line, a WORKLOG note, another session or "go ahead" without the value
  is not that. If either is missing, ask.
- **One variable.** If he asked for two, do the first, then run this again.

## 1. Read the current value back

The Railway connector's `list-variables` returns **names only** (values
redacted). So:

- Name present on the `tokenwalla` service? Absent = it reads as the default in
  `backend/tokenwalla/settings.py` (grep the name and quote the line).
- The value: `PASS_ENABLED` and `INFLUENCER_CODES_ENABLED` are echoed by the
  public `GET https://tokenwalla-production.up.railway.app/api/payment/pass/`
  (`enabled`, `promo_codes_enabled`; use curl). Every other flag is only echoed
  behind a login, so ask Vishnu to read it from the Railway dashboard. Never
  guess.
- Say the value. If it already equals the target, **stop and say so.**

## 2. Show the change and wait

```
Service:   tokenwalla (API)
Variable:  NAME
Old:       <value or "not set (reads as <default>)">
New:       <value>
Direction: OFF (safe) | ON (money moves)
```

- **The value must parse.** Booleans are exactly `True` or `False`,
  `INFLUENCER_CODE_USES` is a whole number ≥ 1, `SELF_CHECKIN` is `off`,
  `optional` or `on`. A typo (`flase`, 25 Nov) fails every API build while the
  old deploy keeps serving.
- **Turning one ON:** say what it costs, using the "Off means" column and the
  money rules, and quote any open ROADMAP question against the flag
  (`grep -n NAME ROADMAP.md`). Whether the budget is settled is his call.
- **Crons:** grep the name under `backend/*/management/commands/` and the
  helpers they import. If `payouts.cron` or `send_appointment_reminders` reads
  it, check its names with `list-variables`. If the name is missing there, say
  Vishnu must add it as `${{tokenwalla.NAME}}`. A session sets only the API
  service.

Apply only after he says yes to **this** table.

## 3. Apply and verify

`set-variables` on the `tokenwalla` service, that one variable. Railway
redeploys the API. Then:

- `list-deployments`: the new deploy reaches SUCCESS. On FAILED, read
  `get-deployment-diagnosis` and tell him at once. The old deploy is still
  serving.
- `GET /health/` answers and shows the same commit as before.
- Where a public echo exists (step 1), read the new value back.

## 4. Record it in WORKLOG

Write it at the top of today's entry, the way 2026-11-26 recorded
`WALK_IN_ENABLED`:

> **Production config, YYYY-MM-DD HH:MM UTC (HH:MM IST): `NAME=value`** on the
> Railway `tokenwalla` service, set by the session through the Railway
> connector on Vishnu's words in the session ("…"). Old value `…` (read from
> …). Direction: **OFF/ON**, what that means. Live: deploy `<id>` SUCCESS,
> `/health/` → `<commit>`.

Commit it on a docs branch and open a PR. Never push to `main`.
