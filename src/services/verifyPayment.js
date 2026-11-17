import API from './api';

// POST /payment/verify/ — retried on a dropped connection or a 5xx, because by
// the time this runs the patient has already paid. One failed call used to end
// in "Contact support" with the money taken and no token. Verify is idempotent
// on the server (keyed by the payment id), so a retry can never double-book.
// A 4xx is the server's answer and is returned at once.
export default async function verifyPayment(body, delays = [1500, 3000]) {
  for (let i = 0; ; i++) {
    try {
      return await API.post('/payment/verify/', body);
    } catch (err) {
      const status = err?.response?.status;
      if (i >= delays.length || (status && status < 500)) throw err;
      await new Promise((r) => setTimeout(r, delays[i]));
    }
  }
}
