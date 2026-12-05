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
  { hospital_id: 3, hospital_name: 'Apollo', bookings: 5, earned: '35.00', staff: [
    person({ staff_id: 8, name: 'Latha', phone: '9222222222', upi: 'latha@okhdfc', earned: '28.00' }),
    person({ staff_id: 10, name: 'Kiran', phone: '9333333333', earned: '7.00' }),
  ] },
  { hospital_id: 4, hospital_name: 'Rainbow Clinic', bookings: 0, earned: '0.00', staff: [
    person({ staff_id: 11, name: 'Meena', phone: '9444444444' }),
  ] },
] };

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/') ? BOARD : [] }));
});

const search = () => screen.getByRole('searchbox', { name: 'Search hospital or staff' });

test('a hospital name shows that whole hospital and hides the rest', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  await userEvent.type(search(), 'rainbow');
  expect(screen.getByText('Meena')).toBeInTheDocument();
  expect(screen.queryByText('Apollo')).not.toBeInTheDocument();
  expect(screen.queryByText('Latha')).not.toBeInTheDocument();
});

test('a staff name shows only that person, still at their real rank', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  await userEvent.type(search(), 'KIRAN');
  const row = screen.getByText('Kiran').closest('.hs-row');
  expect(within(row).getByText('2')).toBeInTheDocument();
  expect(screen.getByText('Apollo')).toBeInTheDocument();
  expect(screen.queryByText('Latha')).not.toBeInTheDocument();
  expect(screen.queryByText('Rainbow Clinic')).not.toBeInTheDocument();
});

test('a phone number finds the person, with spaces or +91 typed', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  await userEvent.type(search(), '+91 94444');
  expect(screen.getByText('Meena')).toBeInTheDocument();
  expect(screen.queryByText('Latha')).not.toBeInTheDocument();
});

test('nothing found says so, and clearing the box shows everyone again', async () => {
  render(<HospitalStaff />);
  await screen.findByText('Latha');
  await userEvent.type(search(), 'zzz');
  expect(screen.getByText('No hospital or staff matches “zzz”.')).toBeInTheDocument();
  await userEvent.clear(search());
  expect(screen.getByText('Latha')).toBeInTheDocument();
  expect(screen.getByText('Meena')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledTimes(1);
});
