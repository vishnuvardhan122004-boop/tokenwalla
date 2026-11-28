/**
 * ROADMAP 53 slice 2b: on a centre tab, what a patient types is matched against
 * TESTS first. "brain" lists the matching tests (test, centre, price), cheapest
 * first, above the centre cards, and each row opens that test on the centre page.
 */
import '../i18n';
import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const DOCTOR = {
  id: 1, name: 'Anita Rao', specialization: 'General', city: 'Hindupur',
  experience: 1, slots: [], fee: 200, available: true, hospital_name: 'City Care',
};
const centre = (id, name, city, kind = 'SCAN_CENTER', seg = 'SCAN') =>
  ({ id, name, city, kind, segments: [seg] });
const scan = (id, center, name, price, extra = {}) =>
  ({ id, center, name, modality: 'MRI', price, keywords: '', ...extra });

const CENTRES = [
  centre(5, 'Vijaya Diagnostics', 'Hindupur'),
  centre(6, 'Sri Scans', 'Anantapur'),
  centre(8, 'Lotus Lab', 'Hindupur', 'BLOOD_CENTER', 'BLOOD'),
];
const SCANS = [
  scan(1, 5, 'MRI Brain', 4500, { keywords: 'headache' }),
  scan(2, 6, 'MRI Brain', 3800),
  scan(3, 5, 'CT Abdomen', 3000, { modality: 'CT' }),
  scan(4, 8, 'Lipid Profile', 400, { modality: 'Blood Test', keywords: 'cholesterol' }),
];

const show = async (scans = SCANS, tab = 'Scan Centres') => {
  API.get.mockImplementation((url) => {
    // The city dropdown is built from the doctors' cities, so it needs one.
    if (url === '/doctors/') return Promise.resolve({ data: [DOCTOR] });
    if (url === '/hospitals/') return Promise.resolve({ data: CENTRES });
    if (url === '/scans/') return Promise.resolve({ data: scans });
    return Promise.resolve({ data: [] });
  });
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  fireEvent.click(await screen.findByText(tab));
  await screen.findByText(tab === 'Scan Centres' ? 'Vijaya Diagnostics' : 'Lotus Lab');
};
const searchBox = () => screen.getByPlaceholderText(/search/i);
const rows = () => within(screen.getByRole('region', { name: /matching your search/i })).getAllByRole('link');

beforeEach(() => jest.clearAllMocks());

test('nothing typed: no test rows, just the centre cards', async () => {
  await show();
  expect(screen.queryByRole('region', { name: /matching your search/i })).not.toBeInTheDocument();
});

test('a typed word lists the matching tests, cheapest first, each with its centre and price', async () => {
  await show();
  await userEvent.type(searchBox(), 'brain');

  const [cheaper, dearer] = rows();
  expect(cheaper).toHaveTextContent('MRI Brain');
  expect(cheaper).toHaveTextContent('Sri Scans · Anantapur');
  expect(cheaper).toHaveTextContent('₹3800');
  expect(dearer).toHaveTextContent('Vijaya Diagnostics · Hindupur');
  expect(dearer).toHaveTextContent('₹4500');
  expect(rows()).toHaveLength(2);
  // A row opens THAT test on THAT centre's page.
  expect(cheaper).toHaveAttribute('href', '/scan-center/6?scan=2');
  expect(dearer).toHaveAttribute('href', '/scan-center/5?scan=1');
});

test("a test's synonyms find it, and the other tab's tests never appear", async () => {
  await show();
  await userEvent.type(searchBox(), 'headache');
  expect(rows()).toHaveLength(1);
  expect(rows()[0]).toHaveAttribute('href', '/scan-center/5?scan=1');

  await userEvent.clear(searchBox());
  await userEvent.type(searchBox(), 'cholesterol');
  expect(screen.queryByRole('region', { name: /matching your search/i })).not.toBeInTheDocument();
});

test('the type filter and the city filter narrow the rows like they narrow the cards', async () => {
  await show();
  await userEvent.type(searchBox(), 'mri');
  expect(rows()).toHaveLength(2);

  await userEvent.selectOptions(screen.getByDisplayValue('All Cities'), 'Hindupur');
  expect(rows()).toHaveLength(1);
  expect(rows()[0]).toHaveTextContent('Vijaya Diagnostics');

  await userEvent.selectOptions(screen.getByDisplayValue('All scan types'), 'CT');
  expect(screen.queryByRole('region', { name: /matching your search/i })).not.toBeInTheDocument();
});

test('a place name alone gives cards, not test rows', async () => {
  await show();
  await userEvent.type(searchBox(), 'hindupur');
  expect(screen.queryByRole('region', { name: /matching your search/i })).not.toBeInTheDocument();
  expect(screen.getByText('Vijaya Diagnostics')).toBeInTheDocument();
});

test('more than ten matches shows the ten cheapest and says there are more', async () => {
  const many = Array.from({ length: 12 }, (_, i) => scan(100 + i, 5, `MRI Scan ${i}`, 1000 + i));
  await show(many);
  await userEvent.type(searchBox(), 'mri');

  expect(rows()).toHaveLength(10);
  expect(rows()[0]).toHaveTextContent('MRI Scan 0');
  expect(screen.getByText('Showing the 10 cheapest of 12 matches. Type more words to narrow them down.')).toBeInTheDocument();
});

test('the blood tab says "tests" and its rows open the blood centre', async () => {
  await show(SCANS, 'Blood Tests');
  await userEvent.type(searchBox(), 'lipid');
  expect(screen.getByRole('region', { name: 'Tests matching your search' })).toBeInTheDocument();
  expect(rows()[0]).toHaveAttribute('href', '/scan-center/8?scan=4');
});

// ROADMAP 89 review: slice 1 deleted this rule with the doctor card's old box,
// and every centre with no photo lost its centred icon.
test('a centre with no photo keeps its centred placeholder icon', async () => {
  await show();
  const box = (await screen.findByText('Vijaya Diagnostics')).closest('.doc-card').querySelector('.card-img-placeholder');
  expect(box).not.toBeNull();
  const css = [...document.querySelectorAll('style')].map(s => s.textContent).join('\n').replace(/\s+/g, ' ');
  expect(css).toMatch(/\.card-img-placeholder \{[^}]*justify-content: center/);
});
