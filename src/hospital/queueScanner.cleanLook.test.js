/**
 * ROADMAP 89 slice 3: a cleaner hospital queue and scanner (display only).
 * Tinted section headers, one blue day filter, no per-card Scan button, the
 * reward card popping in centred, 44px taps in the "Who handled" popup,
 * StaffManager styled on its own, and no emoji rows in the scanner.
 */
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';
import QRScanner from './QRScanner';
import RewardCard from './RewardCard';
import DeskPicker from './DeskPicker';
import StaffManager from './StaffManager';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const pad = (n) => String(n).padStart(2, '0');
const d = new Date();
const TODAY = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const row = (id, name, status) => ({
  id, token: `TW-${id}`, status, date: TODAY, slot: '10:00 AM', doctor: 1,
  doctor_name: 'Dr. Kumar', user_name: name, patient_name: name, patient_mobile: '9800000003',
});
const QUEUE = {
  waiting: [row(1, 'Asha', 'CONFIRMED')], onHold: [row(2, 'Bina', 'ON_HOLD')],
  inProgress: [row(3, 'Chitra', 'IN_PROGRESS')], completed: [row(4, 'Devi', 'COMPLETED')],
};
const EMOJI = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2713}]/u;

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });

const renderQueue = async () => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: QUEUE });
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await screen.findByText('Asha');
};

test('the four section headers are tinted, not solid colour blocks', async () => {
  await renderQueue();
  const SOLID = /\bbg-(warning|info|secondary|success)(?![-\w])|\btext-white\b/;
  for (const label of [/Waiting \(1\)/, /In Progress \(1\)/, /On Hold \(1\)/, /Completed \(1\)/]) {
    const header = screen.getByText(label).closest('.card-header');
    expect(header.className).toMatch(/-subtle\b/);
    expect(header.className).not.toMatch(SOLID);
  }
});

test('Today, Tomorrow and All are one blue', async () => {
  await renderQueue();
  for (const name of [/Today/, /Tomorrow/, /^All/]) {
    const btn = screen.getAllByRole('button', { name }).find((b) => b.closest('.tw-dayfilter'));
    expect(btn.className).toMatch(/\bbtn-(outline-)?primary\b/);
  }
});

test('a waiting card has Call, Hold and Reschedule, and no Scan button', async () => {
  await renderQueue();
  const card = screen.getByText('Asha').closest('.border.rounded');
  expect(within(card).getByRole('button', { name: /Call Patient/ })).toBeInTheDocument();
  expect(within(card).getByRole('button', { name: /Hold/ })).toBeInTheDocument();
  expect(within(card).getByRole('button', { name: /Reschedule/ })).toBeInTheDocument();
  expect(within(card).queryByRole('button', { name: /^Scan$/ })).toBeNull();
});

test("the reward card's pop never animates transform (it would undo the centring)", () => {
  const { container } = render(<RewardCard today={{ name: 'Lata', count: 1, amount: 7 }} />);
  const css = container.querySelector('style').textContent;
  const keyframes = css.match(/@keyframes tw-reward-pop\{.*?\}\}/)[0];
  expect(keyframes).toMatch(/scale:/);
  expect(keyframes).not.toMatch(/transform/);
});

test('every button in the "Who handled" popup is a 44px tap', () => {
  render(<DeskPicker hospitalId={1} staff={[{ id: 8, name: 'Sita' }]} onPick={() => {}} onCancel={() => {}} />);
  const box = screen.getByRole('dialog', { name: 'Who handled this patient' });
  for (const btn of within(box).getAllByRole('button')) expect(btn).toHaveStyle({ minHeight: '44px' });
});

test('StaffManager is its own card and its table scrolls on a phone', async () => {
  API.get.mockResolvedValue({ data: [{ id: 8, name: 'Sita', upi: 'sita@ok', phone: '9222222222', active: true }] });
  render(<StaffManager hospitalId={3} />);
  await screen.findByText('Sita');
  const box = screen.getByTestId('staff-manager');
  expect(box.className).not.toMatch(/hp-staff/);
  expect(box.className).toMatch(/\bborder\b/);
  expect(screen.getByRole('table').parentElement).toHaveClass('table-responsive');
});

test("the scanner's screens and result card carry no emoji", async () => {
  API.get.mockResolvedValue({ data: { valid: true, already_done: false, booking: {
    token: 'TW-1', status: 'CONFIRMED', date: '2099-01-01', slot: '09:00 AM', patient_name: 'Ravi',
    hospital_name: 'City Hospital', amount: 0, earns_incentive: false,
  } } });
  const { container } = render(<QRScanner />);
  expect(container.textContent).not.toMatch(EMOJI);
  await userEvent.type(screen.getByLabelText('Enter Booking Token'), 'TW-1');
  await userEvent.click(screen.getByRole('button', { name: 'Verify' }));
  expect(await screen.findByText('Booking Verified')).toBeInTheDocument();
  expect(screen.getByText('City Hospital')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Mark as In Consultation' })).toBeInTheDocument();
  expect(container.textContent).not.toMatch(EMOJI);
});
