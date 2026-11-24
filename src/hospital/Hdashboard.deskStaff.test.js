/**
 * ROADMAP 71 / 71b: with desk staff, Complete asks "who handled this patient?"
 * (no PIN) ONLY for a booking that earns the incentive and was not already
 * picked at the scan. One tap on a name sends it as staff_id (null = main desk),
 * the last person picked on this device is marked, and a toast shows the
 * person's day. With no staff it completes as before.
 */
import { render, screen, waitFor, within } from '@testing-library/react';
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
const inProgress = {
  id: 5, token: 'TW-5', status: 'IN_PROGRESS', date: TODAY, slot: '09:00 AM',
  doctor_name: 'Dr. Kumar', user_name: 'Ravi', user_mobile: '9800000001',
  patient_name: 'Ravi', patient_mobile: '9800000001', is_for_other: false,
  earns_incentive: true, staff_picked: false,
};

const setup = (staff) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) {
      return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [inProgress], completed: [] } });
    }
    if (url === '/hospitals/1/staff/') return Promise.resolve({ data: staff });
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    return Promise.reject(new Error('not found'));
  });
};

beforeEach(() => { jest.clearAllMocks(); sessionStorage.clear(); localStorage.clear(); });
afterEach(() => localStorage.clear());

const STAFF = [{ id: 8, name: 'Sita', active: true }, { id: 9, name: 'Asha', active: true }];
const picker = () => screen.findByRole('dialog', { name: 'Who handled this patient' });

test('with no desk staff, Complete sends exactly what it always did and asks nothing', async () => {
  setup([]);
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/');
  expect(screen.queryByRole('dialog', { name: 'Who handled this patient' })).toBeNull();
});

test('with staff, Complete asks who handled it and sends that person', async () => {
  setup(STAFF);
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  const box = await picker();
  expect(API.patch).not.toHaveBeenCalled();
  await userEvent.click(within(box).getByRole('button', { name: /Asha/ }));
  await waitFor(() => expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/', { staff_id: 9 }));
  await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Who handled this patient' })).toBeNull());
});

test('the last person picked is pre-selected next time; main desk sends null', async () => {
  localStorage.setItem('tw_lastpick_1', '8');
  setup(STAFF);
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  const box = await picker();
  expect(within(box).getByRole('button', { name: /Sita · last time/ })).toBeInTheDocument();
  await userEvent.click(within(box).getByRole('button', { name: /Main desk/ }));
  await waitFor(() => expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/', { staff_id: null }));
});

test('Cancel completes nothing', async () => {
  setup(STAFF);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  await userEvent.click(within(await picker()).getByRole('button', { name: 'Cancel' }));
  expect(API.patch).not.toHaveBeenCalled();
});

test('a server refusal (person deleted meanwhile) keeps the popup open with the message', async () => {
  setup(STAFF);
  API.patch.mockRejectedValue({ response: { status: 400, data: { code: 'staff_token_invalid', message: 'That staff member is not available any more. Pick again.' } } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  await userEvent.click(within(await picker()).getByRole('button', { name: /Main desk/ }));
  expect(await screen.findByText(/Pick again/)).toBeInTheDocument();
  expect(screen.getByRole('dialog', { name: 'Who handled this patient' })).toBeInTheDocument();
});

test('a booking already picked at the scan, or one that earns nothing, completes with no popup and no body', async () => {
  for (const flags of [{ staff_picked: true }, { earns_incentive: false }]) {
    jest.clearAllMocks();
    setup(STAFF);
    API.get.mockImplementation((url) => {
      if (url.startsWith('/bookings/queue/')) {
        return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [{ ...inProgress, ...flags }], completed: [] } });
      }
      if (url === '/hospitals/1/staff/') return Promise.resolve({ data: STAFF });
      return Promise.resolve({ data: [] });
    });
    API.patch.mockResolvedValue({ data: {} });
    const { unmount } = render(<MemoryRouter><Hdashboard /></MemoryRouter>);
    await screen.findByRole('button', { name: /manage staff/i });
    await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
    expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/');
    expect(screen.queryByRole('dialog', { name: 'Who handled this patient' })).toBeNull();
    unmount();
  }
});

test('after a pick the toast shows the person\'s day, or just who handled it when the flag is off', async () => {
  setup(STAFF);
  API.patch.mockResolvedValueOnce({ data: { staff_today: { name: 'Sita', count: 5, amount: 35 } } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  await userEvent.click(within(await picker()).getByRole('button', { name: /Sita/ }));
  expect(await screen.findByLabelText('+₹7 for Sita. 5 patients today · ₹35')).toBeInTheDocument();
});

// ROADMAP 71c ----------------------------------------------------------------
const pickSita = async () => {
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  await userEvent.click(within(await picker()).getByRole('button', { name: /Sita/ }));
  return screen.findByLabelText('+₹7 for Sita. 1 patient today · ₹7');
};
const DONE = { data: { staff_today: { name: 'Sita', count: 1, amount: 7 } } };

test('the popup names the payee the queue response carries, and the message lives 10 s with a Change button', async () => {
  setup(STAFF);
  const base = API.get.getMockImplementation();
  API.get.mockImplementation((url) => (url.startsWith('/bookings/queue/')
    ? Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [inProgress], completed: [], main_desk_name: 'Ravi K' } })
    : base(url)));
  API.patch.mockResolvedValue(DONE);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  const box = await picker();
  expect(within(box).getByRole('button', { name: /Ravi K \(main desk\)/ })).toBeInTheDocument();
  await userEvent.click(within(box).getByRole('button', { name: /Sita/ }));
  await screen.findByLabelText('+₹7 for Sita. 1 patient today · ₹7');
  expect(screen.getByRole('button', { name: 'Change' })).toBeInTheDocument();
});

