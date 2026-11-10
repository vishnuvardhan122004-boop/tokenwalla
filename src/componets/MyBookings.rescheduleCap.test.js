import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import MyBookings, { today } from './MyBookings';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const booking = (over) => ({
  id: 1, token: 'TW-001', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 100, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Hospital', queue_access: false, queue_position: null,
  free_reschedule: false, is_for_other: false, uses_pass: false, pass_role: null,
  ...over,
});

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
});
afterEach(() => localStorage.clear());

const show = async (b) => {
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [b] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  return screen.findByText(/Reschedule Appointment/);
};

test('the paid reschedule says ₹12 and keeps its button', async () => {
  await show(booking({ paid_reschedules_left: 2 }));
  expect(screen.getByText(/₹12 fee/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Reschedule →/ })).toBeInTheDocument();
});

test('an older server that sends no count still allows the reschedule', async () => {
  await show(booking());
  expect(screen.getByRole('button', { name: /Reschedule →/ })).toBeInTheDocument();
});

test('at zero left the button is gone and the limit is stated', async () => {
  await show(booking({ paid_reschedules_left: 0 }));
  expect(screen.getByText('Reschedule limit reached (3)')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /Reschedule/ })).toBeNull();
});

test('the free reschedule still works at zero paid left', async () => {
  await show(booking({ paid_reschedules_left: 0, free_reschedule: true }));
  expect(screen.getByRole('button', { name: /Reschedule FREE/ })).toBeInTheDocument();
  expect(screen.queryByText(/limit reached/)).toBeNull();
});
