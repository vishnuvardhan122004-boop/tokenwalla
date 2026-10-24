import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';
import { bulkDeleteSummary, bulkEditSummary } from './ScanBulkEdit';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const mk = (id, name, price, extra = {}) => ({
  id, name, modality: 'Blood Test', price, duration_minutes: 15, max_per_slot: 1,
  available: true, slots: ['10:00 AM'], days: ['Mon'], prep_instructions: '',
  payment_collection_mode: 'SERVICE_ONLY', booking_cutoff_hours: null, ...extra,
});
const THREE = [mk(1, 'Lipid Profile', 400), mk(2, 'Thyroid Panel', 600), mk(3, 'Vitamin D', 1000)];

const setup = (scans = THREE) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({
    role: 'hospital', hospital: { id: 1, name: 'Lotus Lab', kind: 'BLOOD_CENTER' },
  }));
  API.get.mockImplementation((url) => {
    if (url === '/scans/') return Promise.resolve({ data: scans });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter initialEntries={['/?tab=doctors']}><Hdashboard /></MemoryRouter>);
};

const bar = () => screen.getByRole('region', { name: 'Selection actions' });
const startSelecting = async () => userEvent.click(await screen.findByRole('button', { name: /Select$/ }));
const tickAll = async () => userEvent.click(within(bar()).getByRole('button', { name: /Select all/ }));

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test('Select appears only when there is more than one test, and turns the list into checkboxes', async () => {
  setup([THREE[0]]);
  await screen.findByText('Lipid Profile');
  expect(screen.queryByRole('button', { name: /Select$/ })).toBeNull();
});

test('select mode hides the per-test buttons and the add/import buttons', async () => {
  setup();
  await startSelecting();

  expect(screen.getAllByRole('checkbox')).toHaveLength(3);
  expect(screen.queryByRole('button', { name: 'Remove' })).toBeNull();
  // The only Edit left is the bar's, which acts on the ticked tests.
  expect(screen.getAllByRole('button', { name: 'Edit' })).toEqual([within(bar()).getByRole('button', { name: 'Edit' })]);
  expect(screen.queryByRole('button', { name: /Add a test/ })).toBeNull();
  expect(screen.queryByRole('button', { name: /Import from file/ })).toBeNull();
  // Nothing ticked: nothing to act on.
  expect(within(bar()).getByRole('button', { name: 'Edit' })).toBeDisabled();
  expect(within(bar()).getByRole('button', { name: 'Delete' })).toBeDisabled();
  expect(within(bar()).getByText('0 selected')).toBeTruthy();
});

test('Select all ticks every test, and the same button clears them again', async () => {
  setup();
  await startSelecting();
  await tickAll();

  expect(within(bar()).getByText('3 selected')).toBeTruthy();
  screen.getAllByRole('checkbox').forEach(c => expect(c).toBeChecked());

  await userEvent.click(within(bar()).getByRole('button', { name: 'Clear selection' }));
  expect(within(bar()).getByText('0 selected')).toBeTruthy();
});

test('tapping a card ticks it; Esc leaves select mode and forgets the ticks', async () => {
  setup();
  await startSelecting();
  await userEvent.click(screen.getByText('Thyroid Panel'));
  expect(screen.getByRole('checkbox', { name: 'Select Thyroid Panel' })).toBeChecked();
  expect(within(bar()).getByText('1 selected')).toBeTruthy();

  await userEvent.keyboard('{Escape}');
  expect(screen.queryByRole('region', { name: 'Selection actions' })).toBeNull();

  await startSelecting();
  expect(within(bar()).getByText('0 selected')).toBeTruthy();
});

test('Select all and Edit act only on the tests the search is showing', async () => {
  const many = [...THREE, mk(4, 'Blood Sugar', 100), mk(5, 'Urine Test', 120), mk(6, 'Sugar Fasting', 90)];
  setup(many);
  await userEvent.type(await screen.findByLabelText(/Search your tests/), 'sugar');
  await startSelecting();

  expect(within(bar()).getByRole('button', { name: 'Select all (2)' })).toBeTruthy();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Edit/ }));

  expect(screen.getByRole('heading', { name: 'Edit 2 tests' })).toBeTruthy();
  await userEvent.click(screen.getByRole('checkbox', { name: 'Listed or hidden' }));
  await userEvent.click(screen.getByRole('button', { name: 'Hidden' }));
  API.post.mockResolvedValue({ data: { updated: 2 } });
  await userEvent.click(screen.getByRole('button', { name: 'Update 2 tests' }));

  const rows = API.post.mock.calls[0][1].rows;
  expect(rows.map(r => r.id)).toEqual([4, 6]);
  await screen.findByText('Updated 2 tests.');
});

