/**
 * A hospital token (walk-in, self check-in) has the day number 1 to 500; an
 * online booking keeps its TW- token. Patients see the number they will watch for.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import BookingToken from './BookingToken';
import MyBookings, { today } from './MyBookings';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn(), shareBookingTicket: jest.fn() }));

const base = {
  id: 1, token: 'TW-143205-A1B2C3', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 0, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR', hospital_name: 'City Hospital',
  queue_access: true, queue_position: 3, free_reschedule: false, is_for_other: false, uses_pass: false,
  pass_role: null, paid_reschedules_left: 3, booked_by_shop_name: null,
};

beforeEach(() => {
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
  API.get.mockResolvedValue({ data: [] });
});
afterEach(() => localStorage.clear());

const myBookings = (b) => {
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [b] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
};

test('My Bookings shows the day number for a hospital token', async () => {
  myBookings({ ...base, day_number: 12 });
  expect(await screen.findByText('Number')).toBeInTheDocument();
  expect(screen.getByText('12')).toBeInTheDocument();
  expect(screen.queryByText('#143205-A1B2C3')).toBeNull();
});

test('My Bookings keeps the TW- token for an online booking', async () => {
  myBookings({ ...base, day_number: null });
  expect(await screen.findByText('#143205-A1B2C3')).toBeInTheDocument();
  expect(screen.queryByText('Number')).toBeNull();
});

const tokenPage = (state) => render(
  <MemoryRouter initialEntries={[{ pathname: '/booking-token', state: {
    token: 'TW-143205-A1B2C3', doctorName: 'Dr Rao', hospital: 'City Care', date: '2026-12-01',
    slot: '09:00 AM', userName: 'Rahul', queue_access: true, ...state } }]}>
    <BookingToken />
  </MemoryRouter>,
);

test('the token page leads with the day number and keeps the ticket underneath', () => {
  tokenPage({ dayNumber: 12 });
  expect(screen.getByText('Your Number Today')).toBeInTheDocument();
  expect(screen.getByText('12')).toBeInTheDocument();
  expect(screen.getByText(/Watch for 12 on the TV\. Ticket: TW-143205-A1B2C3/)).toBeInTheDocument();
});

test('the token page for an online booking is as before', () => {
  tokenPage({});
  expect(screen.getByText('Your Token Number')).toBeInTheDocument();
  expect(screen.getByText('TW-143205-A1B2C3')).toBeInTheDocument();
});
