/**
 * The "⚠ changed" badge on a provider payout row (ROADMAP 65b). Money is wired
 * by hand from this screen, so a payout account changed in the last 7 days is
 * flagged before anyone pays it — the same warning the staff-incentive UPI
 * already carries.
 */
import { render, screen, within } from '@testing-library/react';
import API from '../services/api';
import Payouts from './Payouts';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const ago = (days) => new Date(Date.now() - days * 86400000).toISOString();
const row = (over) => ({
  payee_key: 'doctor:1', doctor_id: 1, center_id: null, doctor_name: 'Dr Rao',
  hospital_name: 'Apollo', pay_to: 'doctor', recipient_name: 'Dr Rao', mode: 'UPI',
  upi_vpa: 'rao@okhdfc', bank_name: '', account_number: '', ifsc: '',
  pending_amount: '500.00', payout_changed_at: null, ...over,
});

const setup = (payouts) => {
  API.get.mockImplementation((url) =>
    url === '/payment/incentives/pending/'
      ? Promise.resolve({ data: { incentives: [] } })
      : Promise.resolve({ data: { payouts } }));
  render(<Payouts />);
};

beforeEach(() => jest.clearAllMocks());

test('a payout account changed 2 days ago is flagged; one changed 10 days ago is not', async () => {
  setup([
    row({ payout_changed_at: ago(2) }),
    row({ payee_key: 'doctor:2', doctor_id: 2, doctor_name: 'Dr Iyer',
          recipient_name: 'Dr Iyer', payout_changed_at: ago(10) }),
    row({ payee_key: 'doctor:3', doctor_id: 3, doctor_name: 'Dr Sen',
          recipient_name: 'Dr Sen', payout_changed_at: null }),
  ]);
  const rao = (await screen.findAllByText('Dr Rao'))[0].closest('tr');
  expect(within(rao).getByText(/⚠ changed/)).toBeInTheDocument();
  expect(within(rao).getByTitle(/payout details were changed in the last 7 days/i))
    .toBeInTheDocument();
  expect(within(screen.getAllByText('Dr Iyer')[0].closest('tr')).queryByText(/⚠/))
    .not.toBeInTheDocument();
  expect(within(screen.getAllByText('Dr Sen')[0].closest('tr')).queryByText(/⚠/))
    .not.toBeInTheDocument();
});
