/**
 * Checkout, with an Appointment Pass in play.
 *
 * The money math is the server's and is tested there — what this covers is the
 * part only the browser can get wrong: which of the three states the screen is
 * in (offer it / spend it / neither), and that spending one skips Razorpay
 * entirely instead of opening checkout for ₹0.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Payment from './Payment';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

// `mock`-prefixed so the jest.mock factory may close over it.
const mockNavigate = jest.fn();
jest.mock('react-router', () => ({
  ...jest.requireActual('react-router'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({
    state: {
      doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
      date: '2026-12-01', slot: '09:00 AM',
    },
  }),
}));

const SERVICE_ONLY_DOCTOR = {
  fee: 200, payment_collection_mode: 'SERVICE_ONLY',
  fee_breakdown: {
    doctor_fee: '0.00', offline_doctor_fee: '200.00',
    collection_mode: 'SERVICE_ONLY', platform_fee: '20.00', gateway_fee: '1.50',
    taxable_value: '21.50', gst_amount: '3.87', final_amount: '25.37',
  },
};
const OFFER = { enabled: true, price: '35.00', original_price: '55.00', bookings: 2, days: 30, pass: null };
const HELD  = {
  ...OFFER,
  pass: { id: 1, remaining: 1, total: 2, used: 1,
          expires_at: '2026-12-31T00:00:00Z', price: '35.00' },
};

/** Wire /doctors/7/ and /payment/pass/ independently of call order. */
const serve = ({ doctor = SERVICE_ONLY_DOCTOR, pass = OFFER } = {}) => {
  API.get.mockImplementation((url) =>
    url.startsWith('/payment/pass')
      ? Promise.resolve({ data: pass })
      : Promise.resolve({ data: doctor }));
};

const show = () => render(<MemoryRouter><Payment /></MemoryRouter>);

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ name: 'Pat', mobile: '9000000001' }));
});

test('the pass is offered as an upgrade, and unselected by default', async () => {
  serve();
  show();
  await screen.findByText(/Appointment Pass — ₹35.00/);
  // The default must stay the cheap single visit — nobody is upsold silently.
  expect(screen.getByRole('button', { name: /Pay ₹25.37/ })).toBeInTheDocument();
  expect(screen.getByText(/save ₹15.74/)).toBeInTheDocument();
});

test('choosing the pass repriced the button to ₹35', async () => {
  serve();
  show();
  const option = await screen.findByRole('radio', { checked: false });
  await userEvent.click(option);
  expect(await screen.findByRole('button', { name: /Pay ₹35.00/ })).toBeInTheDocument();
});

const FULL_DOCTOR = {
  fee: 200, payment_collection_mode: 'FULL',
  fee_breakdown: { ...SERVICE_ONLY_DOCTOR.fee_breakdown,
                   doctor_fee: '200.00', offline_doctor_fee: '0.00',
                   collection_mode: 'FULL', final_amount: '225.37' },
};

test('a doctor who collects the full fee online is offered the pass too, priced fee + 35', async () => {
  serve({ doctor: FULL_DOCTOR });
  show();
  await screen.findByRole('button', { name: /Pay ₹225.37/ });
  expect(screen.getByText(/Appointment Pass/)).toBeInTheDocument();

  const option = await screen.findByRole('radio', { checked: false });
  await userEvent.click(option);
  // Doctor Consultation ₹200 + Appointment Pass ₹35 = ₹235 — never just ₹35,
  // which would mean the consultation fee was silently waived too.
  expect(await screen.findByRole('button', { name: /Pay ₹235.00/ })).toBeInTheDocument();
  // Plain words, not an equation (ROADMAP 89 slice 4b): the price, then what is in it.
  expect(screen.getByText('Appointment Pass — ₹235.00')).toBeInTheDocument();
  expect(screen.getByText(/That is the ₹200.00 consultation fee and the ₹35.00 pass/)).toBeInTheDocument();
});

test('holding a pass on a FULL doctor still charges the consultation fee, never ₹0', async () => {
  serve({ doctor: FULL_DOCTOR, pass: HELD });
  show();
  // A FULL doctor's consultation fee is never waived by the pass — only the
  // service fee is, so this is a real payment, not the free-confirmation flow.
  await screen.findByRole('button', { name: /Pay ₹200.00 & Confirm Appointment/ });
  expect(screen.queryByRole('button', { name: /Use your pass/ })).not.toBeInTheDocument();
  expect(screen.getByText(/pay only the ₹200.00 consultation fee/)).toBeInTheDocument();
});

