/**
 * The hospital profile's "Google sign-in" card (backend: users/google_auth.py).
 *
 * Adding a staff Google account needs an OTP sent to the HOSPITAL's mobile, then
 * Google's account picker, and nothing is sent to /auth/google/identities/
 * before both. Removing one warns that its devices are signed out. Google's
 * script is stubbed as window.google, so nothing loads from Google.
 */
import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import GoogleStaffSignIn from './GoogleStaffSignIn';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), delete: jest.fn() },
}));

const CLIENT_ID = 'web-client.apps.googleusercontent.com';
const MOBILE = '9333300101';
const rejection = (status, data) => Promise.reject({ response: { status, data } });
const LINK = { id: 4, email: 'reception@gmail.com', created_at: '2026-11-01T10:00:00Z', last_used_at: null };

let googleCallback;
let renderButton;
let showToast;

beforeEach(() => {
  jest.clearAllMocks();
  process.env.REACT_APP_GOOGLE_CLIENT_ID = CLIENT_ID;
  localStorage.setItem('user', JSON.stringify({ id: 1, role: 'hospital', mobile: MOBILE }));
  googleCallback = undefined;
  renderButton = jest.fn();
  window.google = { accounts: { id: {
    initialize: jest.fn(({ callback }) => { googleCallback = callback; }),
    renderButton,
  } } };
  showToast = jest.fn();
  API.get.mockResolvedValue({ data: [] });
});

afterEach(() => {
  delete process.env.REACT_APP_GOOGLE_CLIENT_ID;
  delete window.google;
  localStorage.clear();
});

const show = () => render(<GoogleStaffSignIn showToast={showToast} />);

test('renders nothing and calls nothing without a client ID', () => {
  delete process.env.REACT_APP_GOOGLE_CLIENT_ID;
  const { container } = show();
  expect(container).toBeEmptyDOMElement();
  expect(API.get).not.toHaveBeenCalled();
});

test('lists the linked accounts', async () => {
  API.get.mockResolvedValue({ data: [LINK, { ...LINK, id: 5, email: 'doctor@gmail.com', last_used_at: '2026-11-05T09:00:00Z' }] });
  show();
  expect(await screen.findByText('reception@gmail.com')).toBeInTheDocument();
  expect(screen.getByText('doctor@gmail.com')).toBeInTheDocument();
  expect(screen.getByText(/Not used yet/)).toBeInTheDocument();
  expect(screen.getByText(/Last signed in/)).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/auth/google/identities/');
});

test('says so when there are none', async () => {
  show();
  expect(await screen.findByText('No Google accounts added yet.')).toBeInTheDocument();
});

