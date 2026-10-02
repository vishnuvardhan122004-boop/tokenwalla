/**
 * Payout-field normalising.
 *
 * Mirrors normaliseIfsc() in the mobile app's utils/payout.ts, case for case.
 * The two must agree: the same hospital edits the same payout details from the
 * site and from the phone, and a code that one accepts should not be refused by
 * the other.
 */

/**
 * What an IFSC box should keep from what someone types or pastes.
 *
 * An IFSC is exactly eleven alphanumerics — four letters, a 0, then six more —
 * so anything else in the string is packaging. The form already validates on
 * .trim() and IFSC_RE is case-insensitive, so surrounding whitespace and lower
 * case were never the problem here; what it refused was a separator INSIDE the
 * code, "HDFC 0001234", which is how a bank statement prints one.
 *
 * The slice is also the length cap. Unlike the app's version this input never
 * carried a maxLength, so there was no clipping bug to fix on this side — this
 * is the same helper on both surfaces rather than a repair.
 */
export function normaliseIfsc(raw) {
  return String(raw ?? '').replace(/[^A-Za-z0-9]/g, '').toUpperCase().slice(0, 11);
}

export default normaliseIfsc;
