/**
 * The hospital profile's "Signed-in devices" card (backend: users/sessions.py).
 *
 * A hospital is one shared login. This card is the only way staff can see which
 * tablets and phones still hold it and sign the others out, so the guards here
 * are: the current device is marked and can't sign itself out from a row, each
 * row's button hits ITS session's revoke endpoint, the list reloads afterwards,
 * and "sign out all others" only appears when there is someone else to sign out.
 */
import { render, screen, within, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import SignedInDevices from './SignedInDevices';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn() },
}));

// Offsets from now, never fixed dates — this suite must not rot.
const ago = (mins) => new Date(Date.now() - mins * 60000).toISOString();

const THIS  = { id: 'aaa', device: 'Chrome on Windows', ip: '49.37.1.2', created_at: ago(3000), last_seen_at: ago(1),   current: true };
const PHONE = { id: 'bbb', device: 'Pixel 7',           ip: null,        created_at: ago(9000), last_seen_at: ago(125), current: false };
const OLD   = { id: 'ccc', device: '',                  ip: null,        created_at: ago(9000), last_seen_at: ago(4400), current: false };

let showToast;
const renderCard = async (sessions) => {
  API.get.mockResolvedValue({ data: sessions });
  render(<SignedInDevices showToast={showToast} />);
  await screen.findByText(/signed in to this account|no signed-in devices/i);
};
const row = (text) => screen.getByText(text).closest('li');

beforeEach(() => {
  jest.clearAllMocks();
  showToast = jest.fn();
  jest.spyOn(window, 'confirm').mockReturnValue(true);
});
afterEach(() => window.confirm.mockRestore());

test('lists every session, marks this device, and offers no row sign-out for it', async () => {
  await renderCard([THIS, PHONE, OLD]);
  expect(API.get).toHaveBeenCalledWith('/auth/sessions/');
  expect(screen.getByText('3 devices signed in to this account')).toBeInTheDocument();

  const mine = row('Chrome on Windows');
  expect(within(mine).getByText('This device')).toBeInTheDocument();
  expect(within(mine).getByText(/Active now/)).toBeInTheDocument();
  expect(within(mine).queryByRole('button')).toBeNull();

  expect(within(row('Pixel 7')).getByText(/Active 2 h ago/)).toBeInTheDocument();
  expect(within(row('Pixel 7')).queryByText('This device')).toBeNull();
  // A blank label falls back rather than rendering an empty row.
  expect(within(row('Unknown device')).getByText(/Active 3 days ago/)).toBeInTheDocument();

  expect(screen.getAllByRole('button', { name: /^Sign out (?!all)/ })).toHaveLength(2);
});

test('signing a device out confirms, revokes that session, and reloads the list', async () => {
  await renderCard([THIS, PHONE, OLD]);
  API.post.mockResolvedValue({ data: { revoked: 1 } });
  API.get.mockResolvedValue({ data: [THIS, OLD] });

  userEvent.click(screen.getByRole('button', { name: 'Sign out Pixel 7' }));

  expect(window.confirm).toHaveBeenCalledWith(expect.stringContaining('Sign out Pixel 7?'));
  await waitFor(() => expect(API.post).toHaveBeenCalledWith('/auth/sessions/bbb/revoke/'));
  await screen.findByText('2 devices signed in to this account');
  expect(screen.queryByText('Pixel 7')).toBeNull();
  expect(API.get).toHaveBeenCalledTimes(2);
  expect(showToast).toHaveBeenCalledWith('Pixel 7 signed out.');
});

test('a declined confirm sends nothing', async () => {
  await renderCard([THIS, PHONE]);
  window.confirm.mockReturnValue(false);
  userEvent.click(screen.getByRole('button', { name: 'Sign out Pixel 7' }));
  expect(API.post).not.toHaveBeenCalled();
});

test('a failed sign-out shows the server message', async () => {
  await renderCard([THIS, PHONE]);
  API.post.mockRejectedValue({ response: { status: 404, data: { message: 'Device not found or already signed out.' } } });
  userEvent.click(screen.getByRole('button', { name: 'Sign out Pixel 7' }));
  await waitFor(() => expect(showToast).toHaveBeenCalledWith('Device not found or already signed out.', 'error'));
});

test('one session: singular count and no "sign out all other devices"', async () => {
  await renderCard([THIS]);
  expect(screen.getByText('1 device signed in to this account')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /all other devices/i })).toBeNull();
});

test('"sign out all other devices" revokes the others and reloads', async () => {
  await renderCard([THIS, PHONE, OLD]);
  API.post.mockResolvedValue({ data: { revoked: 2 } });
  API.get.mockResolvedValue({ data: [THIS] });

  userEvent.click(screen.getByRole('button', { name: 'Sign out all other devices' }));

  await waitFor(() => expect(API.post).toHaveBeenCalledWith('/auth/sessions/revoke-others/'));
  await screen.findByText('1 device signed in to this account');
  expect(showToast).toHaveBeenCalledWith('All other devices signed out.');
});

test('a failed load says so instead of spinning forever', async () => {
  API.get.mockRejectedValue(new Error('network'));
  render(<SignedInDevices showToast={showToast} />);
  expect(await screen.findByText('Could not load signed-in devices.')).toBeInTheDocument();
});
