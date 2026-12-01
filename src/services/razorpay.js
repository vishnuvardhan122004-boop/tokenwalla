// Loads Razorpay Checkout once. Resolves true/false and never hangs: a tag left
// by a FAILED earlier load (ad blocker, offline) is dropped so a retry is a real
// retry. Same behaviour as the loader inside componets/Payment.js.
export default function loadRazorpay() {
  return new Promise((resolve) => {
    if (window.Razorpay) return resolve(true);
    const existing = document.getElementById('razorpay-sdk');
    if (existing) existing.remove();
    const s = document.createElement('script');
    s.id = 'razorpay-sdk';
    s.src = 'https://checkout.razorpay.com/v1/checkout.js';
    s.onload  = () => resolve(Boolean(window.Razorpay));
    s.onerror = () => { s.remove(); resolve(false); };
    document.body.appendChild(s);
  });
}

// Opens Checkout on its full list of ways to pay, never on one pre-picked app.
// Left alone, mobile Checkout opens as a single "Pay ₹26 · PhonePe" button,
// even on a phone without PhonePe: Pay then does nothing until the payment
// times out, and Checkout offers PhonePe again (seen 1 Dec 2026 on an Oppo with
// only Google Pay; why the dashboard was ~48% "customer drop-off" timeouts).
// Any display block switches that view off; Razorpay has no option for it alone.
export const CHECKOUT_CONFIG = {
  display: {
    blocks: { upiapps: { name: 'Pay with a UPI app', instruments: [{ method: 'upi', flows: ['intent'] }] } },
    sequence: ['block.upiapps'],
    preferences: { show_default_blocks: true },
  },
};
