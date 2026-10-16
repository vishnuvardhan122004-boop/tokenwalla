import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import QRScanner from './QRScanner';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn() },
  logoutUser: jest.fn(),
}));

const ymd = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

const booking = (date, status = 'CONFIRMED') => ({
  valid: true, already_done: false,
  booking: { token: 'TW-1', status, date, slot: '09:00 AM', patient_name: 'Ravi', amount: 0 },
});

const scan = async () => {
  await userEvent.type(screen.getByLabelText('Enter Booking Token'), 'TW-1');
  await userEvent.click(screen.getByRole('button', { name: 'Verify' }));
};

beforeEach(() => jest.clearAllMocks());

it("marks today's booking In Consultation with no button press", async () => {
  API.get.mockResolvedValue({ data: booking(ymd(new Date())) });
  API.post.mockResolvedValue({ data: { success: true } });
  render(<QRScanner />);
  await scan();
  expect(await screen.findByText('Marked as In Consultation!')).toBeInTheDocument();
  expect(API.post).toHaveBeenCalledWith('/bookings/scan/TW-1/');
});

it('leaves a booking for another day to staff', async () => {
  const tomorrow = new Date(); tomorrow.setDate(tomorrow.getDate() + 1);
  API.get.mockResolvedValue({ data: booking(ymd(tomorrow)) });
  render(<QRScanner />);
  await scan();
  expect(await screen.findByText(/not today/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /mark as in consultation/i })).toBeInTheDocument();
  expect(API.post).not.toHaveBeenCalled();
});
