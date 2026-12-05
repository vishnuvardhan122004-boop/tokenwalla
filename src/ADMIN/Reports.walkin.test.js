import { render, screen, fireEvent, within } from '@testing-library/react';
import API from '../services/api';
import Reports, { dayISO } from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const walkins = {
  total: 3, completed: 1, waiting: 2,
  by_hospital: [{ hospital: 'Apollo Hyd', count: 2 }, { hospital: 'Rainbow Blr', count: 1 }],
  bookings: [
    { id: 1, token: 'TW-D1', status: 'CONFIRMED', patient_name: 'Ravi', patient_age: 42, day_number: 7,
      hospital_name: 'Apollo Hyd', date: dayISO(0), booked_via: 'desk', amount: 0 },
    { id: 2, token: 'TW-S1', status: 'CONFIRMED', patient_name: 'Sita', hospital_name: 'Rainbow Blr',
      date: dayISO(0), booked_via: 'self', amount: 0 },
  ],
};

beforeEach(() => {
  API.get.mockReset();
  API.get.mockImplementation((url, opts) => Promise.resolve({
    data: opts?.params?.kind === 'walkin' ? walkins : { total: 0, bookings: [], collected: '0.00' },
  }));
});

test('Walk-ins asks the server for walk-ins and shows the count, each hospital and who', async () => {
  render(<Reports />);
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/');

  fireEvent.click(screen.getByRole('button', { name: 'Walk-ins' }));
  await screen.findByText('TW-D1');
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/', { params: { kind: 'walkin' } });

  expect(screen.getByText('Walk-ins by hospital')).toBeInTheDocument();
  expect(screen.getByText('Walk-ins', { selector: '.rp-stat-label' }).previousSibling).toHaveTextContent('3');
  expect(screen.queryByText('Paid online, after refunds')).not.toBeInTheDocument();
  const apollo = screen.getByTitle('Apollo Hyd').closest('.rp-loc-row');
  expect(within(apollo).getByText('2')).toBeInTheDocument();

  const ravi = screen.getByText('TW-D1').closest('tr');
  expect(ravi).toHaveTextContent('42 yrs');
  expect(ravi).toHaveTextContent('No. 7');
  expect(ravi).toHaveTextContent('Walk-in');
  expect(screen.getByText('TW-S1').closest('tr')).toHaveTextContent('Self check-in');
});

test('the day buttons narrow the walk-ins, and Online bookings goes back', async () => {
  render(<Reports />);
  fireEvent.click(screen.getByRole('button', { name: 'Walk-ins' }));
  await screen.findByText('TW-D1');
  fireEvent.click(screen.getByRole('button', { name: 'Today' }));
  await screen.findByText('TW-D1');
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/', { params: { date: dayISO(0), kind: 'walkin' } });

  fireEvent.click(screen.getByRole('button', { name: 'Online bookings' }));
  await screen.findByText('Paid online, after refunds');
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/', { params: { date: dayISO(0) } });
  expect(screen.queryByText('TW-D1')).not.toBeInTheDocument();
});
