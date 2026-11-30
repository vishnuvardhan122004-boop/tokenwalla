/**
 * Found on the live site 2026-11-14: the doctor page had no <h1> (search and
 * screen readers saw no main heading), and a slot that had already passed
 * today was tagged "Too soon", which reads as "come back later". The tag now
 * says "Closed", like the Hindi, Telugu and Kannada pages already did.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const DOCTOR = {
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 1, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM', '10:00 AM'], days: [], max_per_slot: 10, mobile: '9000000002',
};

const serve = (avail) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: DOCTOR });
    if (url === '/hospitals/3/') return Promise.resolve({ data: { id: 3 } });
    if (url.startsWith('/doctors/5/slot-availability/')) return Promise.resolve({ data: avail });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
};

const day = (over) => ({ booked: 0, max: 10, full: false, on_leave: false, ...over });

test("the doctor's name is the page's one main heading", async () => {
  serve({ '09:00 AM': day(), '10:00 AM': day() });
  expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('Anita Rao');
});

// Found live 2026-11-25: a doctor with a 24h cutoff said "Available Today"
// above a day of Closed slots. The pill is the doctor's on/off switch, not today.
test('an available doctor is "Available", never promising today', async () => {
  serve({ '09:00 AM': day({ too_soon: true }), '10:00 AM': day({ too_soon: true }) });
  await screen.findByRole('heading', { level: 1 });
  // eslint-disable-next-line testing-library/no-node-access -- the pill has no role; "Available" is also the slot legend
  expect(document.querySelector('.dd-avail-pill')).toHaveTextContent(/^Available$/);
  expect(screen.queryByText('Available Today')).toBeNull();
});

test('a slot past the booking cutoff says Closed, not Too soon', async () => {
  serve({ '09:00 AM': day({ full: true, too_soon: true }), '10:00 AM': day() });
  expect(await screen.findByText('Closed')).toBeTruthy();
  expect(screen.queryByText('Too soon')).toBeNull();
});

// ROADMAP 89 slice 4b: no hospital photo means a short band, not a tall empty
// box with a building icon; the map button is an outline beside the booking one.
test('with no hospital photo the banner is a short band, and the map button is an outline', async () => {
  serve({ '09:00 AM': day(), '10:00 AM': day() });
  await screen.findByRole('heading', { level: 1 });
  const banner = document.querySelector('.dd-banner');
  expect(banner).toHaveClass('dd-banner--empty');
  expect(banner.querySelector('.bi-hospital, img')).toBeNull();
  const map = screen.getByRole('link', { name: /View on Map/ });
  expect(map).toHaveStyle({ background: '#fff', color: '#185FA5' });
});
