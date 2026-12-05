/**
 * Remove a token the desk added by mistake. It sits beside Mark as No-show in the
 * token popup, only where the server says `can_remove`, asks first, and says
 * plainly when the server refuses. Removing tells the patient nothing.
 */
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const pad = (n) => String(n).padStart(2, '0');
const d = new Date();
const TODAY = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

const QUESTION = 'Remove this token?\nUse this only if it was added by mistake. The patient gets no message.';
const row = (id, extra = {}) => ({
  id, token: `TW-${id}`, status: 'CONFIRMED', date: TODAY, slot: 'Walk-in', day_number: id,
  doctor_name: 'Dr. Kumar', user_name: `Pat${id}`, patient_name: `Pat${id}`,
  patient_mobile: '9800000001', can_remove: true, ...extra,
});

const queueCalls = () => API.get.mock.calls.filter(([url]) => url.startsWith('/bookings/queue/')).length;

// `queues` is what each successive load of the queue answers; the last one repeats.
const setup = (...queues) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  let loads = 0;
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) {
      const waiting = queues[Math.min(loads++, queues.length - 1)];
      return Promise.resolve({ data: { waiting, onHold: [], inProgress: [], completed: [] } });
    }
    if (url.startsWith('/doctors/?hospital=') || /^\/bookings\/\d+\/reports\/$/.test(url)) {
      return Promise.resolve({ data: [] });   // the doctor list, and the popup's shared documents
    }
    return Promise.reject(new Error('not found'));
  });
  return render(<MemoryRouter><Hdashboard /></MemoryRouter>);
};

const openToken = async (label) => {
  const chip = await screen.findByRole('button', { name: `Token: ${label}` });
  // Inside act, so the popup's document list (which answers a tick later) is flushed too.
  await act(async () => { fireEvent.click(chip); });
};
const removeButton = () => screen.queryByRole('button', { name: 'Remove' });
const closePopup = (container) => userEvent.click(container.querySelector('.btn-close'));

let confirm;
beforeEach(() => {
  jest.clearAllMocks();
  confirm = jest.spyOn(window, 'confirm').mockReturnValue(true);
});
afterEach(() => { localStorage.clear(); confirm.mockRestore(); });

test('Remove shows beside No-show only when the server says can_remove', async () => {
  const { container } = setup([row(1), row(2, { can_remove: false, day_number: null, token: 'TW-2-ABC' }),
                               row(3, { can_remove: undefined })]);

  await openToken('1');
  expect(screen.getByRole('button', { name: /Mark as No-show/ })).toBeInTheDocument();
  expect(removeButton()).toBeInTheDocument();
  await closePopup(container);

  await openToken('TW-2-ABC');
  expect(screen.getByRole('button', { name: /Mark as No-show/ })).toBeInTheDocument();
  expect(removeButton()).not.toBeInTheDocument();
  await closePopup(container);

  // An older server that has never heard of the field offers nothing new.
  await openToken('3');
  expect(removeButton()).not.toBeInTheDocument();
});

test('Cancel on the question sends nothing', async () => {
  setup([row(5)]);
  confirm.mockReturnValue(false);

  await openToken('5');
  await userEvent.click(removeButton());

  expect(confirm).toHaveBeenCalledWith(QUESTION);
  expect(API.patch).not.toHaveBeenCalled();
  expect(removeButton()).toBeInTheDocument();     // still there to think again
});

test('OK removes it: one PATCH, the queue is read again, the popup closes, a short toast', async () => {
  setup([row(5), row(6)], [row(6)]);
  API.patch.mockResolvedValue({ data: {} });

  await openToken('5');
  const before = queueCalls();
  await userEvent.click(removeButton());

  expect(confirm).toHaveBeenCalledWith(QUESTION);
  expect(API.patch).toHaveBeenCalledTimes(1);
  expect(API.patch).toHaveBeenCalledWith('/bookings/remove/5/');
  expect(await screen.findByText('Token removed.')).toBeInTheDocument();
  await waitFor(() => expect(queueCalls()).toBeGreaterThan(before));
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Token: 5' })).not.toBeInTheDocument());
  expect(screen.queryByRole('button', { name: /Mark as No-show/ })).not.toBeInTheDocument();
  // Nothing but the one PATCH: no no-show, no message to the patient.
  expect(API.patch.mock.calls.map(([url]) => url)).toEqual(['/bookings/remove/5/']);
});

test('a refusal shows the server\'s own words and keeps the token', async () => {
  const words = "This token has a payment on it, so it can't be removed. Use No-show instead.";
  setup([row(5)]);
  API.patch.mockRejectedValue({ response: { status: 400, data: { message: words } } });

  await openToken('5');
  await userEvent.click(removeButton());

  expect(await screen.findByText(words)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Token: 5' })).toBeInTheDocument();
});

test('a failure with no words from the server still says something plain', async () => {
  setup([row(5)]);
  API.patch.mockRejectedValue(new Error('Network Error'));

  await openToken('5');
  await userEvent.click(removeButton());

  expect(await screen.findByText('Could not remove the token.')).toBeInTheDocument();
});
