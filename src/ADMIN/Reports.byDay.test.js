import { render, screen, fireEvent } from '@testing-library/react';
import API from '../services/api';
import Reports, { dayISO } from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const booking = (id, token, extra = {}) => ({
  id, token, status: 'CONFIRMED', patient_name: 'Ravi', doctor_name: 'Rao',
  hospital_name: 'Apollo', date: dayISO(0), slot: '09:00 AM', amount: 30,
  patient_mobile: '9000000001', user_mobile: '9000000001', ...extra,
});

beforeEach(() => {
  API.get.mockReset();
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking(1, 'TW-1')] } });
});

test('opens on every day, and Today / Tomorrow / Yesterday ask the server for that day', async () => {
  render(<Reports />);
  await screen.findByText('TW-1');
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/');

  for (const [label, offset] of [['Tomorrow', 1], ['Today', 0], ['Yesterday', -1]]) {
    fireEvent.click(screen.getByRole('button', { name: label }));
    await screen.findByText('TW-1');
    expect(API.get).toHaveBeenLastCalledWith('/payment/reports/', { params: { date: dayISO(offset) } });
    expect(screen.getByRole('button', { name: label })).toHaveClass('active');
  }

  fireEvent.click(screen.getByRole('button', { name: 'All days' }));
  await screen.findByText('TW-1');
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/');
});

test('any day can be picked from the date box', async () => {
  render(<Reports />);
  await screen.findByText('TW-1');
  fireEvent.change(screen.getByLabelText('Pick a day'), { target: { value: '2026-12-25' } });
  await screen.findByText('TW-1');
  expect(API.get).toHaveBeenLastCalledWith('/payment/reports/', { params: { date: '2026-12-25' } });
});

test('an empty day says so, without the latest-500 note', async () => {
  render(<Reports />);
  await screen.findByText('TW-1');
  API.get.mockResolvedValue({ data: { total: 900, bookings: [] } });
  fireEvent.click(screen.getByRole('button', { name: 'Tomorrow' }));
  expect(await screen.findByText('No bookings on this day')).toBeInTheDocument();
  expect(screen.queryByText(/showing the latest/)).toBeNull();
});

test("the patient's and the payer's numbers are tap-to-call links", async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [
    booking(2, 'TW-FOR', { patient_mobile: '9000000002', user_mobile: '9000000003' }),
  ] } });
  render(<Reports />);
  await screen.findByText('TW-FOR');
  expect(screen.getByRole('link', { name: '9000000002' })).toHaveAttribute('href', 'tel:9000000002');
  expect(screen.getByRole('link', { name: '9000000003' })).toHaveAttribute('href', 'tel:9000000003');
});
