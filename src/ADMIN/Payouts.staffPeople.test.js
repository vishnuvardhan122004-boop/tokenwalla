/**
 * ROADMAP 69: the admin pays each PERSON, not the hospital. Two people at one
 * hospital are two rows, and Mark paid names the one that was shown.
 */
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import Payouts from './Payouts';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const ROWS = [
  { hospital_id: 3, hospital_name: 'Apollo', staff_id: null, count: 1, amount: '7.00', payee_name: 'Ravi', payee_upi: 'ravi@okhdfc', upi_changed_at: null },
  { hospital_id: 3, hospital_name: 'Apollo', staff_id: 8, count: 2, amount: '14.00', payee_name: 'Sita', payee_upi: 'sita@okicici', upi_changed_at: null },
];

beforeEach(() => {
  jest.clearAllMocks();
  window.confirm = jest.fn(() => true);
  window.prompt = jest.fn(() => 'UTR9');
  API.get.mockImplementation((url) =>
    url === '/payment/incentives/pending/'
      ? Promise.resolve({ data: { incentives: ROWS } })
      : Promise.resolve({ data: { payouts: [] } }));
  API.post.mockResolvedValue({ data: { success: true } });
});

test('one hospital with two people is two rows, each with its own UPI and amount', async () => {
  render(<Payouts />);
  const s = within((await screen.findByText('Staff incentives')).closest('section'));
  expect(await s.findByText('sita@okicici')).toBeInTheDocument();
  expect(s.getByText('ravi@okhdfc')).toBeInTheDocument();
  expect(s.getByText('₹14.00')).toBeInTheDocument();
  expect(s.getByText('₹7.00')).toBeInTheDocument();
});

test('Mark paid sends the staff_id of the row it was clicked on, and null for the main payee', async () => {
  render(<Payouts />);
  const s = within((await screen.findByText('Staff incentives')).closest('section'));
  await s.findByText('sita@okicici');
  const buttons = s.getAllByRole('button', { name: /mark paid/i });
  await userEvent.click(buttons[1]);
  expect(API.post).toHaveBeenLastCalledWith('/payment/incentives/mark-paid/',
    { hospital_id: 3, staff_id: 8, utr: 'UTR9', expected_amount: '14.00' });
  await userEvent.click(s.getAllByRole('button', { name: /mark paid/i })[0]);
  expect(API.post).toHaveBeenLastCalledWith('/payment/incentives/mark-paid/',
    { hospital_id: 3, staff_id: null, utr: 'UTR9', expected_amount: '7.00' });
});
