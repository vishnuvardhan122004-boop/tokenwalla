import { render, screen, within } from '@testing-library/react';
import API from '../services/api';
import Reports from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const booking = (id, token, booked_via) => ({
  id, token, booked_via, status: 'CONFIRMED', patient_name: 'Ravi', doctor_name: 'Rao',
  hospital_name: 'Apollo', date: '2026-11-19', slot: '09:00 AM', amount: 30,
  patient_mobile: '9000000001',
});

test('each token says whether it was booked from the app, the website or the front desk', async () => {
  API.get.mockResolvedValue({ data: { total: 4, bookings: [
    booking(1, 'TW-APP', 'app'), booking(2, 'TW-WEB', 'web'),
    booking(3, 'TW-DESK', 'desk'), booking(4, 'TW-OLD', ''),
  ] } });
  render(<Reports />);
  const row = async token => (await screen.findByText(token)).closest('tr');
  expect(within(await row('TW-APP')).getByText('App')).toBeInTheDocument();
  expect(within(await row('TW-WEB')).getByText('Website')).toBeInTheDocument();
  expect(within(await row('TW-DESK')).getByText('Front desk')).toBeInTheDocument();
  expect(within(await row('TW-OLD')).getByText('—')).toBeInTheDocument();
  expect(screen.getByRole('columnheader', { name: 'From' })).toBeInTheDocument();
});
