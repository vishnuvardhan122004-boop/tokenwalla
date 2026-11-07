# Google sign-in: one-time setup (Vishnu)

"Continue with Google" is in the code (ROADMAP 62) but **stays off until the
steps below are done**. With no client ID configured, the website hides the
button and `/api/auth/google/*` answers 503. Nothing breaks.

Everything here is a click in Google Cloud Console, Railway or Vercel. None of
it is something a session may do: a Railway variable outside CLAUDE.md's
feature-flag table is a flat no from a session.

> **Done 2026-11-07:** the Web client `TokenWalla web` was created in the existing Google Cloud / Firebase project
> `tokenwalla-a681c` (the one the app's push notifications use; nothing else in it was changed). Its client ID is
> `772828281271-4d2013582j15vtnj330ae4rhemvnqo1e.apps.googleusercontent.com`. A client ID is public, not a secret. Steps 1 and 2
> below are what was done there; step 3 is still to do.

## 1. Google Cloud project and consent screen (once)

1. Open <https://console.cloud.google.com/> with the Google account that should
   own TokenWalla's sign-in. The `vishnu.vy143` account already owns Search
   Console, so it makes sense here too. Create a project called **TokenWalla**,
   or reuse one if it already exists.
2. **APIs & Services → OAuth consent screen** (labelled **Google Auth Platform
   → Branding** in the newer console):
   - User type: **External**
   - App name: **TokenWalla**. Support email: your email. Logo: `public/logo.png`.
   - App domain: `https://www.tokenwalla.com`. Privacy policy:
     `https://www.tokenwalla.com/privacy`. Terms: your terms URL, if you have one.
   - Authorised domain: `tokenwalla.com`
   - Scopes: only **`openid`**, **`email`** and **`profile`**. These are
     non-sensitive, so Google does **not** require an app review.
3. **Audience → Publish app** (move it from *Testing* to *In production*).
   While it is in Testing, only listed test users can sign in.

## 2. Web client: the website (this PR)

**APIs & Services → Credentials → Create credentials → OAuth client ID**

- Application type: **Web application**. Name: `TokenWalla web`.
- **Authorised JavaScript origins**:
  - `https://www.tokenwalla.com`
  - `https://tokenwalla.com`
  - `http://localhost:3000` (local dev)
  - Vercel preview URLs can't be wildcarded. Add one by hand if you want to
    try the button on a preview.
- Authorised redirect URIs: **leave empty.** The button uses Google's popup
  and ID token, not a redirect.

Copy the **Client ID** (`…apps.googleusercontent.com`). The client *secret*
is not used anywhere, so don't put it in any variable.

## 3. Turn it on

The client ID is a public identifier, not a secret: the browser sees it.

| Where | Variable | Value |
|---|---|---|
| **Railway** (API service) | `GOOGLE_OAUTH_CLIENT_IDS` | the Web client ID. Later, the Android and iOS ones too, comma separated |
| **Vercel** (Production, and Preview if wanted) | `REACT_APP_GOOGLE_CLIENT_ID` | the same Web client ID |

- Set Railway first. Adding a variable restarts the service, which is fine.
- Then set Vercel and **redeploy** the website. `REACT_APP_*` values are
  baked in at build time, so the button appears only after a fresh build.

To turn it off again, delete `REACT_APP_GOOGLE_CLIENT_ID` on Vercel and
redeploy (the button goes away), and/or empty `GOOGLE_OAUTH_CLIENT_IDS` on
Railway (the API refuses). People who signed in with Google can still log in
with their mobile + OTP: every Google account is linked to a verified number.

## 4. Check it

1. Open `https://www.tokenwalla.com/login` in a private window. A **Continue
   with Google** button sits under "or".
2. Sign in with a Google account that has never used TokenWalla. You're asked
   for a mobile number, then the OTP. Use your own number: you land signed in,
   and the admin shows the link under **Users → Google identities**.
3. Log out, then tap Continue with Google again. You go straight in, with no OTP.
4. If the button doesn't render, open DevTools → Console. A
   `Content-Security-Policy` error means `vercel.json`'s CSP didn't deploy. An
   `origin_mismatch` error means the address bar's origin isn't in step 2's
   list.

## 5. Hospital staff (ROADMAP 62, slice 2): nothing more to set up

It uses the same Web client and the same two variables. No new Google Cloud step.

To give a staff member Google sign-in, the **hospital** (not you) does this:
1. Sign in at `/Hlogin` with the hospital mobile and password, open **Profile**, and find **Google sign-in**.
2. Tap **Add a Google account**. An OTP is texted to the hospital's own mobile; enter it.
3. Pick the staff member's Google account. They can now use **Continue with Google** on `/Hlogin`.

Good to know:
- **Removing** an account signs out the devices it opened. Devices signed in with the password are not touched.
- **Resetting the hospital password** removes *every* linked account, so staff must be added again.
- A Google account that isn't linked is told how to get linked; it never creates a hospital.
- The installed app has no Google button yet (slice 3), so staff still use the password there.

## 6. Later: the app (ROADMAP 62, slice 3)

The app needs two more OAuth clients in the same project:

- **Android**: package `com.vishnu2004.Tokenwalla`, plus the **SHA-1** of the
  signing key. Use the *Play app signing* key from Play Console → Setup → App
  signing, and also the EAS upload/development key if you want Google sign-in
  in dev builds (`eas credentials`).
- **iOS**: the app's bundle ID from `app.json`.

Their client IDs are added to Railway's `GOOGLE_OAUTH_CLIENT_IDS` (comma
separated, after the Web one). The app calls the same two endpoints as the
website.
