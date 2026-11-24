/**
 * ROADMAP 71: before paying a person's staff incentive, admin sees every
 * booking behind the amount, a check that the unpaid ones add up to the Amount
 * Due, a CSV, and can move an unpaid booking to whoever really handled it.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import IncentiveDetail, { buildIncentiveCsv } from './IncentiveDetail';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const DETAIL = {
  hospital_id: 3, hospital_name: 'Apollo', staff_id: 8, payee_name: 'Sita',
  payee_upi: 'sita@okicici', payee_phone: '9111111111', removed: false, unpaid_amount: '7.00',
  people: [{ staff_id: null, name: 'Ravi' }, { staff_id: 8, name: 'Sita' }],
  rows: [
    { booking_id: 11, token: 'TW-11', date: '2026-11-09', slot: '09:00 AM', provider: 'Dr Rao',
      patient_first_name: 'Anil', amount: '7.00', state: 'UNPAID', paid_at: null, utr: '' },
    { booking_id: 10, token: 'TW-10', date: '2026-11-01', slot: '10:00 AM', provider: 'Dr Rao',
      patient_first_name: '=cmd', amount: '7.00', state: 'PAID', paid_at: '2026-11-05T10:00:00Z', utr: 'UTR1' },
  ],
};

beforeEach(() => { jest.clearAllMocks(); API.get.mockResolvedValue({ data: DETAIL }); });

test('lists each booking with its status and confirms the sum matches the amount due', async () => {
  render(<IncentiveDetail hospitalId={3} staffId={8} amountDue="7.00" />);
  expect(await screen.findByText('TW-11')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/payment/incentives/detail/', { params: { hospital_id: 3, staff_id: 8 } });
  expect(screen.getByText('UTR UTR1')).toBeInTheDocument();
  expect(screen.getByTestId('incentive-check')).toHaveTextContent('✓ Unpaid bookings add up to ₹7.00');
});

test('a mismatch with the amount due is flagged', async () => {
  render(<IncentiveDetail hospitalId={3} staffId={8} amountDue="14.00" />);
  expect(await screen.findByTestId('incentive-check')).toHaveTextContent('✗');
});

test('the main payee is asked for as staff_id "main"', async () => {
  render(<IncentiveDetail hospitalId={3} staffId={null} amountDue="7.00" />);
  await screen.findByText('TW-11');
  expect(API.get).toHaveBeenCalledWith('/payment/incentives/detail/', { params: { hospital_id: 3, staff_id: 'main' } });
});

test('an unpaid booking can be moved to another person; a paid one cannot', async () => {
  jest.spyOn(window, 'confirm').mockReturnValue(true);
  API.post.mockResolvedValue({ data: { success: true } });
  const onChanged = jest.fn();
  render(<IncentiveDetail hospitalId={3} staffId={8} amountDue="7.00" onChanged={onChanged} />);
  await screen.findByText('TW-11');
  expect(screen.queryByLabelText('Move booking TW-10')).toBeNull();
  await userEvent.selectOptions(screen.getByLabelText('Move booking TW-11'), 'main');
  expect(API.post).toHaveBeenCalledWith('/payment/incentives/reassign/', { booking_id: 11, staff_id: null });
  await waitFor(() => expect(onChanged).toHaveBeenCalled());
  window.confirm.mockRestore();
});

test('the CSV has one line per booking and defuses formula cells', () => {
  const csv = buildIncentiveCsv(DETAIL).split('\r\n');
  expect(csv).toHaveLength(3);
  expect(csv[1]).toContain('"TW-11"');
  expect(csv[2]).toContain(`"'=cmd"`);
});

test('a reward completed since the nightly run is listed and can be moved now', async () => {
  API.get.mockResolvedValue({ data: { ...DETAIL, rows: [
    { booking_id: 12, token: 'TW-12', date: '2026-11-24', slot: '11:00 AM', provider: 'Dr Rao',
      patient_first_name: 'Ravi', amount: '7.00', state: 'WAITING', paid_at: null, utr: '' },
    ...DETAIL.rows] } });
  render(<IncentiveDetail hospitalId={3} staffId={8} amountDue="7.00" />);
  expect(await screen.findByText('Completed, added tonight')).toBeInTheDocument();
  expect(screen.getByLabelText('Move booking TW-12')).toBeInTheDocument();
  expect(screen.getByTestId('incentive-check')).toHaveTextContent('✓ Unpaid bookings add up to ₹7.00');
});
