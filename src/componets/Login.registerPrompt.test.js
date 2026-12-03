/**
 * A mobile number with no account, typed into the login page.
 *
 * Get OTP and Sign In used to answer it with a red "not registered, create an
 * account first", which sent the patient off to retype the number on another
 * page. They now open a sign-up popup that asks name, OTP and password in turn
 * against the register page's own endpoints. These tests hold the two things
 * that matter about it: it opens for exactly the right people (a wrong password
 * for a REAL account must not offer to create one), and it sends no SMS until
 * the patient says so.
 */
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import Login from './Login';

jest.mock('../services/api', () => ({ __esModule: true, default: { post: jest.fn() } }));

// jsdom has no scrollIntoView, and useAuthKeyboard calls it on every focus.
Element.prototype.scrollIntoView = jest.fn();

const NEW_NUMBER   = '9123456780';
const KNOWN_NUMBER = '9876543210';

const rejection = (status, data) => Promise.reject({ response: { status, data } });

/** The server, as far as the login page can tell. */
function serve({ registerError, otpRequestError } = {}) {
  API.post.mockImplementation((url, body) => {
    switch (url) {
      case '/auth/check-mobile/':
        return Promise.resolve({ data: { exists: body.mobile === KNOWN_NUMBER, status: 'active' } });
      case '/auth/login/':
        return body.mobile === KNOWN_NUMBER
          ? rejection(401, { message: 'Invalid credentials.' })
          : rejection(401, { message: 'No account found with this mobile.' });
      case '/auth/otp/request/':
        return otpRequestError
          ? rejection(otpRequestError.status, otpRequestError.data)
          : Promise.resolve({ data: { message: 'OTP sent.' } });
      case '/auth/otp/verify/':
        return body.otp === '123456'
          ? Promise.resolve({ data: { verified: true, otp_token: 'proof' } })
          : rejection(400, { message: 'Invalid or expired OTP.', verified: false });
      case '/auth/register/':
        return registerError
          ? rejection(registerError.status, registerError.data)
          : Promise.resolve({ data: {
            user: { id: 7, name: body.name, mobile: body.mobile, role: 'patient' },
            access: 'acc', refresh: 'ref',
          } });
      default:
        return Promise.reject(new Error(`unexpected ${url}`));
    }
  });
}

const show = () => render(
  <MemoryRouter initialEntries={['/login']}>
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/alldoctor" element={<div>doctors page</div>} />
    </Routes>
  </MemoryRouter>,
);

const typeMobile   = (v) => userEvent.type(screen.getByLabelText('Mobile Number'), v);
const typePassword = (v) => userEvent.type(screen.getByLabelText('OTP'), v);
const click        = (name) => userEvent.click(screen.getByRole('button', { name }));
const sentOtp      = () => API.post.mock.calls.some(([url]) => url === '/auth/otp/request/');

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });

