/**
 * Checkout with a promo code (ROADMAP 81). The server judges the code and says
 * what it saves; this page only asks, shows the saving, and sends the code on
 * create-order — which prices the order itself either way.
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
const mockNavigate = jest.fn();
jest.mock('react-router', () => ({
  ...jest.requireActual('react-router'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({ state: mockState }),
}));

const DOCTOR = {
  fee: 200, payment_collection_mode: 'SERVICE_ONLY',
  fee_breakdown: {
    doctor_fee: '0.00', offline_doctor_fee: '200.00', collection_mode: 'SERVICE_ONLY',
    platform_fee: '20.00', gateway_fee: '1.50', gst_amount: '3.87', final_amount: '25.37',
  },
};

const show = (pass = { enabled: false, promo_codes_enabled: true }) => {
  mockState = { doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
                date: '2026-12-01', slot: '09:00 AM' };
  API.get.mockImplementation((url) => Promise.resolve({
    data: url.startsWith('/payment/pass') ? pass : DOCTOR,
  }));
  return render(<MemoryRouter><Payment /></MemoryRouter>);
};

const GOOD = { data: { valid: true, code: 'STAR5', saving: '5.00',
                       message: 'Code applied. You save ₹5.' } };
const refuse = (message) => Promise.reject({ response: { data: { code: 'promo_invalid', message } } });

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ name: 'Pat', mobile: '9000000001' }));
});

afterEach(() => { delete window.Razorpay; });

const apply = async (code) => {
  await userEvent.type(await screen.findByLabelText(/have a promo code/i), code);
  await userEvent.click(screen.getByRole('button', { name: 'Apply' }));
};

test('a good code shows the saving, reprices the button and rides on create-order', async () => {
  window.Razorpay = function () { return { open: () => {}, on: () => {} }; };
  API.post.mockImplementation((url) => (url === '/influencers/check-code/'
    ? Promise.resolve(GOOD)
    : Promise.resolve({ data: { order_id: 'o', key: 'k', amount: '20.37' } })));
  show();
  await apply('star5');
  expect(await screen.findByText('Code applied. You save ₹5.')).toBeInTheDocument();
  expect(API.post).toHaveBeenCalledWith('/influencers/check-code/', { code: 'STAR5' });
  await userEvent.click(await screen.findByRole('button', { name: /Pay ₹20.37/ }));
  expect(API.post).toHaveBeenCalledWith('/payment/create-order/',
    expect.objectContaining({ doctorId: 7, promoCode: 'STAR5' }));
});

test('a refused code shows the server\'s words and the price stays', async () => {
  API.post.mockImplementation(() => refuse('This code is only for a first booking.'));
  show();
  await apply('star5');
  expect(await screen.findByRole('alert')).toHaveTextContent('This code is only for a first booking.');
  expect(screen.getByRole('button', { name: /Pay ₹25.37/ })).toBeInTheDocument();
});

test('removing the code puts the price back and stops sending it', async () => {
  window.Razorpay = function () { return { open: () => {}, on: () => {} }; };
  API.post.mockImplementation((url) => (url === '/influencers/check-code/'
    ? Promise.resolve(GOOD)
    : Promise.resolve({ data: { order_id: 'o', key: 'k', amount: '25.37' } })));
  show();
  await apply('star5');
  await userEvent.click(await screen.findByRole('button', { name: 'Remove' }));
  await userEvent.click(await screen.findByRole('button', { name: /Pay ₹25.37/ }));
  const body = API.post.mock.calls.find(([u]) => u === '/payment/create-order/')[1];
  expect(body).not.toHaveProperty('promoCode');
});

test('changing who the token is for voids an applied code', async () => {
  API.post.mockImplementation(() => Promise.resolve(GOOD));
  show();
  await apply('star5');
  await screen.findByText('Code applied. You save ₹5.');
  await userEvent.click(screen.getByRole('checkbox', { name: /booking for someone else/i }));
  await userEvent.type(await screen.findByLabelText(/patient's mobile number/i), '9876543210');
  expect(screen.queryByText('Code applied. You save ₹5.')).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Pay ₹25.37/ })).toBeInTheDocument();
});

/* With INFLUENCER_CODES_ENABLED off the server refuses every code, so the box
   would only invite a patient to type one and be told no. */
test('no promo box while the server says promo codes are off', async () => {
  show({ enabled: false, promo_codes_enabled: false });
  expect(await screen.findByRole('button', { name: /Pay ₹25.37/ })).toBeInTheDocument();
  expect(screen.queryByLabelText(/have a promo code/i)).not.toBeInTheDocument();
});

test('no promo box from a server that does not say (older backend)', async () => {
  show({ enabled: false });
  expect(await screen.findByRole('button', { name: /Pay ₹25.37/ })).toBeInTheDocument();
  expect(screen.queryByLabelText(/have a promo code/i)).not.toBeInTheDocument();
});
