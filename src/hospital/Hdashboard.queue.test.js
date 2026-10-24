/**
 * The live queue — audit HD-3 and HD-4 (2026-10-10).
 *   HD-3: a booking made for someone else showed the ACCOUNT holder's name,
 *         so reception called out the son for the mother.
 *   HD-4: Hold is a server toggle; the buttons had no in-flight guard, so a
 *         second tap reversed the first. The client now says which way and
 *         sends one request per patient at a time.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const pad = (n) => String(n).padStart(2, '0');
const d = new Date();
const TODAY = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

const waiting = {
  id: 5, token: 'TW-5', status: 'CONFIRMED', date: TODAY, slot: '09:00 AM',
  doctor_name: 'Dr. Kumar', user_name: 'Ravi', user_mobile: '9800000001',
  patient_name: 'Lakshmi', patient_mobile: '9800000002', is_for_other: true,
};

const EMPTY = { waiting: [], onHold: [], inProgress: [], completed: [] };

const setup = (queue = { ...EMPTY, waiting: [waiting] }) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) {
      return Promise.resolve({ data: queue });
    }
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    return Promise.reject(new Error('not found'));
  });
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('the queue names the patient the visit is for, and who booked it', async () => {
  setup();
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByText('Lakshmi')).toBeInTheDocument();
  expect(screen.getByText('Booked by Ravi')).toBeInTheDocument();
  expect(screen.getByText('9800000002')).toBeInTheDocument();
});

test('Hold says which way, and a double tap sends one request', async () => {
  setup();
  let release;
  API.patch.mockImplementation(() => new Promise((r) => { release = r; }));
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  const hold = await screen.findByRole('button', { name: /hold/i });

  await userEvent.click(hold);
  await userEvent.click(hold);

  expect(API.patch).toHaveBeenCalledTimes(1);
  expect(API.patch).toHaveBeenCalledWith('/bookings/hold/5/', { action: 'hold' });
  release({ data: {} });
});

// ── Layout (ROADMAP item 53, slice 1) ────────────────────────────────────────
const booking = (id, name, status) => ({
  id, token: `TW-${id}`, status, date: TODAY, slot: '10:00 AM',
  doctor_name: 'Dr. Kumar', user_name: name, user_mobile: '9800000003',
  patient_name: name, patient_mobile: '9800000003', is_for_other: false,
});

test('an empty section is its header alone, and the top count tiles are gone', async () => {
  setup();
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByText('Lakshmi')).toBeInTheDocument();

  expect(screen.getByText(/In Progress \(0\)/)).toBeInTheDocument();
  expect(screen.getByText(/Completed \(0\)/)).toBeInTheDocument();
  expect(screen.queryByText('No patients')).not.toBeInTheDocument();
  expect(screen.queryByText(/Today Total/)).not.toBeInTheDocument();
});

test('Waiting says so when nobody is waiting', async () => {
  setup({ ...EMPTY });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByText('No patients')).toBeInTheDocument();
});

test('Completed stays closed, with its count, until the header is tapped', async () => {
  setup({ ...EMPTY, completed: [booking(9, 'Meena', 'COMPLETED')] });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  const header = await screen.findByRole('button', { name: /Completed \(1\)/ });

  expect(screen.queryByText('Meena')).not.toBeInTheDocument();
  expect(header).toHaveAttribute('aria-expanded', 'false');

  await userEvent.click(header);
  expect(screen.getByText('Meena')).toBeInTheDocument();
  expect(screen.getByText(/Share document/)).toBeInTheDocument();
  expect(header).toHaveAttribute('aria-expanded', 'true');

  await userEvent.click(header);
  expect(screen.queryByText('Meena')).not.toBeInTheDocument();
});

test('with nobody completed the header is inert', async () => {
  setup();
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByRole('button', { name: /Completed \(0\)/ })).toBeDisabled();
});

test('In Progress and On Hold list their patients with the same actions as before', async () => {
  setup({
    ...EMPTY,
    inProgress: [booking(11, 'Geeta', 'IN_PROGRESS')],
    onHold: [booking(12, 'Hari', 'ON_HOLD')],
  });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  expect(await screen.findByText('Geeta')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Mark Complete' })).toBeInTheDocument();
  expect(screen.getByText(/On Hold \(1\)/)).toBeInTheDocument();
  expect(screen.getByText('Hari')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Resume/ })).toBeInTheDocument();
});
