import { render, screen, waitForElementToBeRemoved, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import QRScanner from './QRScanner';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn() },
  logoutUser: jest.fn(),
}));

const ymd = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

const booking = (date, status = 'CONFIRMED', earns_incentive = true) => ({
  valid: true, already_done: false,
  booking: { token: 'TW-1', status, date, slot: '09:00 AM', patient_name: 'Ravi', amount: 0, earns_incentive },
});

const scan = async () => {
  await userEvent.type(screen.getByLabelText('Enter Booking Token'), 'TW-1');
  await userEvent.click(screen.getByRole('button', { name: 'Verify' }));
};

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });

it("marks today's booking In Consultation with no button press", async () => {
  API.get.mockResolvedValue({ data: booking(ymd(new Date())) });
  API.post.mockResolvedValue({ data: { success: true } });
  render(<QRScanner />);
  await scan();
  expect(await screen.findByText('Marked as In Consultation!')).toBeInTheDocument();
  expect(API.post).toHaveBeenCalledWith('/bookings/scan/TW-1/');
  // ...then clears itself so the next patient can be scanned.
  await waitForElementToBeRemoved(() => screen.queryByText('Marked as In Consultation!'),
                                  { timeout: 4000 });
});

it('asks staff to confirm when this device has the switch off', async () => {
  API.get.mockResolvedValue({ data: booking(ymd(new Date())) });
  render(<QRScanner />);
  await userEvent.click(screen.getByLabelText(/auto-mark in consultation/i));
  expect(localStorage.getItem('tw_scan_auto_confirm')).toBe('0');
  await scan();
  expect(await screen.findByRole('button', { name: /mark as in consultation/i })).toBeInTheDocument();
  expect(API.post).not.toHaveBeenCalled();
});

it('leaves a booking for another day to staff', async () => {
  const tomorrow = new Date(); tomorrow.setDate(tomorrow.getDate() + 1);
  API.get.mockResolvedValue({ data: booking(ymd(tomorrow)) });
  render(<QRScanner />);
  await scan();
  expect(await screen.findByText(/not today/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /mark as in consultation/i })).toBeInTheDocument();
  expect(API.post).not.toHaveBeenCalled();
});

// ROADMAP 71: with desk staff, the scan asks who handled the patient first
// (even with auto-mark on) and sends the pick; no PIN.
describe('who handled this patient', () => {
  const STAFF = [{ id: 8, name: 'Sita', active: true }];

  it('auto-mark opens the popup instead of posting, and one tap on a name sends the pick', async () => {
    API.get.mockResolvedValue({ data: booking(ymd(new Date())) });
    API.post.mockResolvedValue({ data: { success: true } });
    render(<QRScanner hospitalId={3} deskStaff={STAFF} />);
    await scan();
    const box = await screen.findByRole('dialog', { name: 'Who handled this patient' });
    expect(API.post).not.toHaveBeenCalled();
    API.post.mockResolvedValue({ data: { success: true, staff_today: { name: 'Sita', count: 2, amount: 14 } } });
    await userEvent.click(within(box).getByRole('button', { name: /Sita/ }));
    expect(API.post).toHaveBeenCalledWith('/bookings/scan/TW-1/', { staff_id: 8 });
    expect(await screen.findByText(/Sita \+₹7 · ₹14 today/)).toBeInTheDocument();
    expect(box).not.toBeInTheDocument();
    expect(localStorage.getItem('tw_lastpick_3')).toBe('8');
  });

  it('a booking that earns nothing is marked straight away, with no popup', async () => {
    API.get.mockResolvedValue({ data: booking(ymd(new Date()), 'CONFIRMED', false) });
    API.post.mockResolvedValue({ data: { success: true } });
    render(<QRScanner hospitalId={3} deskStaff={STAFF} />);
    await scan();
    await screen.findByText('Marked as In Consultation!');
    expect(API.post).toHaveBeenCalledWith('/bookings/scan/TW-1/');
    expect(screen.queryByRole('dialog', { name: 'Who handled this patient' })).toBeNull();
  });

  it('Cancel marks nothing and leaves the manual button', async () => {
    API.get.mockResolvedValue({ data: booking(ymd(new Date())) });
    render(<QRScanner hospitalId={3} deskStaff={STAFF} />);
    await scan();
    const box = await screen.findByRole('dialog', { name: 'Who handled this patient' });
    await userEvent.click(within(box).getByRole('button', { name: 'Cancel' }));
    expect(API.post).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: /mark as in consultation/i }));
    expect(screen.getByRole('dialog', { name: 'Who handled this patient' })).toBeInTheDocument();
  });
});
