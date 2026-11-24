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
  expect(screen.getByText('No staff yet.')).toBeInTheDocument();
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

test('a reward completed since the nightly run shows at once, beside Owed', async () => {
  const board = { hospitals: [{ hospital_id: 3, hospital_name: 'Apollo', city: '', bookings: 0, earned: '0.00', staff: [
    person({ staff_id: 8, name: 'Latha', upi: 'latha@okhdfc', waiting_count: 2, waiting_amount: '14.00' }),
    person({ staff_id: 10, name: 'Asha', waiting_count: 1, waiting_amount: '7.00' }),
    person({ staff_id: 9, name: 'Sita', waiting_count: 0, waiting_amount: '0.00' }),
  ] }] };
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/') ? board : [] }));
  render(<HospitalStaff />);
  const latha = (await screen.findByText('Latha')).closest('.hs-row');
  expect(within(latha).getByTestId('hs-waiting')).toHaveTextContent('+₹14.00 just completed (2) · added to Owed tonight');
  expect(within(latha).getByText('Paid ₹0.00 · Owed ₹0.00')).toBeInTheDocument();
  expect(within(screen.getByText('Sita').closest('.hs-row')).queryByTestId('hs-waiting')).toBeNull();
  // No UPI: the nightly run holds it, so never promise tonight.
  expect(within(screen.getByText('Asha').closest('.hs-row')).getByTestId('hs-waiting'))
    .toHaveTextContent('+₹7.00 just completed (1) · add a UPI to move it to Owed');
});

test('the header adds just-completed rewards and warns about ones needing a name', async () => {
  const board = { hospitals: [{ hospital_id: 3, hospital_name: 'Apollo', city: '', bookings: 1, earned: '7.00',
    waiting_count: 2, waiting_amount: '14.00', unnamed_count: 2, unnamed_amount: '14.00', unnamed_name_by: '2026-12-20',
    staff: [] }] };
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/') ? board : [] }));
  render(<HospitalStaff />);
  const card = (await screen.findByText('Apollo')).closest('.hs-card');
  expect(within(card).getByText('· +₹14.00 just completed', { exact: false })).toBeInTheDocument();
  expect(within(card).getByTestId('hs-unnamed'))
    .toHaveTextContent('₹14.00 from 2 visits needs a staff name. No staff added yet: add staff and name them by 20 Dec or they\'re dropped.');
});

test('with staff on the card, the warning just says to name them', async () => {
  const board = { hospitals: [{ hospital_id: 3, hospital_name: 'Apollo', city: '', bookings: 0, earned: '0.00',
    waiting_count: 0, waiting_amount: '0.00', unnamed_count: 1, unnamed_amount: '7.00', unnamed_name_by: '2026-12-20',
    staff: [person({ staff_id: 8, name: 'Latha' })] }] };
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/') ? board : [] }));
  render(<HospitalStaff />);
  expect(await screen.findByTestId('hs-unnamed'))
    .toHaveTextContent('₹7.00 from 1 visit needs a staff name. Name it by 20 Dec or it\'s dropped.');
});

test('no warning when nothing needs a name', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  expect(screen.queryByTestId('hs-unnamed')).toBeNull();
});

test('Bookings opens that person\'s list, and Name them opens the held rewards', async () => {
  const board = { hospitals: [{ hospital_id: 3, hospital_name: 'Apollo', city: '', bookings: 0, earned: '0.00',
    waiting_count: 1, waiting_amount: '7.00', unnamed_count: 1, unnamed_amount: '7.00', unnamed_name_by: '2026-12-20',
    staff: [person({ staff_id: 8, name: 'Latha', upi: 'l@okhdfc', waiting_count: 1, waiting_amount: '7.00' }),
            person({ staff_id: 9, name: 'Sita' })] }] };
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/incentives/leaderboard')
    ? board : url.endsWith('/unnamed/') ? { bookings: [], window_days: 30 } : { rows: [], people: [] } }));
  render(<HospitalStaff />);
  const latha = (await screen.findByText('Latha')).closest('.hs-row');
  expect(within(screen.getByText('Sita').closest('.hs-row')).queryByRole('button', { name: 'Bookings' })).toBeNull();
  await userEvent.click(within(latha).getByRole('button', { name: 'Bookings' }));
  expect(API.get).toHaveBeenCalledWith('/payment/incentives/detail/', { params: { hospital_id: 3, staff_id: 8 } });
  await userEvent.click(screen.getByRole('button', { name: 'Name it' }));
  expect(API.get).toHaveBeenCalledWith('/hospitals/3/staff/unnamed/');
});

test('a missed nightly run is called out at the top', async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/')
    ? { ...BOARD, run_missed: true, oldest_waiting: '2026-11-21' } : [] }));
  render(<HospitalStaff />);
  expect(await screen.findByTestId('hs-run-missed'))
    .toHaveTextContent('Rewards from 21 Nov are still not recorded, so the nightly run may have stopped.');
});

test('no missed-run warning on a normal day', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  expect(screen.queryByTestId('hs-run-missed')).toBeNull();
});
