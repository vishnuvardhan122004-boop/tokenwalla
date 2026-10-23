import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

// 09:15 AM is off the 30-minute grid the picker draws.
const scan = {
  id: 5, name: 'Lipid Profile', modality: 'Blood Test', price: 400, duration_minutes: 15,
  max_per_slot: 1, available: true, slots: ['10:00 AM', '09:15 AM'], days: ['Mon'],
  prep_instructions: '', payment_collection_mode: 'SERVICE_ONLY', booking_cutoff_hours: null,
};

const setup = (kind = 'BLOOD_CENTER') => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'Lotus Lab', kind } }));
  API.get.mockImplementation((url) => {
    if (url === '/scans/') return Promise.resolve({ data: [scan] });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  API.patch.mockResolvedValue({ data: {} });
  render(<MemoryRouter initialEntries={['/?tab=doctors']}><Hdashboard /></MemoryRouter>);
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

const datalist = (id) => [...document.getElementById(id).options].map(o => o.value);

test('editing a test shows its slots and days as chips and saves the arrays in grid order', async () => {
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));

  // The off-grid slot is kept and offered for removal, not silently dropped.
  expect(screen.getByText('Other times already saved')).toBeTruthy();
  expect(screen.getByRole('button', { name: '09:15 AM' })).toBeTruthy();

  await userEvent.click(screen.getByRole('button', { name: '09:00 AM' }));
  await userEvent.click(screen.getByRole('button', { name: 'Tue' }));
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

  expect(API.patch).toHaveBeenCalledTimes(1);
  const [url, body] = API.patch.mock.calls[0];
  expect(url).toBe('/scans/5/');
  expect(body.slots).toEqual(['09:00 AM', '10:00 AM', '09:15 AM']);
  expect(body.days).toEqual(['Mon', 'Tue']);
  await screen.findByText('Scan updated');
});

test('Clear All empties the slots so the test saves as walk-in', async () => {
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.click(screen.getByRole('button', { name: 'Clear All' }));

  expect(screen.getByText(/Walk-in mode/)).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
  expect(API.patch.mock.calls[0][1].slots).toEqual([]);
  await screen.findByText('Scan updated');
});

test('a blood centre gets blood suggestions for name and type, and no scan ones', async () => {
  setup('BLOOD_CENTER');
  await userEvent.click(await screen.findByRole('button', { name: /Add a test/ }));

  const names = datalist('scan-name-options');
  expect(names).toContain('Complete Blood Count (CBC)');
  expect(names).not.toContain('MRI Brain');
  expect(datalist('scan-type-options')).toEqual(expect.arrayContaining(['Blood Test']));
  expect(datalist('scan-type-options')).not.toContain('MRI');
});

test('a scanning centre gets scan suggestions', async () => {
  setup('SCAN_CENTER');
  await userEvent.click(await screen.findByRole('button', { name: /Add a scan/ }));

  expect(datalist('scan-name-options')).toContain('MRI Brain');
  expect(datalist('scan-type-options')).toContain('MRI');
  expect(datalist('scan-name-options')).not.toContain('Lipid Profile');
});
