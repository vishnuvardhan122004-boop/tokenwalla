/**
 * The doctor's "Before you come" note on My Bookings: shown on an upcoming
 * token and put on its downloaded ticket; not on a finished one.
 */
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import { downloadBookingTicket, shareBookingTicket } from '../services/downloadTicket';
import MyBookings, { today } from './MyBookings';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));
jest.mock('../services/downloadTicket', () => ({
  downloadBookingTicket: jest.fn(() => Promise.resolve()),
  shareBookingTicket: jest.fn(() => Promise.resolve()),
}));

const booking = (over) => ({
  id: 1, token: 'TW-001', status: 'CONFIRMED', date: today, slot: '10:30 AM',
  amount: 100, doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Hospital', queue_access: false, queue_position: null,
  free_reschedule: false, is_for_other: false, uses_pass: false, pass_role: null,
  paid_reschedules_left: 3, instructions: 'Come fasting.\nBring old reports.',
  ...over,
});

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Patient' }));
});
afterEach(() => localStorage.clear());

const show = async (b) => {
  API.get.mockImplementation((url) => {
    if (url === '/bookings/my/') return Promise.resolve({ data: [b] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter><MyBookings /></MemoryRouter>);
  await screen.findByText('#001');
};

test('an upcoming token shows the note and its download carries it', async () => {
  await show(booking());
  expect(screen.getByText('Before you come:')).toBeInTheDocument();
  expect(screen.getByText(/Come fasting\./)).toHaveClass('mb-note');
  fireEvent.click(screen.getByRole('button', { name: 'Download' }));
  await waitFor(() => expect(downloadBookingTicket).toHaveBeenCalledWith(
    expect.objectContaining({ token: 'TW-001', instructions: 'Come fasting.\nBring old reports.' })));
});

test('a finished visit does not show it', async () => {
  await show(booking({ status: 'COMPLETED' }));
  expect(screen.queryByText('Before you come:')).not.toBeInTheDocument();
});

test('no note written, nothing shown', async () => {
  await show(booking({ instructions: '' }));
  expect(screen.queryByText('Before you come:')).not.toBeInTheDocument();
});

test('WhatsApp sends the same ticket through the share sheet', async () => {
  await show(booking());
  fireEvent.click(screen.getByRole('button', { name: 'WhatsApp' }));
  await waitFor(() => expect(shareBookingTicket).toHaveBeenCalledWith(
    expect.objectContaining({ token: 'TW-001', hospital: 'City Hospital' })));
  expect(downloadBookingTicket).not.toHaveBeenCalled();
});
