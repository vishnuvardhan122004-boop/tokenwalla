/**
 * ROADMAP 89, slice 2: the page a patient sees right after paying.
 * - The consultation fee still owed at the hospital is a main line, not an
 *   11px ℹ️ note under the QR.
 * - The QR card shows the QR, not the token, doctor, hospital, date and slot
 *   again (they are right above it).
 * - No developer text: "Queue View Active", "Basic Token", "Auto-refreshes every 15s".
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import BookingQR from './BookingQR';
import BookingToken from './BookingToken';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn() }));

// CRA resets mock implementations before each test.
beforeEach(() => API.get.mockResolvedValue({ data: [] }));

const show = (state) => render(
  <MemoryRouter initialEntries={[{ pathname: '/booking-token', state: {
    token: 'TW-1', doctorName: 'Dr Rao', hospital: 'City Care',
    date: '2026-12-01', slot: '09:00 AM', userName: 'Rahul', queue_access: true, ...state,
  } }]}>
    <BookingToken />
  </MemoryRouter>
);

test('the fee still owed at the hospital is a main line of the token', () => {
  show({ offlineDoctorFee: '200.00' });
  const item = screen.getByText('Pay at the hospital').closest('.bt-info-item');
  expect(item).toHaveTextContent('₹200.00 consultation fee');
  expect(screen.queryByText(/paid only for the service/)).not.toBeInTheDocument();
});

test('nothing owed at the hospital, no line', () => {
  show({ offlineDoctorFee: '0.00' });
  expect(screen.queryByText('Pay at the hospital')).not.toBeInTheDocument();
});

test('no developer wording on the token page', () => {
  show({});
  for (const text of [/Queue View Active/, /Auto-refreshes/]) {
    expect(screen.queryByText(text)).not.toBeInTheDocument();
  }
});

test('no "Basic Token" row on a token without live queue access', () => {
  show({ queue_access: false });
  expect(screen.queryByText(/Basic Token/)).not.toBeInTheDocument();
  expect(screen.queryByText(/no live tracking/)).not.toBeInTheDocument();
});

// Review of slice 2: My Bookings shows the token as "#143052-…", which the
// scanner's manual box can't find, so the opened QR card there keeps the full
// code reception can type if the scan fails.
test('the My Bookings QR card still gives the full token code to type', async () => {
  render(<BookingQR token="TW-143052-A3F9B1" doctorName="Dr Rao" hospital="City Care"
    date="2026-12-01" slot="09:00 AM" variant="button" />);
  screen.getByRole('button', { name: /Show QR/ }).click();
  expect(await screen.findByText('TW-143052-A3F9B1')).toBeInTheDocument();
  expect(screen.queryByText('City Care')).not.toBeInTheDocument();
});

test('the QR card shows the QR and one line, not the booking details again', () => {
  const { container } = render(<BookingQR token="TW-1" doctorName="Dr Rao" hospital="City Care"
    date="2026-12-01" slot="09:00 AM" variant="inline" />);
  expect(container.querySelector('svg')).not.toBeNull();
  expect(screen.getByText('Show this QR at reception')).toBeInTheDocument();
  for (const text of ['TW-1', 'Dr Rao', 'City Care', '2026-12-01', '09:00 AM']) {
    expect(screen.queryByText(text)).not.toBeInTheDocument();
  }
});
