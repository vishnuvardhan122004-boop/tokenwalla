/**
 * Every mobile box on a standalone form, held to one rule.
 *
 * maxLength clips a paste BEFORE onChange fires (verified in Chrome 152, for
 * type="text" and type="tel" alike), so an input that filters its own value must
 * not carry it — the filter's own slice is the length cap. These four boxes had
 * maxLength={10} and no filter at all, which made the clip the only thing
 * shaping the value: "+91 98765 43210" arrived as "+91 98765 " and the field
 * then failed its own 10-digit check.
 *
 * jsdom does NOT enforce maxLength on type="tel" while Chrome does, so a paste
 * assertion alone cannot catch a re-added attribute. Each case asserts both.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import Login from './componets/Login';
import Hlogin from './hospital/Hlogin';
import Contact from './componets/Contact';
import Usercreate from './hospital/Usercreate';

import API from './services/api';
jest.mock('./services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
  logoutUser: jest.fn(),
}));

// jsdom has no scrollIntoView; some auth forms focus-scroll on mount.
Element.prototype.scrollIntoView = jest.fn();

const CASES = [
  ['+91 98765 43210', '9876543210'],   // the way a contact card shows it
  ['(98765) 43210',   '9876543210'],
  ['98765-43210',     '9876543210'],
  ['9198765432',      '9198765432'],   // a real mobile starting 91 survives
  ['98765432109999',  '9876543210'],   // the slice is the cap, not maxLength
];

const FORMS = [
  ['patient login',     Login,      '10-digit mobile number'],
  ['hospital login',    Hlogin,     'Registered mobile number'],
  ['contact form',      Contact,    '10-digit number'],
  ['hospital sign-up',  Usercreate, '10-digit mobile'],
];

describe.each(FORMS)('%s mobile', (_label, Component, placeholder) => {
  const box = () => screen.getByPlaceholderText(placeholder);

  beforeEach(() => {
    jest.clearAllMocks();
    render(<MemoryRouter><Component /></MemoryRouter>);
  });
  afterEach(() => localStorage.clear());

  it('carries no maxLength', () => {
    expect(box()).not.toHaveAttribute('maxlength');
  });

  it.each(CASES)('normalises a pasted %s to %s', async (pasted, expected) => {
    await userEvent.clear(box());
    await userEvent.paste(box(), pasted);
    expect(box().value).toBe(expected);
  });
});

test("the hospital sign-up OTP box carries no maxLength and is still capped", async () => {
  API.post.mockResolvedValue({ data: {} });
  render(<MemoryRouter><Usercreate /></MemoryRouter>);

  const mobile = screen.getByPlaceholderText('10-digit mobile');
  await userEvent.paste(mobile, '+91 98765 43210');
  expect(mobile.value).toBe('9876543210');          // and so the OTP request is valid
  await userEvent.click(screen.getByRole('button', { name: /get otp/i }));

  const otp = await screen.findByPlaceholderText('6-digit code');
  expect(otp).not.toHaveAttribute('maxlength');
  await userEvent.paste(otp, ' 123 456 789 ');
  expect(otp.value).toBe('123456');                  // the slice is the cap
});
