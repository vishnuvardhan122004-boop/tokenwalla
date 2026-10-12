/**
 * The hospital profile's mobile box and its OTP box.
 *
 * Both carried a maxLength that clipped a paste before onChange ever ran. The
 * OTP box is the one to watch: maxLength={6} was its ONLY length cap — its
 * handler filtered digits but never sliced — so removing the attribute without
 * adding the slice would have left it unbounded. Hence an explicit over-length
 * case here, not just a paste case.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hprofile from './Hprofile';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
  logoutUser: jest.fn(),
}));

// The component hydrates twice: synchronously from localStorage, then again from
// GET /hospitals/:id/. The two carry DIFFERENT mobiles on purpose, so a test can
// wait for the fetched one to appear and know the second hydrate has landed —
// otherwise it overwrites whatever the test just typed.
const STORED  = { id: 1, name: 'City Hospital', mobile: '9000000601', landline: '', city: 'Hindupur' };
const FETCHED = { ...STORED, mobile: '9000000603' };

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: STORED }));
  API.get.mockImplementation((url) =>
    url.includes('/payment-details/') ? Promise.reject(new Error('none'))
      : url.startsWith('/doctors/')   ? Promise.resolve({ data: [] })
      : Promise.resolve({ data: FETCHED }));
});
afterEach(() => localStorage.clear());

const mobileBox = async () => {
  render(<MemoryRouter><Hprofile /></MemoryRouter>);
  // The profile renders read-only; the form is behind Edit.
  await userEvent.click(await screen.findByRole('button', { name: /^edit$/i }));
  const box = await screen.findByPlaceholderText('10-digit mobile');
  await screen.findByDisplayValue(FETCHED.mobile);   // the second hydrate has landed
  return box;
};

test('the mobile box carries no maxLength and normalises a pasted number', async () => {
  const box = await mobileBox();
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

test('the landline box carries no maxLength', async () => {
  await mobileBox();
  expect(screen.getByPlaceholderText('08812-234567')).not.toHaveAttribute('maxlength');
});

describe('the OTP box, whose only length cap used to be maxLength', () => {
  const openOtp = async () => {
    const box = await mobileBox();
    // Changing the mobile is what reveals the OTP panel.
    await userEvent.clear(box);
    await userEvent.paste(box, '9876543210');
    API.post.mockResolvedValue({ data: {} });
    await userEvent.click(await screen.findByRole('button', { name: /send otp to new number/i }));
    return screen.findByPlaceholderText('Enter OTP');
  };

  test('carries no maxLength but is still capped at 6 digits', async () => {
    const otp = await openOtp();
    expect(otp).not.toHaveAttribute('maxlength');

    // The regression this guards: dropping maxLength without adding .slice(0, 6)
    // leaves the box unbounded.
    await userEvent.paste(otp, '1234567890');
    expect(otp.value).toBe('123456');
  });

  test('keeps only digits, and does not country-code strip a code', async () => {
    const otp = await openOtp();
    await userEvent.paste(otp, ' 123 456 ');
    expect(otp.value).toBe('123456');

    await userEvent.clear(otp);
    await userEvent.paste(otp, '914567');     // a code beginning 91 is not a phone number
    expect(otp.value).toBe('914567');
  });

  test('the OTP request goes out for the normalised number', async () => {
    await openOtp();
    await waitFor(() => expect(API.post).toHaveBeenCalled());
    expect(API.post).toHaveBeenCalledWith('/auth/otp/request/', { mobile: '9876543210', via: 'sms' });
  });
});
