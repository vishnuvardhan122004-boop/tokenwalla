/**
 * ROADMAP 79. The queue panel ("You're next! Head to the clinic.") is for the
 * booking's own day only: a token for next week that is first in its slot must
 * not send the patient to the clinic today. And a token a shop booked tells the
 * customer to ask the shop to cancel, instead of a Cancel button the server
 * refuses.
 */
import { render, screen, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import MyBookings, { today } from './MyBookings';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const nextWeek = (() => {
  const d = new Date();
  d.setDate(d.getDate() + 7);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
})();

const booking = (over) => ({
  id: 1, token: 'TW-001', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 20, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Hospital', queue_access: true, queue_position: 1,
  free_reschedule: false, is_for_other: false, uses_pass: false, pass_role: null,
  paid_reschedules_left: 3, booked_by_shop_name: null,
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

test("today's token first in its slot is told to head to the clinic", async () => {
  jest.useFakeTimers('modern');   // Jest 27 ignores a `now` option
  jest.setSystemTime(new Date(`${today}T10:15:00`));   // slot is 10:30 AM
  try {
    await show(booking());
    expect(screen.getByText("You're next! Head to the clinic.")).toBeInTheDocument();
  } finally {
    jest.useRealTimers();
  }
});

test('a token for next week shows no queue position', async () => {
  await show(booking({ date: nextWeek }));
  expect(screen.queryByText("You're next! Head to the clinic.")).not.toBeInTheDocument();
  expect(screen.queryByText('Your position in queue')).not.toBeInTheDocument();
});

test('a shop booking says ask the shop, with no Cancel button', async () => {
  await show(booking({ booked_by_shop_name: 'Sri Xerox' }));
  expect(screen.getByText(/Booked at Sri Xerox\. Ask the shop to cancel it\./)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Cancel →' })).not.toBeInTheDocument();
});

test('a patient booking still has its Cancel button', async () => {
  await show(booking());
  expect(screen.getByRole('button', { name: 'Cancel →' })).toBeInTheDocument();
});

test('a page left open past midnight shows the queue on the new day', async () => {
  // `today` was worked out once when the page loaded, so a token for tomorrow
  // stayed hidden after midnight until a reload. The 15 s refresh must pick
  // up the new date.
  jest.useFakeTimers({ now: new Date(`${today}T23:59:30`) });
  const tomorrow = (() => {
    const d = new Date(`${today}T12:00:00`);
    d.setDate(d.getDate() + 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  })();
  try {
    await show(booking({ date: tomorrow }));
    expect(screen.queryByText('Your position in queue')).not.toBeInTheDocument();
    jest.setSystemTime(new Date(`${tomorrow}T00:00:30`));
    await act(async () => { jest.advanceTimersByTime(16000); });
    expect(await screen.findByText('Your position in queue')).toBeInTheDocument();
  } finally {
    jest.useRealTimers();
  }
});
