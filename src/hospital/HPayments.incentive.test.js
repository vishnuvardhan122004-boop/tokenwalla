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

const PAYEE = { incentive_name: 'Ravi', incentive_upi: 'ravi@okhdfc', incentive_upi_changed_at: null };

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
  expect(await screen.findByText(/₹4\.75 to this person for every paid booking your patients complete/i))
    .toBeInTheDocument();
});

test('shows the saved name and UPI', async () => {
  setup();
  await waitFor(() => expect(screen.getByLabelText(/staff name/i)).toHaveValue('Ravi'));
  expect(screen.getByLabelText(/staff upi id/i)).toHaveValue('ravi@okhdfc');
});

test('saves only the two payee fields, to the hospital\'s own payment-details', async () => {
  const showToast = setup({ incentive_name: '', incentive_upi: '' });
  const name = await screen.findByLabelText(/staff name/i);
  await userEvent.type(name, 'Sita');
  await userEvent.type(screen.getByLabelText(/staff upi id/i), '  sita@okicici ');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  await waitFor(() => expect(API.put).toHaveBeenCalledTimes(1));
  expect(API.put).toHaveBeenCalledWith('/hospitals/1/payment-details/', {
    incentive_name: 'Sita', incentive_upi: 'sita@okicici',
  });
  expect(showToast).toHaveBeenCalledWith(expect.stringMatching(/saved/i), 'success');
});

test('a malformed UPI is refused before anything is sent', async () => {
  setup({ incentive_name: '', incentive_upi: '' });
  await userEvent.type(await screen.findByLabelText(/staff upi id/i), 'not-a-upi');
  await userEvent.click(screen.getByRole('button', { name: /save staff incentive/i }));
  expect(await screen.findByText(/valid UPI ID/i)).toBeInTheDocument();
  expect(API.put).not.toHaveBeenCalled();
});

test('the server\'s UPI error is shown against the field', async () => {
  setup({ incentive_name: '', incentive_upi: '' });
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
  }));
});
