// ROADMAP 112: a day the doctor doesn't work is greyed out in the date strip
// (as the app always did), and the server's closed_day says so in plain words.
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const WEEK = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const tomorrow = new Date(); tomorrow.setDate(tomorrow.getDate() + 1);
const CLOSED_DOW = WEEK[tomorrow.getDay()];

const doctor = (days) => ({
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 1, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM', '10:00 AM'], days, max_per_slot: 10, mobile: '9000000002',
});

const serve = (doc, avail) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: doc });
    if (url === '/hospitals/3/') return Promise.resolve({ data: { id: 3 } });
    if (url.startsWith('/doctors/5/slot-availability/')) return Promise.resolve({ data: avail });
    return Promise.resolve({ data: {} });
  });
  return render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
};

const slot = (over) => ({ booked: 0, max: 10, full: false, on_leave: false, leave_reason: '', ...over });
const open = { '09:00 AM': slot(), '10:00 AM': slot() };

test("the doctor's closed day is greyed out and can't be picked", async () => {
  const { container } = serve(doctor(WEEK.filter(d => d !== CLOSED_DOW)), open);
  await screen.findByText('09:00 AM');
  const chips = container.querySelectorAll('.dd-date-chip');
  expect(chips[0].disabled).toBe(false);   // today
  expect(chips[1].disabled).toBe(true);    // tomorrow, the closed day
  expect(chips[1].title).toBe('Closed on this day');
});

test('a doctor with no working days set is open every day', async () => {
  const { container } = serve(doctor([]), open);
  await screen.findByText('09:00 AM');
  container.querySelectorAll('.dd-date-chip').forEach(c => expect(c.disabled).toBe(false));
});

test("the server's closed_day shows a plain notice instead of slots", async () => {
  const shut = slot({ full: true, closed_day: true });
  serve(doctor([]), { '09:00 AM': shut, '10:00 AM': shut });
  expect(await screen.findByText('Closed on this day')).toBeTruthy();
  expect(screen.queryByText('09:00 AM')).toBeNull();
});