describe('adding an account', () => {
  const serve = ({ verified = true, addError } = {}) => {
    API.post.mockImplementation((url) => {
      switch (url) {
        case '/auth/otp/request/': return Promise.resolve({ data: { message: 'OTP sent.' } });
        case '/auth/otp/verify/':
          return verified
            ? Promise.resolve({ data: { verified: true, otp_token: 'PROOF' } })
            : rejection(400, { message: 'Invalid or expired OTP.', verified: false });
        case '/auth/google/identities/':
          return addError ? rejection(addError.status, addError.data)
                          : Promise.resolve({ data: { id: 9, email: 'new@gmail.com' } });
        default: return Promise.reject(new Error(`unexpected ${url}`));
      }
    });
  };

  const toGooglePicker = async () => {
    await userEvent.click(await screen.findByRole('button', { name: /add a google account/i }));
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '123456');
    await userEvent.click(screen.getByRole('button', { name: 'Verify' }));
    await waitFor(() => expect(renderButton).toHaveBeenCalled());
  };

  test('sends no SMS until Add is tapped, and sends it to the hospital mobile', async () => {
    serve();
    show();
    await screen.findByText('No Google accounts added yet.');
    expect(API.post).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: /add a google account/i }));
    expect(API.post).toHaveBeenCalledWith('/auth/otp/request/', { mobile: MOBILE });
    expect(await screen.findByText(MOBILE)).toBeInTheDocument();
  });

  test('OTP, then the Google account, then the link is saved with the OTP proof', async () => {
    serve();
    show();
    await toGooglePicker();
    expect(API.post).toHaveBeenCalledWith('/auth/otp/verify/', { mobile: MOBILE, otp: '123456' });
    expect(API.post).not.toHaveBeenCalledWith('/auth/google/identities/', expect.anything());

    API.get.mockResolvedValue({ data: [{ ...LINK, email: 'new@gmail.com' }] });
    await act(async () => { await googleCallback({ credential: 'google.id.token' }); });

    expect(API.post).toHaveBeenCalledWith('/auth/google/identities/',
      { credential: 'google.id.token', otp_token: 'PROOF' });
    expect(showToast).toHaveBeenCalledWith('new@gmail.com can now sign in with Google.');
    expect(await screen.findByText('new@gmail.com')).toBeInTheDocument();
    expect(screen.queryByLabelText('6-digit OTP')).not.toBeInTheDocument();
  });

  test('a wrong OTP never reaches Google or the link endpoint', async () => {
    serve({ verified: false });
    show();
    await userEvent.click(await screen.findByRole('button', { name: /add a google account/i }));
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '000000');
    await userEvent.click(screen.getByRole('button', { name: 'Verify' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid or expired OTP');
    expect(renderButton).not.toHaveBeenCalled();
    expect(API.post).not.toHaveBeenCalledWith('/auth/google/identities/', expect.anything());
  });

  test('a refusal from the server is shown', async () => {
    serve({ addError: { status: 409, data: { message: 'This Google account is already linked to a different TokenWalla account.' } } });
    show();
    await toGooglePicker();
    await act(async () => { await googleCallback({ credential: 'x' }); });
    expect(await screen.findByRole('alert')).toHaveTextContent('already linked to a different');
    expect(showToast).not.toHaveBeenCalled();
  });

  test('cancel closes the flow', async () => {
    serve();
    show();
    await userEvent.click(await screen.findByRole('button', { name: /add a google account/i }));
    await userEvent.click(await screen.findByRole('button', { name: 'Cancel' }));
    expect(screen.queryByLabelText('6-digit OTP')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /add a google account/i })).toBeInTheDocument();
  });
});

describe('removing an account', () => {
  beforeEach(() => {
    API.get.mockResolvedValue({ data: [LINK] });
    API.delete.mockResolvedValue({ data: { removed: true, signed_out: 1 } });
  });

  test('confirms, warns about the sign-out, deletes that link, reloads', async () => {
    const confirm = jest.spyOn(window, 'confirm').mockReturnValue(true);
    show();
    await userEvent.click(await screen.findByRole('button', { name: 'Remove reception@gmail.com' }));
    expect(confirm.mock.calls[0][0]).toMatch(/signed out/);
    expect(API.delete).toHaveBeenCalledWith('/auth/google/identities/4/');
    await waitFor(() => expect(showToast).toHaveBeenCalledWith('reception@gmail.com removed.'));
    expect(API.get).toHaveBeenCalledTimes(2);
    confirm.mockRestore();
  });

  test('does nothing if the confirmation is declined', async () => {
    const confirm = jest.spyOn(window, 'confirm').mockReturnValue(false);
    show();
    await userEvent.click(await screen.findByRole('button', { name: 'Remove reception@gmail.com' }));
    expect(API.delete).not.toHaveBeenCalled();
    confirm.mockRestore();
  });

  test('a failure is toasted as an error', async () => {
    const confirm = jest.spyOn(window, 'confirm').mockReturnValue(true);
    API.delete.mockImplementation(() => rejection(500, { message: 'Boom' }));
    show();
    await userEvent.click(await screen.findByRole('button', { name: 'Remove reception@gmail.com' }));
    await waitFor(() => expect(showToast).toHaveBeenCalledWith('Boom', 'error'));
    confirm.mockRestore();
  });
});
