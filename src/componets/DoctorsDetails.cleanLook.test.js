/**
 * ROADMAP 89, slice 2: the screen where a patient picks a slot. No legend box,
 * no four-colour fill bar in every slot, no stats row repeating the profile,
 * and no text smaller than 11px (the date chip was 7–8px on phones).
 */
import '../i18n';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const DOCTOR = {
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 12, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM', '10:00 AM'], days: [], max_per_slot: 10, mobile: '9000000002',
};

const serve = () => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: DOCTOR });
    if (url === '/hospitals/3/') return Promise.resolve({ data: { id: 3 } });
    if (url.startsWith('/doctors/5/slot-availability/')) return Promise.resolve({ data: {
      '09:00 AM': { booked: 7, max: 10, full: false, on_leave: false },   // filling up
      '10:00 AM': { booked: 2, max: 10, full: false, on_leave: false },
    } });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
};

const pageCss = () => [...document.querySelectorAll('style')]
  .map(s => s.textContent).find(t => t.includes('.dd-root')) || '';

test('the slot picker has no legend box and no fill bar in each slot', async () => {
  serve();
  await screen.findByRole('heading', { level: 1 });
  await screen.findByText(/3 left/);   // availability has loaded
  expect(document.querySelector('.dd-legend')).toBeNull();
  expect(document.querySelector('.dd-slot-bar')).toBeNull();
});

test('no stats row repeating the experience already in the profile', async () => {
  serve();
  await screen.findByRole('heading', { level: 1 });
  expect(document.querySelector('.dd-stats-row')).toBeNull();
  expect(screen.getAllByText(/12/).length).toBeGreaterThan(0);   // the profile pill still says it
});

test('no text on the doctor page is smaller than 11px, phone sizes included', async () => {
  serve();
  await screen.findByRole('heading', { level: 1 });
  const tiny = [...pageCss().matchAll(/font-size:\s*(\d+(?:\.\d+)?)px/g)]
    .map(m => Number(m[1])).filter(px => px < 11);
  expect(tiny).toEqual([]);
});
