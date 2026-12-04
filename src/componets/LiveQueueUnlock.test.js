/**
 * ROADMAP 104 slice 2: "See your place in the queue live — ₹11".
 * The SERVER decides who is offered it (`live_queue_price` on the booking row)
 * and what is charged; the page only shows the card, opens Checkout on the
 * server's order and asks the server to verify.
 */
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import verifyPayment from '../services/verifyPayment';
import { CHECKOUT_CONFIG } from '../services/razorpay';
import LiveQueueUnlock from './LiveQueueUnlock';
import MyBookings, { today } from './MyBookings';
import BookingToken from './BookingToken';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));
jest.mock('../services/verifyPayment', () => ({ __esModule: true, default: jest.fn() }));
jest.mock('../services/downloadTicket', () => ({ downloadBookingTicket: jest.fn(), shareBookingTicket: jest.fn() }));

const row = (over) => ({
  id: 7, token: 'TW-007', status: 'CONFIRMED', date: today, slot: '10:30 AM', amount: 0,
  doctor: 5, doctor_name: 'Rao', provider_kind: 'DOCTOR', hospital_name: 'City Hospital',
  queue_access: false, queue_position: null, free_reschedule: false, is_for_other: false,
  uses_pass: false, pass_role: null, paid_reschedules_left: 3, booked_by_shop_name: null,
  live_queue_price: '11.00', ...over,
});

let rzp;
beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ id: 1, name: 'Ravi', mobile: '9876500011' }));
  rzp = { on: jest.fn(), open: jest.fn() };
  window.Razorpay = jest.fn(() => rzp);
  API.post.mockResolvedValue({ data: { order_id: 'order_1', key: 'rzp_test_x', amount: '11.00', currency: 'INR' } });
  verifyPayment.mockResolvedValue({ data: { success: true } });
});
afterEach(() => { localStorage.clear(); delete window.Razorpay; });

const options = () => window.Razorpay.mock.calls[0][0];
const tapPay = async () => {
  fireEvent.click(screen.getByRole('button', { name: /Pay ₹11/ }));
  await waitFor(() => expect(window.Razorpay).toHaveBeenCalled());
};

