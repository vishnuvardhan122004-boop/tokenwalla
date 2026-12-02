/**
 * ROADMAP 101 #5: a token booked for family. We WhatsApp only the payer, so the
 * token page tells them to send it on and the button carries that person's
 * name and number.
 */
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import BookingToken from './BookingToken';
import { shareBookingTicket } from '../services/downloadTicket';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(() => Promise.resolve({ data: [] })) },
}));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn(), shareBookingTicket: jest.fn() }));
jest.mock('./BookingQR', () => () => null);

const show = (state) => render(
  <MemoryRouter initialEntries={[{ pathname: '/booking-token', state: {
    token: 'TW-1', doctorName: 'Dr Rao', hospital: 'City Care',
    date: '2026-12-01', slot: '09:00 AM', userName: 'Amma', ...state,
  } }]}>
    <BookingToken />
  </MemoryRouter>
);

test('booked for family: the button sends it to them, with their number', () => {
  show({ forName: 'Amma', forMobile: '9876543210' });
  expect(screen.getByText(/Send Amma the ticket/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: /Send ticket to Amma on WhatsApp/ }));
  expect(shareBookingTicket).toHaveBeenCalledWith(expect.objectContaining({ forName: 'Amma', forMobile: '9876543210' }));
});

test('booked for yourself: the plain button, no hint', () => {
  show({});
  expect(screen.getByRole('button', { name: /^Send ticket on WhatsApp/ })).toBeInTheDocument();
  expect(screen.queryByText(/Send .* the ticket/)).toBeNull();
});
