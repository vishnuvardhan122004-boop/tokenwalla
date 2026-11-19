/**
 * "Book for someone else" rides on the ORDER too (ROADMAP 76f), so if this
 * page never reaches /verify/ (a reload mid-UPI) the server's Razorpay webhook
 * still books the token for that person and the WhatsApp names them.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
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
  useLocation: () => ({ state: { doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
                                 date: '2026-12-01', slot: '09:00 AM' } }),
}));

const BD = { doctor_fee: '0.00', offline_doctor_fee: '200.00', collection_mode: 'SERVICE_ONLY',
             platform_fee: '20.00', gateway_fee: '1.50', gst_amount: '3.87', final_amount: '25.37' };

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('user', JSON.stringify({ name: 'Pat', mobile: '9000000001' }));
  window.Razorpay = function () { return { open: () => {}, on: () => {} }; };
  API.get.mockImplementation((url) => Promise.resolve({
    data: url.startsWith('/payment/pass') ? { enabled: false } : { fee: 200, fee_breakdown: BD },
  }));
  API.post.mockResolvedValue({ data: { order_id: 'o', key: 'k', amount: '25.37' } });
});

afterEach(() => { delete window.Razorpay; });

test('the other person\'s name and number go with the order', async () => {
  render(<MemoryRouter><Payment /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('checkbox'));
  await userEvent.type(screen.getByLabelText("Patient's full name"), 'Amma');
  await userEvent.type(screen.getByLabelText("Patient's mobile number"), '9876543210');
  await userEvent.click(await screen.findByRole('button', { name: /Pay ₹25.37/ }));
  expect(API.post).toHaveBeenCalledWith('/payment/create-order/',
    expect.objectContaining({ doctorId: 7, bookedForName: 'Amma', bookedForMobile: '9876543210' }));
});

test('booking for yourself sends no one else', async () => {
  render(<MemoryRouter><Payment /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /Pay ₹25.37/ }));
  expect(API.post.mock.calls[0][1]).not.toHaveProperty('bookedForName');
});
