import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import HospitalStaff from './HospitalStaff';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
}));

const person = (o) => ({
  staff_id: null, name: 'Ravi', main_desk: false, phone: '', upi: '', removed: false, active: true,
  bookings: 0, earned: '0.00', paid: '0.00', unpaid: '0.00', ...o,
});
const BOARD = { hospitals: [
  { hospital_id: 3, hospital_name: 'Apollo', city: 'Hyd', bookings: 5, earned: '35.00', staff: [
    person({ staff_id: 8, name: 'Latha', phone: '9222222222', upi: 'latha@okhdfc', bookings: 4, earned: '28.00', paid: '7.00', unpaid: '21.00' }),
    person({ name: 'Ravi', main_desk: true, bookings: 1, earned: '7.00', unpaid: '7.00' }),
    person({ staff_id: 9, name: 'Sita', removed: true, active: false }),
  ] },
  { hospital_id: 4, hospital_name: 'Rainbow', city: '', bookings: 0, earned: '0.00', staff: [] },
] };

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockImplementation((url) => Promise.resolve(
    { data: url.startsWith('/payment/') ? BOARD : [] }));
});

test('shows each hospital with its staff ranked, money split and tags', async () => {
  render(<HospitalStaff />);
  const latha = (await screen.findByText('Latha')).closest('.hs-row');
  expect(within(latha).getByText('₹28.00')).toBeInTheDocument();
  expect(within(latha).getByText('Paid ₹7.00 · Owed ₹21.00')).toBeInTheDocument();
  expect(within(latha).getByText('9222222222 · latha@okhdfc')).toBeInTheDocument();
  expect(within(latha).getByText('1')).toBeInTheDocument();
  expect(screen.getByText('Main desk')).toBeInTheDocument();
  expect(screen.getByText('Removed')).toBeInTheDocument();
  expect(screen.getByText('No desk staff yet.')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/payment/incentives/leaderboard/', { params: { period: 'month' } });
});

test('the period buttons reload with that period', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  await userEvent.click(screen.getByRole('button', { name: 'This week' }));
  expect(API.get).toHaveBeenLastCalledWith('/payment/incentives/leaderboard/', { params: { period: 'week' } });
  expect(screen.getByRole('button', { name: 'This week' })).toHaveAttribute('aria-pressed', 'true');
});

test('Manage staff opens the hospital staff editor for that hospital', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Rainbow');
  const card = screen.getByText('Rainbow').closest('.hs-card');
  await userEvent.click(within(card).getByRole('button', { name: 'Manage staff' }));
  expect(API.get).toHaveBeenCalledWith('/hospitals/4/staff/');
  expect(await within(card).findByRole('button', { name: /add a person/i })).toBeInTheDocument();
});

test('a failed load says so in plain words', async () => {
  API.get.mockRejectedValue(new Error('x'));
  render(<HospitalStaff />);
  expect(await screen.findByText('Could not load hospital staff. Try again.')).toBeInTheDocument();
});
