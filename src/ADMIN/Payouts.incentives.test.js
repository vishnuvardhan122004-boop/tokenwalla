/**
 * The "Staff incentives" section of the admin payouts page (ROADMAP 60).
 * Money is wired by hand, so the page has to show who and where, warn about a
 * recently changed UPI, demand a UTR, and send back the amount it SHOWED so the
 * server can refuse if it has since changed.
 */
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import Payouts from './Payouts';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const ago = (days) => new Date(Date.now() - days * 86400000).toISOString();
const ROW = {
  hospital_id: 3, hospital_name: 'Apollo', count: 2, amount: '9.50',
  payee_name: 'Ravi', payee_upi: 'ravi@okhdfc', upi_changed_at: null,
};

const setup = (rows = [ROW]) => {
  API.get.mockImplementation((url) =>
    url === '/payment/incentives/pending/'
      ? Promise.resolve({ data: { incentives: rows } })
      : Promise.resolve({ data: { payouts: [] } }));
  API.post.mockResolvedValue({ data: { success: true } });
  render(<Payouts />);
};

const section = async () => within((await screen.findByText('Staff incentives')).closest('section'));

beforeEach(() => {
  jest.clearAllMocks();
  window.confirm = jest.fn(() => true);
  window.prompt = jest.fn(() => 'UTR123');
});

test('lists each hospital with its payee, UPI, count and amount', async () => {
  setup();
  const s = await section();
  expect(await s.findByText('Apollo')).toBeInTheDocument();
  expect(s.getByText('Ravi')).toBeInTheDocument();
  expect(s.getByText('ravi@okhdfc')).toBeInTheDocument();
  expect(s.getByText('2')).toBeInTheDocument();
  expect(s.getByText('₹9.50')).toBeInTheDocument();
});

test('says so when nothing is owed', async () => {
  setup([]);
  const s = await section();
  expect(await s.findByText(/nothing owed/i)).toBeInTheDocument();
});

test('a UPI changed in the last 7 days carries a warning; an older one does not', async () => {
  setup([
    { ...ROW, upi_changed_at: ago(2) },
    { ...ROW, hospital_id: 4, hospital_name: 'Rainbow', upi_changed_at: ago(30) },
    { ...ROW, hospital_id: 5, hospital_name: 'Lotus', upi_changed_at: null },
  ]);
  const s = await section();
  await s.findByText('Apollo');
  expect(s.getAllByText(/⚠/)).toHaveLength(1);
  expect(within(s.getByText('Apollo').closest('tr')).getByText(/⚠/)).toBeInTheDocument();
  expect(within(s.getByText('Rainbow').closest('tr')).queryByText(/⚠/)).not.toBeInTheDocument();
});

test('Mark paid sends the UTR and the amount that was on screen, never an amount of its own', async () => {
  setup();
  const s = await section();
  await userEvent.click(await s.findByRole('button', { name: /mark paid/i }));
  await waitFor(() => expect(API.post).toHaveBeenCalledTimes(1));
  expect(API.post).toHaveBeenCalledWith('/payment/incentives/mark-paid/', {
    hospital_id: 3, staff_id: null, utr: 'UTR123', expected_amount: '9.50',
  });
  expect(window.confirm).toHaveBeenCalledWith(expect.stringContaining('₹9.50'));
});

test('a blank UTR sends nothing', async () => {
  setup();
  window.prompt = jest.fn(() => '   ');
  const s = await section();
  await userEvent.click(await s.findByRole('button', { name: /mark paid/i }));
  expect(API.post).not.toHaveBeenCalled();
});

test('declining the confirmation sends nothing', async () => {
  setup();
  window.confirm = jest.fn(() => false);
  const s = await section();
  await userEvent.click(await s.findByRole('button', { name: /mark paid/i }));
  expect(API.post).not.toHaveBeenCalled();
});

test('a 409 shows the server\'s message and reloads the list', async () => {
  setup();
  API.post.mockRejectedValue({ response: { status: 409, data: { message: 'The amount owed has changed. Reload and check it again.' } } });
  const s = await section();
  await userEvent.click(await s.findByRole('button', { name: /mark paid/i }));
  expect(await screen.findByText(/amount owed has changed/i)).toBeInTheDocument();
  await waitFor(() =>
    expect(API.get.mock.calls.filter(([u]) => u === '/payment/incentives/pending/').length).toBe(2));
});

test('shows the hospital\'s payout cycle and next date, and flags one that is due', async () => {
  setup([
    { ...ROW, frequency: 'WEEKLY', frequency_days: 7, next_payout_date: '2026-11-14', due: true },
    { ...ROW, hospital_id: 4, hospital_name: 'Rainbow', frequency: 'MONTHLY', frequency_days: 30,
      next_payout_date: '2026-12-01', due: false },
  ]);
  const s = await section();
  const apollo = within((await s.findByText('Apollo')).closest('tr'));
  expect(apollo.getByText(/weekly/i)).toBeInTheDocument();
  expect(apollo.getByText(/due/i)).toBeInTheDocument();
  const rainbow = within(s.getByText('Rainbow').closest('tr'));
  expect(rainbow.getByText(/monthly/i)).toBeInTheDocument();
  expect(rainbow.queryByText(/^due$/i)).not.toBeInTheDocument();
});
