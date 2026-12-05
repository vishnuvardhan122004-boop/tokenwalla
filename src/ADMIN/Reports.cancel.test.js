/**
 * An admin cancels a patient's booking from Reports after phoning them. It is
 * the patient's own cancel (PATCH /bookings/cancel/<id>/), so the words come
 * from the server's answer, the same as the toast on My Bookings.
 */
import { render, screen, fireEvent, within, act, waitFor } from '@testing-library/react';
import API from '../services/api';
import Reports from './Reports';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), patch: jest.fn() } }));

const booking = (extra = {}) => ({
  id: 7, token: 'TW-7', status: 'CONFIRMED', patient_name: 'Ravi', doctor: 3, doctor_name: 'Rao',
  hospital_name: 'Apollo', date: '2999-01-01', slot: '09:00 AM', amount: 30, ...extra,
});
const ASK = 'Cancel this booking for Ravi?\nThe refund follows the normal cancellation rules, '
  + 'and the patient gets the usual cancellation message.';
const REFUNDED = { message: 'Booking cancelled successfully.', pass: null,
  refund: { refunded: true, percentage: '0.70', amount: '154.37' } };
const REFUNDED_WORDS = 'Appointment cancelled. ₹154.37 will be refunded in 5–7 days.';

const row = async token => (await screen.findByText(token)).closest('tr');
const cancelButton = async token =>
  within(await row(token)).getByRole('button', { name: /Cancel(ling…| booking)/ });

beforeEach(() => {
  API.get.mockReset();
  API.patch.mockReset();
  API.get.mockResolvedValue({ data: { total: 1, bookings: [booking()] } });
  window.confirm = jest.fn(() => true);
});
afterEach(() => jest.useRealTimers());

test('Cancel booking is on a waiting booking whatever its date, and on nothing else', async () => {
  const others = ['COMPLETED', 'CANCELLED', 'NO_SHOW', 'ON_HOLD', 'IN_PROGRESS'];
  API.get.mockResolvedValue({ data: { bookings: [
    booking({ id: 1, token: 'TW-WAIT' }),
    booking({ id: 2, token: 'TW-OLD', date: '2000-01-01' }),     // too late to Reschedule, not to cancel
    ...others.map((status, i) => booking({ id: 10 + i, token: `TW-${status}`, status })),
  ] } });
  render(<Reports />);
  expect(within(await row('TW-WAIT')).getByRole('button', { name: 'Cancel booking' })).toBeInTheDocument();
  expect(within(await row('TW-OLD')).getByRole('button', { name: 'Cancel booking' })).toBeInTheDocument();
  expect(within(await row('TW-OLD')).queryByText('Reschedule')).toBeNull();
  for (const status of others) {
    expect(within(await row(`TW-${status}`)).queryByRole('button', { name: 'Cancel booking' })).toBeNull();
  }
});

test('Cancel on the confirm sends nothing', async () => {
  window.confirm = jest.fn(() => false);
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(window.confirm).toHaveBeenCalledWith(ASK);
  expect(API.patch).not.toHaveBeenCalled();
  expect(within(await row('TW-7')).getByText('Confirmed')).toBeInTheDocument();
});

test('OK cancels it, marks the row Cancelled and says what the server refunded', async () => {
  API.patch.mockResolvedValue({ data: REFUNDED });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(await screen.findByText(REFUNDED_WORDS)).toBeInTheDocument();
  expect(API.patch).toHaveBeenCalledTimes(1);
  expect(API.patch).toHaveBeenCalledWith('/bookings/cancel/7/');
  const r = await row('TW-7');
  expect(within(r).getByText('Cancelled')).toBeInTheDocument();
  expect(within(r).queryByRole('button', { name: /Cancel/ })).toBeNull();
  expect(API.get).toHaveBeenCalledTimes(1);          // the list is not reloaded
});

test('names the patient by mobile when the row has no name', async () => {
  API.get.mockResolvedValue({ data: { bookings: [booking({ patient_name: '', patient_mobile: '9000000001' })] } });
  API.patch.mockResolvedValue({ data: REFUNDED });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(window.confirm.mock.calls[0][0]).toMatch(/^Cancel this booking for 9000000001\?\n/);
  await screen.findByText(REFUNDED_WORDS);
});

test.each([
  ['nothing refunded', { refund: { refunded: false }, pass: null },
    'Appointment cancelled. No refund was due on this booking.'],
  ['a pass credit going back', { refund: { refunded: false }, pass: 'credit_restored' },
    "Appointment cancelled. The visit is back on the patient's Appointment Pass."],
  ['a pass ending with a part refund', { refund: { refunded: true, amount: '309.72' }, pass: 'voided' },
    "Appointment cancelled. The patient's Appointment Pass ended with it. ₹309.72 will be refunded in 5–7 days."],
])('says %s in the same words My Bookings uses, about the patient', async (_name, answer, words) => {
  API.patch.mockResolvedValue({ data: answer });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(await screen.findByText(words)).toBeInTheDocument();
});

