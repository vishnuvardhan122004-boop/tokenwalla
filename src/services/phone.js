/**
 * Normalising what someone types or pastes into a phone box.
 *
 * Mirrors tenDigitMobile() in the mobile app's utils/phone.ts, case for case.
 * It lives here rather than inline in a component because the same paste has to
 * come out the same way on every phone field in the product — mirrored helpers
 * in these two repos have drifted before.
 */

/**
 * Digits only, 10 max, dropping a leading country code when one is clearly
 * there.
 *
 * The country-code step is the part that matters. A plain digit filter turns a
 * pasted "+91 98765 43210" into "9198765432" — ten digits starting with 9, so
 * every 10-digit mobile check in this app ACCEPTS it and a wrong number goes
 * through clean. On a login or forgot-password box that is a lookup that can
 * never match; on a field that saves, it is a wrong number stored for good.
 * The 91 is dropped only at exactly 12 digits, so a real mobile that begins 91
 * is left alone.
 *
 * An input using this must NOT also carry maxLength. The browser applies
 * maxLength to a paste before onChange fires, so "+91 98765 43210" arrives here
 * already clipped to "+91 98765 " — seven digits, not twelve, and the country
 * code can no longer be recognised. The slice below is the length cap; on a
 * controlled input it is the only one needed.
 */
export function tenDigitMobile(raw) {
  // A leading trunk 0 ("098765 43210", ROADMAP 102) goes the same way, as the
  // server's normalize_mobile already does.
  return (raw || '').replace(/\D/g, '').replace(/^(91|0)(?=\d{10}$)/, '').slice(0, 10);
}

export default tenDigitMobile;
