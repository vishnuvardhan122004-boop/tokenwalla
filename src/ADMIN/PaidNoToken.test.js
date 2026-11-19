import { fireEvent, render, screen } from '@testing-library/react';
import API from '../services/api';
import PaidNoToken from './PaidNoToken';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() } }));

const row = (over = {}) => ({
  payment_id: 'pay_lost', order_id: 'order_1', paid_at: '2026-11-17T10:30:00+05:30',
  amount: '255.37', refunded: '0.00', needs_action: true, what: 'Booking',
  state: 'Money taken. Refund it in Razorpay or book the token by hand.',
  patient_name: 'Ravi', patient_mobile: '9000000001', provider: 'Rao', hospital: 'Apollo',
  ...over,
});

test('lists who paid with no token, what for, and what to do', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, payments: [row()] } });
  render(<PaidNoToken />);
  expect(await screen.findByText('Ravi · 9000000001')).toBeInTheDocument();
  expect(screen.getByText('₹255.37')).toBeInTheDocument();
  expect(screen.getByText(/Booking with Rao, Apollo/)).toBeInTheDocument();
  expect(screen.getByText(/Refund it in Razorpay/)).toBeInTheDocument();
  expect(screen.getByText('Razorpay payment pay_lost')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/payment/paid-no-token/');
});

test('says nobody when every payment got its token', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 0, payments: [] } });
  render(<PaidNoToken />);
  expect(await screen.findByText('✓ Nobody')).toBeInTheDocument();
});

test('a Razorpay error is shown in plain words', async () => {
  API.get.mockRejectedValue({ response: { status: 502, data: { message: 'Could not reach Razorpay. Try again.' } } });
  render(<PaidNoToken />);
  expect(await screen.findByText('Could not reach Razorpay. Try again.')).toBeInTheDocument();
});

test('a row with a saved date and slot can be booked from here', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, payments: [
    row({ can_book: true, date: '2026-11-20', slot: '09:00 AM' })] } });
  API.post.mockResolvedValue({ data: { success: true, token: 'TW-42' } });
  window.confirm = jest.fn(() => true);
  render(<PaidNoToken />);
  expect(await screen.findByText('Picked 2026-11-20, 09:00 AM')).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Book token' }));
  expect(await screen.findByText('Token TW-42 booked. The patient gets it on WhatsApp.')).toBeInTheDocument();
  expect(API.post).toHaveBeenCalledWith('/payment/paid-no-token/book/', { order_id: 'order_1' });
  expect(window.confirm.mock.calls[0][0]).toMatch(/refunded instead/);
  expect(screen.queryByRole('button', { name: 'Book token' })).not.toBeInTheDocument();
});

test('the server saying the slot is gone is shown, and nothing is booked without a yes', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, payments: [
    row({ can_book: true, date: '2026-11-20', slot: '09:00 AM' })] } });
  API.post.mockRejectedValue({ response: { status: 409, data: { message: 'That slot is full. ₹225.37 refunded.' } } });
  window.confirm = jest.fn(() => false);
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Book token' }));
  expect(API.post).not.toHaveBeenCalled();
  window.confirm = jest.fn(() => true);
  fireEvent.click(screen.getByRole('button', { name: 'Book token' }));
  expect(await screen.findByText('That slot is full. ₹225.37 refunded.')).toBeInTheDocument();
});

test('an older order with no date saved gets no button', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, payments: [row({ can_book: false })] } });
  render(<PaidNoToken />);
  await screen.findByText('Ravi · 9000000001');
  expect(screen.queryByRole('button', { name: 'Book token' })).not.toBeInTheDocument();
});

test('the header counts what is open and what is done', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, open: 1, done: 4, payments: [row()] } });
  render(<PaidNoToken />);
  expect(await screen.findByText('1 open · 4 done')).toBeInTheDocument();
});

test('Mark done asks first, clears the row and moves the count', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, open: 1, done: 0, payments: [row()] } });
  API.post.mockResolvedValue({ data: { success: true } });
  window.confirm = jest.fn(() => false);
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Mark done' }));
  expect(API.post).not.toHaveBeenCalled();
  window.confirm = jest.fn(() => true);
  fireEvent.click(screen.getByRole('button', { name: 'Mark done' }));
  expect(await screen.findByText('Marked done.')).toBeInTheDocument();
  expect(API.post).toHaveBeenCalledWith('/payment/paid-no-token/done/', { order_id: 'order_1' });
  expect(window.confirm.mock.calls[0][0]).toMatch(/refunded it in Razorpay/);
  expect(screen.getByText('0 open · 1 done')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Mark done' })).not.toBeInTheDocument();
});

test('booking a token also counts as done', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, open: 1, done: 0, payments: [
    row({ can_book: true, date: '2026-11-20', slot: '09:00 AM' })] } });
  API.post.mockResolvedValue({ data: { success: true, token: 'TW-7' } });
  window.confirm = jest.fn(() => true);
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Book token' }));
  expect(await screen.findByText('0 open · 1 done')).toBeInTheDocument();
});

test('a paid reschedule that never finished can be moved from here', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, open: 1, done: 0, payments: [
    row({ what: 'Reschedule', amount: '12.00', can_book: true, date: '2026-11-21', slot: '10:00 AM' })] } });
  API.post.mockResolvedValue({ data: { success: true, booking: { token: 'TW-9' } } });
  window.confirm = jest.fn(() => true);
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Move token' }));
  expect(await screen.findByText('Token TW-9 moved to 2026-11-21, 10:00 AM.')).toBeInTheDocument();
  expect(window.confirm.mock.calls[0][0]).toMatch(/^Move the token for Ravi to 2026-11-21, 10:00 AM\?/);
  expect(screen.getByText('0 open · 1 done')).toBeInTheDocument();
});

test('a row with no saved date says why there is no Book button and what to do', async () => {
  API.get.mockResolvedValue({ data: { days: 30, count: 1, payments: [row({ can_book: false })] } });
  render(<PaidNoToken />);
  expect(await screen.findByText(/no Book token button/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Book token' })).not.toBeInTheDocument();
});
