/**
 * ROADMAP 69: Complete carries the signed token of the PIN-signed-in desk person
 * (so the incentive is credited to them), sends nothing when nobody signed in,
 * and drops the token when the server says it expired.
 */
import { render, screen, waitFor } from '@testing-library/react';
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

beforeEach(() => { jest.clearAllMocks(); sessionStorage.clear(); });
afterEach(() => localStorage.clear());

const signInAsSita = async () => {
  await userEvent.click(await screen.findByRole('button', { name: 'Change' }));
  await userEvent.click(screen.getByRole('button', { name: 'Sita' }));
  await userEvent.type(screen.getByLabelText(/PIN for Sita/), '1234');
  await userEvent.click(screen.getByRole('button', { name: 'Start' }));
  await screen.findByText('Sita');
};

test('with nobody signed in, Complete sends exactly what it always did', async () => {
  setup([{ id: 8, name: 'Sita', active: true }]);
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /mark complete/i }));
  expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/');
});

test('after a PIN sign-in, Complete carries the token', async () => {
  setup([{ id: 8, name: 'Sita', active: true }]);
  API.post.mockResolvedValue({ data: { token: 'tok-sita', name: 'Sita' } });
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await signInAsSita();
  await userEvent.click(screen.getByRole('button', { name: /mark complete/i }));
  expect(API.patch).toHaveBeenCalledWith('/bookings/complete/5/', { staff_token: 'tok-sita' });
});

test('an expired token is dropped: the bar falls back to the main desk', async () => {
  setup([{ id: 8, name: 'Sita', active: true }]);
  API.post.mockResolvedValue({ data: { token: 'tok-sita', name: 'Sita' } });
  API.patch.mockRejectedValue({ response: { data: { code: 'staff_token_invalid', message: 'Staff sign-in expired.' } } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await signInAsSita();
  await userEvent.click(screen.getByRole('button', { name: /mark complete/i }));
  await waitFor(() => expect(screen.getByText('Main desk')).toBeInTheDocument());
  API.patch.mockResolvedValue({ data: {} });
  await userEvent.click(screen.getByRole('button', { name: /mark complete/i }));
  expect(API.patch).toHaveBeenLastCalledWith('/bookings/complete/5/');
});
