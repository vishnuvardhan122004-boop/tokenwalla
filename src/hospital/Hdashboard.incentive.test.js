/**
 * The staff-incentive card on the hospital dashboard (ROADMAP 60). It is the
 * only place the front desk sees the money, so it must say nothing when the
 * flag is off or the totals could not be read, and must point at Payments when
 * nobody has been named to be paid.
 */
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const TOTALS = {
  enabled: true, per_booking: '4.75', month_count: 2, month_amount: '9.50',
  unpaid_amount: '14.25', paid_total: '0.00', payee_set: true,
};

const setup = (incentive) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url === '/hospitals/1/incentive/') {
      return incentive instanceof Error ? Promise.reject(incentive) : Promise.resolve({ data: incentive });
    }
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter initialEntries={['/']}><Hdashboard /></MemoryRouter>);
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('shows this month and what is waiting to be paid', async () => {
  setup(TOTALS);
  expect(await screen.findByText(/Staff incentive: ₹9\.50 this month \(2 bookings\) · ₹14\.25 waiting to be paid/))
    .toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/hospitals/1/incentive/');
});

test('one booking is singular', async () => {
  setup({ ...TOTALS, month_count: 1, month_amount: '4.75' });
  expect(await screen.findByText(/₹4\.75 this month \(1 booking\)/)).toBeInTheDocument();
});

test('is hidden while the flag is off', async () => {
  setup({ ...TOTALS, enabled: false });
  await waitFor(() => expect(API.get).toHaveBeenCalledWith('/hospitals/1/incentive/'));
  expect(screen.queryByText(/Staff incentive/i)).not.toBeInTheDocument();
});

test('is hidden when the totals cannot be read', async () => {
  setup(new Error('boom'));
  await waitFor(() => expect(API.get).toHaveBeenCalledWith('/hospitals/1/incentive/'));
  expect(screen.queryByText(/Staff incentive/i)).not.toBeInTheDocument();
});

test('with nobody named it points at Payments and shows no money', async () => {
  setup({ ...TOTALS, payee_set: false, month_count: 0, month_amount: '0.00', unpaid_amount: '0.00' });
  expect(await screen.findByText(/Add a UPI in Payments so we can pay it/)).toBeInTheDocument();
  // With the flag on, no UPI means held, not lost: the card must not say earning hasn't started.
  expect(screen.getByText(/bookings still count/)).toBeInTheDocument();
  expect(screen.queryByText(/start earning/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/waiting to be paid/)).not.toBeInTheDocument();
});
