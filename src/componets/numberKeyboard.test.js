/**
 * A patient types a 10-digit mobile and a 6-digit code on a phone: those boxes
 * must open the number pad, not the letter keyboard (ROADMAP 89, slice 1).
 * No maxLength either: it clips a paste (phoneInputs.paste.test.js).
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import ForgotPassword from './ForgotPassword';
import Login from './Login';
import Profilecreate from './profilecreate';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() }, logoutUser: jest.fn() }));

// jsdom has no scrollIntoView, and useAuthKeyboard calls it on every focus.
Element.prototype.scrollIntoView = jest.fn();

beforeEach(() => {
  jest.clearAllMocks();
  API.post.mockResolvedValue({ data: {} });
});

const expectMobilePad = (box) => {
  expect(box).toHaveAttribute('inputmode', 'numeric');
  expect(box).toHaveAttribute('autocomplete', 'tel');   // +91 is stripped by tenDigitMobile
};
const expectCodePad = (box) => {
  expect(box).toHaveAttribute('inputmode', 'numeric');
  expect(box).toHaveAttribute('autocomplete', 'one-time-code');
};

test('login: the mobile box opens the number pad', () => {
  render(<MemoryRouter><Login /></MemoryRouter>);
  expectMobilePad(screen.getByPlaceholderText('10-digit mobile number'));
});

test('sign-up: the mobile and OTP boxes open the number pad', async () => {
  render(<MemoryRouter><Profilecreate /></MemoryRouter>);
  const mobile = screen.getByPlaceholderText('10-digit mobile');
  expectMobilePad(mobile);
  await userEvent.type(mobile, '9876543210');
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));
  expectCodePad(await screen.findByPlaceholderText('6-digit OTP'));
});

test('forgot password: the mobile and OTP boxes open the number pad', async () => {
  render(<MemoryRouter><ForgotPassword /></MemoryRouter>);
  const mobile = screen.getByPlaceholderText('10-digit mobile number');
  expectMobilePad(mobile);
  await userEvent.type(mobile, '9876543210');
  await userEvent.click(screen.getByRole('button', { name: /Send OTP/ }));
  expectCodePad(await screen.findByPlaceholderText('Enter 6-digit OTP'));
});
