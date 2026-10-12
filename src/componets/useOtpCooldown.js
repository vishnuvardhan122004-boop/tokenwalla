import { useEffect, useState } from 'react';

/* ── Mirror the server's 60s OTP cooldown in the UI ───────────────────────
   /auth/otp/request/ refuses a second send to the same number inside 60
   seconds (users.auth_views.RequestOTPView → `otp_limit:<mobile>`), and
   every OTP button on the site was disabled only while its own request was
   in flight — which is ~200ms. So the button came back live immediately,
   the 429 looked like a transient failure, and a user who kept tapping got
   a real SMS the instant each cooldown lapsed: one text per minute, for as
   long as they kept tapping.

   Seen live on 2026-10-03 — 5 SMS to one number in 4 minutes with 13
   requests 429'd in between. The caps all held (the 10/day ceiling would
   have stopped it at ten), but the recipient's phone still rang every
   minute, and the person tapping had no way to know why.

   So the countdown is the fix: it turns an invisible 429 into a visible
   wait. Keep the default at 60 to match the server — a shorter one just
   puts the 429 back.
─────────────────────────────────────────────────────────────────────────── */
export default function useOtpCooldown(seconds = 60) {
  const [left, setLeft] = useState(0);

  useEffect(() => {
    if (left <= 0) return;
    const t = setTimeout(() => setLeft((n) => n - 1), 1000);
    return () => clearTimeout(t);
  }, [left]);

  return [left, () => setLeft(seconds)];
}
