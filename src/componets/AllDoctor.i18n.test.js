/**
 * ROADMAP 28, claims 15 + 16 — the browse page in the pilot language.
 *
 * Claim 15: the whole centre path of AllDoctor.js (header, counts, cards,
 * prices, empty and error states) was hard-coded English, so a Telugu
 * patient switching to Scan Centres got an English page. keys.test.js could
 * not see it: a hard-coded literal is not a missing key.
 *
 * Claim 16: "{{count}} yrs" / "{{count}} slots today" read "1 yrs" and
 * "1 slots today". They're now _one/_other plurals.
 */
import i18n from '../i18n';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const DOCTOR = {
  id: 1, name: 'Anita Rao', specialization: 'General', city: 'Hindupur',
  experience: 1, slots: ['09:00 AM'], fee: 200, available: true, hospital_name: 'City Care',
};
const CENTRE = { id: 5, name: 'Vijaya', city: 'Hindupur', kind: 'SCAN_CENTER', segments: ['SCAN'] };
const SCAN   = { id: 9, center: 5, name: 'MRI Brain', modality: 'MRI', price: 4500 };

const serve = ({ doctors = [DOCTOR], failDoctors = false } = {}) => {
  API.get.mockImplementation((url) => {
    if (url === '/doctors/') return failDoctors ? Promise.reject(new Error('net')) : Promise.resolve({ data: doctors });
    if (url === '/hospitals/') return Promise.resolve({ data: [CENTRE] });
    if (url === '/scans/') return Promise.resolve({ data: [SCAN] });
    return Promise.resolve({ data: [] });
  });
};
const show = () => render(<MemoryRouter><AllDoctor /></MemoryRouter>);
// Rendered text only: the page's inline <style> block has English CSS comments.
const visibleText = () => {
  const body = document.body.cloneNode(true);
  body.querySelectorAll('style').forEach(el => el.remove());
  return body.textContent;
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => act(() => { i18n.changeLanguage('en'); }));

test('one year and one slot read in the singular', async () => {
  serve();
  show();
  expect(await screen.findByText('1 yr')).toBeInTheDocument();
  expect(screen.getByText('1 slot today')).toBeInTheDocument();
  expect(screen.queryByText('1 yrs')).not.toBeInTheDocument();
});

test('two still read in the plural', async () => {
  serve({ doctors: [{ ...DOCTOR, experience: 2, slots: ['09:00 AM', '10:00 AM'] }] });
  show();
  expect(await screen.findByText('2 yrs')).toBeInTheDocument();
  expect(screen.getByText('2 slots today')).toBeInTheDocument();
});

test('the scan-centre tab in Telugu carries no English chrome', async () => {
  act(() => { i18n.changeLanguage('te'); });
  serve();
  show();
  await screen.findByText(/ఈరోజు 1 స్లాట్/);
  fireEvent.click(screen.getByText('స్కాన్ సెంటర్లు'));
  await screen.findByText('Vijaya');

  expect(screen.getByText('1 స్కాన్ అందుబాటులో ఉంది')).toBeInTheDocument();
  expect(screen.getByText('₹4500 నుండి')).toBeInTheDocument();
  expect(screen.getByText('స్కాన్‌లు చూడండి')).toBeInTheDocument();
  // Data (centre/scan names, MRI) is the provider's own text; everything
  // around it must not be English.
  const text = visibleText();
  for (const english of ['Scan Centre', 'available', 'per scan', 'View scans', 'from ₹',
                         'centre', 'Book a', 'All scan types', 'Prices on request']) {
    expect(text).not.toContain(english);
  }
});

test('a failed load reads in Telugu too', async () => {
  act(() => { i18n.changeLanguage('te'); });
  serve({ failDoctors: true });
  show();
  expect(await screen.findByText('డాక్టర్లను లోడ్ చేయలేకపోయాము')).toBeInTheDocument();
  expect(screen.getByText('మళ్లీ ప్రయత్నించండి')).toBeInTheDocument();
  expect(visibleText()).not.toContain("Couldn't load doctors");
});

test('one city reads "in 1 city", not "across 1 cities"', async () => {
  serve({ doctors: [DOCTOR, { ...DOCTOR, id: 2, name: 'Ravi K' }] });
  show();
  expect(await screen.findByText('2 doctors in 1 city')).toBeInTheDocument();
  expect(visibleText()).not.toMatch(/1 cities/);
});

test('two cities still say "across 2 cities"', async () => {
  serve({ doctors: [DOCTOR, { ...DOCTOR, id: 2, name: 'Ravi K', city: 'Anantapur' }] });
  show();
  expect(await screen.findByText('2 doctors across 2 cities')).toBeInTheDocument();
});
