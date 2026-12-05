import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import API from '../services/api';
import PaidNoToken from './PaidNoToken';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() } }));

const owed = (over = {}) => ({
  payment_id: 'pay_owed', order_id: 'o1', amount: '12.00', reason: 'full',
  why: 'The slot filled up while they paid.', created: '2026-12-02T10:30:00+05:30',
  patient_name: 'Ravi', patient_mobile: '9000000001', ...over,
});

const load = (refunds) => API.get.mockImplementation((url) => (url === '/payment/refunds-owed/'
  ? Promise.resolve({ data: { count: refunds.length, refunds } })
  : Promise.reject({ response: { status: 502, data: { message: 'Could not reach Razorpay. Try again.' } } })));

beforeEach(() => jest.clearAllMocks());

test('shows who we owe even when the Razorpay check fails', async () => {
  load([owed()]);
  render(<PaidNoToken />);
  expect(await screen.findByText('Refunds we owe')).toBeInTheDocument();
  expect(screen.getByText('₹12.00')).toBeInTheDocument();
  expect(screen.getByText(/The slot filled up/)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: '9000000001' })).toHaveAttribute('href', 'tel:9000000001');
});

test('the section is hidden when nothing is owed', async () => {
  load([]);
  render(<PaidNoToken />);
  expect(await screen.findByText('Could not reach Razorpay. Try again.')).toBeInTheDocument();
  expect(screen.queryByText('Refunds we owe')).not.toBeInTheDocument();
});

test('Mark refunded sends the id and note and removes the row', async () => {
  load([owed()]);
  API.post.mockResolvedValue({ data: { success: true } });
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Mark refunded' }));
  fireEvent.change(screen.getByLabelText(/UTR or note/), { target: { value: 'UTR123' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save' }));
  await waitFor(() => expect(screen.queryByText('Refunds we owe')).not.toBeInTheDocument());
  expect(API.post).toHaveBeenCalledWith('/payment/refunds-owed/done/', { payment_id: 'pay_owed', note: 'UTR123' });
});

test('a refusal shows the server words and keeps the row', async () => {
  load([owed()]);
  API.post.mockRejectedValue({ response: { data: { message: 'Type the UTR or a note.' } } });
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Mark refunded' }));
  fireEvent.click(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText('Type the UTR or a note.')).toBeInTheDocument();
  expect(screen.getByText('₹12.00')).toBeInTheDocument();
});

test('Cancel posts nothing', async () => {
  load([owed()]);
  render(<PaidNoToken />);
  fireEvent.click(await screen.findByRole('button', { name: 'Mark refunded' }));
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
  expect(API.post).not.toHaveBeenCalled();
  expect(screen.getByRole('button', { name: 'Mark refunded' })).toBeInTheDocument();
});
