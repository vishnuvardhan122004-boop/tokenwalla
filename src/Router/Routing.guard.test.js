/**
 * The patient-only routes, and who is turned away from them.
 *
 * Hiding the Book buttons from a provider's staff account (hospitalBooking
 * .test.js) is the offer; this is the enforcement. /payment, /booking-token,
 * /my-bookings and /my-documents are all behind this one component, so a
 * bookmark, a shared reception browser or a tab left open from yesterday is the
 * case it has to answer — and it has to answer it by sending staff to their own
 * dashboard, not to a login screen they are already past.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import { RequireAuth } from './Routing';

const Guarded = () => <div>patient screen</div>;

const show = (path = '/my-bookings') => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/my-bookings" element={<RequireAuth><Guarded /></RequireAuth>} />
      <Route path="/login"      element={<div>login screen</div>} />
      <Route path="/Hdashboard" element={<div>hospital dashboard</div>} />
    </Routes>
  </MemoryRouter>
);

const signIn = (role) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ id: 1, role }));
};

afterEach(() => localStorage.clear());

test('a patient gets the screen', () => {
  signIn('patient');
  show();
  expect(screen.getByText('patient screen')).toBeTruthy();
});

test('a hospital account is sent to its dashboard, not to login', () => {
  // Not /login: they ARE signed in, just not as a patient. A login redirect
  // reads as "your session expired" and invites them to sign in again, into
  // the same wall.
  signIn('hospital');
  show();
  expect(screen.getByText('hospital dashboard')).toBeTruthy();
  expect(screen.queryByText('patient screen')).toBeNull();
});

test('an admin gets the screen — admins are patient-capable', () => {
  signIn('admin');
  show();
  expect(screen.getByText('patient screen')).toBeTruthy();
});

test('signed out still goes to login', () => {
  show();
  expect(screen.getByText('login screen')).toBeTruthy();
});

test('a user object with no access token is treated as signed out', () => {
  localStorage.setItem('user', JSON.stringify({ id: 1, role: 'patient' }));
  show();
  expect(screen.getByText('login screen')).toBeTruthy();
});
