/**
 * "Instructions for patients" on the doctor form. The server shows it on the
 * patient's token, so a field that never reaches the FormData looks exactly
 * like a working feature nobody reads. Hence a test on the request body, and
 * one that clearing it sends an empty value (omitting the key would keep the
 * old text on the token).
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
  id: 7, name: 'Kumar', specialization: 'ENT', experience: 4,
  mobile: '9000000603', landline: '', whatsapp_number: '',
  available: true, running_delay_minutes: 0, days: ['Mon'], slots: [], max_per_slot: 10,
  instructions: 'Bring your old reports.',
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
  return screen.findByLabelText(/instructions for patients/i);
};

const save = async () => {
  await userEvent.click(screen.getByRole('button', { name: /save|update/i }));
  await waitFor(() => expect(API.patch).toHaveBeenCalled());
  return API.patch.mock.calls[0][1];
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('the stored text is prefilled and the edit is sent back', async () => {
  const box = await openEdit(doctor());
  expect(box.value).toBe('Bring your old reports.');

  await userEvent.clear(box);
  await userEvent.type(box, 'Come fasting.');
  expect((await save()).get('instructions')).toBe('Come fasting.');
});

test('clearing it sends an empty value', async () => {
  const box = await openEdit(doctor());
  await userEvent.clear(box);
  expect((await save()).get('instructions')).toBe('');
});

test('a doctor saved before this existed opens with an empty box', async () => {
  const box = await openEdit(doctor({ instructions: undefined }));
  expect(box.value).toBe('');
});
