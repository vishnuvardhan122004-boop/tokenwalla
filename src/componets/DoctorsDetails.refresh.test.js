/**
 * ROADMAP 98: the doctor page loaded its slots once, so a slot that reached
 * its booking cutoff while the page sat open still looked bookable. It now
 * asks again each minute, greys the slot out and drops it if it was picked.
 */
import { act, fireEvent, render, screen } from '@testing-library/react';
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
const day = (over) => ({ booked: 0, max: 10, full: false, on_leave: false, ...over });

afterEach(() => jest.useRealTimers());

test('a picked slot that closes while the page is open greys out and is dropped', async () => {
  jest.useFakeTimers();
  let avail = { '09:00 AM': day(), '10:00 AM': day() };
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: DOCTOR });
    if (url.startsWith('/doctors/5/slot-availability/')) return Promise.resolve({ data: avail });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
  fireEvent.click((await screen.findAllByText('09:00 AM'))[0]);
  expect(screen.getByText(/✓ 09:00 AM/)).toBeTruthy();

  avail = { '09:00 AM': day({ full: true, too_soon: true }), '10:00 AM': day() };
  await act(async () => { jest.advanceTimersByTime(60000); });

  expect(await screen.findByText('Closed')).toBeTruthy();
  expect(screen.queryByText(/✓ 09:00 AM/)).toBeNull();
});
