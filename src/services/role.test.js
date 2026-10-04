/**
 * One question, one answer, everywhere: is this account a provider's staff
 * account? Every booking entry point on the site now asks it, so a wrong answer
 * either hides booking from patients or offers it to accounts that cannot pay.
 */
import { getStoredUser, isHospitalAccount } from './role';

afterEach(() => localStorage.clear());

test('a hospital account is a staff account; a patient and an admin are not', () => {
  localStorage.setItem('user', JSON.stringify({ role: 'hospital' }));
  expect(isHospitalAccount()).toBe(true);

  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  expect(isHospitalAccount()).toBe(false);

  // Admins have always had My Bookings in the nav and occasionally book to
  // reproduce something — they are patient-capable on purpose.
  localStorage.setItem('user', JSON.stringify({ role: 'admin' }));
  expect(isHospitalAccount()).toBe(false);
});

test('signed out is not a staff account', () => {
  expect(getStoredUser()).toBeNull();
  expect(isHospitalAccount()).toBe(false);
});

test('unparseable storage reads as signed out instead of throwing', () => {
  // A half-written or truncated value would otherwise throw inside a render
  // and blank the page — on the landing page, for every visitor it happened to.
  localStorage.setItem('user', '{not json');
  expect(getStoredUser()).toBeNull();
  expect(isHospitalAccount()).toBe(false);
});

test('an explicit user argument wins over storage', () => {
  // The scan page already holds a parsed user; it must not have to re-read.
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  expect(isHospitalAccount({ role: 'hospital' })).toBe(true);
});
