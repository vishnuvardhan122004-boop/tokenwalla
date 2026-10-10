/**
 * Audit SCAN-3: the reschedule panel was offered on scan bookings, but the
 * modal loads a DOCTOR's slots (`/doctors/${booking.doctor}/`, null for a
 * scan), so it always said "No slots available for this doctor". The app
 * already hides it for scans (my-bookings.tsx canReschedule); so does the site.
 */
import { render, screen, waitFor } from '@testing-library/react';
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
const serve = (bookings) => API.get.mockImplementation((url) =>
  url === '/bookings/my/' ? Promise.resolve({ data: bookings })
    : url.startsWith('/doctors/') ? Promise.resolve({ data: { running_delay_minutes: 0, slots: [] } })
      : Promise.reject(new Error('not found')));

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
});
afterEach(() => localStorage.clear());

test('a scan booking is not offered a reschedule it cannot complete', async () => {
  serve([booking({ doctor: null, scan: 9, doctor_name: 'MRI Brain', provider_kind: 'SCAN' })]);
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  await waitFor(() => expect(screen.getByText('MRI Brain')).toBeTruthy());
  expect(screen.queryByText('Reschedule →')).toBeNull();
  expect(screen.queryByText('Reschedule Appointment')).toBeNull();
});

test('a doctor booking still is', async () => {
  serve([booking()]);
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  expect(await screen.findByText('Reschedule →')).toBeTruthy();
});
