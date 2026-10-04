/**
 * The hospital's end of the conversation.
 *
 * The feature fails in exactly one way that matters: a patient asks something
 * and nobody at the desk notices. So the badge on the tab — which has to be
 * live while staff are looking at the QUEUE, not at the messages — is what these
 * tests are mostly about.
 */
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const thread = (over) => ({
  booking_id: 11, token: 'TW-011', status: 'CONFIRMED', date: '2026-10-05',
  slot: '09:00 AM', patient_name: 'Rahul', patient_mobile: '9000000503',
  hospital_name: 'City Hospital', provider_name: 'Rao',
  message_count: 2, unread: 1,
  last_body: 'Do I need to fast?', last_sender: 'PATIENT',
  last_at: '2026-10-04T09:00:00Z', ...over,
});

const setup = ({ threads = [], messages = [] } = {}) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({
    role: 'hospital', hospital: { id: 1, name: 'City Hospital' },
  }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) {
      return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    }
    if (url === '/bookings/messages/threads/') {
      return Promise.resolve({ data: {
        threads,
        unread_total: threads.reduce((n, t) => n + t.unread, 0),
      } });
    }
    if (/\/bookings\/\d+\/messages\/$/.test(url)) {
      return Promise.resolve({ data: {
        booking: { id: 11, token: 'TW-011' }, side: 'HOSPITAL',
        messages, can_post: true, closed_reason: '',
      } });
    }
    return Promise.reject(new Error(`unmocked ${url}`));
  });
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

const openMessagesTab = async () => {
  const tab = await screen.findByRole('button', { name: /messages/i });
  await act(async () => { await userEvent.click(tab); });
  return tab;
};

test('the unread count is on the tab itself, while staff are still on the queue', async () => {
  setup({ threads: [thread({ unread: 3 })] });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  const tab = await screen.findByRole('button', { name: /messages/i });
  // Not opened — the dashboard loads the thread list on mount precisely so the
  // number is visible before anyone goes looking for it.
  await waitFor(() => expect(tab.textContent).toMatch(/3/));
});

test('the list shows who asked, which booking, and their number', async () => {
  setup({ threads: [thread()] });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openMessagesTab();

  const row = await screen.findByRole('button', { name: /Rahul/ });
  expect(row.textContent).toMatch(/#011/);            // the token, de-prefixed
  expect(row.textContent).toMatch(/Dr\. Rao/);        // provider, labelled
  expect(row.textContent).toMatch(/9000000503/);      // so the desk can ring back
  expect(row.textContent).toMatch(/Do I need to fast\?/);
});

test('picking a conversation opens that booking\'s thread and nothing before', async () => {
  setup({
    threads: [thread()],
    messages: [{ id: 1, sender_role: 'PATIENT', sender_name: 'Rahul',
                 body: 'Do I need to fast?', created: '2026-10-04T09:00:00Z' }],
  });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openMessagesTab();

  expect(API.get).not.toHaveBeenCalledWith('/bookings/11/messages/');

  await act(async () => {
    await userEvent.click(await screen.findByRole('button', { name: /Rahul/ }));
  });

  await waitFor(() => expect(API.get).toHaveBeenCalledWith('/bookings/11/messages/'));
  expect(await screen.findByLabelText(/reply to the patient/i)).toBeTruthy();
});

test('a reply goes to that booking', async () => {
  setup({ threads: [thread()], messages: [] });
  API.post.mockResolvedValue({ data: {
    id: 2, sender_role: 'HOSPITAL', sender_name: 'City Hospital',
    body: 'No fasting needed.', created: '2026-10-04T09:05:00Z',
  } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openMessagesTab();
  await act(async () => {
    await userEvent.click(await screen.findByRole('button', { name: /Rahul/ }));
  });

  const box = await screen.findByLabelText(/reply to the patient/i);
  await userEvent.type(box, 'No fasting needed.');
  await act(async () => {
    await userEvent.click(screen.getByRole('button', { name: /^send$/i }));
  });

  await waitFor(() => expect(API.post).toHaveBeenCalledWith(
    '/bookings/11/messages/', { body: 'No fasting needed.' }));
});

test('no conversations yet says so, and the tab carries no badge', async () => {
  setup({ threads: [] });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  const tab = await openMessagesTab();

  expect(await screen.findByText(/no patient messages yet/i)).toBeTruthy();
  expect(tab.textContent).not.toMatch(/\d/);
});

test('a backend without the endpoint leaves the rest of the dashboard alone', async () => {
  // The queue is the screen a desk cannot lose. A 404 on the chat list must not
  // take it with it.
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({
    role: 'hospital', hospital: { id: 1, name: 'City Hospital' },
  }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) {
      return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    }
    return Promise.reject({ response: { status: 404 } });
  });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  expect(await screen.findByRole('button', { name: /queue/i })).toBeTruthy();
  const tab = await openMessagesTab();
  expect(tab.textContent).not.toMatch(/\d/);
  expect(await screen.findByText(/no patient messages yet/i)).toBeTruthy();
});
