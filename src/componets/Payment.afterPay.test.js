/**
 * What a patient reads when verify fails AFTER the card is charged.
 * The money moved, so the words must never sound like a failed payment (they
 * would pay again), and a slot-full refund (a 409) must show the server's own
 * plain reply instead of a generic "verification error".
 */
import { render, screen, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Payment from './Payment';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const mockNavigate = jest.fn();
jest.mock('react-router', () => ({
  ...jest.requireActual('react-router'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({
    state: {
      doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
      date: '2026-12-01', slot: '09:00 AM',
    },
  }),
}));

const SERVICE_ONLY_DOCTOR = {
  fee: 200, payment_collection_mode: 'SERVICE_ONLY',
  fee_breakdown: {
    doctor_fee: '0.00', offline_doctor_fee: '200.00',
    collection_mode: 'SERVICE_ONLY', platform_fee: '20.00', gateway_fee: '1.50',
    taxable_value: '21.50', gst_amount: '3.87', final_amount: '25.37',
  },
};
const NO_PASS = { enabled: false, price: '35.00', bookings: 2, days: 30, pass: null };

const serve = () => {
  API.get.mockImplementation((url) =>
    url.startsWith('/payment/pass')
      ? Promise.resolve({ data: NO_PASS })
      : Promise.resolve({ data: SERVICE_ONLY_DOCTOR }));
};

const show = () => render(<MemoryRouter><Payment /></MemoryRouter>);

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ name: 'Pat', mobile: '9000000001' }));
});


async function payAndGetHandler() {
  const scriptEl = document.createElement('script');
  scriptEl.src = 'https://checkout.razorpay.com/v1/checkout.js';
  document.body.appendChild(scriptEl);
  let captured = null;
  window.Razorpay = function (options) { captured = options; return { open: () => {}, on: () => {} }; };
  serve();
  show();
  await userEvent.click(await screen.findByRole('button', { name: /Pay ₹25.37/ }));
  await screen.findByText(/Opening Payment Gateway/i);
  return { handler: captured.handler, cleanup: () => { delete window.Razorpay; scriptEl.remove(); } };
}

const createOrder = (verify) => API.post.mockImplementation((url) =>
  url.includes('create-order')
    ? Promise.resolve({ data: { order_id: 'ord_1', key: 'rzp_test_x', amount: '25.37' } })
    : verify());

test('a slot-full refund (409) shows the server\'s own words, not a generic error', async () => {
  const msg = 'This slot just filled up. Your payment of ₹25.37 has been refunded in full — it should reach your account in 5–7 working days.';
  createOrder(() => Promise.reject({ response: { status: 409, data: { success: false, refunded: true, message: msg } } }));
  const { handler, cleanup } = await payAndGetHandler();
  try {
    await act(async () => { await handler({ razorpay_payment_id: 'pay_1' }); });
    expect(await screen.findByRole('alert')).toHaveTextContent('refunded in full');
    expect(screen.queryByText(/contact support/i)).toBeNull();
  } finally { cleanup(); }
});

test('a verify that fails after payment says payment was received, not to pay again', async () => {
  createOrder(() => Promise.reject({ response: { status: 502, data: {} } }));
  const { handler, cleanup } = await payAndGetHandler();
  try {
    await act(async () => { await handler({ razorpay_payment_id: 'pay_1' }); });
    const toast = await screen.findByRole('alert');
    expect(toast).toHaveTextContent(/received your payment/i);
    expect(toast).toHaveTextContent(/don't pay again/i);
    expect(toast).toHaveTextContent('Payment ID pay_1');
  } finally { cleanup(); }
});

test('that message has a My Bookings button', async () => {
  createOrder(() => Promise.reject(new Error('Network Error')));
  const { handler, cleanup } = await payAndGetHandler();
  try {
    await act(async () => { await handler({}); });
    await userEvent.click(await screen.findByRole('button', { name: 'My Bookings' }));
    expect(mockNavigate).toHaveBeenCalledWith('/my-bookings');
  } finally { cleanup(); }
});
