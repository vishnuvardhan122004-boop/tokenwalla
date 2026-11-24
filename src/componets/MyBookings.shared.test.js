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
  free_reschedule: false, is_for_other: true, patient_name: 'Amma', user_name: 'Ravi',
  uses_pass: false, pass_role: null, paid_reschedules_left: 3,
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
  await screen.findByText('#001');
};

test('a token booked for you shows who booked it, with no Cancel, Reschedule or Receipt', async () => {
  await show(booking({ is_shared: true }));
  expect(screen.getByText(/Booked for you by Ravi/)).toBeInTheDocument();
  expect(screen.queryByText(/For Amma/)).not.toBeInTheDocument();
  expect(screen.queryByText('Cancel →')).not.toBeInTheDocument();
  expect(screen.queryByText('Reschedule →')).not.toBeInTheDocument();
  expect(screen.queryByText('Receipt')).not.toBeInTheDocument();
  // Shared rows are opt-in, so installed app builds see no change.
  expect(API.get).toHaveBeenCalledWith('/bookings/my/', { params: { shared: 1 } });
});

test('the payer still gets Cancel, Reschedule and Receipt', async () => {
  await show(booking({ is_shared: false }));
  expect(screen.getByText(/For Amma/)).toBeInTheDocument();
  expect(screen.getByText('Cancel →')).toBeInTheDocument();
  expect(screen.getByText('Reschedule →')).toBeInTheDocument();
  expect(screen.getByText('Receipt')).toBeInTheDocument();
});

test('on a leave day the shared viewer is told who can reschedule', async () => {
  await show(booking({ is_shared: true, free_reschedule: true }));
  expect(screen.getByText(/Ask Ravi to reschedule it at no charge/)).toBeInTheDocument();
});

test('Share my queue shows only when the server gives a live link (ROADMAP 84)', async () => {
  await show(booking({ is_for_other: false, live_key: 'K1' }));
  expect(screen.getByRole('button', { name: /Share my queue/ })).toBeInTheDocument();
});

test('no live link, no Share my queue', async () => {
  await show(booking({ is_for_other: false, live_key: null }));
  expect(screen.queryByRole('button', { name: /Share my queue/ })).toBeNull();
});
