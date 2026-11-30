/**
 * The hospital's Payments tab and the staff incentive. The hospital-level
 * payee form (one name, UPI, WhatsApp and payout cycle, ROADMAP 60) was
 * removed on 2026-11-30: the ₹7 is paid to the staff the hospital adds, each
 * at their own UPI, so Payments must not offer a second, hospital-level payee.
 */
import { render, screen } from '@testing-library/react';
import API from '../services/api';
import HPayments from './HPayments';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), put: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const PAYEE = {
  incentive_name: 'Ravi', incentive_upi: 'ravi@okhdfc', incentive_upi_changed_at: null,
  incentive_phone: '', incentive_frequency: 'MONTHLY',
};

const setup = (payee = PAYEE) => {
  API.get.mockImplementation((url) => {
    if (url.includes('/payment-summary/')) return Promise.resolve({ data: { doctors: [], totals: {} } });
    if (url === '/hospitals/1/payment-details/') return Promise.resolve({ data: payee });
    return Promise.reject(new Error('unexpected ' + url));
  });
  API.put.mockResolvedValue({ data: {} });
  const showToast = jest.fn();
  render(<HPayments hospital={{ id: 1, name: 'City Hospital' }} showToast={showToast} />);
  return showToast;
};

beforeEach(() => jest.clearAllMocks());

test('there is no hospital-level payee form: no name, UPI, WhatsApp or cycle to save', async () => {
  setup();
  expect(await screen.findByText(/Example: ₹500 consultation/)).toBeInTheDocument();
  expect(screen.queryByLabelText(/staff name/i)).not.toBeInTheDocument();
  expect(screen.queryByLabelText(/staff upi id/i)).not.toBeInTheDocument();
  expect(screen.queryByLabelText(/staff whatsapp number/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/How often to be paid/i)).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /save staff incentive/i })).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /every 15 days/i })).not.toBeInTheDocument();
});

test('Payments never writes the hospital payee', async () => {
  setup();
  await screen.findByText(/Example: ₹500 consultation/);
  expect(API.put).not.toHaveBeenCalled();
});

test('the ₹500 example says the patient pays the fee PLUS the service charge', async () => {
  // It read "₹500 consultation → patient pays ₹25.37", which no patient does.
  setup();
  const eg = await screen.findByText(/Example: ₹500 consultation/);
  expect(eg.textContent).toMatch(/patient pays ₹500 \+ ₹26\.00 service\s+fee/);
  expect(eg.textContent).toMatch(/TokenWalla keeps ₹26\.00/);
});
