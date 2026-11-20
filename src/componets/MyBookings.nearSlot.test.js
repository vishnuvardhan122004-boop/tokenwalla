/**
 * "You're next! Head to the clinic" waits until near the slot (Vishnu,
 * 2026-11-20). First in line hours before a later slot today says when the slot
 * is instead, so nobody rushes in early. The token page right after booking
 * follows the same rule.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import MyBookings, { today } from './MyBookings';
import BookingToken from './BookingToken';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn() }));
jest.mock('./BookingQR', () => () => null);

const booking = {
  id: 1, token: 'TW-001', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 20, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Hospital', queue_access: true, queue_position: 1,
  free_reschedule: false, is_for_other: false, uses_pass: false, pass_role: null,
  paid_reschedules_left: 3, booked_by_shop_name: null,
};

// Jest 27 ignores a `now` option, so pin the clock with setSystemTime.
const at = (time) => {
  jest.useFakeTimers('modern');
  jest.setSystemTime(new Date(`${today}T${time}`));
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [booking] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject(new Error('not found'));
  });
});
afterEach(() => { jest.useRealTimers(); localStorage.clear(); });

const myBookings = async () => {
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  await screen.findByText('#001');
};

test('My Bookings: hours before the slot it says when the slot is', async () => {
  at('08:00:00');
  await myBookings();
  expect(screen.queryByText("You're next! Head to the clinic.")).not.toBeInTheDocument();
  expect(screen.getByText("You're first in line. Your slot is at 10:30 AM.")).toBeInTheDocument();
});

test('My Bookings: the last half hour before the slot says head to the clinic', async () => {
  at('10:05:00');
  await myBookings();
  expect(screen.getByText("You're next! Head to the clinic.")).toBeInTheDocument();
});

test('My Bookings: people ahead and your turn are untouched, at any hour', async () => {
  at('08:00:00');
  booking.queue_position = 3;
  await myBookings();
  expect(screen.getByText('2 patients ahead of you')).toBeInTheDocument();
  booking.queue_position = 1;
});

const tokenPage = async (time) => {
  at(time);
  render(
    <MemoryRouter initialEntries={[{ pathname: '/booking-token', state: {
      token: 'TW-001', doctorName: 'Dr Rao', hospital: 'City Care', date: today,
      slot: '10:30 AM', userName: 'Rahul', queue_access: true,
    } }]}>
      <BookingToken />
    </MemoryRouter>
  );
};

test('token page: hours before the slot it says when the slot is', async () => {
  await tokenPage('08:00:00');
  expect(await screen.findByText("You're first in line. Your slot is at 10:30 AM")).toBeInTheDocument();
});

test('token page: near the slot it says head to the clinic', async () => {
  await tokenPage('10:10:00');
  expect(await screen.findByText("You're next! Head to the clinic")).toBeInTheDocument();
});
