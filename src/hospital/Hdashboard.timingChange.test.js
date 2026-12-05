/**
 * Saving the doctor form after removing a slot or a working day: the server
 * tells the patients booked there and answers `patients_told`. The hospital has
 * to learn that it happened, in plain words, or it will phone people itself.
 * A save that told nobody (or an older server that sends no count) keeps the
 * old "Doctor updated successfully!" and says nothing about patients.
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
  available: true, running_delay_minutes: 0, days: ['Mon'], slots: ['09:00 AM'], max_per_slot: 10,
  ...over,
});

// `answer` is what the server's PATCH returns: the doctor plus, from a newer
// server, `patients_told`.
const saveWith = async (answer) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [doctor()] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  API.patch.mockResolvedValue({ data: answer });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /doctors/i }));
  await screen.findByText('Kumar');
  await userEvent.click(screen.getByRole('button', { name: /edit doctor/i }));
  await userEvent.click(await screen.findByRole('button', { name: /save|update/i }));
  await waitFor(() => expect(API.patch).toHaveBeenCalled());
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('patients told are counted in the toast', async () => {
  await saveWith({ ...doctor(), patients_told: 3 });
  expect(await screen.findByText(
    'Saved. 3 patients booked on the removed times were told and can move their token free.',
  )).toBeTruthy();
  expect(screen.queryByText('Doctor updated successfully!')).toBeNull();
});

test('one patient reads singular', async () => {
  await saveWith({ ...doctor(), patients_told: 1 });
  expect(await screen.findByText(
    'Saved. 1 patient booked on the removed times was told and can move their token free.',
  )).toBeTruthy();
});

test('a save that told nobody says nothing about patients', async () => {
  await saveWith({ ...doctor(), patients_told: 0 });
  expect(await screen.findByText('Doctor updated successfully!')).toBeTruthy();
  expect(screen.queryByText(/told/)).toBeNull();
});

test('an older server with no patients_told keeps the usual toast', async () => {
  await saveWith(doctor());
  expect(await screen.findByText('Doctor updated successfully!')).toBeTruthy();
  expect(screen.queryByText(/told/)).toBeNull();
});
