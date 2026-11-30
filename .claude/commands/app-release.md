---
description: Cut a production app build (.aab) — count the month first, audit, build from main, check the file, log it
---

Production app release: $ARGUMENTS

The app repo is `~/Desktop/app/Tokenwalla`. Its `CLAUDE.md` is Vishnu's
gitignored memory: append to it, never overwrite it.

## 0. Count first, spend nothing

- Read the tally in the app repo's `RELEASING.md`. **Say this calendar month's
  count.** If it is already 2, stop. A third needs Vishnu's explicit go-ahead in
  this session.
- Never build the `production` profile to test anything. Its remote
  `autoIncrement` spends a versionCode even on a failed build (vc48). Use
  `preview` or `development` for tests.

## 1. Audit (nothing spent yet)

In the app repo, on an up-to-date `main` (`git fetch && git status`; the local
checkout is often stale):

- `npx jest`, `npx tsc --noEmit`, `npx expo lint .` (with the dot),
  `npx expo export --platform android`, `npx expo-doctor`
- shipped code has no `localhost`, LAN IP or `http://`
- `app.json`: the Railway `apiBaseUrl`, the publishable **live** Razorpay key
  id, and Sentry
- `npx eas-cli build:version:get`: say the remote versionCode
- the live API `/health/` commit equals the website's `main`. Each endpoint this
  build calls answers 401 to an unauthenticated GET, not 404 (the API deploys
  first).
- `npm audit`: sort out the real hits

Any ❌: stop and ask.

## 2. Release PR

Bump `version` in `app.json` and `package.json` only (the versionCode is
remote). Vishnu merges it, along with any feature PRs, first. Build only from
merged `main`.

## 3. Build: from the main checkout, never a worktree

A worktree lacks the gitignored `google-services.json`. The tree must be clean.
Run it in the background (about 16 minutes):

```bash
env -u API_BASE_URL -u RAZORPAY_KEY_ID -u SENTRY_DSN npx eas-cli build --platform android --profile production --non-interactive
```

## 4. Check the file

`npx eas-cli build:view <id>`. Download the artifact to
`~/Desktop/app/releases/`, then `unzip -tq`. Read `base/assets/app.config` for
the version, apiBaseUrl, key kind and permissions. Run
`keytool -printcert -jarfile` for the signing cert.

## 5. Log it, even if it failed

Open a tally PR that adds the row to `RELEASING.md`, marked pending until
uploaded. A failed or unshipped build gets a row too.

## 6. Hand over

Vishnu's steps, which a session can't do: upload to Play with the release notes
(write them for him in plain English). Once Play shows it live, he sets
`APP_LATEST_VERSION` to the new version **name** on Railway. Leave
`APP_MIN_VERSION` empty.

If the guard hook fires on prose that quotes the live-key prefix or a forced
removal, reword it or split the command. Never edit the hook.
