import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import API from '../services/api';
import StaffRescheduleModal from './StaffRescheduleModal';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), patch: jest.fn() } }));

const booking = { id: 7, doctor: 3, doctor_name: 'Dr Rao', patient_name: 'Ravi', token: 'T1', date: '2030-01-01', slot: '09:00 AM' };

test('sends the chosen date and slot to the staff endpoint, then reports done', async () => {
  API.get.mockResolvedValue({ data: { slots: ['09:00 AM', '10:00 AM'] } });
  API.patch.mockResolvedValue({});
  const onDone = jest.fn();
  render(<StaffRescheduleModal booking={booking} onClose={() => {}} onDone={onDone} />);
  await screen.findByText('10:00 AM');
  fireEvent.change(screen.getByLabelText('New date'), { target: { value: '2030-02-02' } });
  fireEvent.change(screen.getByLabelText('New time slot'), { target: { value: '10:00 AM' } });
  fireEvent.click(screen.getByText('Reschedule'));
  await waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(API.patch).toHaveBeenCalledWith('/bookings/staff-reschedule/7/', { date: '2030-02-02', slot: '10:00 AM' });
});

test('shows the server refusal and stays open', async () => {
  API.get.mockResolvedValue({ data: { slots: ['10:00 AM'] } });
  API.patch.mockRejectedValue({ response: { data: { message: 'Slot is full.' } } });
  const onDone = jest.fn();
  render(<StaffRescheduleModal booking={booking} onClose={() => {}} onDone={onDone} />);
  await screen.findByText('10:00 AM');
  fireEvent.change(screen.getByLabelText('New date'), { target: { value: '2030-02-02' } });
  fireEvent.change(screen.getByLabelText('New time slot'), { target: { value: '10:00 AM' } });
  fireEvent.click(screen.getByText('Reschedule'));
  await screen.findByText('Slot is full.');
  expect(onDone).not.toHaveBeenCalled();
});

test('a scan booking loads the scan slots, and shows the open days', async () => {
  API.get.mockResolvedValue({ data: { slots: ['08:00 AM'], days: ['Mon', 'Tue'] } });
  render(<StaffRescheduleModal booking={{ ...booking, doctor: null, scan: 9 }} onClose={() => {}} onDone={() => {}} />);
  await screen.findByText('08:00 AM');
  expect(API.get).toHaveBeenCalledWith('/scans/9/');
  expect(screen.getByText('Open: Mon, Tue')).toBeInTheDocument();
});

test('a refusal goes away once a different date or slot is picked', async () => {
  API.get.mockResolvedValue({ data: { slots: ['09:00 AM', '10:00 AM'] } });
  API.patch.mockRejectedValue({ response: { data: { message: 'Closed on that day.' } } });
  render(<StaffRescheduleModal booking={booking} onClose={() => {}} onDone={() => {}} />);
  await screen.findByText('10:00 AM');
  fireEvent.change(screen.getByLabelText('New date'), { target: { value: '2030-02-02' } });
  fireEvent.change(screen.getByLabelText('New time slot'), { target: { value: '10:00 AM' } });
  fireEvent.click(screen.getByText('Reschedule'));
  await screen.findByText('Closed on that day.');
  fireEvent.change(screen.getByLabelText('New date'), { target: { value: '2030-02-03' } });
  expect(screen.queryByText('Closed on that day.')).toBeNull();
});
