/**
 * "Book ahead" on the doctor form and the test form (ROADMAP 53 slice 4).
 * The server enforces the window, so a field that never reaches the request
 * looks exactly like a working limit that does nothing. Hence tests on the
 * request body, and on clearing it: blank must be SENT (omitting the key keeps
 * the old limit, so removing it would appear to do nothing).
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
  mobile: '9000000603', landline: '', whatsapp_number: '',
  available: true, running_delay_minutes: 0, days: ['Mon'], slots: [], max_per_slot: 10,
  ...over,
});
const scan = (over) => ({
  id: 5, name: 'Lipid Profile', modality: 'Blood Test', price: 400, duration_minutes: 15,
  max_per_slot: 1, available: true, slots: ['10:00 AM'], days: ['Mon'],
  prep_instructions: '', payment_collection_mode: 'SERVICE_ONLY', booking_cutoff_hours: null,
  ...over,
});

const serve = ({ doctors = [], scans = [], kind } = {}) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City', kind } }));
  API.get.mockImplementation((url) => {
    if (url === '/scans/') return Promise.resolve({ data: scans });
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: doctors });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter initialEntries={['/?tab=doctors']}><Hdashboard /></MemoryRouter>);
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

describe('doctor form', () => {
  const openEdit = async (doc) => {
    serve({ doctors: [doc] });
    await userEvent.click(await screen.findByRole('button', { name: /doctors/i }));
    await screen.findByText('Kumar');
    await userEvent.click(screen.getByRole('button', { name: /edit doctor/i }));
    return screen.findByLabelText('Book ahead');
  };
  const save = async () => {
    await userEvent.click(screen.getByRole('button', { name: /save|update/i }));
    await waitFor(() => expect(API.patch).toHaveBeenCalled());
    return API.patch.mock.calls[0][1];
  };

  test('the stored window is prefilled and a change is sent back', async () => {
    const select = await openEdit(doctor({ max_days_ahead: 2 }));
    expect(select.value).toBe('2');

    await userEvent.selectOptions(select, '1');
    expect((await save()).get('max_days_ahead')).toBe('1');
  });

  test('choosing "No limit" sends an empty value so the server clears it', async () => {
    const select = await openEdit(doctor({ max_days_ahead: 2 }));
    await userEvent.selectOptions(select, '');
    expect((await save()).get('max_days_ahead')).toBe('');
  });

  test('a doctor with no window opens on "No limit"', async () => {
    expect((await openEdit(doctor({ max_days_ahead: null }))).value).toBe('');
  });
});

describe('test form', () => {
  const openEdit = async (sc) => {
    serve({ scans: [sc], kind: 'BLOOD_CENTER' });
    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
    return screen.findByLabelText('Book ahead');
  };
  const save = async () => {
    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
    await waitFor(() => expect(API.patch).toHaveBeenCalled());
    return API.patch.mock.calls[0][1];
  };

  test('the stored window is prefilled and sent as a number', async () => {
    const select = await openEdit(scan({ max_days_ahead: 3 }));
    expect(select.value).toBe('3');

    await userEvent.selectOptions(select, '1');
    expect((await save()).max_days_ahead).toBe(1);
  });

  test('"No limit" is sent as null, not left out', async () => {
    const select = await openEdit(scan({ max_days_ahead: 3 }));
    await userEvent.selectOptions(select, '');
    expect((await save()).max_days_ahead).toBeNull();
  });

  test('a test saved before this existed opens on "No limit"', async () => {
    expect((await openEdit(scan({}))).value).toBe('');
  });
});
