/**
 * PR #226: tap a doctor's photo to see it full-screen, on the doctor page and
 * on the browse cards. On a card the photo sits inside the card's <Link>, so
 * the tap must open the viewer and NOT open the doctor page. No viewer for the
 * placeholder (no photo uploaded).
 */
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const PHOTO = 'https://res.cloudinary.com/demo/image/upload/doctor-5.jpg';
const DOCTOR = {
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 1, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM'], days: [], max_per_slot: 10, mobile: '9000000002', image: PHOTO,
};

const serve = (doctor) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/') return Promise.resolve({ data: [doctor] });
    if (url === '/doctors/5/') return Promise.resolve({ data: doctor });
    if (url === '/hospitals/3/') return Promise.resolve({ data: { id: 3 } });
    if (url === '/hospitals/' || url === '/scans/') return Promise.resolve({ data: [] });
    return Promise.resolve({ data: {} });
  });
};

const viewer = () => document.querySelector('dialog.plb');
const photos = () => Array.from(document.querySelectorAll(`img[src="${PHOTO}"]`));

beforeEach(() => jest.clearAllMocks());

test('the doctor page photo opens the viewer, and the viewer closes', async () => {
  serve(DOCTOR);
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
  await screen.findByText('09:00 AM');
  expect(viewer()).toBeNull();
  fireEvent.click(photos()[0]);
  expect(viewer()).not.toBeNull();
  expect(viewer().querySelector(`img[src="${PHOTO}"]`)).not.toBeNull();
  fireEvent.click(viewer().querySelector('.plb-close'));
  expect(viewer()).toBeNull();
});

test('a browse card photo opens the viewer instead of the doctor page', async () => {
  serve(DOCTOR);
  render(
    <MemoryRouter initialEntries={['/doctors']}>
      <Routes>
        <Route path="/doctors" element={<AllDoctor />} />
        <Route path="*" element={<div>navigated away</div>} />
      </Routes>
    </MemoryRouter>,
  );
  await screen.findByText('1 yr');
  fireEvent.click(photos()[0]);
  expect(viewer()).not.toBeNull();
  expect(screen.queryByText('navigated away')).not.toBeInTheDocument();
});

test('no photo uploaded: nothing to open', async () => {
  serve({ ...DOCTOR, image: '' });
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
  await screen.findByText('09:00 AM');
  expect(photos()).toHaveLength(0);
  expect(viewer()).toBeNull();
});
