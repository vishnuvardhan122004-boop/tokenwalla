/**
 * Checkout with a priority seat on offer. The price (incl. GST) is the
 * difference between the server's two breakdowns; what this covers is that the
 * option shows only when a seat is free, reprices the button, and tells the
 * server — which charges by its own order amount either way.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Payment from './Payment';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

let mockState;
// One stable function: a fresh jest.fn() per render re-fires Payment's
// [navigate] effect forever.
const mockNavigate = jest.fn();
jest.mock('react-router', () => ({
  ...jest.requireActual('react-router'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({ state: mockState }),
}));

const bd = (doctorFee, final) => ({
  doctor_fee: doctorFee, offline_doctor_fee: '200.00', collection_mode: 'SERVICE_ONLY',
  platform_fee: '20.00', gateway_fee: '1.50', gst_amount: '3.87', final_amount: final,
});
const DOCTOR = {
  fee: 200, payment_collection_mode: 'SERVICE_ONLY', priority_fee: 50,
  fee_breakdown: bd('0.00', '25.37'),
  priority_fee_breakdown: { ...bd('50.00', '84.37'), priority_fee: '50.00' },
};

const show = (priorityLeft) => {
  mockState = { doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
                date: '2026-12-01', slot: '09:00 AM', priorityLeft };
  API.get.mockImplementation((url) => Promise.resolve({
    data: url.startsWith('/payment/pass') ? { enabled: false } : DOCTOR,
  }));
  return render(<MemoryRouter><Payment /></MemoryRouter>);
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ name: 'Pat', mobile: '9000000001' }));
});

afterEach(() => { delete window.Razorpay; });

test('choosing priority reprices the button and flags the order', async () => {
  window.Razorpay = function () { return { open: () => {}, on: () => {} }; };
  API.post.mockResolvedValue({ data: { order_id: 'o', key: 'k', amount: '84.37' } });
  show(2);
  await userEvent.click(await screen.findByRole('checkbox', { name: /priority booking/i }));
  await userEvent.click(await screen.findByRole('button', { name: /Pay ₹84.37/ }));
  expect(API.post).toHaveBeenCalledWith('/payment/create-order/',
    expect.objectContaining({ doctorId: 7, priority: true }));
});

test('no free priority seat, no option', async () => {
  show(0);
  await screen.findByRole('button', { name: /Pay ₹25.37/ });
  expect(screen.queryByRole('checkbox', { name: /priority booking/i })).toBeNull();
});

test('with a pass on offer, "Just this visit" quotes the price incl. the priority seat', async () => {
  mockState = { doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
                date: '2026-12-01', slot: '09:00 AM', priorityLeft: 2 };
  API.get.mockImplementation((url) => Promise.resolve({
    data: url.startsWith('/payment/pass')
      ? { enabled: true, price: '35.00', bookings: 2, days: 30, pass: null }
      : DOCTOR,
  }));
  render(<MemoryRouter><Payment /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('checkbox', { name: /priority booking/i }));
  expect(await screen.findByText(/Just this visit — ₹84.37/)).toBeInTheDocument();
});
