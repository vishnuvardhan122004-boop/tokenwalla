/**
 * Doctor page on a phone: the fee and the next step sit in a bar at the bottom
 * (not below every slot), the hospital's About comes after booking, and a
 * Closed/Full tag sits under the slot time instead of on top of it.
 */
import '../i18n';
import { fireEvent, render, screen, within } from '@testing-library/react';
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
const day = { booked: 0, max: 10, full: false, on_leave: false };

const serve = () => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: DOCTOR });
    if (url === '/hospitals/3/') return Promise.resolve({ data: { id: 3, description: 'Open all week.' } });
    if (url.startsWith('/doctors/5/slot-availability/')) return Promise.resolve({ data: { '09:00 AM': day, '10:00 AM': day } });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/doctor/5']}>
      <Routes>
        <Route path="/doctor/:id" element={<DoctorDetails />} />
        <Route path="/payment" element={<div>PAYMENT PAGE</div>} />
        <Route path="/login" element={<div>LOGIN PAGE</div>} />
      </Routes>
    </MemoryRouter>,
  );
};

// jsdom ignores media queries, so the phone-only bar is display:none here: hence hidden: true.
const bar = async () => {
  await screen.findByRole('heading', { level: 1 });
  return within(document.querySelector('.dd-mbar'));
};

afterEach(() => localStorage.clear());

test('signed out, the bar shows the fee and sends the patient to log in', async () => {
  serve();
  const b = await bar();
  expect(b.getByText('₹200')).toBeTruthy();
  fireEvent.click(b.getByRole('button', { name: /Login to Book/, hidden: true }));
  expect(await screen.findByText('LOGIN PAGE')).toBeTruthy();
});

test('signed in, the bar asks for a slot, then Pay & Book goes to checkout', async () => {
  localStorage.setItem('user', JSON.stringify({ id: 1, role: 'patient' }));
  serve();
  const b = await bar();
  expect(b.getByRole('button', { name: 'Select Time Slot', hidden: true })).toBeTruthy();

  fireEvent.click(await screen.findByRole('button', { name: /10:00 AM/ }));
  expect(b.getByText('10:00 AM')).toBeTruthy();
  fireEvent.click(b.getByRole('button', { name: 'Pay & Book', hidden: true }));
  expect(await screen.findByText('PAYMENT PAGE')).toBeTruthy();
});

test("the hospital's About comes after the booking card", async () => {
  serve();
  const about = await screen.findByText('Open all week.');
  const card = document.querySelector('.dd-booking-card');
  expect(card.compareDocumentPosition(about) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test('a Closed/Full tag sits under the slot time, not on top of it', async () => {
  serve();
  await screen.findByRole('heading', { level: 1 });
  const css = [...document.querySelectorAll('style')].map(s => s.textContent).join('\n').replace(/\s+/g, ' ');
  expect(css).toMatch(/\.dd-slot-full-tag \{ order: 2;/);
  expect(css).not.toMatch(/\.dd-slot-full-tag \{[^}]*position: absolute/);
});
