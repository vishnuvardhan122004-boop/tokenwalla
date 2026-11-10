/**
 * ROADMAP 71: with desk staff, Complete first asks "who handled this patient?"
 * (no PIN), pre-selects the last person picked on this device, and sends the
 * pick as staff_id (null = main desk). With no staff it completes as before.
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
  await userEvent.click(within(box).getByRole('radio', { name: /Asha/ }));
  await userEvent.click(within(box).getByRole('button', { name: 'Confirm' }));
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
  expect(within(box).getByRole('radio', { name: /Sita/ })).toHaveAttribute('aria-checked', 'true');
  await userEvent.click(within(box).getByRole('radio', { name: /Main desk/ }));
  await userEvent.click(within(box).getByRole('button', { name: 'Confirm' }));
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
  await userEvent.click(within(await picker()).getByRole('button', { name: 'Confirm' }));
  expect(await screen.findByText(/Pick again/)).toBeInTheDocument();
  expect(screen.getByRole('dialog', { name: 'Who handled this patient' })).toBeInTheDocument();
});
