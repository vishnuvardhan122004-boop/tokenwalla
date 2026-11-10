/**
 * ROADMAP 69: the "who is at the desk?" bar. Hidden with no extra staff; a PIN
 * is checked by the server and the token it returns is handed to the parent,
 * which sends it with Complete.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import DeskStaffBar from './DeskStaffBar';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const STAFF = [{ id: 8, name: 'Sita', active: true }, { id: 9, name: 'Old', active: false }];

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
});

test('renders nothing when the hospital has no extra staff', async () => {
  API.get.mockResolvedValue({ data: [] });
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} />);
  await new Promise((r) => setTimeout(r, 0));
  expect(screen.queryByTestId('desk-bar')).toBeNull();
});

test('an older server (non-list answer) shows nothing and does not crash', async () => {
  API.get.mockResolvedValue({ data: { queue: [] } });
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} />);
  await new Promise((r) => setTimeout(r, 0));
  expect(screen.queryByTestId('desk-bar')).toBeNull();
});

test('picking a person and the right PIN hands the token to the parent; inactive people are not offered', async () => {
  API.get.mockResolvedValue({ data: STAFF });
  API.post.mockResolvedValue({ data: { token: 'tok123', name: 'Sita' } });
  const onToken = jest.fn();
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={onToken} />);
  expect(await screen.findByText('Main desk')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  expect(screen.queryByRole('button', { name: 'Old' })).toBeNull();
  await userEvent.click(screen.getByRole('button', { name: 'Sita' }));
  await userEvent.type(screen.getByLabelText(/PIN for Sita/), '1234');
  await userEvent.click(screen.getByRole('button', { name: 'Start' }));
  expect(API.post).toHaveBeenCalledWith('/hospitals/3/staff/8/pin/', { pin: '1234' });
  await waitFor(() => expect(onToken).toHaveBeenCalledWith('tok123'));
  expect(await screen.findByText('Sita')).toBeInTheDocument();
});

test('a wrong PIN shows the server message and gives no token', async () => {
  API.get.mockResolvedValue({ data: STAFF });
  API.post.mockRejectedValue({ response: { data: { message: 'Wrong PIN.' } } });
  const onToken = jest.fn();
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={onToken} />);
  await screen.findByText('Main desk');
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  await userEvent.click(screen.getByRole('button', { name: 'Sita' }));
  await userEvent.type(screen.getByLabelText(/PIN for Sita/), '0000');
  await userEvent.click(screen.getByRole('button', { name: 'Start' }));
  expect(await screen.findByText('Wrong PIN.')).toBeInTheDocument();
  expect(onToken).not.toHaveBeenCalled();
});

test('with no extra staff it still offers "+ Add desk staff", which opens the manager', async () => {
  API.get.mockResolvedValue({ data: [] });
  const onManage = jest.fn();
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} onManage={onManage} />);
  await userEvent.click(await screen.findByRole('button', { name: '+ Add desk staff' }));
  expect(onManage).toHaveBeenCalled();
});

test('with staff the bar has a "Manage staff" link', async () => {
  API.get.mockResolvedValue({ data: STAFF });
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} onManage={jest.fn()} />);
  expect(await screen.findByRole('button', { name: 'Manage staff' })).toBeInTheDocument();
});
