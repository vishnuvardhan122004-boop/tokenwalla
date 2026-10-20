import { fireEvent, render, screen, waitFor } from '@testing-library/react';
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

// The slider is a native <input type=range>; fireEvent.change is how a
// controlled range is driven in jsdom.
const dial = (minutes) => fireEvent.change(screen.getByRole('slider', { name: 'Delay' }), { target: { value: String(minutes) } });

test('the timer starts at 15m, notifying posts the dialled value, and the card shows it', async () => {
  setup(doctor());
  API.post.mockResolvedValue({ data: { id: 7, running_delay_minutes: 15, notified_count: 3 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  expect(screen.getByRole('slider', { name: 'Delay' }).value).toBe('15');
  await userEvent.click(screen.getByRole('button', { name: 'Notify patients' }));

  expect(API.post).toHaveBeenCalledWith('/doctors/7/set-delay/', { delay_minutes: 15 });
  expect(await screen.findByText(/marked 15m late\. 3 patients notified/i)).toBeTruthy();
  expect(await screen.findByRole('button', { name: 'Update patients' })).toBeTruthy();
});

test('the timer reaches 3 hours and goes no further, and reads in hours', async () => {
  setup(doctor());
  API.post.mockResolvedValue({ data: { id: 7, running_delay_minutes: 180, notified_count: 2 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  const slider = screen.getByRole('slider', { name: 'Delay' });
  expect(slider.max).toBe('180');
  expect(slider.step).toBe('5');

  dial(180);
  expect(screen.getByText('3h')).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'More delay' }));
  expect(slider.value).toBe('180');                      // clamped, not 185

  await userEvent.click(screen.getByRole('button', { name: 'Notify patients' }));
  expect(API.post).toHaveBeenCalledWith('/doctors/7/set-delay/', { delay_minutes: 180 });
  expect(await screen.findByText(/marked 3h late\. 2 patients notified/i)).toBeTruthy();
});

test('the + and - buttons step by 5 minutes and stop at 5', async () => {
  setup(doctor());
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  const slider = screen.getByRole('slider', { name: 'Delay' });
  await userEvent.click(screen.getByRole('button', { name: 'More delay' }));
  expect(slider.value).toBe('20');
  dial(5);
  await userEvent.click(screen.getByRole('button', { name: 'Less delay' }));
  expect(slider.value).toBe('5');
});

test('an active delay seeds the timer, and a chosen reason rides along', async () => {
  setup(doctor({ running_delay_minutes: 90 }));
  API.post.mockResolvedValue({ data: { id: 7, running_delay_minutes: 120, notified_count: 4 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  expect(screen.getByRole('slider', { name: 'Delay' }).value).toBe('90');
  dial(120);
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Reason' }), 'surgery');
  await userEvent.click(screen.getByRole('button', { name: 'Update patients' }));

  expect(API.post).toHaveBeenCalledWith('/doctors/7/set-delay/', { delay_minutes: 120, reason: 'surgery' });
  expect(await screen.findByText(/marked 2h late\. 4 patients notified/i)).toBeTruthy();
});

test('Arrived posts to the arrived endpoint, clears the delay and does not claim everyone was told', async () => {
  setup(doctor({ running_delay_minutes: 60 }));
  API.post.mockResolvedValue({ data: { id: 7, running_delay_minutes: 0, notified_count: 5 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  await userEvent.click(screen.getByRole('button', { name: 'Arrived' }));

  expect(API.post).toHaveBeenCalledWith('/doctors/7/arrived/');
  expect(await screen.findByText(
    'Dr. Kumar marked arrived. Patients with the app were notified; WhatsApp-only patients were not (5 booked today).',
  )).toBeTruthy();
  await waitFor(() => expect(screen.getByRole('button', { name: 'Arrived' })).toBeDisabled());
  expect(screen.getByRole('slider', { name: 'Delay' }).value).toBe('15');   // draft reset
});

test('Arrived with nobody booked today just says so, without a count', async () => {
  setup(doctor({ running_delay_minutes: 60 }));
  API.post.mockResolvedValue({ data: { id: 7, running_delay_minutes: 0, notified_count: 0 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  await userEvent.click(screen.getByRole('button', { name: 'Arrived' }));

  expect(await screen.findByText('Dr. Kumar marked arrived.')).toBeTruthy();
});

test('Arrived is disabled when the doctor is not running late', async () => {
  setup(doctor());
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  expect(screen.getByRole('button', { name: 'Arrived' })).toBeDisabled();
});

test('Clear sends delay_minutes 0 and is disabled when there is nothing to clear', async () => {
  setup(doctor({ running_delay_minutes: 20 }));
  API.post.mockResolvedValue({ data: { id: 7, running_delay_minutes: 0, notified_count: 0 } });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openDoctorsTab();

  const clearBtn = screen.getByRole('button', { name: 'Clear' });
  expect(clearBtn).not.toBeDisabled();

  await userEvent.click(clearBtn);

  expect(API.post).toHaveBeenCalledWith('/doctors/7/set-delay/', { delay_minutes: 0 });
  expect(await screen.findByText(/Dr\. Kumar's delay cleared/i)).toBeTruthy();
  await waitFor(() => expect(screen.getByRole('button', { name: 'Clear' })).toBeDisabled());
});
