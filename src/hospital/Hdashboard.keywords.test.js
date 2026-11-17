/**
 * The doctor form's "Search Keywords" box offers tap-to-add terms that fit the
 * doctor's specialization (the app's form already had chips), and what's
 * tapped is what gets saved.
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

const doctor = (over) => ({
  id: 7, name: 'Kumar', specialization: 'Orthopedic Surgeon', experience: 4,
  mobile: '9000000603', landline: '', whatsapp_number: '',
  available: true, running_delay_minutes: 0, days: ['Mon'], slots: [], max_per_slot: 10,
  keywords: '',
  ...over,
});

const openEdit = async (doc) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [doc] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  API.patch.mockResolvedValue({ data: doc });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /doctors/i }));
  await screen.findByText('Kumar');
  await userEvent.click(screen.getByRole('button', { name: /edit doctor/i }));
  return screen.findByLabelText(/search keywords/i);
};

const save = async () => {
  await userEvent.click(screen.getByRole('button', { name: /save|update/i }));
  await waitFor(() => expect(API.patch).toHaveBeenCalled());
  return API.patch.mock.calls[0][1];
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test("an orthopedic surgeon is offered bone and joint terms, and a tap adds one that gets saved", async () => {
  const box = await openEdit(doctor());
  expect(screen.getByRole('button', { name: '+ joint pain' })).toBeTruthy();

  await userEvent.click(screen.getByRole('button', { name: '+ fracture' }));
  expect(box.value).toBe('fracture, ');
  expect(screen.queryByRole('button', { name: '+ fracture' })).toBeNull();   // already in the box

  expect((await save()).get('keywords')).toBe('fracture,');
});
