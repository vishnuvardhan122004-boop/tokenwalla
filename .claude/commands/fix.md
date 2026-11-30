---
description: One-line problem in, PR out — find the cause, fix it, prove it, report in three lines
---

Fix this: $ARGUMENTS

Work quietly. Vishnu wants the result, not the journey. One short progress line
per step is enough.

## 1. Find the cause, not the symptom

- Reproduce it. Find the page, endpoint or command, and read the code end to end.
  If it can only be seen in prod data or prod logs, stop: that's Vishnu's.
- Find the root cause, then grep **every caller** of the function you'll touch.
  Fix it once, where they all meet, never just the path the report names.
- Check the web/app pair: is the same bug in `~/Desktop/app/Tokenwalla`? Read
  it with `git show origin/main:<path>`, because the local checkout is often
  stale. Note it, but fix only this repo unless told otherwise.

## 2. Stop and ask if it's risky

Before writing code, stop and ask Vishnu, in one line with the reason, if the
fix:

- touches money: fees, verify, refunds, payouts, ledger, pass, promo, shop
  discount. Quote the CLAUDE.md money rule it goes near.
- changes the `/api/payment/*` or `/api/bookings/*` request or response shape
  (additive is fine, say so)
- needs a migration that isn't purely additive
- is bigger than one slice (~3h), or the cause is unclear after reading

Otherwise go on without asking.

## 3. Fix it

- Branch off fresh `origin/main` (`fix/<short-name>`). Never commit to `main` or
  `develop`. Check `git status` first, because another session may share this
  checkout.
- Reuse an existing helper before writing one. Keep the smallest diff that fixes
  the root cause.
- Write the test that would have caught it. Follow the CLAUDE.md traps: patch the
  background threads, no hard-coded dates, pin the clock.
- Text a patient or hospital sees is plain, short English.
- Commit.

## 4. Prove it

- Run `/red-check`: the test fails without the fix and passes with it, then both
  full suites pass.
- If the fix changes any UI, run `/see-it` at desktop and phone width.
- If the test counts moved, update the CLAUDE.md "Testing" line and commit.

Any failure here: stop and ask. Never warn and carry on.

## 5. Ship the PR

Push the branch, open a PR (what broke, the cause, the fix, red-check output,
suite counts, the API contract unchanged or additive), and run `ccd_pr`
`get_status`. **Don't merge.** Merging is the deploy, and that's Vishnu's.

## 6. Report: three lines, nothing more

```
Broke:   <what the user saw, and the cause in plain words>
Changed: <the fix in one line> · red-checked · backend N / web N green
PR:      <link>   (+ "app has the same bug" if it does)
```