test("a refusal shows the server's words and leaves the row as it was", async () => {
  API.patch.mockRejectedValue({ response: { status: 400, data: { message: 'Cannot cancel a booking with status "COMPLETED".' } } });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(await screen.findByText('Cannot cancel a booking with status "COMPLETED".')).toBeInTheDocument();
  expect(screen.getByRole('alert')).toBeInTheDocument();
  const r = await row('TW-7');
  expect(within(r).getByText('Confirmed')).toBeInTheDocument();
  expect(within(r).getByRole('button', { name: 'Cancel booking' })).toBeEnabled();
});

test('a refund Razorpay would not make says so, and nothing looks cancelled', async () => {
  const words = "We couldn't refund this right now, so the booking is still active. Please try later or contact TokenWalla support.";
  API.patch.mockRejectedValue({ response: { status: 502, data: { message: words } } });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(await screen.findByText(words)).toBeInTheDocument();
  expect(within(await row('TW-7')).getByText('Confirmed')).toBeInTheDocument();
});

test('with no answer from the server it still says something plain', async () => {
  API.patch.mockRejectedValue(new Error('Network Error'));
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-7'));
  expect(await screen.findByText("Couldn't cancel it. Try again.")).toBeInTheDocument();
});

test('while one cancel runs, every Cancel booking button waits', async () => {
  let answer;
  API.patch.mockReturnValue(new Promise(resolve => { answer = resolve; }));
  API.get.mockResolvedValue({ data: { bookings: [booking({ id: 1, token: 'TW-A' }), booking({ id: 2, token: 'TW-B' })] } });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-A'));
  expect(within(await row('TW-A')).getByRole('button', { name: 'Cancelling…' })).toBeDisabled();
  expect(within(await row('TW-B')).getByRole('button', { name: 'Cancel booking' })).toBeDisabled();

  await act(async () => answer({ data: REFUNDED }));
  expect(await screen.findByText(REFUNDED_WORDS)).toBeInTheDocument();
  await waitFor(() => expect(within(screen.getByText('TW-B').closest('tr')).getByRole('button', { name: 'Cancel booking' })).toBeEnabled());
});

test('the result still shows when a Confirmed filter takes the cancelled row off the list', async () => {
  API.patch.mockResolvedValue({ data: REFUNDED });
  render(<Reports />);
  await row('TW-7');
  fireEvent.click(screen.getByRole('button', { name: 'Confirmed' }));
  fireEvent.click(await cancelButton('TW-7'));
  expect(await screen.findByText(REFUNDED_WORDS)).toBeInTheDocument();
  expect(screen.queryByText('TW-7')).toBeNull();
});

test('the result goes away by itself, and an older timer never cuts a newer one short', async () => {
  jest.useFakeTimers();
  API.get.mockResolvedValue({ data: { bookings: [booking({ id: 1, token: 'TW-A' }), booking({ id: 2, token: 'TW-B' })] } });
  API.patch
    .mockResolvedValueOnce({ data: REFUNDED })
    .mockResolvedValueOnce({ data: { refund: { refunded: false }, pass: null } });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-A'));
  await screen.findByText(REFUNDED_WORDS);

  act(() => { jest.advanceTimersByTime(4000); });
  await waitFor(() => expect(within(screen.getByText('TW-B').closest('tr')).getByRole('button', { name: 'Cancel booking' })).toBeEnabled());
  fireEvent.click(within(screen.getByText('TW-B').closest('tr')).getByRole('button', { name: 'Cancel booking' }));
  const second = 'Appointment cancelled. No refund was due on this booking.';
  await screen.findByText(second);

  act(() => { jest.advanceTimersByTime(4000); });   // 8 s after the first toast: its own timer is long past
  expect(screen.getByText(second)).toBeInTheDocument();
  act(() => { jest.advanceTimersByTime(3000); });
  expect(screen.queryByText(second)).toBeNull();
});

test("the confirm warns about the patient's pass the way My Bookings does", async () => {
  window.confirm = jest.fn(() => false);
  API.get.mockResolvedValue({ data: { bookings: [
    booking({ id: 8, token: 'TW-8', pass_role: 'purchase' }),
    booking({ id: 9, token: 'TW-9', pass_role: 'redeemed' }),
  ] } });
  render(<Reports />);
  fireEvent.click(await cancelButton('TW-8'));
  expect(window.confirm.mock.calls[0][0]).toBe(`${ASK}\nThis booking bought the patient's Appointment Pass: `
    + 'cancelling it ends the pass, and only the unused part is refunded.');
  fireEvent.click(await cancelButton('TW-9'));
  expect(window.confirm.mock.calls[1][0]).toBe(`${ASK}\nThe visit goes back on the patient's Appointment Pass.`);
  expect(API.patch).not.toHaveBeenCalled();
});
