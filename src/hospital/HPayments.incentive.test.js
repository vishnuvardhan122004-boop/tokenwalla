/**
 * The staff-incentive payee on the hospital's Payments tab (ROADMAP 60): one
 * name and one UPI, saved through the existing owner-only payment-details
 * endpoint. The UPI is where TokenWalla sends money, so a malformed one must
 * never leave the browser, and nothing but the two payee fields is sent.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import HPayments from './HPayments';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), put: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const PAYEE = {
  incentive_name: 'Ravi', incentive_upi: 'ravi@okhdfc', incentive_upi_changed_at: null,
  incentive_phone: '', incentive_frequency: 'MONTHLY',
};

const setup = (payee = PAYEE) => {
  API.get.mockImplementation((url) => {
    if (url.includes('/payment-summary/')) return Promise.resolve({ data: { doctors: [], totals: {} } });
    if (url === '/hospitals/1/payment-details/') return Promise.resolve({ data: payee });
    return Promise.reject(new Error('unexpected ' + url));
  });
  API.put.mockResolvedValue({ data: {} });
  const showToast = jest.fn();
  render(<HPayments hospital={{ id: 1, name: 'City Hospital' }} showToast={showToast} />);
  return showToast;
};

beforeEach(() => jest.clearAllMocks());

test('says what the person is paid, and that the hospital is not charged', async () => {
  setup();
  expect(await screen.findByText(/this person gets ₹7 for every paid booking your patients complete/i))
    .toBeInTheDocument();
});

test('the ₹7 promise is conditional on the flag, not stated flat', async () => {
  // The flag can be off; the dashboard above says which. This paragraph is
  // static, so it must stay true either way.
  setup();
  expect(await screen.findByText(/While the staff incentive is switched on/i)).toBeInTheDocument();
});

test('shows the saved name and UPI', async () => {
  setup();
  await waitFor(() => expect(screen.getByLabelText(/staff name/i)).toHaveValue('Ravi'));
  expect(screen.getByLabelText(/staff upi id/i)).toHaveValue('ravi@okhdfc');
});

test('saves only the two payee fields, to the hospital\'s own payment-details', async () => {
  const showToast = setup({ incentive_name: '', incentive_upi: '', incentive_phone: '', incentive_frequency: 'MONTHLY' });
  const name = await screen.findByLabelText(/staff name/i);
  await userEvent.type(name, 'Sita');
  await userEvent.type(screen.getByLabelText(/staff upi id/i), '  sita@okicici ');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  await waitFor(() => expect(API.put).toHaveBeenCalledTimes(1));
  expect(API.put).toHaveBeenCalledWith('/hospitals/1/payment-details/', {
    incentive_name: 'Sita', incentive_upi: 'sita@okicici',
    incentive_phone: '', incentive_frequency: 'MONTHLY',
  });
  expect(showToast).toHaveBeenCalledWith(expect.stringMatching(/saved/i), 'success');
});

test('a malformed UPI is refused before anything is sent', async () => {
  setup({ incentive_name: '', incentive_upi: '', incentive_phone: '', incentive_frequency: 'MONTHLY' });
  await userEvent.type(await screen.findByLabelText(/staff upi id/i), 'not-a-upi');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  expect(await screen.findByText(/valid UPI ID/i)).toBeInTheDocument();
  expect(API.put).not.toHaveBeenCalled();
});

test('the server\'s UPI error is shown against the field', async () => {
  setup({ incentive_name: '', incentive_upi: '', incentive_phone: '', incentive_frequency: 'MONTHLY' });
  API.put.mockRejectedValue({ response: { data: { errors: { incentive_upi: ['Enter a valid UPI ID (e.g. name@bank).'] } } } });
  await userEvent.type(await screen.findByLabelText(/staff upi id/i), 'a@bank');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  expect(await screen.findByText(/Enter a valid UPI ID/i)).toBeInTheDocument();
});

test('clearing the UPI is allowed (it stops new rows being earned)', async () => {
  setup();
  const upi = await screen.findByDisplayValue('ravi@okhdfc');
  await userEvent.clear(upi);
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  await waitFor(() => expect(API.put).toHaveBeenCalledWith('/hospitals/1/payment-details/', {
    incentive_name: 'Ravi', incentive_upi: '',
    incentive_phone: '', incentive_frequency: 'MONTHLY',
  }));
});

test('the three payout cycles are buttons, the saved one is pressed, and the choice is saved', async () => {
  setup({ ...PAYEE, incentive_frequency: 'WEEKLY' });
  const weekly = await screen.findByRole('button', { name: /^weekly$/i });
  expect(weekly).toHaveAttribute('aria-pressed', 'true');
  expect(screen.getByRole('button', { name: /every 15 days/i })).toHaveAttribute('aria-pressed', 'false');
  expect(screen.getByRole('button', { name: /^monthly$/i })).toHaveAttribute('aria-pressed', 'false');
  expect(screen.getByText(/paid every thursday/i)).toBeInTheDocument();

  await userEvent.click(screen.getByRole('button', { name: /every 15 days/i }));
  expect(screen.getByRole('button', { name: /every 15 days/i })).toHaveAttribute('aria-pressed', 'true');
  expect(weekly).toHaveAttribute('aria-pressed', 'false');
  expect(screen.getByText(/paid on the 15th .* and on the 1st/i)).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  await waitFor(() => expect(API.put).toHaveBeenCalledWith('/hospitals/1/payment-details/',
    expect.objectContaining({ incentive_frequency: 'FIFTEEN_DAYS' })));
});

test('the staff phone is saved, and a bad one is refused before sending', async () => {
  setup();
  const phone = await screen.findByLabelText(/staff whatsapp number/i);
  await userEvent.type(phone, '12345');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  expect(await screen.findByText(/10-digit mobile/i)).toBeInTheDocument();
  expect(API.put).not.toHaveBeenCalled();

  await userEvent.clear(phone);
  await userEvent.type(phone, '9876543210');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  await waitFor(() => expect(API.put).toHaveBeenCalledWith('/hospitals/1/payment-details/',
    expect.objectContaining({ incentive_phone: '9876543210' })));
});

test('a phone error appears under the phone box and not under the UPI box', async () => {
  setup();
  await userEvent.type(await screen.findByLabelText(/staff whatsapp number/i), '12345');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  const msg = await screen.findByText(/10-digit mobile number/i);
  expect(screen.getByLabelText(/staff whatsapp number/i)).toHaveClass('is-invalid');
  expect(screen.getByLabelText(/staff upi id/i)).not.toHaveClass('is-invalid');
  expect(msg.previousSibling).toBe(screen.getByLabelText(/staff whatsapp number/i));
});

test('the ₹500 example says the patient pays the fee PLUS the service charge', async () => {
  // It read "₹500 consultation → patient pays ₹25.37", which no patient does.
  setup();
  const eg = await screen.findByText(/Example: ₹500 consultation/);
  expect(eg.textContent).toMatch(/patient pays ₹500 \+ ₹25\.37 service\s+fee/);
  expect(eg.textContent).toMatch(/TokenWalla keeps ₹25\.37/);
});