describe('who gets the popup', () => {
  test('Get OTP for a number with no account — and no SMS is sent yet', async () => {
    serve();
    show();
    await typeMobile(NEW_NUMBER);
    await click('Get OTP');

    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('Create your free account')).toBeInTheDocument();
    expect(within(dialog).getByText(NEW_NUMBER)).toBeInTheDocument();
    expect(screen.queryByText(/Please create an account first/)).not.toBeInTheDocument();
    expect(sentOtp()).toBe(false);
  });

  test('Sign In with a number and OTP that match no account', async () => {
    serve();
    show();
    await typeMobile(NEW_NUMBER);
    await typePassword('123456');
    await click(/Sign In/);

    expect(await screen.findByRole('dialog')).toBeInTheDocument();
    // The login page does not also tell them their password is wrong.
    expect(screen.queryByText(/Invalid credentials|No account found/)).not.toBeInTheDocument();
  });

  test('Sign In with only a number, which is the usual first move of a new patient', async () => {
    serve();
    show();
    await typeMobile(NEW_NUMBER);
    await click(/Sign In/);

    expect(await screen.findByRole('dialog')).toBeInTheDocument();
    expect(API.post).not.toHaveBeenCalledWith('/auth/login/', expect.anything());
  });

  test('a wrong OTP for a real account is just a wrong OTP', async () => {
    serve();
    show();
    await typeMobile(KNOWN_NUMBER);
    await typePassword('000000');
    await click(/Sign In/);

    expect(await screen.findByText('Invalid credentials.')).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('a known number with no OTP still gets the old prompt, not the popup', async () => {
    serve();
    show();
    await typeMobile(KNOWN_NUMBER);
    await click(/Sign In/);

    expect(await screen.findByText('Enter your mobile and OTP')).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('a half-typed number is never offered an account', async () => {
    serve();
    show();
    await typeMobile('91234');
    await click(/Sign In/);

    expect(await screen.findByText('Enter your mobile and OTP')).toBeInTheDocument();
    expect(API.post).not.toHaveBeenCalledWith('/auth/check-mobile/', expect.anything());
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('if the account check itself fails, the login error stands', async () => {
    serve();
    API.post.mockImplementation((url) => (url === '/auth/check-mobile/'
      ? Promise.reject(new Error('network'))
      : rejection(401, { message: 'No account found with this mobile.' })));
    show();
    await typeMobile(NEW_NUMBER);
    await typePassword('123456');
    await click(/Sign In/);

    expect(await screen.findByText('No account found with this mobile.')).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });
});

describe('the three questions', () => {
  async function openPopup() {
    serve();
    show();
    await typeMobile(NEW_NUMBER);
    await click('Get OTP');
    return screen.findByRole('dialog');
  }

  test('name, then the OTP, then a password — and the patient lands signed in', async () => {
    await openPopup();

    await userEvent.type(screen.getByLabelText('Your full name'), 'Rahul Kumar');
    await click('Send OTP →');
    expect(API.post).toHaveBeenCalledWith('/auth/otp/request/', { mobile: NEW_NUMBER });

    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '123456');
    await click('Verify →');

    await userEvent.type(await screen.findByLabelText('Password'), 'Test@1234');
    await click('Create my account →');

    // Same body the register page sends, OTP proof included.
    expect(API.post).toHaveBeenCalledWith('/auth/register/', {
      name: 'Rahul Kumar', mobile: NEW_NUMBER, password: 'Test@1234', otp_token: 'proof',
    });
    expect(await screen.findByText('doctors page')).toBeInTheDocument();
    expect(localStorage.getItem('access')).toBe('acc');
    expect(localStorage.getItem('refresh')).toBe('ref');
    expect(JSON.parse(localStorage.getItem('user')).name).toBe('Rahul Kumar');
  });

  test('a name with digits is refused before any SMS is sent', async () => {
    await openPopup();
    await userEvent.type(screen.getByLabelText('Your full name'), 'R2D2');
    await click('Send OTP →');

    expect(await screen.findByRole('alert')).toHaveTextContent('Enter your full name');
    expect(sentOtp()).toBe(false);
  });

  test('a wrong OTP shows the server\'s reason and stays on the OTP step', async () => {
    await openPopup();
    await userEvent.type(screen.getByLabelText('Your full name'), 'Rahul Kumar');
    await click('Send OTP →');
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '000000');
    await click('Verify →');

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid or expired OTP.');
    expect(screen.getByLabelText('6-digit OTP')).toBeInTheDocument();
    expect(API.post).not.toHaveBeenCalledWith('/auth/register/', expect.anything());
  });

  test('an all-numeric password is refused before the request', async () => {
    await openPopup();
    await userEvent.type(screen.getByLabelText('Your full name'), 'Rahul Kumar');
    await click('Send OTP →');
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '123456');
    await click('Verify →');
    await userEvent.type(await screen.findByLabelText('Password'), '123456');
    await click('Create my account →');

    expect(await screen.findByRole('alert')).toHaveTextContent('cannot be entirely numbers');
    expect(API.post).not.toHaveBeenCalledWith('/auth/register/', expect.anything());
  });

  test('the server\'s password rejection is shown, not a generic failure', async () => {
    serve({ registerError: { status: 400, data: { password: ['This password is too common.'] } } });
    show();
    await typeMobile(NEW_NUMBER);
    await click('Get OTP');
    await screen.findByRole('dialog');
    await userEvent.type(screen.getByLabelText('Your full name'), 'Rahul Kumar');
    await click('Send OTP →');
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '123456');
    await click('Verify →');
    await userEvent.type(await screen.findByLabelText('Password'), 'Password1');
    await click('Create my account →');

    expect(await screen.findByRole('alert')).toHaveTextContent('This password is too common.');
    expect(localStorage.getItem('access')).toBeNull();
  });

  test('a 429 on the OTP request shows the wait and counts it down', async () => {
    serve({ otpRequestError: { status: 429, data: { message: 'Wait 60 seconds before requesting again.' } } });
    show();
    await typeMobile(NEW_NUMBER);
    await click('Get OTP');
    await screen.findByRole('dialog');
    await userEvent.type(screen.getByLabelText('Your full name'), 'Rahul Kumar');
    await click('Send OTP →');

    expect(await screen.findByRole('alert')).toHaveTextContent('Wait 60 seconds');
    expect(screen.getByRole('button', { name: /Wait 60s/ })).toBeDisabled();
  });
});

describe('OTP only', () => {
  test('no password box, no Forgot Password, no Google button — only the OTP', () => {
    serve();
    show();
    expect(screen.queryByLabelText(/password/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/forgot password/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /show password/i })).not.toBeInTheDocument();
    expect(screen.queryByTestId('google-signin')).not.toBeInTheDocument();
    expect(screen.getByLabelText('OTP')).toHaveAttribute('inputmode', 'numeric');
  });

  test('the OTP box takes digits only, six at most, even from a paste', async () => {
    serve();
    show();
    fireEvent.change(screen.getByLabelText('OTP'), { target: { value: '12ab34-5678' } });
    expect(screen.getByLabelText('OTP')).toHaveValue('123456');
  });
});

describe('getting out of it', () => {
  test('"Wrong number?" closes the popup and puts the cursor back on the number', async () => {
    serve();
    show();
    await typeMobile(NEW_NUMBER);
    await click('Get OTP');
    await screen.findByRole('dialog');
    await click('Wrong number? Change it');

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByLabelText('Mobile Number')).toHaveFocus();
    expect(screen.getByLabelText('Mobile Number')).toHaveValue(NEW_NUMBER);
  });

  test('Escape closes it, and the page scrolls again', async () => {
    serve();
    show();
    await typeMobile(NEW_NUMBER);
    await click('Get OTP');
    await screen.findByRole('dialog');
    expect(document.body.style.overflow).toBe('hidden');

    await userEvent.keyboard('{Escape}');
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(document.body.style.overflow).not.toBe('hidden');
  });
});
