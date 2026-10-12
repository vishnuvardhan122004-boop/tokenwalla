/**
 * ROADMAP 38 — the scan-centre page in hi / te / kn.
 *
 * ScanCenterDetails.js (and the About panel inside it) was entirely
 * hard-coded English, so a Telugu patient got an English page with a Telugu
 * navbar. keys.test.js can't see that: a literal is not a missing key. This
 * renders the page in each language, opens a slotted scan and a walk-in scan,
 * and checks that none of the page's English chrome survives. Provider data
 * (names, modality, prep text) is the centre's own text and stays as typed.
 */
import i18n from '../i18n';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import ScanCenterDetails from './ScanCenterDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(() => Promise.resolve({})) },
}));

const DICTS = { hi: require('../i18n/hi.json'), te: require('../i18n/te.json'), kn: require('../i18n/kn.json') };

const CENTRE = {
  id: 7, name: 'Vijaya Diagnostics', city: 'Hindupur', kind: 'SCAN_CENTER', mobile: '9000000001',
  open_time: '08:00', close_time: '20:00', description: 'Est. 1998', services: ['MRI'],
  gallery: [{ id: 1, url: 'https://example.com/front.jpg' }],
};
const SLOTTED = {
  id: 1, name: 'MRI Brain', modality: 'MRI', price: 4500, duration_minutes: 30, available: true,
  slots: ['09:00 AM'], days: ['Mon', 'Tue'], prep_instructions: 'Fast 4 hours',
  fee_breakdown: { collection_mode: 'SERVICE_ONLY' },
};
// Days are typed free-hand on the hospital dashboard, so case varies.
const WALKIN = { id: 2, name: 'X-Ray Chest', modality: 'XRAY', price: 300, duration_minutes: 10, slots: [], days: ['wed'] };

const serve = ({ centre = CENTRE, scans = [SLOTTED, WALKIN] } = {}) => {
  // CRA runs with resetMocks, so the factory's post stub is gone by now.
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/hospitals/7/') return Promise.resolve({ data: centre });
    if (url === '/scans/') return Promise.resolve({ data: scans });
    if (url === '/scans/1/slot-availability/') {
      return Promise.resolve({ data: { '09:00 AM': { max: 5, booked: 2, full: false } } });
    }
    return Promise.resolve({ data: {} });
  });
};
const show = () => render(
  <MemoryRouter initialEntries={['/scan-center/7']}>
    <Routes><Route path="/scan-center/:id" element={<ScanCenterDetails />} /></Routes>
  </MemoryRouter>,
);
// Rendered text only: the inline <style> blocks carry English CSS.
const visibleText = () => {
  const body = document.body.cloneNode(true);
  body.querySelectorAll('style').forEach(el => el.remove());
  return body.textContent;
};
// What a screen reader announces, and what a tooltip shows.
const attrText = () => [...document.querySelectorAll('[aria-label],[alt],[title]')]
  .map(e => ['aria-label', 'alt', 'title'].map(a => e.getAttribute(a) || '').join(' ')).join(' ');
// The page's own English, every string a patient could see on it.
const ENGLISH = [
  'Back', 'Scanning Centre', 'About the', 'Scans & Prices', 'View on Map', 'Call ', 'Walk-in',
  ' min', 'Select', 'Details', 'Close', 'Before you come', 'Available days', 'Pick a date',
  'Pick a time', 'Login to Book', 'Pay the', 'service fee', 'walk-in', 'Centre hours',
  'Pay at the centre', 'Open now', 'Closed', 'SERVICES', 'PHOTOS', 'scans', 'Mon', 'Tue', 'Wed',
  'wed', 'Open photo', 'Facility', 'Logo', 'too close',
];

beforeEach(() => jest.clearAllMocks());
afterEach(() => act(() => { i18n.changeLanguage('en'); }));

describe.each(Object.keys(DICTS))('%s', (lang) => {
  const d = DICTS[lang].centreDetails;

  test('a slotted scan and a walk-in scan carry no English chrome', async () => {
    act(() => { i18n.changeLanguage(lang); });
    serve();
    show();
    await screen.findByText('Vijaya Diagnostics');
    expect(screen.getByText(d.scan.menuTitle)).toBeInTheDocument();

    // Open the slotted scan, pick its one slot.
    fireEvent.click(screen.getByText('MRI Brain'));
    expect(await screen.findByText(d.pickDate)).toBeInTheDocument();
    const slot = await screen.findByRole('button', { name: '09:00 AM' });
    expect(slot).toHaveAttribute('title', i18n.t('centreDetails.slotsLeft', { count: 3 }));
    fireEvent.click(slot);
    expect(screen.getByText(d.loginToBook)).toBeInTheDocument();
    const slottedText = visibleText() + attrText();

    // Then the walk-in one (opening it closes the first).
    fireEvent.click(screen.getByText('X-Ray Chest'));
    expect(await screen.findByText(d.scan.walkInNote)).toBeInTheDocument();
    const walkInText = visibleText() + attrText();

    for (const english of ENGLISH) {
      expect(slottedText).not.toContain(english);
      expect(walkInText).not.toContain(english);
    }
  });

  test('an empty blood centre: its own nouns, and the call link survives translation', async () => {
    act(() => { i18n.changeLanguage(lang); });
    serve({ centre: { ...CENTRE, kind: 'BLOOD_CENTER' }, scans: [] });
    show();
    expect(await screen.findByText(d.blood.menuTitle)).toBeInTheDocument();
    // SEO appends " | TokenWalla" itself; the page used to add a second one.
    expect(document.title.match(/TokenWalla/g)).toHaveLength(1);
    expect(screen.getByText(d.blood.notListed, { exact: false })).toBeInTheDocument();
    // <a>{{number}}</a> inside the sentence must still be a working tel: link.
    const links = screen.getAllByRole('link', { name: '9000000001' });
    expect(links.some(a => a.getAttribute('href') === 'tel:9000000001')).toBe(true);
    expect(visibleText()).not.toContain('to ask what they offer');
  });
});
