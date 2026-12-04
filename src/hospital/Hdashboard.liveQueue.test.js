/** Hospital live queue, slice 1 (ROADMAP 104): the queue shows an age, and the TV and Send-link buttons are on the Queue tab. */
import { render, screen } from '@testing-library/react';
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
const row = (id, age) => ({ id, token: `TW-${id}`, status: 'CONFIRMED', date: TODAY, slot: '09:00 AM',
  doctor_name: 'Dr. Kumar', user_name: `Pat${id}`, patient_name: `Pat${id}`, patient_age: age });

const setup = (waiting) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital', segments: ['CONSULT'] } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting, onHold: [], inProgress: [], completed: [] } });
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [{ id: 3, name: 'Kumar', available: true, slots: [] }] });
    return Promise.reject(new Error('not found'));
  });
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('a patient with an age shows it beside the name; one without shows nothing extra', async () => {
  setup([row(1, 42), row(2, null)]);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByText(/, 42 yrs/)).toBeInTheDocument();
  expect(screen.getAllByText(/yrs/)).toHaveLength(1);
});

test('the Queue tab has the TV screen and Send booking link buttons', async () => {
  setup([row(1, null)]);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByRole('button', { name: /TV screen/ })).toBeInTheDocument();
  expect(await screen.findByRole('button', { name: /Send booking link/ })).toBeInTheDocument();
});

test('the queue calls a hospital token by its day number, an online one by its TW- token', async () => {
  setup([{ ...row(1, null), day_number: 12 }, row(2, null)]);
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  expect(await screen.findByText('Token: 12')).toBeInTheDocument();
  expect(screen.getByText('Token: TW-2')).toBeInTheDocument();
});
