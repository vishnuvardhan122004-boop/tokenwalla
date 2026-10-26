/**
 * ROADMAP 53 slice 4: a doctor or a test may limit how far ahead a patient can
 * book. The server refuses a later date either way; these pin that the date
 * strip stops offering one, and that a provider with no limit keeps the week.
 */
import '../i18n';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import DoctorDetails from './DoctorsDetails';
import ScanCenterDetails from './ScanCenterDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const DOCTOR = {
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 1, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM'], days: ['Mon'], max_per_slot: 10, mobile: '9000000002',
};

const showDoctor = (over) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: { ...DOCTOR, ...over } });
    if (url === '/hospitals/3/') return Promise.resolve({ data: { id: 3 } });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
};

const CENTRE = { id: 7, name: 'Vijaya Diagnostics', city: 'Hindupur', kind: 'SCAN_CENTER', mobile: '9000000001' };
const scanRow = (id, name, over = {}) => ({
  id, name, modality: 'MRI', price: 300, duration_minutes: 10, slots: ['09:00 AM'], days: [], keywords: '', ...over,
});

const showCentre = (scans) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/hospitals/7/') return Promise.resolve({ data: CENTRE });
    if (url === '/scans/') return Promise.resolve({ data: scans });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/scan-center/7']}>
      <Routes><Route path="/scan-center/:id" element={<ScanCenterDetails />} /></Routes>
    </MemoryRouter>,
  );
};

// The page says "Dr. Anita Rao", so wait on the strip itself.
const stripShown = () => waitFor(() => expect(document.querySelector('.dd-date-row')).not.toBeNull());
const chips = () => document.querySelectorAll('.dd-date-chip').length;
const pills = () => document.querySelectorAll('.sc-date').length;

beforeEach(() => jest.clearAllMocks());

describe('doctor page', () => {
  test('no limit keeps the 7-day strip', async () => {
    showDoctor({ max_days_ahead: null });
    await stripShown();
    expect(chips()).toBe(7);
  });

  test('a window of 1 offers today and tomorrow only', async () => {
    showDoctor({ max_days_ahead: 1 });
    await stripShown();
    expect(chips()).toBe(2);
  });

  test('a doctor an older API served without the key keeps the week', async () => {
    showDoctor({});
    await stripShown();
    expect(chips()).toBe(7);
  });
});

describe('centre page', () => {
  test('each test carries its own window', async () => {
    showCentre([
      scanRow(1, 'MRI Brain', { max_days_ahead: 2 }),
      scanRow(2, 'X-Ray Chest'),
    ]);

    await userEvent.click(await screen.findByRole('button', { name: /MRI Brain/ }));
    expect(pills()).toBe(3);                       // today + 2

    await userEvent.click(screen.getByRole('button', { name: /X-Ray Chest/ }));
    expect(pills()).toBe(7);                       // no limit: the week
  });
});