test('the kill switch hides the offer', async () => {
  serve({ pass: { ...OFFER, enabled: false } });
  show();
  await screen.findByRole('button', { name: /Pay ₹25.37/ });
  expect(screen.queryByText(/Appointment Pass/)).not.toBeInTheDocument();
});

test('holding a pass turns checkout into a free confirmation', async () => {
  serve({ pass: HELD });
  show();
  const button = await screen.findByRole('button', { name: /Use your pass/ });
  expect(screen.getByText(/covered — no payment needed/)).toBeInTheDocument();
  // Both the service-fee line and the total read ₹0.00 — that is the point.
  expect(screen.getAllByText('₹0.00')).toHaveLength(2);

  API.post.mockResolvedValue({ data: {
    success: true, token: 'TW-1', booking: { paymentId: '' },
    pass: { remaining: 0 },
  } });
  await userEvent.click(button);

  await waitFor(() => expect(API.post).toHaveBeenCalledWith(
    '/payment/pass/redeem/', expect.objectContaining({ doctorId: 7, slot: '09:00 AM' })));
  // No order, no gateway — the whole point of a ₹0 booking.
  expect(API.post).toHaveBeenCalledTimes(1);
  expect(mockNavigate).toHaveBeenCalledWith('/booking-token',
    expect.objectContaining({ state: expect.objectContaining({ passRemaining: 0 }) }));
});

test("the provider's instructions ride along to the token page", async () => {
  serve({ pass: HELD });
  show();
  API.post.mockResolvedValue({ data: {
    success: true, token: 'TW-2',
    booking: { paymentId: '', instructions: 'Bring your old reports.' },
    pass: { remaining: 1 },
  } });
  await userEvent.click(await screen.findByRole('button', { name: /Use your pass/ }));

  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/booking-token',
    expect.objectContaining({ state: expect.objectContaining({ instructions: 'Bring your old reports.' }) })));
});

test('the booking shows the struck-out ₹35 beside the offer price, the pass its struck-out ₹55', async () => {
  serve();
  show();
  const row = (await screen.findByText('Offer price')).closest('.pay-row');
  expect(row).toHaveTextContent('₹35');
  expect(row.querySelector('s')).toHaveTextContent('₹35');
  await userEvent.click(await screen.findByRole('radio', { checked: false }));
  expect((await screen.findByText('₹55.00')).tagName).toBe('S');
});

test('a backend without the endpoint just means no pass', async () => {
  API.get.mockImplementation((url) =>
    url.startsWith('/payment/pass')
      ? Promise.reject(new Error('404'))
      : Promise.resolve({ data: SERVICE_ONLY_DOCTOR }));
  show();
  await screen.findByRole('button', { name: /Pay ₹25.37/ });
  expect(screen.queryByText(/Appointment Pass/)).not.toBeInTheDocument();
});

test('the Pay button waits for the pass check, so a holder is never charged for a covered visit', async () => {
  // The fee and the pass are two independent requests with no ordering between
  // them. This pins the dangerous interleaving: the fee lands FIRST, the pass is
  // still in flight. Before the fix the button went live reading "Pay ₹25.37"
  // and `canRedeem` was still false, so tapping it opened Razorpay and charged
  // a patient for a visit their pass covers at ₹0.
  let landPass;
  API.get.mockImplementation((url) =>
    url.startsWith('/payment/pass')
      ? new Promise((resolve) => { landPass = () => resolve({ data: HELD }); })
      : Promise.resolve({ data: SERVICE_ONLY_DOCTOR }));
  show();

  // The fee HAS arrived — the total is on screen — and the button is still held.
  await screen.findAllByText('₹25.37');
  expect(screen.getByRole('button', { name: /Loading…/ })).toBeDisabled();

  landPass();

  // Once the pass lands the same button is a free confirmation, not a charge.
  expect(await screen.findByRole('button', { name: /Use your pass/ })).toBeEnabled();
  expect(API.post).not.toHaveBeenCalled();
});

test('a checkout with no pass still unblocks when the pass call fails', async () => {
  // The button waits on the pass call now, so a failure must still settle it —
  // otherwise one bad response disables checkout for every patient.
  API.get.mockImplementation((url) =>
    url.startsWith('/payment/pass')
      ? Promise.reject(new Error('timeout'))
      : Promise.resolve({ data: SERVICE_ONLY_DOCTOR }));
  show();
  expect(await screen.findByRole('button', { name: /Pay ₹25.37/ })).toBeEnabled();
});
