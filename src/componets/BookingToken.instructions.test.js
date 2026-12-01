/**
 * "Before you come" on the token page: the doctor's instructions or a test's
 * prep, as written by the provider. Before this a test's prep reached a patient
 * only by WhatsApp, and a doctor's not at all. No box when nothing was written,
 * so an ordinary token is exactly what it was.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import BookingToken from './BookingToken';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(() => Promise.resolve({ data: [] })) },
}));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn(), shareBookingTicket: jest.fn() }));
jest.mock('./BookingQR', () => () => null);

const show = (state) => render(
  <MemoryRouter initialEntries={[{ pathname: '/booking-token', state: {
    token: 'TW-1', doctorName: 'Dr Rao', hospital: 'City Care',
    date: '2026-12-01', slot: '09:00 AM', userName: 'Rahul', ...state,
  } }]}>
    <BookingToken />
  </MemoryRouter>
);

test('shows what the provider wrote, line breaks kept', () => {
  show({ instructions: 'Fast for 8 hours.\nBring old reports.' });
  expect(screen.getByText('Before you come')).toBeInTheDocument();
  expect(screen.getByText(/Fast for 8 hours\./)).toHaveStyle({ whiteSpace: 'pre-line' });
});

test('shows no box when nothing was written', () => {
  show({ instructions: '' });
  expect(screen.queryByText('Before you come')).not.toBeInTheDocument();
});

test('a token from before this existed (no key at all) still renders', () => {
  show({});
  expect(screen.getByText('TW-1')).toBeInTheDocument();
  expect(screen.queryByText('Before you come')).not.toBeInTheDocument();
});

test('the downloaded ticket carries the note too', async () => {
  const { downloadBookingTicket } = require('../services/downloadTicket');
  show({ instructions: 'Come fasting.' });
  screen.getByRole('button', { name: 'Download Ticket' }).click();
  expect(downloadBookingTicket).toHaveBeenCalledWith(
    expect.objectContaining({ token: 'TW-1', instructions: 'Come fasting.' }));
});

test('Send ticket on WhatsApp shares the same ticket', () => {
  const { shareBookingTicket, downloadBookingTicket } = require('../services/downloadTicket');
  show({});
  screen.getByRole('button', { name: 'Send ticket on WhatsApp' }).click();
  expect(shareBookingTicket).toHaveBeenCalledWith(expect.objectContaining({ token: 'TW-1', hospital: 'City Care' }));
  expect(downloadBookingTicket).not.toHaveBeenCalled();
});
