/**
 * The hospital's Payments tab and the staff incentive. The front-desk person's
 * boxes (name, UPI, WhatsApp, ROADMAP 60) were removed on 2026-11-30 (ROADMAP
 * 92): the ₹7 is paid to the staff the hospital adds, each at their own UPI.
 * Only how often it is paid stays, and saving it sends the cycle and nothing else.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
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

test('there are no front-desk person boxes: no name, UPI or WhatsApp to fill in', async () => {
  setup();
  expect(await screen.findByText(/Example: ₹500 consultation/)).toBeInTheDocument();
  expect(screen.queryByLabelText(/staff name/i)).not.toBeInTheDocument();
  expect(screen.queryByLabelText(/staff upi id/i)).not.toBeInTheDocument();
  expect(screen.queryByLabelText(/staff whatsapp number/i)).not.toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /save staff incentive/i })).not.toBeInTheDocument();
});

test('the three payout cycles are buttons and the saved one is pressed', async () => {
  setup({ ...PAYEE, incentive_frequency: 'WEEKLY' });
  const weekly = await screen.findByRole('button', { name: /^weekly$/i });
  await waitFor(() => expect(weekly).toHaveAttribute('aria-pressed', 'true'));
  expect(screen.getByRole('button', { name: /every 15 days/i })).toHaveAttribute('aria-pressed', 'false');
  expect(screen.getByRole('button', { name: /^monthly$/i })).toHaveAttribute('aria-pressed', 'false');
  expect(screen.getByText(/paid every thursday/i)).toBeInTheDocument();
});

test('saving the cycle sends only the cycle, never a payee', async () => {
  const showToast = setup();
  await userEvent.click(await screen.findByRole('button', { name: /every 15 days/i }));
  expect(screen.getByText(/paid on the 15th .* and on the 1st/i)).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: /save payout cycle/i }));
  await waitFor(() => expect(API.put).toHaveBeenCalledTimes(1));
  expect(API.put).toHaveBeenCalledWith('/hospitals/1/payment-details/', { incentive_frequency: 'FIFTEEN_DAYS' });
  expect(showToast).toHaveBeenCalledWith(expect.stringMatching(/saved/i), 'success');
});

test('a failed save says so', async () => {
  const showToast = setup();
  API.put.mockRejectedValue({ response: { data: { message: 'Validation failed' } } });
  await userEvent.click(await screen.findByRole('button', { name: /save payout cycle/i }));
  await waitFor(() => expect(showToast).toHaveBeenCalledWith('Validation failed', 'error'));
});

test('Payments writes nothing until Save payout cycle is pressed', async () => {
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
