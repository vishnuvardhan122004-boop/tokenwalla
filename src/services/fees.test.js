/**
 * The website's mirror of backend/payments/fees.py.
 *
 * It is a FALLBACK — checkout renders the server's own fee_breakdown — but it
 * has to agree with the backend when it does run, and `collection_mode` now
 * decides whether the Appointment Pass is offered at all. The app carries the
 * same mirror and the same test (utils/fees.test.ts); edit both or they drift.
 */
import fs from 'fs';
import path from 'path';
import { computeFeeBreakdown, PLATFORM_FEE, GATEWAY_FEE, GST_RATE } from './fees';

test('SERVICE_ONLY (the default) charges only the service fee online', () => {
  const b = computeFeeBreakdown(200);
  expect(b.doctor_fee).toBe(0);
  expect(b.offline_doctor_fee).toBe(200);
  expect(b.final_amount).toBe(25.37);
});

test('FULL adds the consultation fee to the online total', () => {
  expect(computeFeeBreakdown(200, 'FULL').final_amount).toBe(225.37);
});

test('the three constants still match backend/payments/fees.py', () => {
  // The comment at the top of fees.js has always said "keep in sync". A comment
  // is not a mechanism: the asserts below pin the mirror to ITSELF, so a change
  // made only in fees.py drifted silently. This reads the backend file and
  // fails at the moment the two disagree — the one place that can notice.
  // The app carries a third copy it cannot check from its own repo, so when
  // this test goes red, update utils/fees.ts too (it needs a store release).
  const py = fs.readFileSync(
    path.join(__dirname, '../../backend/payments/fees.py'), 'utf8');
  const constant = (name) => {
    const m = py.match(new RegExp(`^${name}\\s*=\\s*Decimal\\('([\\d.]+)'\\)`, 'm'));
    if (!m) throw new Error(`${name} not found in backend/payments/fees.py`);
    return Number(m[1]);
  };
  expect(PLATFORM_FEE).toBe(constant('PLATFORM_FEE'));
  expect(GATEWAY_FEE).toBe(constant('GATEWAY_FEE'));
  expect(GST_RATE).toBe(constant('GST_RATE'));
});

test('reports a canonical collection_mode — checkout gates the pass on it', () => {
  // Blank/unknown reports SERVICE_ONLY rather than echoing the input, so a
  // doctor nobody configured is never treated as collecting online.
  expect(computeFeeBreakdown(200, '').collection_mode).toBe('SERVICE_ONLY');
  expect(computeFeeBreakdown(200, 'WHATEVER').collection_mode).toBe('SERVICE_ONLY');
  expect(computeFeeBreakdown(200, 'FULL').collection_mode).toBe('FULL');
});