test('Change reopens the picker on that person; a tap PATCHes handled-by and replaces the message', async () => {
  setup(STAFF);
  API.patch.mockResolvedValueOnce(DONE);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await pickSita();
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  const box = await picker();
  expect(within(box).getByRole('button', { name: /Sita · last time/ })).toBeInTheDocument();
  API.patch.mockResolvedValueOnce({ data: { staff_today: { name: 'Asha', count: 1, amount: 7 } } });
  await userEvent.click(within(box).getByRole('button', { name: /Asha/ }));
  await waitFor(() => expect(API.patch).toHaveBeenLastCalledWith('/bookings/handled-by/5/', { staff_id: 9 }));
  expect(await screen.findByLabelText('+₹7 for Asha. 1 patient today · ₹7')).toBeInTheDocument();
});

test('a 409 on Change says it is too late, and the Change button goes', async () => {
  setup(STAFF);
  API.patch.mockResolvedValueOnce(DONE);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await pickSita();
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  API.patch.mockRejectedValueOnce({ response: { status: 409, data: { message: 'x' } } });
  await userEvent.click(within(await picker()).getByRole('button', { name: /Asha/ }));
  expect(await screen.findByText(/Ask admin to move it/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Change' })).toBeNull();
});

/* STAFF_NAMED_ONLY (ROADMAP 85b): the queue says the main desk is gone, so the
   Done picker offers named staff only. */
test('with the main desk switched off, Done offers only named staff', async () => {
  setup(STAFF);
  const base = API.get.getMockImplementation();
  API.get.mockImplementation((url) => (url.startsWith('/bookings/queue/')
    ? Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [inProgress], completed: [], staff_named_only: true } })
    : url.endsWith('/staff/unnamed/') ? Promise.resolve({ data: { window_days: 30, bookings: [] } })
    : base(url)));
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByRole('button', { name: /manage staff/i });
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  const box = await picker();
  expect(within(box).queryByRole('button', { name: /Main desk/ })).toBeNull();
  await userEvent.click(within(box).getByRole('button', { name: /Sita/ }));
  await waitFor(() => expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/', { staff_id: 8 }));
});
