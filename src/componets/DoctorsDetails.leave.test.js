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

const day = (over) => ({ booked: 0, max: 10, full: false, on_leave: false, leave_reason: '', ...over });

test('a leave day shows the notice and reason instead of slots', async () => {
  const closed = day({ full: true, on_leave: true, leave_reason: 'Out of station' });
  serve({ '09:00 AM': closed, '10:00 AM': closed });
  expect(await screen.findByText(/Doctor on leave — Out of station/)).toBeTruthy();
  expect(screen.queryByText('09:00 AM')).toBeNull();
});

test('an ordinary day still lists its slots', async () => {
  serve({ '09:00 AM': day(), '10:00 AM': day() });
  expect(await screen.findByText('09:00 AM')).toBeTruthy();
  expect(screen.queryByText(/Doctor on leave/)).toBeNull();
});
