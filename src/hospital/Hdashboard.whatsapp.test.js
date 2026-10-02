/**
 * The doctor's WhatsApp number on the add/edit form.
 *
 * This field is the whole opt-in: the backend WhatsApps a doctor about a new
 * booking only when it holds a number. So a field that silently fails to reach
 * the request body looks exactly like a working feature that never notifies
 * anyone — nothing errors, nothing logs, the doctor just hears nothing. Hence a
 * test on the FormData itself rather than on the input's value.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const doctor = (over) => ({
  id: 7, name: 'Kumar', specialization: 'ENT', experience: 4,
  mobile: '9000000603', landline: '', whatsapp_number: '9000000609',
  available: true, running_delay_minutes: 0, days: ['Mon'], slots: [], max_per_slot: 10,
  ...over,
});

const setup = (doc) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [doc] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
};

const openEdit = async () => {
  await userEvent.click(await screen.findByRole('button', { name: /doctors/i }));
  await screen.findByText('Kumar');
  await userEvent.click(screen.getByRole('button', { name: /edit doctor/i }));
  return screen.findByLabelText(/doctor's whatsapp/i);
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('the stored number is prefilled and sent back on save', async () => {
  setup(doctor());
  API.patch.mockResolvedValue({ data: doctor() });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  const field = await openEdit();
  expect(field.value).toBe('9000000609');

  await userEvent.clear(field);
  await userEvent.type(field, '9000000611');
  await userEvent.click(screen.getByRole('button', { name: /save|update/i }));

  await waitFor(() => expect(API.patch).toHaveBeenCalled());
  const fd = API.patch.mock.calls[0][1];
  expect(fd.get('whatsapp_number')).toBe('9000000611');
});

test('clearing it sends an empty value, so the doctor really is switched off', async () => {
  // Omitting the key would leave the old number in place and keep the doctor
  // subscribed — the same trap booking_cutoff_hours already documents.
  setup(doctor());
  API.patch.mockResolvedValue({ data: doctor({ whatsapp_number: '' }) });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  const field = await openEdit();
  await userEvent.clear(field);
  await userEvent.click(screen.getByRole('button', { name: /save|update/i }));

  await waitFor(() => expect(API.patch).toHaveBeenCalled());
  expect(API.patch.mock.calls[0][1].get('whatsapp_number')).toBe('');
});

test('a short number blocks the save with a field error', async () => {
  setup(doctor());
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  const field = await openEdit();
  await userEvent.clear(field);
  await userEvent.type(field, '12345');
  await userEvent.click(screen.getByRole('button', { name: /save|update/i }));

  expect(await screen.findByText(/valid 10-digit indian mobile number/i)).toBeTruthy();
  expect(API.patch).not.toHaveBeenCalled();
});

test('a pasted number keeps only its digits — both phone fields', async () => {
  // /\D/ without the g flag strips only the FIRST non-digit, so pasting
  // "+91 98765 43210" left "91 98765 4" in the box. Typing never hit it (one
  // new character per keystroke), which is why it survived — but a WhatsApp
  // number is exactly the field staff paste from a contact card. Every other
  // digit filter in this repo already uses /\D/g; these two were the outliers.
  setup(doctor());
  API.patch.mockResolvedValue({ data: doctor() });
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  const whatsapp = await openEdit();
  for (const [pasted, expected] of [
    ['+91 98765 43210', '9876543210'],   // the way WhatsApp shows a contact
    ['(98765) 43210',   '9876543210'],
    ['98765-43210',     '9876543210'],
    ['9198765432',      '9198765432'],   // a real mobile that starts 91 survives
  ]) {
    await userEvent.clear(whatsapp);
    await userEvent.paste(whatsapp, pasted);
    expect(whatsapp.value).toBe(expected);
  }

  // Mobile and WhatsApp share a placeholder; Mobile is first in the DOM.
  const mobile = screen.getAllByPlaceholderText('9000000000')[0];
  await userEvent.clear(mobile);
  await userEvent.paste(mobile, '+91 98765 43210');
  expect(mobile.value).toBe('9876543210');
});

test('neither phone field carries maxLength — it clips a paste before onChange', async () => {
  // Verified in Chrome 152: maxLength=10 on type="tel" hands the handler
  // "+91 98765 " — seven digits, no country code left to recognise — so
  // tenDigitMobile cannot undo it and "+91 98765 43210" saves as "9198765".
  // jsdom does NOT enforce maxLength on type="tel", so the paste test above
  // passes either way and cannot catch a re-added attribute. This can.
  setup(doctor());
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);

  const whatsapp = await openEdit();
  expect(whatsapp).not.toHaveAttribute('maxlength');
  expect(screen.getAllByPlaceholderText('9000000000')[0]).not.toHaveAttribute('maxlength');
});

test('the landline box carries no maxLength either', async () => {
  setup(doctor());
  render(<MemoryRouter><Hdashboard /></MemoryRouter>);
  await openEdit();
  expect(screen.getByPlaceholderText('08812-234567')).not.toHaveAttribute('maxlength');
});
