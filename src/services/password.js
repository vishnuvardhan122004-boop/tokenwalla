/**
 * Client-side password rule for the screens that SET a password: the register
 * page and the sign-up popup on the login page.
 *
 * The server is the real gate (Django's validators: min 6, not all-numeric, not
 * a common password, not similar to the mobile or name) and refuses through a
 * field-keyed serializer error the screens show. These two checks only save the
 * round trip for the cheap, exact cases.
 *
 * Mirrors passwordComplaint() in the mobile app's utils/password.ts — two
 * spellings of "valid password" across repos is how they drift. Change one,
 * change the other.
 */
export function passwordComplaint(password) {
  // Checked first: an all-numeric password also fails the rule below (no
  // letter), which would otherwise hide this, the more specific message.
  if (/^\d+$/.test(password)) return 'Password cannot be entirely numbers';
  // `.` and not a symbol whitelist: the server accepts anything Django's
  // validators allow. The old [A-Za-z\d] class rejected `Test@1234` in the
  // browser and never let the request out.
  if (!/^(?=.*[A-Za-z])(?=.*\d).{6,}$/.test(password)) {
    return 'Min 6 chars with at least one letter & number';
  }
  return '';
}

export default passwordComplaint;
