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

// Opens Checkout on the UPI app buttons, never on one pre-picked app.
// Left alone, mobile Checkout opens as a single "Pay ₹26 · PhonePe" button,
// even on a phone without PhonePe: Pay then does nothing until the payment
// times out, and Checkout offers PhonePe again (seen 1 Dec 2026 on an Oppo with
// only Google Pay; why the dashboard was ~48% "customer drop-off" timeouts).
// Any display block switches that view off; Razorpay has no option for it alone.
// UPI only (Vishnu, 1 Dec 2026): a phone sees the four app buttons straight
// away, none picked, with Razorpay's own "Recommended" and "UPI" rows gone; a
// computer sees the UPI QR. Cards, net banking, wallets and other UPI apps are
// deliberately not offered. Razorpay drew only these four of the apps tried.
export const CHECKOUT_CONFIG = {
  display: {
    blocks: {
      upi: {
        name: 'Pay with your UPI app',
        instruments: [
          { method: 'upi', flows: ['intent'], apps: ['google_pay'] },
          { method: 'upi', flows: ['intent'], apps: ['phonepe'] },
          { method: 'upi', flows: ['intent'], apps: ['paytm'] },
          { method: 'upi', flows: ['intent'], apps: ['cred'] },
          { method: 'upi', flows: ['collect', 'qr'] },   // a computer can't open apps: it gets the UPI QR
        ],
      },
    },
    sequence: ['block.upi'],
    preferences: { show_default_blocks: false },
  },
};
