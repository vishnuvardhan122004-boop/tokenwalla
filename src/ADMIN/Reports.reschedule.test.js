import { render, screen, within } from '@testing-library/react';
import API from '../services/api';
import Reports from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const booking = (id, token, extra = {}) => ({
  id, token, status: 'CONFIRMED', patient_name: 'Ravi', doctor: 3, doctor_name: 'Rao',
  hospital_name: 'Apollo', date: '2999-01-01', slot: '09:00 AM', amount: 30, ...extra,
});
const row = async token => (await screen.findByText(token)).closest('tr');

test('Reschedule only on a waiting booking from today on, a scan included', async () => {
  API.get.mockResolvedValue({ data: { bookings: [
    booking(1, 'TW-FUTURE'),
    booking(2, 'TW-OLD', { date: '2000-01-01' }),
    booking(3, 'TW-DONE', { status: 'COMPLETED' }),
    booking(4, 'TW-SCAN', { doctor: null, scan: 9 }),
  ] } });
  render(<Reports />);
  expect(within(await row('TW-FUTURE')).getByText('Reschedule')).toBeInTheDocument();
  expect(within(await row('TW-SCAN')).getByText('Reschedule')).toBeInTheDocument();
  expect(within(await row('TW-OLD')).queryByText('Reschedule')).toBeNull();
  expect(within(await row('TW-DONE')).queryByText('Reschedule')).toBeNull();
});

test('says who moved a booking', async () => {
  API.get.mockResolvedValue({ data: { bookings: [
    booking(1, 'TW-H', { moved_by: 'hospital' }),
    booking(2, 'TW-A', { moved_by: 'admin' }),
    booking(3, 'TW-N'),
  ] } });
  render(<Reports />);
  expect(within(await row('TW-H')).getByText('Moved by hospital')).toBeInTheDocument();
  expect(within(await row('TW-A')).getByText('Moved by admin')).toBeInTheDocument();
  expect(within(await row('TW-N')).queryByText(/Moved by/)).toBeNull();
});
