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

const setup = (kind = 'BLOOD_CENTER', scans = [scan]) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'Lotus Lab', kind } }));
  API.get.mockImplementation((url) => {
    if (url === '/scans/') return Promise.resolve({ data: scans });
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

test('a quick-hours button sets the test to that range and keeps a time saved off the grid', async () => {
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.click(screen.getByRole('button', { name: '9 AM – 1 PM' }));
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

  // 09:00 AM through 12:30 PM, in grid order, then the 09:15 AM that was already saved.
  expect(API.patch.mock.calls[0][1].slots).toEqual([
    '09:00 AM', '09:30 AM', '10:00 AM', '10:30 AM', '11:00 AM', '11:30 AM', '12:00 PM', '12:30 PM', '09:15 AM',
  ]);
  await screen.findByText('Scan updated');
});

test('"9 AM – 9 PM" ends at 08:30 PM and replaces what was picked before', async () => {
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.click(screen.getByRole('button', { name: '9 AM – 9 PM' }));

  // 24 half-hours from 09:00 AM, plus the 09:15 AM the test already had.
  expect(screen.getByText('(25 of 48 selected)')).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
  const { slots } = API.patch.mock.calls[0][1];
  expect(slots[0]).toBe('09:00 AM');
  expect(slots).toContain('08:30 PM');
  expect(slots).not.toContain('09:00 PM');
  await screen.findByText('Scan updated');
});

test('a quick-hours button drops an on-grid slot outside its range instead of adding to it', async () => {
  setup();   // saved slots: 10:00 AM (on the grid) and 09:15 AM (off it)
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.click(screen.getByRole('button', { name: '6 PM – 9 PM' }));
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

  expect(API.patch.mock.calls[0][1].slots).toEqual([
    '06:00 PM', '06:30 PM', '07:00 PM', '07:30 PM', '08:00 PM', '08:30 PM', '09:15 AM',
  ]);
  await screen.findByText('Scan updated');
});

test('All days ticks Monday to Sunday on a test', async () => {
  setup();
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.click(screen.getByRole('button', { name: 'All days' }));
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

  expect(API.patch.mock.calls[0][1].days).toEqual(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']);
  await screen.findByText('Scan updated');
});

test('the doctor form has the same All days and quick-hours buttons', async () => {
  setup('HOSPITAL');
  await userEvent.click(await screen.findByRole('button', { name: '+ Add Doctor' }));

  expect(screen.getByText('(0 of 7 selected)')).toBeTruthy();
  await userEvent.click(screen.getByRole('button', { name: 'All days' }));
  expect(screen.getByText('(7 of 7 selected)')).toBeTruthy();

  await userEvent.click(screen.getByRole('button', { name: '6 PM – 9 PM' }));
  expect(screen.getByText('(6 of 48 selected)')).toBeTruthy();
  // A second preset replaces the first rather than adding to it.
  await userEvent.click(screen.getByRole('button', { name: '9 AM – 1 PM' }));
  expect(screen.getByText('(8 of 48 selected)')).toBeTruthy();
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

test('search words typed on a test are saved with it, and an existing set is kept on edit', async () => {
  setup('BLOOD_CENTER', [{ ...scan, keywords: 'sugar, diabetes' }]);
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));

  const box = screen.getByLabelText('Search words (optional)');
  expect(box.value).toBe('sugar, diabetes');
  await userEvent.type(box, ', glucose  ');
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

  expect(API.patch.mock.calls[0][1].keywords).toBe('sugar, diabetes, glucose');
  await screen.findByText('Scan updated');
});

test('a new test sends blank search words rather than leaving them out', async () => {
  API.post.mockResolvedValue({ data: {} });
  setup('BLOOD_CENTER');
  await userEvent.click(await screen.findByRole('button', { name: /Add a test/ }));
  await userEvent.type(screen.getByLabelText('Test name'), 'ESR');
  await userEvent.type(screen.getByLabelText('Price (₹)'), '100');
  await userEvent.click(screen.getByRole('button', { name: 'Add test' }));

  expect(API.post.mock.calls[0][1].keywords).toBe('');
  await screen.findByText('Scan added');
});

describe('searching your tests', () => {
  const many = ['Lipid Profile', 'Thyroid Profile', 'ESR', 'CBC', 'HbA1c', 'Blood Sugar Fasting']
    .map((name, i) => ({ ...scan, id: i + 1, name, keywords: name === 'HbA1c' ? 'diabetes' : '' }));

  test('narrows the list by name or search words and says so when nothing matches', async () => {
    setup('BLOOD_CENTER', many);
    const box = await screen.findByRole('searchbox', { name: 'Search your tests' });
    expect(screen.getAllByRole('button', { name: 'Edit' })).toHaveLength(6);

    await userEvent.type(box, 'profile');
    expect(screen.getAllByRole('button', { name: 'Edit' })).toHaveLength(2);

    await userEvent.clear(box);
    await userEvent.type(box, 'diabetes');
    expect(screen.getAllByRole('button', { name: 'Edit' })).toHaveLength(1);
    expect(screen.getByText('HbA1c')).toBeTruthy();

    await userEvent.clear(box);
    await userEvent.type(box, 'zzz');
    expect(screen.getByText('Nothing matches your search.')).toBeTruthy();
    expect(screen.queryAllByRole('button', { name: 'Edit' })).toHaveLength(0);
  });

  test('a short list has no box', async () => {
    setup('BLOOD_CENTER', many.slice(0, 5));
    await screen.findByText('HbA1c');
    expect(screen.queryByRole('searchbox')).toBeNull();
  });
});
