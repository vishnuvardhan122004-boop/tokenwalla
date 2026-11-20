// src/services/fees.js
// Client-side mirror of backend/payments/fees.py, kept ONLY for the hospital
// dashboard's illustrative "what-if" previews (the static ₹500 example and the
// live preview while a hospital edits a doctor's collection mode) — figures
// that are explanatory, never charged.
//
// Checkout reads the server-computed `doctor.fee_breakdown` instead, so the
// quoted price can't drift from what the backend actually charges; this is only
// its fallback when an older backend doesn't serve that field (better a preview
// that may be stale than a checkout stuck on "Loading…"). The amount actually
// charged always comes from the server's order. Keep the constants below in
// sync with payments/fees.py.

export const PLATFORM_FEE = 20.53;
export const GATEWAY_FEE  = 1.5;
export const GST_RATE     = 0.18;
// Display only (mirrors SERVICE_FEE_WAS in payments/fees.py): the struck-out
// reference beside the ₹26 that is actually charged. Never used in money math.
export const SERVICE_FEE_WAS = 35;

const round2 = (n) => Math.round((Number(n) + Number.EPSILON) * 100) / 100;

// doctor_fee is a GST-exempt healthcare service; GST applies only to the
// platform + gateway fees. Mirrors compute_fee_breakdown().
//
// Anything other than an explicit "FULL" means the consultation fee is
// collected at the clinic, so nothing is captured online for the doctor and no
// payout is owed — `offline_doctor_fee` carries the amount payable at the desk.
// Blank/unset counts as service-only, same as the backend.
export function computeFeeBreakdown(doctorFee, collectionMode = "SERVICE_ONLY") {
  const fee          = round2(doctorFee || 0);
  const serviceOnly  = collectionMode !== "FULL";
  const doctor_fee   = serviceOnly ? 0 : fee;
  const offline_doctor_fee = serviceOnly ? fee : 0;
  const platform_fee = round2(PLATFORM_FEE);
  const gateway_fee  = round2(GATEWAY_FEE);
  const taxable      = round2(platform_fee + gateway_fee);
  const gst_amount   = round2(taxable * GST_RATE);
  const final_amount = round2(doctor_fee + platform_fee + gateway_fee + gst_amount);
  return {
    doctor_fee, offline_doctor_fee, platform_fee, gateway_fee,
    // Canonical, like the backend: a blank/unknown mode reports as SERVICE_ONLY.
    // Checkout reads this to decide whether an Appointment Pass applies.
    collection_mode: serviceOnly ? "SERVICE_ONLY" : "FULL",
    taxable_value: taxable, gst_amount, final_amount,
    // What TokenWalla charges the patient on top of the consultation fee.
    // Never deducted from the doctor — they receive their fee in full.
    service_total: round2(platform_fee + gateway_fee + gst_amount),
  };
}
