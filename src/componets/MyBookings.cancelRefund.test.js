/**
 * After a cancel, the toast says what the server actually refunded. It used to
 * say "Refund will be processed in 5–7 days" every time, even when the cancel
 * was too late for any refund, or the refund was only part of what was paid.
 */
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import MyBookings, { today } from './MyBookings';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const booking = {
  id: 1, token: 'TW-001', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 21, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Hospital', queue_access: true, queue_position: 3,
  free_reschedule: false, is_for_other: false, uses_pass: false, pass_role: null,
  paid_reschedules_left: 3, booked_by_shop_name: null,
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
  window.confirm = jest.fn(() => true);
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [booking] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject(new Error('not found'));
  });
});
afterEach(() => localStorage.clear());

const cancelWith = async (data) => {
  API.patch.mockResolvedValue({ data });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  fireEvent.click(await screen.findByRole('button', { name: 'Cancel →' }));
};

test('says the amount the server refunded', async () => {
  await cancelWith({ refund: { refunded: true, percentage: '0.50', amount: '8.15' } });
  expect(await screen.findByText(/₹8\.15 will be refunded in 5–7 days/)).toBeInTheDocument();
});

test('says no refund was due when nothing was refunded', async () => {
  await cancelWith({ refund: { refunded: false, percentage: '0.00', amount: '0.00' } });
  expect(await screen.findByText(/No refund was due on this booking/)).toBeInTheDocument();
  expect(screen.queryByText(/Refund will be processed/)).not.toBeInTheDocument();
});

test('a pass credit going back still says so', async () => {
  await cancelWith({ refund: { refunded: false }, pass: 'credit_restored' });
  expect(await screen.findByText('Appointment cancelled. The visit is back on your Appointment Pass.')).toBeInTheDocument();
});

test('a paid pass visit says the credit and the consultation-fee refund', async () => {
  await cancelWith({ refund: { refunded: true, amount: '350.00' }, pass: 'credit_restored' });
  expect(await screen.findByText(
    'Appointment cancelled. The visit is back on your Appointment Pass. ₹350.00 will be refunded in 5–7 days.',
  )).toBeInTheDocument();
});

test('ending a pass says the part refunded, not "the payment"', async () => {
  await cancelWith({ refund: { refunded: true, amount: '309.72' }, pass: 'voided' });
  expect(await screen.findByText(
    'Appointment cancelled. Your Appointment Pass ended with it. ₹309.72 will be refunded in 5–7 days.',
  )).toBeInTheDocument();
});

test('the Cancel button never promises a refund (none is due under 2 hours)', async () => {
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  expect(await screen.findByText(/Part refund if 2\+ hrs before slot/)).toBeInTheDocument();
  expect(screen.queryByText(/Refund in 5–7 days/)).not.toBeInTheDocument();
});
