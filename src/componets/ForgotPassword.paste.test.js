/**
 * Pasting a number into the forgot-password flow.
 *
 * Both inputs here filtered digits with /\D/ — no g flag — so only the FIRST
 * non-digit was stripped and a pasted "+91 98765 43210" became "91 98765 4".
 * Typing never hit it (one new character per keystroke), which is why it
 * survived. The mobile box matters most: requestOTP only checks length, so a
 * mangled-but-10-digit value sends an OTP request for a number that isn't the
 * account's, and the person waits for a text that was never addressed to them.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import ForgotPassword from './ForgotPassword';

jest.mock('../services/api', () => ({ __esModule: true, default: { post: jest.fn() } }));

// jsdom has no scrollIntoView, and useAuthKeyboard calls it on every focus.
Element.prototype.scrollIntoView = jest.fn();

beforeEach(() => jest.clearAllMocks());

const mobileBox = () => screen.getByPlaceholderText('10-digit mobile number');

test('a pasted mobile keeps only its digits, country code dropped', async () => {
  render(<MemoryRouter><ForgotPassword /></MemoryRouter>);

  for (const [pasted, expected] of [
    ['+91 98765 43210', '9876543210'],   // the way a contact card shows it
    ['(98765) 43210',   '9876543210'],
    ['98765-43210',     '9876543210'],
    ['9198765432',      '9198765432'],   // a real mobile starting 91 survives
  ]) {
    await userEvent.clear(mobileBox());
    await userEvent.paste(mobileBox(), pasted);
    expect(mobileBox().value).toBe(expected);
  }
});

test('the OTP request goes out for the pasted number, not a mangled one', async () => {
  // The assertion that actually protects the user: "+91 98765 43210" must not
  // reach the backend as "9198765432", which is ten digits and passes the
  // length check, so nothing errors and no OTP ever arrives.
  API.post.mockResolvedValue({ data: {} });
  render(<MemoryRouter><ForgotPassword /></MemoryRouter>);

  await userEvent.paste(mobileBox(), '+91 98765 43210');
  await userEvent.click(screen.getByRole('button', { name: /send otp/i }));

  await waitFor(() => expect(API.post).toHaveBeenCalled());
  expect(API.post).toHaveBeenCalledWith('/auth/otp/request/', { mobile: '9876543210', via: 'sms' });
});

test('a pasted OTP keeps only its digits — and no country-code strip', async () => {
  // A 6-digit code is not a phone number: tenDigitMobile must NOT be used here.
  API.post.mockResolvedValue({ data: {} });
  render(<MemoryRouter><ForgotPassword /></MemoryRouter>);

  await userEvent.paste(mobileBox(), '9876543210');
  await userEvent.click(screen.getByRole('button', { name: /send otp/i }));

  const otpBox = await screen.findByPlaceholderText('Enter 6-digit OTP');
  await userEvent.paste(otpBox, ' 123 456 ');
  expect(otpBox.value).toBe('123456');

  // A code that happens to begin 91 is left exactly as sent.
  await userEvent.clear(otpBox);
  await userEvent.paste(otpBox, '914567');
  expect(otpBox.value).toBe('914567');
});

test('neither box carries maxLength — it clips a paste before onChange', async () => {
  API.post.mockResolvedValue({ data: {} });
  render(<MemoryRouter><ForgotPassword /></MemoryRouter>);
  expect(mobileBox()).not.toHaveAttribute('maxlength');

  await userEvent.paste(mobileBox(), '9876543210');
  await userEvent.click(screen.getByRole('button', { name: /send otp/i }));
  expect(await screen.findByPlaceholderText('Enter 6-digit OTP')).not.toHaveAttribute('maxlength');
});
