/**
 * ROADMAP 104: a hospital's ₹5 of each paid live-queue unlock is a payout row
 * like any other once it has an account; until then admin sees it on hold, and
 * when it will be dropped.
 */
import { render, screen } from '@testing-library/react';
import API from '../services/api';
import Payouts from './Payouts';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const setup = (data) => {
  API.get.mockImplementation((url) =>
    url === '/payment/incentives/pending/'
      ? Promise.resolve({ data: { incentives: [] } })
      : Promise.resolve({ data }));
  render(<Payouts />);
};

test('hospitals with ₹5 shares on hold are listed with the day the first is dropped', async () => {
  setup({ payouts: [], live_queue_held: [
    { hospital_id: 4, hospital_name: 'Sri Clinic', amount: '15.00', count: 3, drops_on: '2027-01-02' }] });
  const section = await screen.findByRole('region', { name: 'Live queue shares on hold' });
  expect(section).toHaveTextContent('Sri Clinic');
  expect(section).toHaveTextContent('₹15.00');
  expect(section).toHaveTextContent('3');
  expect(section).toHaveTextContent(new Date('2027-01-02T00:00:00').toLocaleDateString('en-IN'));
});

test('nothing on hold, no section; an older server that sends nothing is fine', async () => {
  setup({ payouts: [] });
  await screen.findByText(/Everyone is paid up/);
  expect(screen.queryByText(/shares on hold/)).not.toBeInTheDocument();
});
