/**
 * The dashboard has a History tab (ROADMAP 105): it opens the booking register
 * for this hospital, and ?tab=history opens it directly.
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const setup = (path = '/') => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    if (url.startsWith('/bookings/history/')) {
      return Promise.resolve({ data: { from: 'a', to: 'b', truncated: false, bookings: [],
        summary: { total: 0, paid_online: '0.00', to_collect: '0.00', by_status: {} } } });
    }
    if (url === '/hospitals/1/staff/') return Promise.resolve({ data: [] });
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter initialEntries={[path]}><Hdashboard /></MemoryRouter>);
};

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });
afterEach(() => localStorage.clear());

test('the History tab opens the register for this hospital', async () => {
  setup();
  fireEvent.click(await screen.findByRole('button', { name: /History/ }));
  expect(await screen.findByRole('button', { name: 'This week' })).toBeInTheDocument();
  await waitFor(() => expect(API.get).toHaveBeenCalledWith('/bookings/history/1/', expect.anything()));
});

test('?tab=history opens it directly', async () => {
  setup('/?tab=history');
  expect(await screen.findByRole('button', { name: 'Pick dates' })).toBeInTheDocument();
});
