/**
 * The "booking for someone else" mobile on checkout.
 *
 * It carried maxLength={10}, which clips a paste before onChange fires (Chrome
 * 152, type="tel" included), so "+91 98765 43210" reached the handler as
 * "+91 98765 " and the patient's number was stored seven digits long. This is
 * the number the hospital reads at reception, so a wrong one is a patient who
 * cannot be reached about their own appointment.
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
  useLocation: () => ({
    state: {
      doctorId: 7, doctorName: 'Rao', hospital: 'Apollo',
      date: '2026-12-01', slot: '09:00 AM',
    },
  }),
}));

const DOCTOR = {
  fee: 200, payment_collection_mode: 'SERVICE_ONLY',
  fee_breakdown: {
    doctor_fee: '0.00', offline_doctor_fee: '200.00',
    collection_mode: 'SERVICE_ONLY', platform_fee: '20.00', gateway_fee: '1.50',
    taxable_value: '21.50', gst_amount: '3.87', final_amount: '25.37',
  },
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ id: 3, name: 'Patient', mobile: '9000000600' }));
  API.get.mockImplementation((url) =>
    url.startsWith('/doctors/') ? Promise.resolve({ data: DOCTOR })
      : Promise.resolve({ data: { enabled: false, pass: null } }));
});
afterEach(() => localStorage.clear());

const otherMobileBox = async () => {
  render(<MemoryRouter><Payment /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('checkbox'));
  return screen.findByPlaceholderText('10-digit mobile number');
};

test("carries no maxLength and normalises a pasted number", async () => {
  const box = await otherMobileBox();
  expect(box).not.toHaveAttribute('maxlength');

  for (const [pasted, expected] of [
    ['+91 98765 43210', '9876543210'],
    ['(98765) 43210',   '9876543210'],
    ['9198765432',      '9198765432'],   // a real mobile starting 91 survives
    ['98765432109999',  '9876543210'],   // the slice is the cap now
  ]) {
    await userEvent.clear(box);
    await userEvent.paste(box, pasted);
    expect(box.value).toBe(expected);
  }
});
