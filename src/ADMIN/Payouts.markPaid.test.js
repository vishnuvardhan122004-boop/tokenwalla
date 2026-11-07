/**
 * Mark Paid on a provider payout row (ROADMAP 64c). Money is wired by hand from
 * what this screen shows, so the request carries that amount: the server
 * re-sums the ledger and refuses if a row was added after the screen loaded,
 * instead of marking paid money that was never sent.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import Payouts from './Payouts';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const PAYOUT = {
  payee_key: 'doctor:7', doctor_id: 7, center_id: null,
  doctor_name: 'Dr Rao', hospital_name: 'Apollo', pay_to: 'doctor',
  recipient_name: 'Dr Rao', mode: 'UPI', upi_vpa: 'rao@okhdfc',
  bank_name: '', account_number: '', ifsc: '', pending_amount: '1200.50',
};

const setup = (payouts = [PAYOUT], post = () => Promise.resolve({ data: { success: true } })) => {
  API.get.mockImplementation((url) =>
    url === '/payment/incentives/pending/'
      ? Promise.resolve({ data: { incentives: [] } })
      : Promise.resolve({ data: { payouts } }));
  API.post.mockImplementation(post);
  render(<Payouts />);
};

beforeEach(() => {
  jest.clearAllMocks();
  window.confirm = jest.fn(() => true);
  window.prompt = jest.fn(() => 'UTR999');
});

test('Mark Paid sends the amount that was on screen', async () => {
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Mark Paid' }));
  await waitFor(() => expect(API.post).toHaveBeenCalledTimes(1));
  expect(API.post).toHaveBeenCalledWith('/payment/payouts/mark-paid/', {
    doctor_id: 7, reference: 'UTR999', expected_amount: '1200.50',
  });
});

test('a centre row sends its centre id and its amount', async () => {
  setup([{ ...PAYOUT, payee_key: 'center:4', doctor_id: null, center_id: 4,
           pay_to: 'center', pending_amount: '300.00' }]);
  await userEvent.click(await screen.findByRole('button', { name: 'Mark Paid' }));
  await waitFor(() => expect(API.post).toHaveBeenCalledTimes(1));
  expect(API.post).toHaveBeenCalledWith('/payment/payouts/mark-paid/', {
    center_id: 4, reference: 'UTR999', expected_amount: '300.00',
  });
});

test('the server refusing a changed amount shows its message', async () => {
  setup([PAYOUT], () => Promise.reject({
    response: { status: 409,
                data: { message: 'The amount owed has changed. Reload and check it again.' } },
  }));
  await userEvent.click(await screen.findByRole('button', { name: 'Mark Paid' }));
  expect(await screen.findByText(/amount owed has changed/i)).toBeInTheDocument();
});
