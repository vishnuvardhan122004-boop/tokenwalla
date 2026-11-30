---
description: Open the changed pages locally and screenshot them at desktop and phone width — proof for any UI change
---

Show this UI change working: $ARGUMENTS

## ⚠️ The local backend sends real messages

`backend/.env` has live WhatsApp and SMS credentials. **Never press Call, Hold,
No-show, Scan, Send/Get OTP or Resend**, and never submit a form that texts
someone. Local test numbers may belong to real people. Bookings made through
the ORM send nothing, so seed with those.

## 1. Pick the pages

From `git diff origin/main --stat -- src/`, list each page the change shows up
on and the state it needs (logged out, patient, hospital, admin, empty list,
long text). Say the list before starting.

## 2. Start it

`preview_start` reads the **main checkout's** `.claude/launch.json`, even from
a worktree.

- **Logged-out pages:** `tokenwalla-api-e2e` + `tokenwalla-web-localapi`. Never
  `tokenwalla-web`, whose API may be the live one.
- **Logged-in pages:** same pair. `-e2e` uses a throwaway `SECRET_KEY`. Log in
  through the UI with a throwaway password: back up the hash, set it with
  `openssl rand` in the shell and never print it, then restore after. Patients
  and admins use `User.set_password`; hospitals use `Hospital.password` at
  `/hospitals/login/`.
- **From a worktree:** back up `launch.json` to the scratchpad and add entries
  that `cd` into the worktree. Copy the backup back at the end.

## 3. Look at each page

For each page, at **desktop** (`resize_window` preset `desktop`) and **phone**
(custom 360×780, a common Android):

1. `read_console_messages` with `onlyErrors`. Any error is a finding.
2. `read_page` / `get_page_text`: the new text is there, plain English, with no
   codes or developer words.
3. Phone: no sideways scroll (`document.documentElement.scrollWidth <=
   innerWidth`), nothing clipped, taps ≥ 44px. CSS: check with
   `getComputedStyle` in the page. jsdom applies no styles, and `index.css`
   loses equal-specificity ties to Bootstrap.
4. Screenshot. If it comes out mis-scaled after `navigate`, call
   `resize_window` again and retake it.

## 4. Leave nothing behind

Restore every password hash and seeded row, stop both servers, set the
viewport back to `desktop`, restore `launch.json` if it changed, and close the
tabs you opened.

Report: each page × width, ✅ or the finding, with the screenshots. Any finding
is a stop. Fix it or ask Vishnu, don't ship around it.
