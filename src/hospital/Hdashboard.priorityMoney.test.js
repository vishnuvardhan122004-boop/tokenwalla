/**
 * A priority booking on the hospital queue says what the seat paid online and
 * what the patient still settles at the desk, so staff know what to collect.
 */
import { render, screen } from '@testing-library/react';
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
const base = {
  status: 'CONFIRMED', date: TODAY, slot: '09:00 AM', doctor_name: 'Dr. Kumar', user_name: 'Ravi',
  user_mobile: '9800000001', patient_name: 'Ravi', patient_mobile: '9800000001', is_for_other: false,
};

const setup = (waiting) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting, onHold: [], inProgress: [], completed: [] } });
    if (url === '/hospitals/1/staff/') return Promise.resolve({ data: [] });
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    return Promise.reject(new Error('not found'));
  });
};

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });
afterEach(() => localStorage.clear());

test('a priority booking shows the fee paid online and the amount to collect at the desk', async () => {
  setup([{ ...base, id: 1, token: 'TW-1', is_priority: true, priority_paid: '50.00', collect_at_desk: '200.00' }]);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByTestId('priority-money')).toHaveTextContent('Priority ₹50 paid online · Collect ₹200 at the desk');
});

test('with nothing left to pay it says so; a normal booking shows no money line', async () => {
  setup([
    { ...base, id: 1, token: 'TW-1', is_priority: true, priority_paid: '50.00', collect_at_desk: '0.00' },
    { ...base, id: 2, token: 'TW-2', is_priority: false, priority_paid: null, collect_at_desk: null },
  ]);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByTestId('priority-money')).toHaveTextContent('Nothing to collect');
  expect(screen.getAllByTestId('priority-money')).toHaveLength(1);
});

test('a self check-in token is tagged in Waiting; others are not (ROADMAP 59)', async () => {
  setup([
    { ...base, id: 1, token: 'TW-1', booked_via: 'self' },
    { ...base, id: 2, token: 'TW-2', booked_via: 'web' },
  ]);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByText('Self check-in')).toBeInTheDocument();
  expect(screen.getAllByText('Self check-in')).toHaveLength(1);
});
