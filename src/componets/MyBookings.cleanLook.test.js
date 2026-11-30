/**
 * ROADMAP 89, slice 1. A confirmed token is good news, so it is a still green
 * badge (it was the blinking amber of On Hold). The cancel toast carries the
 * refund amount, so it must wrap on a phone, not run off both edges.
 */
import { render, screen } from '@testing-library/react';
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
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [booking] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject(new Error('not found'));
  });
});
afterEach(() => localStorage.clear());

const css = () => [...document.querySelectorAll('style')].map(s => s.textContent).join('\n').replace(/\s+/g, ' ');

test('a confirmed token shows a still green badge, not the blinking amber of On Hold', async () => {
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  const badge = (await screen.findByText('Confirmed')).closest('.badge');
  expect(badge).toHaveClass('badge-green');
  expect(badge.querySelector('span')).toBeNull();   // no pulsing dot
});

test('the toast wraps inside a phone screen instead of running off both edges', async () => {
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  await screen.findByText('Confirmed');
  const toast = css().match(/\.mb-toast \{[^}]*\}/)[0];
  expect(toast).not.toContain('white-space: nowrap');
  expect(toast).toContain('max-width: calc(100vw - 32px)');
});

test('Show / Download Token has a QR icon, not a black square (slice 4b)', async () => {
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  const title = await screen.findByText('Show / Download Token');
  expect(title.querySelector('i')).toHaveClass('bi-qr-code');
});
