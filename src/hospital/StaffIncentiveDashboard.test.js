/**
 * The staff-incentive dashboard on the hospital's Payments tab (ROADMAP 60).
 * It exists so the front desk understands the scheme without asking anyone:
 * what they earn, what is waiting, what was paid and when, and the rules. It
 * shows totals only, never a patient or a booking.
 */
import { render, screen, within } from '@testing-library/react';
import API from '../services/api';
import StaffIncentiveDashboard from './StaffIncentiveDashboard';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const DATA = {
  enabled: true, per_booking: '4.75', month_count: 2, month_amount: '9.50',
  unpaid_amount: '14.25', paid_total: '23.75', payee_set: true, payee_name: 'Ravi',
  frequency: 'WEEKLY', frequency_days: 7, next_payout_date: '2026-11-14',
  daily: [
    { date: '2026-11-06', count: 2, amount: '9.50' },
    { date: '2026-11-05', count: 1, amount: '4.75' },
  ],
  payments: [{ paid_at: '2026-11-01T10:00:00Z', utr: 'UTR-77', count: 5, amount: '23.75' }],
};

const setup = (data = DATA) => {
  API.get.mockImplementation(() => data instanceof Error ? Promise.reject(data) : Promise.resolve({ data }));
  render(<StaffIncentiveDashboard hospitalId={1} />);
};

beforeEach(() => jest.clearAllMocks());

test('shows the four numbers a front desk asks about', async () => {
  setup();
  expect(await screen.findByText('This month')).toBeInTheDocument();
  expect(screen.getByTestId('inc-month')).toHaveTextContent('₹9.50');
  expect(screen.getByTestId('inc-month')).toHaveTextContent('2 bookings');
  expect(screen.getByTestId('inc-waiting')).toHaveTextContent('₹14.25');
  expect(screen.getByTestId('inc-paid')).toHaveTextContent('₹23.75');
  expect(screen.getByTestId('inc-next')).toHaveTextContent(/14 Nov 2026/);
  expect(screen.getByTestId('inc-next')).toHaveTextContent(/weekly/i);
  expect(API.get).toHaveBeenCalledWith('/hospitals/1/incentive/');
});

test('explains how it works in plain words, including what does not count', async () => {
  setup();
  expect(await screen.findByText(/How it works/i)).toBeInTheDocument();
  expect(screen.getByText(/₹4\.75 for every booking/i)).toBeInTheDocument();
  expect(screen.getByText(/walk-in/i)).toBeInTheDocument();
  expect(screen.getByText(/refunded/i)).toBeInTheDocument();
  expect(screen.getByText(/Ravi/)).toBeInTheDocument();
});

test('lists the last days and the payments with their UTR', async () => {
  setup();
  const days = await screen.findByTestId('inc-daily');
  expect(within(days).getAllByRole('row')).toHaveLength(3);           // header + 2 days
  expect(within(days).getByText('₹4.75')).toBeInTheDocument();
  const pays = screen.getByTestId('inc-payments');
  expect(within(pays).getByText('UTR-77')).toBeInTheDocument();
  expect(within(pays).getByText('₹23.75')).toBeInTheDocument();
});

test('one booking is singular and empty histories say so', async () => {
  setup({ ...DATA, month_count: 1, daily: [], payments: [], next_payout_date: null });
  expect(await screen.findByTestId('inc-month')).toHaveTextContent('1 booking');
  expect(screen.getByTestId('inc-month')).not.toHaveTextContent('1 bookings');
  expect(screen.getByText(/No bookings earned in the last 30 days/i)).toBeInTheDocument();
  expect(screen.getByText(/No payments yet/i)).toBeInTheDocument();
  expect(screen.getByTestId('inc-next')).toHaveTextContent('—');
});

// The hospital-level payee form is gone from Payments (2026-11-30): with no
// saved payee and no staff, the only thing to do is add staff.
test('with nobody named it says to add staff, never to add a UPI', async () => {
  setup({ ...DATA, payee_set: false, payee_name: '' });
  expect(await screen.findByText('Add your staff below.')).toBeInTheDocument();
  expect(screen.queryByText(/Add a UPI/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/UPI below/i)).not.toBeInTheDocument();
  expect(screen.getByText(/paid by TokenWalla to each person's own UPI/)).toBeInTheDocument();
  expect(screen.queryByText(/start earning/i)).not.toBeInTheDocument();
});

test('while the flag is off it says it is not switched on and shows no money', async () => {
  setup({ ...DATA, enabled: false });
  expect(await screen.findByText(/not switched on yet/i)).toBeInTheDocument();
  expect(screen.queryByTestId('inc-month')).not.toBeInTheDocument();
});

test('renders nothing when the totals cannot be read', async () => {
  setup(new Error('boom'));
  await Promise.resolve();
  expect(screen.queryByText(/Staff incentive/i)).not.toBeInTheDocument();
});

// STAFF_NAMED_ONLY (ROADMAP 85b): rewards go to named staff, never the
// hospital's own UPI, so a hospital with nobody added is asked for staff.
test('named-only with no staff asks for staff, not for a UPI', async () => {
  setup({ ...DATA, payee_set: false, named_only: true, people: [{ staff_id: null, name: 'Main desk' }] });
  expect(await screen.findByText('Add your staff below.')).toBeInTheDocument();
  expect(screen.queryByText(/Add a UPI below/)).not.toBeInTheDocument();
});
