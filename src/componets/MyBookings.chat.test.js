/**
 * The patient's end of the conversation, on the bookings page.
 *
 * Two things here are easy to get wrong and expensive to miss: the unread badge
 * (the only thing that tells a patient a reply arrived) and the fact that the
 * thread must NOT mount until it is opened — one BookingChat per card, each
 * polling every 8s, would turn a five-booking page into a request every second
 * and a half for conversations nobody is reading.
 */
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import MyBookings, { today } from './MyBookings';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const booking = (over) => ({
  id: 11, token: 'TW-011', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 100, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Hospital', queue_access: false, queue_position: null,
  free_reschedule: false, is_for_other: false, uses_pass: false, pass_role: null,
  ...over,
});

const mockApi = ({ bookings = [booking()], threads = [], messages = [] }) => {
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: bookings });
    if (url === '/bookings/messages/threads/') {
      return Promise.resolve({ data: {
        threads,
        unread_total: threads.reduce((n, t) => n + t.unread, 0),
      } });
    }
    if (/\/bookings\/\d+\/messages\/$/.test(url)) {
      return Promise.resolve({ data: {
        booking: { id: 11, token: 'TW-011' }, side: 'PATIENT',
        messages, can_post: true, closed_reason: '',
      } });
    }
    if (/\/bookings\/\d+\/reports\/$/.test(url)) return Promise.resolve({ data: [] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0, slots: [] } });
    if (url === '/payment/pass/') return Promise.resolve({ data: { enabled: false } });
    if (url === '/auth/me/') return Promise.resolve({ data: { whatsapp_opt_in: true } });
    return Promise.reject(new Error(`unmocked ${url}`));
  });
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient', role: 'patient' }));
});
afterEach(() => localStorage.clear());

test('every booking card offers a conversation with the hospital', async () => {
  mockApi({});
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  expect(await screen.findByRole('button', { name: /^messages$/i })).toBeTruthy();
});

test('an unread reply shows a count on the card, from ONE threads request', async () => {
  mockApi({ threads: [{ booking_id: 11, unread: 2, token: 'TW-011', last_body: 'No fasting needed.' }] });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);

  const button = await screen.findByRole('button', { name: /messages/i });
  await waitFor(() => expect(button.textContent).toMatch(/2/));

  // One request for the whole page, not one per card.
  const threadCalls = API.get.mock.calls.filter(c => c[0] === '/bookings/messages/threads/');
  expect(threadCalls.length).toBe(1);
});

test('the thread is not fetched until the patient opens it', async () => {
  mockApi({ messages: [{ id: 1, sender_role: 'HOSPITAL', sender_name: 'City Hospital',
                         body: 'No fasting needed.', created: '2026-10-04T09:00:00Z' }] });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);

  const button = await screen.findByRole('button', { name: /^messages$/i });
  expect(API.get).not.toHaveBeenCalledWith('/bookings/11/messages/');

  // userEvent.click is act-wrapped, but the thread's first GET resolves in the
  // microtask AFTER that scope closes — so the state it sets lands outside act
  // and React warns. Wrapping the click flushes both inside one scope.
  await act(async () => { await userEvent.click(button); });
  expect(await screen.findByText('No fasting needed.')).toBeTruthy();
  expect(API.get).toHaveBeenCalledWith('/bookings/11/messages/');

  // And it closes again, which is what stops the poll.
  await act(async () => {
    await userEvent.click(screen.getByRole('button', { name: /hide messages/i }));
  });
  await waitFor(() => expect(screen.queryByText('No fasting needed.')).toBeNull());
});

test('a cancelled booking still has the conversation — that is where refunds are asked about', async () => {
  mockApi({ bookings: [booking({ status: 'CANCELLED' })] });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);

  expect(await screen.findByRole('button', { name: /^messages$/i })).toBeTruthy();
  // The cancel and reschedule panels are gone on a cancelled booking; the
  // conversation is deliberately not.
  expect(screen.queryByRole('button', { name: /reschedule/i })).toBeNull();
});

test('a backend without the chat endpoints leaves the page working', async () => {
  // Same contract as the pass banner: a 404 here means no badges, never a
  // blank bookings page.
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [booking()] });
    if (/\/bookings\/\d+\/reports\/$/.test(url)) return Promise.resolve({ data: [] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject({ response: { status: 404 } });
  });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);

  expect(await screen.findByText('Dr. Rao')).toBeTruthy();
  const button = await screen.findByRole('button', { name: /^messages$/i });
  expect(button.textContent).not.toMatch(/\d/);
});
