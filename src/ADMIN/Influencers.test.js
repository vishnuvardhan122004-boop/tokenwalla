/**
 * Admin Influencers page (ROADMAP 81): approve or reject, see each person's
 * Instagram and numbers, and record a manual payout. Money is wired by hand
 * from what this screen shows, so the request carries the amount on screen.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import Influencers from './Influencers';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const INF = {
  id: 3, name: 'Insta', mobile: '9333300001', instagram_id: 'insta_star',
  instagram_url: 'https://www.instagram.com/insta_star/', upi_id: 'star@okaxis', bank_details: '',
  code: 'STAR5', status: 'pending', created: '2026-11-20T01:00:00Z',
  stats: { bookings: 3, completed: 2, waiting: 1, coming: '5.00', earned: '10.00', paid: '0.00', owed: '10.00' },
};
const ROW = { influencer_id: 3, code: 'STAR5', name: 'Insta', mobile: '9333300001', instagram_id: 'insta_star',
  upi_id: 'star@okaxis', bank_details: '', visits: 20, owed: '100.00', payable: true };

const setup = ({ payouts = [ROW], post } = {}) => {
  API.get.mockImplementation((url) => Promise.resolve({
    data: url === '/influencers/payouts/'
      ? { min_payout: '100.00', results: payouts }
      : { counts: { pending: 1, active: 0, rejected: 0 }, results: [INF] },
  }));
  API.post.mockImplementation(post || (() => Promise.resolve({ data: {} })));
  render(<Influencers />);
};

beforeEach(() => {
  jest.clearAllMocks();
  window.confirm = jest.fn(() => true);
  window.prompt = jest.fn(() => 'UTR999');
});

test('a pending influencer shows Instagram, code and where to pay, and can be approved', async () => {
  setup();
  expect(await screen.findByRole('link', { name: '@insta_star' })).toHaveAttribute('href', 'https://www.instagram.com/insta_star/');
  expect(screen.getByText('STAR5')).toBeInTheDocument();
  expect(screen.getByText(/UPI star@okaxis/)).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Approve' }));
  expect(API.post).toHaveBeenCalledWith('/influencers/3/review/', { action: 'approve' });
});

test('rejecting asks first', async () => {
  window.confirm = jest.fn(() => false);
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Reject' }));
  expect(API.post).not.toHaveBeenCalled();
});

test('Mark paid sends the amount on screen and the UTR', async () => {
  setup();
  await userEvent.click(await screen.findByRole('tab', { name: 'Payouts' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Mark paid' }));
  expect(API.post).toHaveBeenCalledWith('/influencers/payouts/mark-paid/',
    { influencer_id: 3, amount: '100.00', utr: 'UTR999' });
  expect(await screen.findByText('Marked ₹100.00 paid to Insta.')).toBeInTheDocument();
});

test('no UTR, no request', async () => {
  window.prompt = jest.fn(() => '  ');
  setup();
  await userEvent.click(await screen.findByRole('tab', { name: 'Payouts' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Mark paid' }));
  expect(API.post).not.toHaveBeenCalled();
});

test('someone under the minimum has no Mark paid button', async () => {
  setup({ payouts: [{ ...ROW, owed: '45.00', payable: false }] });
  await userEvent.click(await screen.findByRole('tab', { name: 'Payouts' }));
  expect(await screen.findByText('Below ₹100.00')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Mark paid' })).not.toBeInTheDocument();
});

test('a changed amount shows the server\'s words', async () => {
  setup({ post: () => Promise.reject({ response: { data: { message: 'The amount owed is now ₹105.00. Reload and check it.' } } }) });
  await userEvent.click(await screen.findByRole('tab', { name: 'Payouts' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Mark paid' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('The amount owed is now ₹105.00.');
});

test('a changed code shows what it was changed from', async () => {
  API.get.mockImplementation((url) => Promise.resolve({
    data: url === '/influencers/payouts/'
      ? { min_payout: '100.00', results: [] }
      : { counts: { pending: 0, active: 1, rejected: 0 },
          results: [{ ...INF, status: 'active', code: 'SITA2026', old_codes: ['STAR5', 'STAR6'] }] },
  }));
  render(<Influencers />);
  expect(await screen.findByText('Changed from STAR5, STAR6 (still works)')).toBeInTheDocument();
  expect(screen.getByText('SITA2026')).toBeInTheDocument();
});

test('each card shows the money still to come, not only counts', async () => {
  setup();
  expect(await screen.findByText(/Coming/)).toHaveTextContent('Coming ₹5.00');
  expect(screen.getByText(/Earned/)).toHaveTextContent('Earned ₹10.00');
});