describe('the card', () => {
  test('no price from the server, no card', () => {
    const { container } = render(<LiveQueueUnlock booking={row({ live_queue_price: null })} />);
    expect(container).toBeEmptyDOMElement();
  });

  test('says what it is and what it costs in plain words', () => {
    render(<LiveQueueUnlock booking={row()} />);
    expect(screen.getByText(/See your place in the queue live — ₹11/)).toBeInTheDocument();
    expect(screen.getByText(/get a WhatsApp message when you are next/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Pay ₹11 to see it live' })).toBeInTheDocument();
  });

  test('paying opens Checkout on the server\'s order and amount, with the UPI buttons', async () => {
    render(<LiveQueueUnlock booking={row()} />);
    await tapPay();
    expect(API.post).toHaveBeenCalledWith('/payment/live-queue/create-order/', { booking_id: 7 });
    expect(options()).toMatchObject({
      key: 'rzp_test_x', order_id: 'order_1', amount: 1100, currency: 'INR',
      prefill: { name: 'Ravi', contact: '9876500011' }, config: CHECKOUT_CONFIG,
    });
    expect(rzp.open).toHaveBeenCalled();
  });

  test('after Checkout the server is asked to verify the order, nothing else, and the page is told', async () => {
    const onUnlocked = jest.fn();
    render(<LiveQueueUnlock booking={row()} onUnlocked={onUnlocked} />);
    await tapPay();
    await act(async () => { await options().handler({ razorpay_payment_id: 'pay_1', razorpay_signature: 'ignored' }); });
    expect(verifyPayment).toHaveBeenCalledWith({ order_id: 'order_1' });
    expect(onUnlocked).toHaveBeenCalledTimes(1);
  });

  test('a refusal after paying shows the server\'s words and does not unlock', async () => {
    verifyPayment.mockRejectedValue({ response: { data: { message: 'This token is no longer waiting in the queue. Your payment of ₹11.00 has been refunded in full.' } } });
    const onUnlocked = jest.fn();
    render(<LiveQueueUnlock booking={row()} onUnlocked={onUnlocked} />);
    await tapPay();
    await act(async () => { await options().handler({}); });
    expect(screen.getByRole('alert')).toHaveTextContent('refunded in full');
    expect(onUnlocked).not.toHaveBeenCalled();
  });

  test('a refusal before paying (no order) never opens Checkout', async () => {
    API.post.mockRejectedValue({ response: { data: { message: 'The live queue is already on for this token.' } } });
    render(<LiveQueueUnlock booking={row()} />);
    fireEvent.click(screen.getByRole('button', { name: /Pay ₹11/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent('already on');
    expect(window.Razorpay).not.toHaveBeenCalled();
  });

  test('a failed payment says so and lets them try again', async () => {
    render(<LiveQueueUnlock booking={row()} />);
    await tapPay();
    const failed = rzp.on.mock.calls.find(([e]) => e === 'payment.failed')[1];
    act(() => failed({ error: { description: 'Payment was declined.' } }));
    expect(screen.getByRole('alert')).toHaveTextContent('declined');
    expect(screen.getByRole('button', { name: /Pay ₹11/ })).toBeEnabled();
  });

  test('a double tap opens one Checkout', async () => {
    render(<LiveQueueUnlock booking={row()} />);
    const btn = screen.getByRole('button', { name: /Pay ₹11/ });
    fireEvent.click(btn); fireEvent.click(btn);
    await waitFor(() => expect(window.Razorpay).toHaveBeenCalled());
    expect(API.post).toHaveBeenCalledTimes(1);
  });
});

describe('My Bookings', () => {
  const show = async (b) => {
    API.get.mockImplementation((url) => {
      if (url === '/bookings/my/') return Promise.resolve({ data: [b] });
      if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
      return Promise.reject(new Error('not found'));
    });
    render(<MemoryRouter><MyBookings /></MemoryRouter>);
    await screen.findByText('#007');
  };

  test('a locked token for today is offered the live view, in place of it', async () => {
    await show(row());
    expect(screen.getByText(/See your place in the queue live — ₹11/)).toBeInTheDocument();
    expect(screen.queryByText('Your position in queue')).not.toBeInTheDocument();
  });

  test('a token that already has the live view is not offered it', async () => {
    await show(row({ queue_access: true, queue_position: 2, live_queue_price: null }));
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
    expect(screen.getByText('Your position in queue')).toBeInTheDocument();
  });

  test('with the switch off the server sends no price and no card shows', async () => {
    await show(row({ live_queue_price: null }));
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
  });

  test('a token for another day is not offered it', async () => {
    await show(row({ date: '2999-01-01' }));
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
  });

  test('a finished token is not offered it', async () => {
    await show(row({ status: 'COMPLETED' }));
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
  });

  test('paying reloads the list, and the live view takes the card\'s place', async () => {
    let locked = true;
    API.get.mockImplementation((url) => {
      if (url === '/bookings/my/') {
        return Promise.resolve({ data: [locked ? row() : row({ queue_access: true, queue_position: 3, live_queue_price: null })] });
      }
      if (url.startsWith('/doctors/')) return Promise.resolve({ data: { running_delay_minutes: 0 } });
      return Promise.reject(new Error('not found'));
    });
    render(<MemoryRouter><MyBookings /></MemoryRouter>);
    await screen.findByText(/See your place in the queue live/);
    await tapPay();
    locked = false;
    await act(async () => { await options().handler({}); });
    expect(await screen.findByText('Your position in queue')).toBeInTheDocument();
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
  });
});

describe('the token page', () => {
  const state = { token: 'TW-007', doctorName: 'Dr Rao', hospital: 'City Care', date: today,
                  slot: '10:30 AM', userName: 'Ravi', queue_access: false };
  const open = () => render(
    <MemoryRouter initialEntries={[{ pathname: '/booking-token', state }]}><BookingToken /></MemoryRouter>);

  test('a locked token shows the offer, not the position card', async () => {
    API.get.mockResolvedValue({ data: [row()] });
    open();
    expect(await screen.findByText(/See your place in the queue live — ₹11/)).toBeInTheDocument();
    expect(screen.queryByText('Your queue position')).not.toBeInTheDocument();
  });

  test('no offer when the server sends no price', async () => {
    API.get.mockResolvedValue({ data: [row({ live_queue_price: null })] });
    open();
    await waitFor(() => expect(API.get).toHaveBeenCalled());
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
  });

  test('paying shows the live position in place', async () => {
    let locked = true;
    API.get.mockImplementation(() => Promise.resolve({ data: [
      locked ? row() : row({ queue_access: true, queue_position: 3, live_queue_price: null })] }));
    open();
    await screen.findByText(/See your place in the queue live/);
    await tapPay();
    locked = false;
    await act(async () => { await options().handler({}); });
    expect(await screen.findByText('Your queue position')).toBeInTheDocument();
    expect(await screen.findByText('2 patients ahead of you')).toBeInTheDocument();
    expect(screen.queryByText(/See your place in the queue live/)).not.toBeInTheDocument();
  });
});
