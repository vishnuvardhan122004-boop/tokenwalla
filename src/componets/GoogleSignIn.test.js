/**
 * Continue with Google on the website (GoogleSignIn + GoogleMobilePrompt).
 *
 * Google's script is stubbed as window.google, so nothing loads from Google.
 * These hold: no button without a client ID (so this can merge before the
 * Google Cloud client exists), a linked account signs straight in, and a new
 * one is asked for a mobile + OTP — with no SMS until they tap Send OTP — and
 * then linked through /auth/google/link/ with the OTP proof.
 */
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import GoogleSignIn from './GoogleSignIn';

jest.mock('../services/api', () => ({ __esModule: true, default: { post: jest.fn() } }));

const CLIENT_ID = 'web-client.apps.googleusercontent.com';
const SIGNED_IN = { user: { id: 7, name: 'Rahul', mobile: '9876543210' }, access: 'acc', refresh: 'ref' };
const rejection = (status, data) => Promise.reject({ response: { status, data } });

let googleCallback;
let initialize;
let renderButton;

beforeEach(() => {
  jest.clearAllMocks();
  process.env.REACT_APP_GOOGLE_CLIENT_ID = CLIENT_ID;
  initialize = jest.fn(({ callback }) => { googleCallback = callback; });
  renderButton = jest.fn();
  window.google = { accounts: { id: { initialize, renderButton } } };
});

afterEach(() => {
  delete process.env.REACT_APP_GOOGLE_CLIENT_ID;
  delete window.google;
});

async function showAndCredential(onSignedIn = jest.fn()) {
  render(<GoogleSignIn onSignedIn={onSignedIn} />);
  await waitFor(() => expect(renderButton).toHaveBeenCalled());
  await act(async () => { await googleCallback({ credential: 'google.id.token' }); });
  return onSignedIn;
}

test('renders nothing and loads nothing without a client ID', () => {
  delete process.env.REACT_APP_GOOGLE_CLIENT_ID;
  const { container } = render(<GoogleSignIn onSignedIn={jest.fn()} />);
  expect(container).toBeEmptyDOMElement();
  expect(initialize).not.toHaveBeenCalled();
});

test("initialises Google's button with our client ID", async () => {
  render(<GoogleSignIn onSignedIn={jest.fn()} />);
  await waitFor(() => expect(renderButton).toHaveBeenCalled());
  expect(initialize).toHaveBeenCalledWith(expect.objectContaining({ client_id: CLIENT_ID }));
  expect(renderButton.mock.calls[0][1]).toEqual(expect.objectContaining({ text: 'continue_with' }));
});

test('a linked Google account signs straight in', async () => {
  API.post.mockResolvedValueOnce({ data: SIGNED_IN });
  const onSignedIn = await showAndCredential();
  expect(API.post).toHaveBeenCalledWith('/auth/google/', { credential: 'google.id.token' });
  expect(onSignedIn).toHaveBeenCalledWith(SIGNED_IN);
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});

test('a server refusal is shown, not swallowed', async () => {
  API.post.mockImplementationOnce(() => rejection(403, { message: 'Account blocked. Contact support.' }));
  const onSignedIn = await showAndCredential();
  expect(await screen.findByRole('alert')).toHaveTextContent('Account blocked');
  expect(onSignedIn).not.toHaveBeenCalled();
});

test('on the hospital page an unknown account gets a message, never the sign-up popup', async () => {
  API.post.mockResolvedValueOnce({ data: { needs_mobile: true, link_token: 'LINK', name: 'Rahul', email: 'r@gmail.com' } });
  render(<GoogleSignIn audience="hospital" onSignedIn={jest.fn()} />);
  await waitFor(() => expect(renderButton).toHaveBeenCalled());
  await act(async () => { await googleCallback({ credential: 'google.id.token' }); });
  expect(await screen.findByRole('alert')).toHaveTextContent('isn\'t linked to a hospital yet');
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});

