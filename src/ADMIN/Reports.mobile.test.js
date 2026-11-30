import { render, screen, within, fireEvent } from '@testing-library/react';
import API from '../services/api';
import Reports from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const booking = (id, token, extra = {}) => ({
  id, token, status: 'CONFIRMED', patient_name: 'Ravi', doctor_name: 'Rao',
  hospital_name: 'Apollo', date: '2026-11-19', slot: '09:00 AM', amount: 30,
  patient_mobile: '9000000001', user_mobile: '9000000001', ...extra,
});

const show = (data) => {
  API.get.mockResolvedValue({ data });
  render(<Reports />);
};
const row = async token => (await screen.findByText(token)).closest('tr');

test("shows the patient's mobile, and the payer's only when someone else paid", async () => {
  show({ total: 2, bookings: [
    booking(1, 'TW-SELF'),
    booking(2, 'TW-FOR', { patient_name: 'Amma', patient_mobile: '9000000002' }),
  ] });
  const self = await row('TW-SELF');
  expect(screen.getByRole('columnheader', { name: 'Mobile' })).toBeInTheDocument();
  expect(within(self).getByText('9000000001')).toBeInTheDocument();
  expect(within(self).queryByText(/Paid by/)).toBeNull();
  const forOther = await row('TW-FOR');
  expect(within(forOther).getByText('9000000002')).toBeInTheDocument();
  expect(within(forOther).getByText(/Paid by/)).toHaveTextContent('Paid by 9000000001');
});

test('search finds a booking by either mobile number', async () => {
  show({ total: 2, bookings: [
    booking(1, 'TW-A', { patient_mobile: '9111111111', user_mobile: '9111111111' }),
    booking(2, 'TW-B', { patient_mobile: '9222222222', user_mobile: '9333333333' }),
  ] });
  await screen.findByText('TW-A');
  const search = screen.getByPlaceholderText(/mobile/);
  fireEvent.change(search, { target: { value: '93333' } });
  expect(screen.queryByText('TW-A')).toBeNull();
  expect(screen.getByText('TW-B')).toBeInTheDocument();
  fireEvent.change(search, { target: { value: '91111' } });
  expect(screen.getByText('TW-A')).toBeInTheDocument();
  expect(screen.queryByText('TW-B')).toBeNull();
});

test('On Hold has its own filter', async () => {
  show({ total: 2, bookings: [booking(1, 'TW-WAIT'), booking(2, 'TW-HOLD', { status: 'ON_HOLD' })] });
  await screen.findByText('TW-WAIT');
  fireEvent.click(screen.getByRole('button', { name: 'On Hold' }));
  expect(screen.queryByText('TW-WAIT')).toBeNull();
  expect(screen.getByText('TW-HOLD')).toBeInTheDocument();
});

test('says when only the latest bookings are listed', async () => {
  show({ total: 812, bookings: [booking(1, 'TW-1'), booking(2, 'TW-2')] });
  expect(await screen.findByText(/showing the latest 2 of 812/)).toBeInTheDocument();
});

test('no cut-off note when every booking is listed', async () => {
  show({ total: 2, bookings: [booking(1, 'TW-1'), booking(2, 'TW-2')] });
  await screen.findByText('TW-1');
  expect(screen.queryByText(/showing the latest/)).toBeNull();
});

test("the money card is the server's paid-after-refunds total, not the rows added up", async () => {
  show({ total: 1, collected: '1234.5', bookings: [booking(1, 'TW-1', { amount: 99999 })] });
  expect(await screen.findByText('₹1,234.50')).toBeInTheDocument();
  expect(screen.getByText('Paid online, after refunds')).toBeInTheDocument();
  expect(screen.queryByText(/99,999/)).toBeNull();
});

test('an older server without the total shows a dash, not a made-up sum', async () => {
  show({ total: 1, bookings: [booking(1, 'TW-1', { amount: 500 })] });
  await screen.findByText('TW-1');
  const card = screen.getByText('Paid online, after refunds').parentElement;
  expect(within(card).getByText('—')).toBeInTheDocument();
});
