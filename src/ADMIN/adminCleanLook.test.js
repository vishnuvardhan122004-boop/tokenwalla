/**
 * ROADMAP 89 slice 5: the admin pages.
 * Support lists real admins from the paginated users answer; Hospital Staff
 * and the incentive detail carry the po-* styles they use; Hospitals shows the
 * pending count without repeating it; the doctors and shops tables become one
 * card per row on a phone; admin borders are the hairline.
 */
import fs from 'fs';
import path from 'path';
import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Support from './Support';
import HospitalStaff from './HospitalStaff';
import IncentiveDetail from './IncentiveDetail';
import Hospitals from './Hospitals';
import Shops from './Shops';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
}));

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });

const styles = () => [...document.querySelectorAll('style')].map((s) => s.textContent).join('\n');
// Every cell but the row's title and its buttons says what it is, so the phone card can label it.
const unlabelled = (table) => within(table).getAllByRole('row').slice(1)
  .flatMap((r) => [...r.querySelectorAll('td')])
  .filter((td) => !td.dataset.label && !td.classList.contains('adm-main') && !td.classList.contains('adm-actions')
    && !td.hasAttribute('colspan'));

test('Support asks for admins and lists them from the paginated answer', async () => {
  API.get.mockResolvedValue({ data: { count: 1, results: [
    { id: 1, name: 'Vishnu', role: 'admin', mobile: '9000000001', status: 'active' },
  ] } });
  render(<Support />);
  expect(await screen.findByText('Support Contacts (1)')).toBeInTheDocument();
  expect(screen.getByText('Vishnu')).toBeInTheDocument();
  expect(API.get.mock.calls[0][0]).toMatch(/role=admin/);
});

test('Hospital Staff and the incentive detail load the po-* styles they use', async () => {
  API.get.mockResolvedValue({ data: { hospitals: [] } });
  const { unmount } = render(<HospitalStaff />);
  await screen.findByText(/top earner first/);
  expect(styles()).toMatch(/\.po-sub\s*\{/);
  unmount();
  API.get.mockResolvedValue({ data: { hospital_name: 'Apollo', payee_name: 'Latha', rows: [], people: [], unpaid_amount: '0' } });
  render(<IncentiveDetail hospitalId={3} staffId={8} />);
  await screen.findByTestId('incentive-detail');
  expect(styles()).toMatch(/\.po-table\s*\{/);
});

const HOSPITALS = [
  { id: 1, name: 'Multi Care', city: 'Hindupur', status: 'pending', kind: 'HOSPITAL', capabilities: {} },
  { id: 2, name: 'Sai Clinic', city: 'Hindupur', status: 'pending', kind: 'HOSPITAL', capabilities: {} },
  { id: 3, name: 'City Care', city: 'Hindupur', status: 'approved', kind: 'HOSPITAL', capabilities: {} },
];
const DOCTOR = { id: 9, name: 'Ravi', specialization: 'Orthopedic Surgeon', city: 'Hindupur', experience: 3,
  available: true, hospital: 3, hospital_name: 'City Care', view_count: 4, booking_count: 1 };

test('Hospitals says how many are pending without repeating it, and the doctors table is phone cards', async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [DOCTOR] : HOSPITALS }));
  const { container } = render(<MemoryRouter><Hospitals /></MemoryRouter>);
  expect(await screen.findByText('2 hospitals waiting for approval')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Pending (2)' })).toBeInTheDocument();
  expect(container.querySelector('.hp-stat-pill')).toBeNull();
  expect(screen.queryByText('2 pending')).toBeNull();

  const table = (await screen.findByText('Ravi')).closest('table');
  expect(table).toHaveClass('adm-mtable');
  expect(unlabelled(table)).toEqual([]);
  expect(styles()).toMatch(/\.adm-mtable td\[data-label\]::before/);
});

test('the Shops table is phone cards too', async () => {
  API.get.mockResolvedValue({ data: { counts: { pending: 1 }, results: [
    { id: 4, shop_name: 'Sri Ram Xerox', shop_type: 'stationery', owner_name: 'Ram', mobile: '9000000002',
      city: 'Hindupur', address: 'MG Road', created: '2026-11-20T10:00:00Z', bookings: 2, status: 'pending' },
  ] } });
  render(<Shops />);
  const table = (await screen.findByText('Sri Ram Xerox')).closest('table');
  expect(table).toHaveClass('adm-mtable');
  expect(unlabelled(table)).toEqual([]);
});

test('no admin border uses the old blue #B5D4F4, and no graph paper', () => {
  const blue = /\bborder(?:-(?:top|bottom|left|right|color))?\s*:[^;{}\n]*(?:#B5D4F4|var\(--blue-100\))|\bborder(?:Top|Bottom|Left|Right|Color)?\s*:\s*['"][^'"\n]*(?:#B5D4F4|var\(--blue-100\))/i;
  const grid = /linear-gradient\([^)]*\b1px, transparent 1px\)/;
  const hits = fs.readdirSync(__dirname).filter((f) => f.endsWith('.js') && !f.includes('.test.'))
    .filter((f) => { const t = fs.readFileSync(path.join(__dirname, f), 'utf8'); return blue.test(t) || grid.test(t); });
  expect(hits).toEqual([]);
});
