/**
 * The IFSC box on a doctor's payout details.
 *
 * An IFSC is exactly eleven alphanumerics, and a bank statement prints one with
 * a space in it. The form validates on .trim(), so surrounding whitespace always
 * got through — what it refused was "HDFC 0001234", and the hospital retyped a
 * code it already had on the clipboard. normaliseIfsc() keeps the eleven
 * characters that matter.
 *
 * This is the website's half of the pair — the app has the same helper in
 * utils/payout.ts. The app ALSO had a maxLength clipping the paste before its
 * handler ran; this input never carried one, so here it is parity, not a repair.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import HPayments from './HPayments';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), put: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const DOCTOR = { id: 7, name: 'Rao', specialization: 'ENT', owed: '0.00', paid: '0.00' };

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockImplementation((url) =>
    url.includes('/payment-summary/')
      ? Promise.resolve({ data: { doctors: [DOCTOR], totals: {} } })
      : Promise.resolve({ data: { payment_method: 'BANK', ifsc_code: '', account_number: '' } }));
});

/** Open the payout modal for the one doctor and hand back the IFSC input. */
const ifscBox = async () => {
  render(<HPayments hospital={{ id: 1, name: 'City Hospital' }} showToast={jest.fn()} />);
  await userEvent.click(await screen.findByRole('button', { name: /manage/i }));
  return screen.findByPlaceholderText('HDFC0001234');
};

test('a pasted IFSC keeps only the eleven characters that matter', async () => {
  const box = await ifscBox();

  for (const [pasted, expected] of [
    ['HDFC0001234',      'HDFC0001234'],
    [' HDFC0001234 ',    'HDFC0001234'],
    ['HDFC 0001234',     'HDFC0001234'],   // the one the form used to refuse
    ['hdfc0001234',      'HDFC0001234'],   // the box only LOOKS upper-case (CSS)
    ['HDFC0001234EXTRA', 'HDFC0001234'],
  ]) {
    await userEvent.clear(box);
    await userEvent.paste(box, pasted);
    expect(box.value).toBe(expected);
  }
});

test('the normalised code is what the form then accepts', async () => {
  // Before this, " HDFC0001234 " reached validation unchanged and was refused.
  const box = await ifscBox();
  await userEvent.paste(box, ' hdfc 0001234 ');
  expect(box.value).toBe('HDFC0001234');
  expect(/^[A-Za-z]{4}0[A-Za-z0-9]{6}$/.test(box.value)).toBe(true);
});
