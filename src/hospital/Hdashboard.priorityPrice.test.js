/**
 * ROADMAP 86: the hospital sets a priority fee, the patient pays it + TokenWalla's
 * 5% + GST. The form says what the patient pays for the SAVED fee, from the
 * server's own breakdowns, so a hospital is not surprised by a higher price.
 */
import { render, screen } from '@testing-library/react';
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
  priority_fee: 50, priority_per_slot: 2,
  fee_breakdown: { final_amount: '26.00' },
  priority_fee_breakdown: { final_amount: '88.00' },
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
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /doctors/i }));
  await screen.findByText('Kumar');
  await userEvent.click(screen.getByRole('button', { name: /edit doctor/i }));
  return screen.findByLabelText(/priority fee/i);
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('says what the hospital gets and what the patient pays for the saved fee', async () => {
  await openEdit(doctor());
  expect(screen.getByTestId('priority-patient-price'))
    .toHaveTextContent('You get ₹50. The patient pays ₹62.');
  expect(screen.getByText(/TokenWalla's 5% \+ GST/)).toBeInTheDocument();
});

test('hides the figure once the fee is changed, until it is saved', async () => {
  const box = await openEdit(doctor());
  await userEvent.clear(box);
  await userEvent.type(box, '100');
  expect(screen.queryByTestId('priority-patient-price')).not.toBeInTheDocument();
});

test('no figure when priority is off or the server sends no price', async () => {
  await openEdit(doctor({ priority_fee: 0, priority_fee_breakdown: null }));
  expect(screen.queryByTestId('priority-patient-price')).not.toBeInTheDocument();
});
