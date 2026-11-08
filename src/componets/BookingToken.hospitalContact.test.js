/**
 * PR #226: the hospital's number on the token, as a tap-to-call link.
 * DoctorsDetails → Payment → BookingToken carry it as router state. No row when
 * it is missing (a token reopened from My Bookings, or one paid before this).
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import BookingToken from './BookingToken';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(() => Promise.resolve({ data: [] })) },
}));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn() }));
jest.mock('./BookingQR', () => () => null);

const show = (state) => render(
  <MemoryRouter initialEntries={[{ pathname: '/booking-token', state: {
    token: 'TW-1', doctorName: 'Dr Rao', hospital: 'City Care',
    date: '2026-12-01', slot: '09:00 AM', userName: 'Rahul', ...state,
  } }]}>
    <BookingToken />
  </MemoryRouter>
);

test('shows the hospital number as a tel: link', () => {
  show({ hospitalMobile: '9000000111' });
  expect(screen.getByText('Hospital Contact')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: /9000000111/ })).toHaveAttribute('href', 'tel:9000000111');
});

test('shows no row when there is no hospital number', () => {
  show({});
  expect(screen.getByText('TW-1')).toBeInTheDocument();
  expect(screen.queryByText('Hospital Contact')).not.toBeInTheDocument();
});
