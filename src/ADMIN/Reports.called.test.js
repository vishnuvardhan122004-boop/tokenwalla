import { render, screen, fireEvent, within } from '@testing-library/react';
import API from '../services/api';
import Reports, { calledWhen } from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), patch: jest.fn() } }));

const booking = (extra = {}) => ({
  id: 7, token: 'TW-7', status: 'CONFIRMED', patient_name: 'Ravi', doctor_name: 'Rao',
  hospital_name: 'Apollo', date: '2026-11-19', slot: '09:00 AM', amount: 30,
  patient_mobile: '9000000001', user_mobile: '9000000001', call_note: '',
  called_at: null, called_by: '', ...extra,
});

const AT = '2026-12-05T09:40:00Z';

beforeEach(() => { API.get.mockReset(); API.patch.mockReset(); });

test('ticking Called saves at once and shows when and who', async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking()] } });
  API.patch.mockResolvedValue({ data: { called_at: AT, called_by: 'Vishnu' } });
  render(<Reports />);
  const box = await screen.findByRole('checkbox', { name: /^Called/ });
  expect(box).not.toBeChecked();
  fireEvent.click(box);
  expect(API.patch).toHaveBeenCalledWith('/payment/reports/7/called/', { called: true });
  expect(await screen.findByText('by Vishnu')).toBeInTheDocument();
  expect(screen.getByRole('checkbox', { name: `Called · ${calledWhen(AT)}` })).toBeChecked();
});

test('unticking sends called: false and clears the time', async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking({ called_at: AT, called_by: 'Vishnu' })] } });
  API.patch.mockResolvedValue({ data: { called_at: null, called_by: '' } });
  render(<Reports />);
  fireEvent.click(await screen.findByRole('checkbox', { name: /^Called/ }));
  expect(API.patch).toHaveBeenCalledWith('/payment/reports/7/called/', { called: false });
  await screen.findByRole('checkbox', { name: 'Called' });
  expect(screen.getByRole('checkbox', { name: 'Called' })).not.toBeChecked();
  expect(screen.queryByText('by Vishnu')).toBeNull();
});

test("a failed save unticks it back and shows the server's words", async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking()] } });
  API.patch.mockRejectedValue({ response: { data: { error: 'Booking not found.' } } });
  render(<Reports />);
  fireEvent.click(await screen.findByRole('checkbox', { name: /^Called/ }));
  expect(await screen.findByText('Booking not found.')).toBeInTheDocument();
  expect(screen.getByRole('checkbox', { name: 'Called' })).not.toBeChecked();
});

test('the Called / Not called filter shows only those rows, and search still works', async () => {
  API.get.mockResolvedValue({ data: { total: 2, bookings: [
    booking({ id: 1, token: 'TW-A', called_at: AT, called_by: 'Vishnu' }),
    booking({ id: 2, token: 'TW-B', patient_name: 'Sita' }),
  ] } });
  render(<Reports />);
  await screen.findByText('TW-A');
  const group = screen.getByRole('group', { name: 'Called' });

  fireEvent.click(within(group).getByRole('button', { name: 'Called' }));
  expect(screen.getByText('TW-A')).toBeInTheDocument();
  expect(screen.queryByText('TW-B')).toBeNull();

  fireEvent.click(within(group).getByRole('button', { name: 'Not called' }));
  expect(screen.queryByText('TW-A')).toBeNull();
  expect(screen.getByText('TW-B')).toBeInTheDocument();
  fireEvent.change(screen.getByPlaceholderText(/note/), { target: { value: 'ravi' } });
  expect(screen.queryByText('TW-B')).toBeNull();

  fireEvent.change(screen.getByPlaceholderText(/note/), { target: { value: '' } });
  fireEvent.click(within(group).getByRole('button', { name: 'All' }));
  expect(screen.getByText('TW-A')).toBeInTheDocument();
  expect(screen.getByText('TW-B')).toBeInTheDocument();
});