test('bulk edit sends nothing until something is ticked, and only what is ticked', async () => {
  setup();
  await startSelecting();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Edit/ }));

  const update = screen.getByRole('button', { name: 'Update 3 tests' });
  expect(update).toBeDisabled();

  await userEvent.click(screen.getByLabelText('Before you come'));
  await userEvent.type(screen.getByRole('textbox', { name: 'Before you come' }), 'Fast 8 hours');
  expect(update).toBeEnabled();

  API.post.mockResolvedValue({ data: { updated: 3 } });
  await userEvent.click(update);

  expect(API.post).toHaveBeenCalledTimes(1);
  const [url, body] = API.post.mock.calls[0];
  expect(url).toBe('/scans/bulk-update/');
  // The payment mode is never part of a bulk edit.
  expect(body.rows).toEqual([
    { id: 1, prep_instructions: 'Fast 8 hours' },
    { id: 2, prep_instructions: 'Fast 8 hours' },
    { id: 3, prep_instructions: 'Fast 8 hours' },
  ]);
  await screen.findByText('Updated 3 tests.');
  expect(screen.queryByRole('region', { name: 'Selection actions' })).toBeNull();
});

test('raising prices by a percentage previews each test and sends each test its own new price', async () => {
  setup();
  await startSelecting();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Edit/ }));
  await userEvent.click(screen.getByLabelText('Price'));
  await userEvent.click(screen.getByLabelText('Raise or lower', { selector: 'input' }));
  await userEvent.type(screen.getByLabelText('Amount'), '10');

  const preview = within(screen.getByRole('list', { name: 'New prices' }));
  expect(preview.getByText('₹400 →', { exact: false }).textContent).toContain('₹440');
  expect(preview.getByText('₹1000 →', { exact: false }).textContent).toContain('₹1100');

  API.post.mockResolvedValue({ data: { updated: 3 } });
  await userEvent.click(screen.getByRole('button', { name: 'Update 3 tests' }));
  expect(API.post.mock.calls[0][1].rows.map(r => r.price)).toEqual([440, 660, 1100]);
  await screen.findByText('Updated 3 tests.');
});

test('setting one price, and lowering below zero is refused before anything is sent', async () => {
  setup();
  await startSelecting();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Edit/ }));
  await userEvent.click(screen.getByLabelText('Price'));

  await userEvent.type(screen.getByLabelText('New price'), '500');
  API.post.mockResolvedValue({ data: { updated: 3 } });
  const update = screen.getByRole('button', { name: 'Update 3 tests' });
  expect(update).toBeEnabled();

  await userEvent.click(screen.getByLabelText('Raise or lower', { selector: 'input' }));
  await userEvent.selectOptions(screen.getByLabelText('Raise or lower', { selector: 'select' }), 'down');
  await userEvent.selectOptions(screen.getByLabelText('Percent or rupees'), 'amount');
  await userEvent.type(screen.getByLabelText('Amount'), '500');   // Lipid Profile is only 400
  expect(screen.getByText(/below ₹0/)).toBeTruthy();
  expect(update).toBeDisabled();
  expect(API.post).not.toHaveBeenCalled();
});

test('a server refusal is shown and the panel stays open with what was typed', async () => {
  setup();
  await startSelecting();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Edit/ }));
  await userEvent.click(screen.getByLabelText('Before you come'));
  await userEvent.type(screen.getByRole('textbox', { name: 'Before you come' }), 'x');
  API.post.mockRejectedValue({ response: { data: {
    message: 'Some tests could not be updated, so none were.',
    errors: [{ id: 2, name: 'Thyroid Panel', errors: { price: ['Price cannot be negative.'] } }],
  } } });
  await userEvent.click(screen.getByRole('button', { name: 'Update 3 tests' }));

  const alert = await screen.findByText(/none were\./);
  expect(alert.textContent).toContain('Thyroid Panel: Price cannot be negative.');
  expect(screen.getByRole('textbox', { name: 'Before you come' })).toHaveValue('x');
});

test('Delete asks first, then sends the ticked ids and says what was hidden instead', async () => {
  setup();
  await startSelecting();
  await userEvent.click(screen.getByRole('checkbox', { name: 'Select Lipid Profile' }));
  await userEvent.click(screen.getByRole('checkbox', { name: 'Select Vitamin D' }));
  await userEvent.click(within(bar()).getByRole('button', { name: /Delete/ }));

  expect(API.post).not.toHaveBeenCalled();
  expect(within(bar()).getByText('Delete 2 tests?')).toBeTruthy();
  expect(within(bar()).getByText('Lipid Profile, Vitamin D')).toBeTruthy();

  // Keep backs out without sending anything.
  await userEvent.click(within(bar()).getByRole('button', { name: 'Keep' }));
  expect(API.post).not.toHaveBeenCalled();

  await userEvent.click(within(bar()).getByRole('button', { name: /Delete/ }));
  API.post.mockResolvedValue({ data: { deleted: 1, hidden: 1 } });
  await userEvent.click(within(bar()).getByRole('button', { name: 'Delete 2' }));

  expect(API.post).toHaveBeenCalledWith('/scans/bulk-delete/', { ids: [1, 3] });
  await screen.findByText(/Deleted 1 test\. 1 test has booking history/);
  expect(screen.queryByRole('region', { name: 'Selection actions' })).toBeNull();
});

