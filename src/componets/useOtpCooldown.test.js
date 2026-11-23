import { render, screen, renderHook, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Login from './Login';
import useOtpCooldown from './useOtpCooldown';

jest.mock('../services/api', () => ({ __esModule: true, default: { post: jest.fn() } }));

// jsdom has no scrollIntoView, and useAuthKeyboard calls it on every focus.
Element.prototype.scrollIntoView = jest.fn();

beforeEach(() => jest.clearAllMocks());

/* The live incident (2026-10-03): /auth/otp/request/ enforces a 60s cooldown
   per number, the button was disabled only while its own request was in
   flight, and a user tapping every ~7s got a real SMS the moment each
   cooldown lapsed — one text per minute to someone else's phone. These two
   tests fail if the countdown stops locking the button. */

test('a sent OTP locks the button for 60s, so a second tap sends nothing', async () => {
  API.post.mockImplementation((url) =>
    url === '/auth/check-mobile/' ? Promise.resolve({ data: { exists: true, status: 'active' } })
                                  : Promise.resolve({ data: {} }));

  render(<MemoryRouter><Login /></MemoryRouter>);
  await userEvent.type(screen.getByLabelText('Mobile Number'), '9876543210');
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));

  const btn = await screen.findByRole('button', { name: /Resend in \d+s/ });
  expect(btn).toBeDisabled();

  await userEvent.click(btn);
  expect(API.post.mock.calls.filter(([url]) => url === '/auth/otp/request/')).toHaveLength(1);
});

test('a 429 starts the countdown too — the server is already refusing', async () => {
  API.post.mockImplementation((url) =>
    url === '/auth/check-mobile/' ? Promise.resolve({ data: { exists: true, status: 'active' } })
                                  : Promise.reject({ response: { status: 429, data: { message: 'Wait 60 seconds' } } }));

  render(<MemoryRouter><Login /></MemoryRouter>);
  await userEvent.type(screen.getByLabelText('Mobile Number'), '9876543210');
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));

  expect(await screen.findByRole('button', { name: /Resend in \d+s/ })).toBeDisabled();
});

test('the countdown runs down to zero and releases the button', () => {
  jest.useFakeTimers();
  try {
    const { result } = renderHook(() => useOtpCooldown(3));
    expect(result.current[0]).toBe(0);

    act(() => result.current[1]());
    expect(result.current[0]).toBe(3);

    // One tick per act: each timer is scheduled by the effect that the
    // previous tick's state change re-ran, so they cannot be flushed at once.
    for (let i = 0; i < 3; i++) act(() => jest.advanceTimersByTime(1000));
    expect(result.current[0]).toBe(0);

    // And it stays there rather than counting into the negatives.
    act(() => jest.advanceTimersByTime(5000));
    expect(result.current[0]).toBe(0);
  } finally {
    jest.useRealTimers();
  }
});

/* The wait grows per number (10s, 15s, 30s, 60s) and the server says it as
   `retry_after`. The countdown must show that wait, from a send or a 429. */
test("the countdown shows the server's wait after a send and after a 429", async () => {
  API.post.mockImplementation((url) =>
    url === '/auth/check-mobile/' ? Promise.resolve({ data: { exists: true, status: 'active' } })
                                  : Promise.resolve({ data: { message: 'OTP sent.', retry_after: 10 } }));
  render(<MemoryRouter><Login /></MemoryRouter>);
  await userEvent.type(screen.getByLabelText('Mobile Number'), '9876543210');
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));
  expect(await screen.findByRole('button', { name: 'Resend in 10s' })).toBeDisabled();
});

test("a 429's retry_after is the countdown, not a fixed 60", async () => {
  API.post.mockImplementation((url) =>
    url === '/auth/check-mobile/' ? Promise.resolve({ data: { exists: true, status: 'active' } })
                                  : Promise.reject({ response: { status: 429, data: { retry_after: 27 } } }));
  render(<MemoryRouter><Login /></MemoryRouter>);
  await userEvent.type(screen.getByLabelText('Mobile Number'), '9876543210');
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));
  expect(await screen.findByRole('button', { name: 'Resend in 27s' })).toBeDisabled();
});

test('no retry_after (an older server) falls back to the full 60s', () => {
  const { result } = renderHook(() => useOtpCooldown());
  act(() => result.current[1](undefined));
  expect(result.current[0]).toBe(60);
  act(() => result.current[1](15));
  expect(result.current[0]).toBe(15);
});
