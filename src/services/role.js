/**
 * Who is signed in, as the rest of the website asks it.
 *
 * The cached user object is read with its own try/catch in nine other
 * components, each with its own idea of what a parse failure means. That is
 * survivable until one question has to be answered the SAME way everywhere —
 * and "should this account be offered a booking?" is exactly that question:
 * one Book button that forgets to ask it is the whole rule, undone.
 *
 * An unreadable `user` key reads as signed out, which is the safe answer for
 * both callers: nothing patient-only is offered to nobody, and nothing is
 * hidden from a patient whose localStorage happens to be mangled.
 */
export function getStoredUser() {
  try {
    const raw = localStorage.getItem('user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

/**
 * True for a hospital / scanning-centre / blood-centre staff account.
 *
 * These accounts manage a provider; they are not patients and cannot be. They
 * have no patient profile, their bookings page would always be empty, and a
 * payment they started would bind a token to a staff account that no queue
 * screen shows. So every booking entry point asks this and stands down.
 *
 * Admins are deliberately NOT included: an admin IS a patient-capable account
 * (the nav has always offered them My Bookings) and support occasionally books
 * to reproduce something.
 */
export function isHospitalAccount(user = getStoredUser()) {
  return user?.role === 'hospital';
}