test('the delete prompt is frozen: a stray tap cannot add a test to what was confirmed', async () => {
  setup();
  await startSelecting();
  await userEvent.click(screen.getByRole('checkbox', { name: 'Select Lipid Profile' }));
  await userEvent.click(within(bar()).getByRole('button', { name: /Delete/ }));

  // Cards ignore taps while the prompt is open.
  await userEvent.click(screen.getByText('Vitamin D'));
  expect(screen.getByRole('checkbox', { name: 'Select Vitamin D' })).not.toBeChecked();
  expect(screen.getByRole('checkbox', { name: 'Select Vitamin D' })).toBeDisabled();
  expect(within(bar()).getByText('Delete 1 test?')).toBeTruthy();

  API.post.mockResolvedValue({ data: { deleted: 1, hidden: 0 } });
  await userEvent.click(within(bar()).getByRole('button', { name: 'Delete 1' }));
  expect(API.post).toHaveBeenCalledWith('/scans/bulk-delete/', { ids: [1] });
  await screen.findByText('Deleted 1 test.');
});

test('days, time slots and listed/hidden are sent for every ticked test, in order', async () => {
  setup();
  await startSelecting();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Edit/ }));

  await userEvent.click(screen.getByRole('checkbox', { name: 'Listed or hidden' }));
  await userEvent.click(screen.getByRole('button', { name: 'Hidden' }));
  await userEvent.click(screen.getByRole('checkbox', { name: 'Days' }));
  await userEvent.click(screen.getByRole('button', { name: 'All days' }));
  await userEvent.click(screen.getByRole('checkbox', { name: 'Time slots' }));
  await userEvent.click(screen.getByRole('button', { name: '9 AM – 1 PM' }));
  await userEvent.click(screen.getByRole('button', { name: '02:00 PM' }));

  API.post.mockResolvedValue({ data: { updated: 3 } });
  await userEvent.click(screen.getByRole('button', { name: 'Update 3 tests' }));

  const rows = API.post.mock.calls[0][1].rows;
  expect(rows).toHaveLength(3);
  rows.forEach(r => {
    expect(r.available).toBe(false);
    expect(r.days).toEqual(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']);
    // 09:00 AM through 12:30 PM from the preset, then the one added by hand, in grid order.
    expect(r.slots).toEqual([
      '09:00 AM', '09:30 AM', '10:00 AM', '10:30 AM', '11:00 AM', '11:30 AM', '12:00 PM', '12:30 PM', '02:00 PM',
    ]);
    expect(r).not.toHaveProperty('price');
    expect(r).not.toHaveProperty('payment_collection_mode');
  });
  await screen.findByText('Updated 3 tests.');
});

test('a test ticked and then filtered out by the search is not deleted', async () => {
  const many = [...THREE, mk(4, 'Blood Sugar', 100), mk(5, 'Urine Test', 120), mk(6, 'Sugar Fasting', 90)];
  setup(many);
  await startSelecting();
  await tickAll();
  expect(within(bar()).getByText('6 selected')).toBeTruthy();

  await userEvent.type(screen.getByLabelText(/Search your tests/), 'sugar');
  expect(within(bar()).getByText('2 selected')).toBeTruthy();

  await userEvent.click(within(bar()).getByRole('button', { name: /Delete/ }));
  API.post.mockResolvedValue({ data: { deleted: 2, hidden: 0 } });
  await userEvent.click(within(bar()).getByRole('button', { name: 'Delete 2' }));
  expect(API.post).toHaveBeenCalledWith('/scans/bulk-delete/', { ids: [4, 6] });
  await screen.findByText('Deleted 2 tests.');
});

test('a failed delete keeps the selection so nothing has to be re-ticked', async () => {
  setup();
  await startSelecting();
  await tickAll();
  await userEvent.click(within(bar()).getByRole('button', { name: /Delete/ }));
  API.post.mockRejectedValue({ response: { data: { message: 'Some of these tests no longer exist.' } } });
  await userEvent.click(within(bar()).getByRole('button', { name: 'Delete 3' }));

  await screen.findByText('Some of these tests no longer exist.');
  expect(within(bar()).getByText('3 selected')).toBeTruthy();
});

test('the toast wording', () => {
  const unit = { one: 'test', many: 'Tests' };
  expect(bulkEditSummary({ updated: 1 }, unit)).toBe('Updated 1 test.');
  expect(bulkDeleteSummary({ deleted: 2, hidden: 0 }, unit)).toBe('Deleted 2 tests.');
  expect(bulkDeleteSummary({ deleted: 0, hidden: 2 }, unit))
    .toBe('2 tests have booking history, so they were set to Hidden instead of deleted. Patients can still see them but cannot book.');
});
