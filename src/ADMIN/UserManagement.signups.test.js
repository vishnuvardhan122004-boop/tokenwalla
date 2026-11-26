import { render, screen, within, fireEvent, waitFor } from '@testing-library/react';
import API from '../services/api';
import UserManagement from './UserManagement';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), patch: jest.fn(), delete: jest.fn() } }));

const user = (id, extra = {}) => ({
  id, name: `User ${id}`, mobile: `90000000${id}`.slice(0, 10), role: 'patient', status: 'active',
  booking_count: 0, promo_count: 0, date_joined: '2026-11-26T06:30:00+00:00', ...extra,
});
const SUMMARY = { registered: 12, booked: 3, promo_users: 2, promo_bookings: 5, by_role: { patient: 12 } };

const serve = (data) => API.get.mockResolvedValue({ data });
const lastUrl = () => API.get.mock.calls[API.get.mock.calls.length - 1][0];
const stat = label => screen.getByText(label, { exact: false }).closest('.um-stat');

beforeEach(() => jest.clearAllMocks());

test('the cards show who signed up, how many booked and how many used a promo code', async () => {
  serve({ count: 1, results: [user(1)], summary: SUMMARY });
  render(<UserManagement />);
  await screen.findByText('User 1');
  expect(within(stat('Signed up')).getByText('12')).toBeInTheDocument();
  expect(within(stat('Booked at least once')).getByText('3')).toBeInTheDocument();
  expect(stat('Booked at least once')).toHaveTextContent('(25%)');
  expect(within(stat('Used a promo code')).getByText('2')).toBeInTheDocument();
  expect(within(stat('Bookings with a promo code')).getByText('5')).toBeInTheDocument();
});

test('each period button asks the server for that period', async () => {
  serve({ count: 1, results: [user(1)], summary: SUMMARY });
  render(<UserManagement />);
  await screen.findByText('User 1');
  expect(lastUrl()).not.toContain('joined=');
  for (const [label, key] of [['Today', 'today'], ['Yesterday', 'yesterday'],
                              ['Last 7 days', '7d'], ['This month', 'month']]) {
    fireEvent.click(screen.getByRole('button', { name: label }));
    await waitFor(() => expect(lastUrl()).toContain(`joined=${key}`));
  }
  fireEvent.click(screen.getByRole('button', { name: 'All time' }));
  await waitFor(() => expect(lastUrl()).not.toContain('joined='));
});

test('the role buttons, Shop included, go to the server so the counts follow them', async () => {
  serve({ count: 1, results: [user(1)], summary: SUMMARY });
  render(<UserManagement />);
  await screen.findByText('User 1');
  fireEvent.click(screen.getByRole('button', { name: 'Shop' }));
  await waitFor(() => expect(lastUrl()).toContain('role=shop'));
});

test('each row shows when they joined and how many bookings used a promo code', async () => {
  serve({ count: 1, results: [user(1, { booking_count: 4, promo_count: 2 })], summary: SUMMARY });
  render(<UserManagement />);
  const row = (await screen.findByText('User 1')).closest('tr');
  expect(screen.getByRole('columnheader', { name: 'Joined' })).toBeInTheDocument();
  expect(screen.getByRole('columnheader', { name: 'Promo' })).toBeInTheDocument();
  expect(within(row).getByText('26 Nov 2026')).toBeInTheDocument();
  expect(row.querySelector('td[data-label="Promo"]')).toHaveTextContent('2');
  expect(row.querySelector('td[data-label="Bookings"]')).toHaveTextContent('4');
});

test('an admin has no Block button; one blocked before can still be activated', async () => {
  serve({ count: 2, summary: SUMMARY, results: [
    user(1, { name: 'Boss', role: 'admin' }),
    user(2, { name: 'Old Boss', role: 'admin', status: 'blocked' }),
  ] });
  render(<UserManagement />);
  const boss = (await screen.findByText('Boss')).closest('tr');
  expect(within(boss).queryByRole('button')).toBeNull();
  const old = screen.getByText('Old Boss').closest('tr');
  expect(within(old).getByRole('button', { name: 'Activate' })).toBeInTheDocument();
});

test('says when only the newest accounts are listed', async () => {
  serve({ count: 812, results: [user(1), user(2)], summary: SUMMARY });
  render(<UserManagement />);
  expect(await screen.findByText(/showing the newest 2 of 812/)).toBeInTheDocument();
});

test('an older server without the counts shows no period buttons', async () => {
  serve({ count: 1, results: [user(1)] });
  render(<UserManagement />);
  await screen.findByText('User 1');
  expect(screen.queryByRole('button', { name: 'Today' })).toBeNull();
  expect(screen.queryByText('Signed up')).toBeNull();
});
