import { render, screen } from '@testing-library/react';
import API from '../services/api';
import PaidNoToken from './PaidNoToken';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const row = (over = {}) => ({
  payment_id: 'pay_lost', order_id: 'order_1', paid_at: '2026-11-17T10:30:00+05:30',
  amount: '255.37', refunded: '0.00', needs_action: true, what: 'Booking',
  state: 'Money taken. Refund it in Razorpay or book the token by hand.',
  patient_name: 'Ravi', patient_mobile: '9000000001', provider: 'Rao', hospital: 'Apollo',
  ...over,
});

test('lists who paid with no token, what for, and what to do', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, payments: [row()] } });
  render(<PaidNoToken />);
  expect(await screen.findByText('Ravi · 9000000001')).toBeInTheDocument();
  expect(screen.getByText('₹255.37')).toBeInTheDocument();
  expect(screen.getByText(/Booking with Rao, Apollo/)).toBeInTheDocument();
  expect(screen.getByText(/Refund it in Razorpay/)).toBeInTheDocument();
  expect(screen.getByText('Razorpay payment pay_lost')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/payment/paid-no-token/');
});

test('says nobody when every payment got its token', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 0, payments: [] } });
  render(<PaidNoToken />);
  expect(await screen.findByText('✓ Nobody')).toBeInTheDocument();
});

test('a Razorpay error is shown in plain words', async () => {
  API.get.mockRejectedValue({ response: { status: 502, data: { message: 'Could not reach Razorpay. Try again.' } } });
  render(<PaidNoToken />);
  expect(await screen.findByText('Could not reach Razorpay. Try again.')).toBeInTheDocument();
});
