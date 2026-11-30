/**
 * ROADMAP 89, slice 2: a checkout a patient can read on a phone. Platform fee,
 * gateway fee and GST are shown as the parts of the service fee (indented
 * sub-rows), and the consultation fee paid at the clinic sits below the online
 * total instead of above it, where five equal rows seemed to add up to ₹225+.
 * Display only: every amount still comes from the server's breakdown.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Payment from './Payment';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const mockNavigate = jest.fn();
jest.mock('react-router', () => ({
  ...jest.requireActual('react-router'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({ state: { doctorId: 7, doctorName: 'Rao', hospital: 'Apollo', date: '2026-12-01', slot: '09:00 AM' } }),
}));

const SERVICE_ONLY_DOCTOR = {
  fee: 200, payment_collection_mode: 'SERVICE_ONLY',
  fee_breakdown: {
    doctor_fee: '0.00', offline_doctor_fee: '200.00',
    collection_mode: 'SERVICE_ONLY', platform_fee: '20.00', gateway_fee: '1.50',
    taxable_value: '21.50', gst_amount: '3.87', final_amount: '25.37',
  },
};

const show = (pass = { enabled: false, promo_codes_enabled: true }) => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url.startsWith('/payment/pass') ? pass : SERVICE_ONLY_DOCTOR }));
  render(<MemoryRouter><Payment /></MemoryRouter>);
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ name: 'Pat', mobile: '9000000001' }));
});

const row = (text) => screen.getByText(text).closest('.pay-row');

test('platform fee, gateway fee and GST are sub-rows of the service fee', async () => {
  show();
  await screen.findByText('Platform Fee');
  for (const label of ['Platform Fee', 'Payment Gateway Fee', 'GST (18%)']) {
    expect(row(label)).toHaveClass('pay-row-sub');
  }
  expect(screen.getByText(/Offer price/).closest('.pay-row')).not.toHaveClass('pay-row-sub');
});

test('the consultation fee paid at the clinic comes after the online total, not inside it', async () => {
  show();
  const total = (await screen.findByText('Total Payable Now')).closest('.pay-total-row');
  const clinic = screen.getByText('₹200.00').closest('.pay-clinic-row');
  expect(clinic).not.toBeNull();
  expect(clinic.closest('.pay-rows')).toBeNull();
  // eslint-disable-next-line no-bitwise
  expect(total.compareDocumentPosition(clinic) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test('the promo Apply button is styled as a button, not as a second empty input', async () => {
  show();
  const apply = await screen.findByRole('button', { name: 'Apply' });
  expect(apply).not.toHaveClass('pay-other-input');
  expect(apply).toHaveClass('pay-promo-btn');
});

test('the payment is "secured" in one quiet line, not a card of chips and cipher names (slice 4b)', async () => {
  show();
  const line = await screen.findByText(/Secured by Razorpay · UPI, cards, net banking, wallets/);
  expect(line.tagName).toBe('P');
  expect(screen.queryByText(/256-bit|PCI DSS/)).toBeNull();
  expect(document.querySelector('.pay-method-chip')).toBeNull();
});
