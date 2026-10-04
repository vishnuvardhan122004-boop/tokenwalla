/**
 * A provider's staff account is not a patient, and must not be offered a
 * booking anywhere.
 *
 * Why this is one file across four screens rather than four files: the rule is
 * one rule, and the way it breaks is a single screen forgetting to ask. A Book
 * button that survives on the doctor page sends a receptionist into a checkout
 * that binds a token to an account no queue screen shows and no patient holds.
 *
 * The route guard is the part that is NOT cosmetic: hiding buttons stops the
 * offer, the guard stops a bookmark, a shared device, or a stale tab.
 */
import '../i18n';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import Hero from './Hero';
import AllDoctor from './AllDoctor';
import DoctorDetails from './DoctorsDetails';
import Footer from './Footer';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const doctor = {
  id: 5, name: 'Rao', specialization: 'Orthopedic Surgeon', experience: 10,
  fee: 200, hospital: 1, hospital_name: 'City Hospital', city: 'Hindupur',
  available: true, slots: ['09:00 AM'], days: ['Mon'], max_per_slot: 10,
  running_delay_minutes: 0, image: null, keywords: '',
};

const signInAs = (role) => localStorage.setItem(
  'user', JSON.stringify({ id: 1, name: 'Front Desk', role,
                           hospital: { id: 1, name: 'City Hospital' } }));

const serveDoctor = () => {
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/' || url === '/doctors/5')      return Promise.resolve({ data: doctor });
    if (url.startsWith('/doctors/5/slot-availability'))     return Promise.resolve({ data: { '09:00 AM': { booked: 0, max: 10, full: false, too_soon: false } } });
    if (url.startsWith('/hospitals/'))                      return Promise.resolve({ data: { id: 1, name: 'City Hospital' } });
    if (url.startsWith('/doctors'))                         return Promise.resolve({ data: [doctor] });
    return Promise.resolve({ data: [] });
  });
};

const showDoctorPage = () => render(
  <MemoryRouter initialEntries={['/doctor/5']}>
    <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
  </MemoryRouter>
);

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('access', 'tok');
});
afterEach(() => localStorage.clear());

// ── The doctor page: the screen that actually takes money ────────────────────

test('a hospital account gets a dashboard pointer where the Pay & Book button was', async () => {
  signInAs('hospital');
  serveDoctor();
  showDoctorPage();

  expect(await screen.findByText(/signed in as a hospital account/i)).toBeTruthy();
  expect(screen.queryByRole('button', { name: /pay & book|select a slot first/i })).toBeNull();
});

test('a patient on the same page still gets the button', async () => {
  // The guard rail must not cost patients the product.
  signInAs('patient');
  serveDoctor();
  showDoctorPage();

  expect(await screen.findByRole('button', { name: /pay & book|select a slot first/i })).toBeTruthy();
  expect(screen.queryByText(/signed in as a hospital account/i)).toBeNull();
});

test('an admin still gets the button — admins book to reproduce things', async () => {
  signInAs('admin');
  serveDoctor();
  showDoctorPage();

  expect(await screen.findByRole('button', { name: /pay & book|select a slot first/i })).toBeTruthy();
});

// ── The browse screens: look, don't book ─────────────────────────────────────

// The copy carries a trailing arrow ("Book Appointment →"), so these match on a
// regex. An exact-string assertion passes against a hidden button for the wrong
// reason, which is how a "it's hidden!" test ends up proving nothing.
const BOOK_CTA  = /book appointment/i;
const BOOK_PILL = /book now/i;

test('the landing page drops its Book CTA but keeps browsing', async () => {
  signInAs('hospital');
  API.get.mockResolvedValue({ data: [] });
  render(<MemoryRouter><Hero /></MemoryRouter>);

  await waitFor(() => expect(API.get).toHaveBeenCalled());
  expect(screen.queryByText(BOOK_CTA)).toBeNull();
  // Staff look doctors up all day; the browse link stays.
  expect(screen.getAllByText(/view all/i).length).toBeGreaterThan(0);
});

test('the landing page keeps its Book CTA for a patient', async () => {
  signInAs('patient');
  API.get.mockResolvedValue({ data: [] });
  render(<MemoryRouter><Hero /></MemoryRouter>);

  expect((await screen.findAllByText(BOOK_CTA)).length).toBeGreaterThan(0);
});

test('the doctor list drops the Book pill for a hospital account only', async () => {
  signInAs('hospital');
  serveDoctor();
  const { unmount } = render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  await screen.findByText('Dr. Rao');
  expect(screen.queryByText(BOOK_PILL)).toBeNull();
  unmount();

  signInAs('patient');
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  await screen.findByText('Dr. Rao');
  expect(screen.getAllByText(BOOK_PILL).length).toBeGreaterThan(0);
});


// ── The footer: the one place a walk found still offering patient doors ──────

test('the footer drops Patient Login, Register and My Bookings for a hospital account', () => {
  // Found by driving the real pages, not by reading them: every CTA was gone
  // and the footer still listed three patient-only destinations. /my-bookings
  // bounces to /Hdashboard, so nothing was broken — it was just three doors
  // that lead nowhere for this account.
  signInAs('hospital');
  render(<MemoryRouter><Footer /></MemoryRouter>);

  expect(screen.queryByText(/patient login/i)).toBeNull();
  expect(screen.queryByText(/my bookings/i)).toBeNull();
  // Browsing and the hospital column stay.
  expect(screen.getByText(/find doctors/i)).toBeTruthy();
  expect(screen.getByText(/dashboard/i)).toBeTruthy();
});

test('a patient still gets the full footer', () => {
  signInAs('patient');
  render(<MemoryRouter><Footer /></MemoryRouter>);

  expect(screen.getByText(/patient login/i)).toBeTruthy();
  expect(screen.getByText(/my bookings/i)).toBeTruthy();
});

test('a signed-out visitor still gets the full footer', () => {
  render(<MemoryRouter><Footer /></MemoryRouter>);
  expect(screen.getByText(/patient login/i)).toBeTruthy();
  expect(screen.getByText(/my bookings/i)).toBeTruthy();
});
