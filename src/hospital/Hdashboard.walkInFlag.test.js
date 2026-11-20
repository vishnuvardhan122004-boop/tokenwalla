/**
 * "Add walk-in" is back behind WALK_IN_ENABLED: the queue response says whether
 * it is on, and the button shows only then (and only where the hospital sells
 * consultations). Off, or an older server that never sends the field, hides it.
 */
import { render, screen, waitFor, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const setup = (queueExtra) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) {
      return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [], ...queueExtra } });
    }
    if (url === '/hospitals/1/staff/') return Promise.resolve({ data: [] });
    // One bookable doctor: the form hides itself when there is none.
    if (url.startsWith('/doctors/?hospital=')) {
      return Promise.resolve({ data: [{ id: 5, name: 'Rao', available: true, slots: ['09:00 AM'] }] });
    }
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
};

// Both loads answered and rendered, so an absent button is a real "no".
const loaded = async () => {
  await waitFor(() => expect(API.get).toHaveBeenCalledWith(expect.stringMatching(/^\/doctors\/\?hospital=/)));
  await waitFor(() => expect(API.get).toHaveBeenCalledWith(expect.stringMatching(/^\/bookings\/queue\//)));
  await act(async () => {});
};

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });
afterEach(() => localStorage.clear());

test('flag on: the queue shows Add walk-in', async () => {
  setup({ walk_in_enabled: true });
  expect(await screen.findByRole('button', { name: /Add walk-in/ })).toBeInTheDocument();
});

test('flag off: no Add walk-in', async () => {
  setup({ walk_in_enabled: false });
  await loaded();
  expect(screen.queryByRole('button', { name: /Add walk-in/ })).not.toBeInTheDocument();
});

test('an older server without the field: no Add walk-in', async () => {
  setup({});
  await loaded();
  expect(screen.queryByRole('button', { name: /Add walk-in/ })).not.toBeInTheDocument();
});
