import { render, screen, fireEvent } from '@testing-library/react';
import API from '../services/api';
import Reports from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), patch: jest.fn() } }));

const booking = (extra = {}) => ({
  id: 7, token: 'TW-7', status: 'COMPLETED', patient_name: 'Ravi', doctor_name: 'Rao',
  hospital_name: 'Apollo', date: '2026-11-19', slot: '09:00 AM', amount: 30,
  patient_mobile: '9000000001', user_mobile: '9000000001', call_note: '', ...extra,
});

beforeEach(() => { API.get.mockReset(); API.patch.mockReset(); });

test('Add note saves what was typed and shows it on the row', async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking()] } });
  API.patch.mockResolvedValue({ data: { call_note: 'No answer, try 6pm', call_note_at: '2026-11-30T12:00:00Z' } });
  render(<Reports />);
  fireEvent.click(await screen.findByRole('button', { name: 'Add note' }));
  fireEvent.change(screen.getByLabelText('Call note'), { target: { value: 'No answer, try 6pm' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save note' }));
  // Wait for the saved row: the textarea itself also holds the typed text until then.
  expect(await screen.findByRole('button', { name: 'Edit note' })).toBeInTheDocument();
  expect(screen.getByText('No answer, try 6pm')).toBeInTheDocument();
  expect(API.patch).toHaveBeenCalledWith('/payment/reports/7/note/', { note: 'No answer, try 6pm' });
  expect(screen.queryByLabelText('Call note')).toBeNull();
});

test('Edit note starts from the saved note; Cancel sends nothing', async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking({ call_note: 'Slot too far' })] } });
  render(<Reports />);
  fireEvent.click(await screen.findByRole('button', { name: 'Edit note' }));
  expect(screen.getByLabelText('Call note')).toHaveValue('Slot too far');
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
  expect(API.patch).not.toHaveBeenCalled();
  expect(screen.getByText('Slot too far')).toBeInTheDocument();
});

test("a failed save keeps the text and says so in the server's words", async () => {
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking()] } });
  API.patch.mockRejectedValue({ response: { data: { error: 'Keep the note under 1000 characters.' } } });
  render(<Reports />);
  fireEvent.click(await screen.findByRole('button', { name: 'Add note' }));
  fireEvent.change(screen.getByLabelText('Call note'), { target: { value: 'hello' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save note' }));
  expect(await screen.findByText('Keep the note under 1000 characters.')).toBeInTheDocument();
  expect(screen.getByLabelText('Call note')).toHaveValue('hello');
});

test('search finds a booking by its note', async () => {
  API.get.mockResolvedValue({ data: { total: 2, bookings: [
    booking({ id: 1, token: 'TW-A', call_note: 'wants evening slot' }),
    booking({ id: 2, token: 'TW-B' }),
  ] } });
  render(<Reports />);
  await screen.findByText('TW-A');
  fireEvent.change(screen.getByPlaceholderText(/note/), { target: { value: 'evening' } });
  expect(screen.getByText('TW-A')).toBeInTheDocument();
  expect(screen.queryByText('TW-B')).toBeNull();
});
