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
  expect(await screen.findByText('not signed in')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Sign in with PIN' }));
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
  await screen.findByText('not signed in');
  await userEvent.click(screen.getByRole('button', { name: 'Sign in with PIN' }));
  await userEvent.click(screen.getByRole('button', { name: 'Sita' }));
  await userEvent.type(screen.getByLabelText(/PIN for Sita/), '0000');
  await userEvent.click(screen.getByRole('button', { name: 'Start' }));
  expect(await screen.findByText('Wrong PIN.')).toBeInTheDocument();
  expect(onToken).not.toHaveBeenCalled();
});

test('with no extra staff it still offers "+ Add staff", which opens the manager', async () => {
  API.get.mockResolvedValue({ data: [] });
  const onManage = jest.fn();
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} onManage={onManage} />);
  await userEvent.click(await screen.findByRole('button', { name: '+ Add staff' }));
  expect(onManage).toHaveBeenCalled();
});

test('with staff the bar has a "Manage staff" link', async () => {
  API.get.mockResolvedValue({ data: STAFF });
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} onManage={jest.fn()} />);
  expect(await screen.findByRole('button', { name: 'Manage staff' })).toBeInTheDocument();
});

test('signed in, "My earnings" posts the desk token and shows only that person\'s figures', async () => {
  sessionStorage.setItem('tw_desk_3', JSON.stringify({ id: 8, name: 'Sita', token: 'tok123' }));
  API.get.mockResolvedValue({ data: STAFF });
  API.post.mockResolvedValue({ data: {
    name: 'Sita', enabled: true, per_booking: '7.00', upi_set: false, month_count: 2,
    month_amount: '14.00', unpaid_amount: '14.00', paid_total: '7.00',
    today_count: 3, today_amount: '21.00',
    daily: [{ date: '2026-11-09', count: 2, amount: '14.00' }],
    payments: [{ paid_at: '2026-11-01T10:00:00Z', utr: 'UTR9', count: 1, amount: '7.00' }],
  } });
  render(<DeskStaffBar hospitalId={3} token="tok123" onToken={jest.fn()} />);
  await userEvent.click(await screen.findByRole('button', { name: 'My earnings' }));
  expect(API.post).toHaveBeenCalledWith('/hospitals/3/staff/me/', { token: 'tok123' });
  const box = await screen.findByTestId('my-earnings');
  expect(box).toHaveTextContent('₹14.00');
  expect(box).toHaveTextContent('2 bookings');
  // today is live, not waiting for the nightly ledger
  expect(screen.getByTestId('my-earnings-today')).toHaveTextContent('Today: 3 bookings · ₹21.00');
  expect(screen.getByText(/UTR UTR9/)).toBeInTheDocument();
  expect(screen.getByText(/No UPI saved for you yet/)).toBeInTheDocument();
});

test('no "My earnings" button for the main desk', async () => {
  API.get.mockResolvedValue({ data: STAFF });
  render(<DeskStaffBar hospitalId={3} token={undefined} onToken={jest.fn()} />);
  await screen.findByText('not signed in');
  expect(screen.queryByRole('button', { name: 'My earnings' })).toBeNull();
});

test('My earnings has period chips: Today first, then 7 days, This month and All', async () => {
  sessionStorage.setItem('tw_desk_3', JSON.stringify({ id: 8, name: 'Sita', token: 'tok123' }));
  API.get.mockResolvedValue({ data: STAFF });
  API.post.mockResolvedValue({ data: {
    name: 'Sita', enabled: true, per_booking: '7.00', upi_set: true, month_count: 2,
    month_amount: '14.00', unpaid_amount: '14.00', paid_total: '7.00', daily: [], payments: [],
    periods: {
      today: { count: 3, amount: '21.00' }, week: { count: 5, amount: '35.00' },
      month: { count: 9, amount: '63.00' }, all: { count: 20, amount: '140.00' },
    },
  } });
  render(<DeskStaffBar hospitalId={3} token="tok123" onToken={jest.fn()} />);
  await userEvent.click(await screen.findByRole('button', { name: 'My earnings' }));
  const tile = await screen.findByTestId('my-earnings-period');
  expect(tile).toHaveTextContent('Today');
  expect(tile).toHaveTextContent('₹21.00');
  expect(tile).toHaveTextContent('3 bookings');
  await userEvent.click(screen.getByRole('button', { name: '7 days' }));
  expect(screen.getByTestId('my-earnings-period')).toHaveTextContent('₹35.00');
  await userEvent.click(screen.getByRole('button', { name: 'All' }));
  expect(screen.getByTestId('my-earnings-period')).toHaveTextContent('20 bookings');  // The server counts a reward the moment it's done (ROADMAP 85d): never "overnight".
  expect(screen.getByTestId('my-earnings-note'))
    .toHaveTextContent('Updates as soon as a patient is done. Paid goes up when TokenWalla sends the money.');
  expect(screen.queryByText(/overnight/)).toBeNull();
});
