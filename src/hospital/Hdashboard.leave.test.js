import { fireEvent, render, screen } from '@testing-library/react';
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
  available: true, running_delay_minutes: 0, days: [], slots: [], max_per_slot: 10,
  leave_dates: [],
  ...over,
});

const setup = (doc) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [doc] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

const openDoctorsTab = async () => {
  await userEvent.click(await screen.findByRole('button', { name: /doctors/i }));
  return screen.findByText('Kumar');
};

const fillLeave = (date, reason) => {
  fireEvent.change(screen.getByLabelText('Date'), { target: { value: date } });
  if (reason) fireEvent.change(screen.getByPlaceholderText('e.g. Out of station'), { target: { value: reason } });
};

test('the modal posts the day and reason, then toasts how many patients were told', async () => {
  setup(doctor());
  API.post.mockResolvedValue({ data: { date: '2099-01-05', reason: 'Out of station', affected: 3 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  await userEvent.click(screen.getByRole('button', { name: /On leave/ }));
  expect(screen.getByText(/WhatsApp \+ app alert and a free reschedule/)).toBeTruthy();
  const save = screen.getByRole('button', { name: 'Save leave' });
  expect(save.disabled).toBe(true);                       // no date yet
  expect(screen.getByLabelText('Date').min).toMatch(/^\d{4}-\d{2}-\d{2}$/);

  fillLeave('2099-01-05', 'Out of station');
  await userEvent.click(save);

  expect(API.post).toHaveBeenCalledWith('/doctors/7/leave/', { date: '2099-01-05', reason: 'Out of station' });
  expect(await screen.findByText('3 patients notified')).toBeTruthy();
  expect(screen.queryByRole('dialog')).toBeNull();
  expect(screen.getByText(/2099-01-05 · Out of station/)).toBeTruthy();   // the chip
});

test('one patient reads singular, and a reason over 120 characters cannot be saved', async () => {
  setup(doctor());
  API.post.mockResolvedValue({ data: { date: '2099-01-05', reason: '', affected: 1 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  await userEvent.click(screen.getByRole('button', { name: /On leave/ }));
  fillLeave('2099-01-05', 'x'.repeat(121));
  expect(screen.getByText('121/120')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Save leave' }).disabled).toBe(true);

  fillLeave('2099-01-05', 'ok');
  await userEvent.click(screen.getByRole('button', { name: 'Save leave' }));
  expect(await screen.findByText('1 patient notified')).toBeTruthy();
});

test('the server refusing the date shows its message and keeps the modal open', async () => {
  setup(doctor());
  API.post.mockRejectedValue({ response: { data: { message: 'That date has already passed.' } } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  await userEvent.click(screen.getByRole('button', { name: /On leave/ }));
  fillLeave('2000-01-01');
  await userEvent.click(screen.getByRole('button', { name: 'Save leave' }));
  expect(await screen.findByText('That date has already passed.')).toBeTruthy();
  expect(screen.getByRole('dialog')).toBeTruthy();
});

test('upcoming leave days show as chips, and the x reopens one', async () => {
  setup(doctor({ leave_dates: [{ date: '2099-01-05', reason: 'Conference' }] }));
  API.delete.mockResolvedValue({ status: 204 });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  expect(screen.getByText(/2099-01-05 · Conference/)).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Reopen 2099-01-05' }));

  expect(API.delete).toHaveBeenCalledWith('/doctors/7/leave/', { params: { date: '2099-01-05' } });
  expect(await screen.findByText('Day reopened.')).toBeTruthy();
  expect(screen.queryByText(/2099-01-05 · Conference/)).toBeNull();
});
