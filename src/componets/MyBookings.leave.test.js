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
  free_reschedule: true, is_for_other: false, uses_pass: false, pass_role: null,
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
  return screen.findByText((_, el) => el?.className === 'mb-unavail-banner');
};

test('the banner carries the leave reason when there is one', async () => {
  const banner = await show(booking({ leave_reason: 'Out of station' }));
  expect(banner.textContent).toMatch(/is unavailable \(Out of station\)\. Reschedule below at no charge\./);
});

test('the banner is unchanged without a reason', async () => {
  const banner = await show(booking({ leave_reason: '' }));
  expect(banner.textContent).toMatch(/is unavailable\. Reschedule below/);
  expect(banner.textContent).not.toContain('(');
});
