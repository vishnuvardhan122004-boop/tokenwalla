/**
 * ROADMAP 97. Left alone, phone Checkout opens on one pre-picked UPI app even
 * where it isn't installed, and Pay hangs until the payment times out.
 */
import fs from 'fs';
import path from 'path';
import { CHECKOUT_CONFIG } from './razorpay';

// The app keeps the same object (tokenwalla.app utils/payment.ts) and this
// same literal in utils/payment.upiIntent.test.ts: change all four together.
test('the checkout setting is the one both repos use', () => {
  expect(CHECKOUT_CONFIG).toEqual({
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
  });
});

const sources = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
  const p = path.join(dir, e.name);
  if (e.isDirectory()) return sources(p);
  return /\.jsx?$/.test(e.name) && !/\.test\.jsx?$/.test(e.name) ? [p] : [];
});

test('every checkout on the site opens with it: booking, reschedule fee, shop, live queue', () => {
  const checkouts = sources(path.join(__dirname, '..'))
    .filter((f) => fs.readFileSync(f, 'utf8').includes('new window.Razorpay('));
  expect(checkouts.map((f) => path.basename(f)).sort()).toEqual(['LiveQueueUnlock.js', 'MyBookings.js', 'Payment.js', 'ShopBook.js']);
  for (const f of checkouts) {
    expect([f, fs.readFileSync(f, 'utf8').includes('config: CHECKOUT_CONFIG')]).toEqual([f, true]);
  }
});

// Without the patient's number Checkout first asks them to type it, a screen
// before the UPI apps (the reschedule fee did, until 1 Dec 2026).
test('patient checkouts fill in the signed-in patient\'s mobile', () => {
  const src = (f) => fs.readFileSync(path.join(__dirname, '..', 'componets', f), 'utf8');
  expect(src('Payment.js')).toMatch(/contact:\s*user\?\.mobile/);
  expect(src('MyBookings.js')).toMatch(/contact:\s*me\.mobile/);
  expect(src('LiveQueueUnlock.js')).toMatch(/contact:\s*me\.mobile/);
});