describe('a new Google account', () => {
  function serve({ verified = true, linkError } = {}) {
    API.post.mockImplementation((url, body) => {
      switch (url) {
        case '/auth/google/':
          return Promise.resolve({ data: {
            needs_mobile: true, link_token: 'LINK', name: 'Rahul Kumar', email: 'rahul@gmail.com',
          } });
        case '/auth/otp/request/':
          return Promise.resolve({ data: { message: 'OTP sent.' } });
        case '/auth/otp/verify/':
          return verified
            ? Promise.resolve({ data: { verified: true, otp_token: 'PROOF' } })
            : rejection(400, { message: 'Invalid or expired OTP.', verified: false });
        case '/auth/google/link/':
          return linkError ? rejection(linkError.status, linkError.data) : Promise.resolve({ data: SIGNED_IN });
        default:
          return Promise.reject(new Error(`unexpected ${url}`));
      }
    });
  }

  test('is asked for a mobile, and no SMS goes until Send OTP', async () => {
    serve();
    await showAndCredential();
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('Hi Rahul, add your mobile');
    expect(dialog).toHaveTextContent('rahul@gmail.com');
    expect(API.post).not.toHaveBeenCalledWith('/auth/otp/request/', expect.anything());
  });

  test('refuses a bad number without sending', async () => {
    serve();
    await showAndCredential();
    await userEvent.type(await screen.findByLabelText('Mobile number'), '12345');
    await userEvent.click(screen.getByRole('button', { name: /send otp/i }));
    expect(screen.getByRole('alert')).toHaveTextContent('valid 10-digit');
    expect(API.post).not.toHaveBeenCalledWith('/auth/otp/request/', expect.anything());
  });

  test('mobile + OTP links Google with the OTP proof and signs in', async () => {
    serve();
    const onSignedIn = await showAndCredential();
    await userEvent.type(await screen.findByLabelText('Mobile number'), '9876543210');
    await userEvent.click(screen.getByRole('button', { name: /send otp/i }));
    expect(API.post).toHaveBeenCalledWith('/auth/otp/request/', { mobile: '9876543210' });

    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '123456');
    await userEvent.click(screen.getByRole('button', { name: /verify & continue/i }));

    await waitFor(() => expect(onSignedIn).toHaveBeenCalledWith(SIGNED_IN));
    expect(API.post).toHaveBeenCalledWith('/auth/otp/verify/', { mobile: '9876543210', otp: '123456' });
    expect(API.post).toHaveBeenCalledWith('/auth/google/link/', {
      link_token: 'LINK', mobile: '9876543210', otp_token: 'PROOF',
    });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('a wrong OTP never reaches the link endpoint', async () => {
    serve({ verified: false });
    const onSignedIn = await showAndCredential();
    await userEvent.type(await screen.findByLabelText('Mobile number'), '9876543210');
    await userEvent.click(screen.getByRole('button', { name: /send otp/i }));
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '000000');
    await userEvent.click(screen.getByRole('button', { name: /verify & continue/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid or expired OTP');
    expect(API.post).not.toHaveBeenCalledWith('/auth/google/link/', expect.anything());
    expect(onSignedIn).not.toHaveBeenCalled();
  });

  test("a hospital number's refusal is shown in the popup", async () => {
    serve({ linkError: { status: 403, data: { message: 'This number belongs to a hospital account. Use Hospital Login instead.' } } });
    const onSignedIn = await showAndCredential();
    await userEvent.type(await screen.findByLabelText('Mobile number'), '9876543210');
    await userEvent.click(screen.getByRole('button', { name: /send otp/i }));
    await userEvent.type(await screen.findByLabelText('6-digit OTP'), '123456');
    await userEvent.click(screen.getByRole('button', { name: /verify & continue/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Use Hospital Login');
    expect(onSignedIn).not.toHaveBeenCalled();
  });

  test('closing the popup signs nobody in', async () => {
    serve();
    const onSignedIn = await showAndCredential();
    await userEvent.click(await screen.findByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(onSignedIn).not.toHaveBeenCalled();
  });
});
