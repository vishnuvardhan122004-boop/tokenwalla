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
