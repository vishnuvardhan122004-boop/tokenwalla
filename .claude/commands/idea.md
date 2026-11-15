---
description: Cross-check an idea or change before building it — demand, web+app, money, smallest slice
---

Cross-check this idea: $ARGUMENTS

Read the code it would touch first (don't guess), then answer each, one or
two lines, with evidence:

1. **Demand** — does it help get more hospitals or bookings? yes / no / maybe + why.
2. **Web + app** — does the app repo (`~/Desktop/app/Tokenwalla`) need a change?
   Does the `/api/payment/*` or `/api/bookings/*` contract change?
3. **Money/safety** — payments, refunds, payouts, live data, migrations? Quote
   the CLAUDE.md money rules it goes near.
4. **Smallest slice** — the smallest version that proves it (files, the test
   that will be red-checked), and what is left out.
5. **UI check** — will it need a browser check? Which pages?

End with **BUILD** (one slice, ≤3h) or **ASK** (what's weak or failing). On
ASK, or any "no" in 1, stop and wait for Vishnu. Write no code in this command.
