/**
 * ROADMAP 38 — the doctor booking page in hi / te / kn.
 *
 * DoctorsDetails.js was entirely hard-coded English — the page every doctor
 * booking goes through — while its About panel was already translated (#144),
 * so a Telugu patient got a mixed page. This renders it in each language, for
 * a slotted doctor (date strip, slot states, the booking card's money lines)
 * and a walk-in one, and checks no English chrome survives in the text or in
 * aria/alt/title. Names, city, specialization and hospital text are data.
 */
import i18n from '../i18n';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const DICTS = { hi: require('../i18n/hi.json'), te: require('../i18n/te.json'), kn: require('../i18n/kn.json') };

const DOCTOR = {
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 1, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM', '10:00 AM', '04:00 PM'], days: ['Mon', 'tue'], max_per_slot: 10, mobile: '9000000002',
};
const HOSPITAL = {
  id: 3, open_time: '08:00', close_time: '20:00', description: 'Since 1990', services: ['OPD'],
  gallery: [{ id: 1, url: 'https://example.com/h.jpg' }], landline: '08556000000',
};
// One slot with a place left, one full, one past the booking cutoff.
const AVAIL = {
  '09:00 AM': { booked: 9, max: 10, full: false },
  '10:00 AM': { booked: 10, max: 10, full: true },
  '04:00 PM': { booked: 0, max: 10, full: true, too_soon: true },
};

const serve = (doctor = DOCTOR) => {
  // CRA runs with resetMocks, so stubs are set per test.
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/doctors/5/') return Promise.resolve({ data: doctor });
    if (url === '/hospitals/3/') return Promise.resolve({ data: HOSPITAL });
    if (url.startsWith('/doctors/5/slot-availability/')) return Promise.resolve({ data: AVAIL });
    return Promise.resolve({ data: {} });
  });
};
const show = () => render(
  <MemoryRouter initialEntries={['/doctor/5']}>
    <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
  </MemoryRouter>,
);
// Rendered text, without the page's inline <style> blocks.
const visibleText = () => {
  const body = document.body.cloneNode(true);
  body.querySelectorAll('style').forEach(el => el.remove());
  return body.textContent;
};
// What a screen reader announces, and what a tooltip shows.
const attrText = () => [...document.querySelectorAll('[aria-label],[alt],[title]')]
  .map(e => ['aria-label', 'alt', 'title'].map(a => e.getAttribute(a) || '').join(' ')).join(' ');

// Every piece of the page's own English a patient could see or hear.
const ENGLISH = [
  'Back', 'Share', 'yrs exp', 'yr exp', 'Available Today', 'View on Map', 'Years Exp', 'Daily Slots',
  'Per Slot', 'Select Date', 'Select Time Slot', 'Available', 'Filling up', 'Fully booked', 'Morning',
  'Afternoon', 'Evening', 'Too soon', 'Full', ' left', 'remaining', 'Book Appointment', 'Instant',
  'Doctor', 'Date', 'Slot', 'Not selected', 'Consultation Fee', 'Pay & Book', 'platform fee',
  'Secured by', 'Cards', 'Wallets', 'Refundable', 'Today', 'Too close', 'Login to Book',
  'Walk-in', 'walk-in', 'Visit', 'Hospital hours', 'Days Open', 'Call ', 'Pay the', 'No online',
  'Open now', 'Closed', 'SERVICES', 'PHOTOS', 'About the', 'Open photo', 'Facility',
  'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun',
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
  localStorage.setItem('user', JSON.stringify({ name: 'Patient' }));
});
afterEach(() => {
  localStorage.removeItem('user');
  act(() => { i18n.changeLanguage('en'); });
});

test('English: the slot tooltip reads "1 slot remaining", and one year is singular', async () => {
  serve();
  show();
  const slot = await screen.findByRole('button', { name: /09:00 AM/ });
  expect(await screen.findByText('1 left')).toBeInTheDocument();
  expect(slot).toHaveAttribute('title', '1 slot remaining');   // was "1 left slots remaining"
  expect(screen.getByText('1 yr exp')).toBeInTheDocument();     // was "1 yrs exp"
  expect(screen.getAllByText('Consultation Fee')[0]).toBeInTheDocument();   // card + phone bar
  // The refund is 70/60/50% and never the gateway fee or GST, so never "Refundable" alone.
  expect(screen.getByText('Part refund if cancelled 2+ hrs before slot', { exact: false })).toBeInTheDocument();
});

describe.each(Object.keys(DICTS))('%s', (lang) => {
  const d = DICTS[lang].doctorDetails;

  test('a slotted doctor: date strip, slot states and booking card carry no English', async () => {
    act(() => { i18n.changeLanguage(lang); });
    serve();
    show();
    expect((await screen.findAllByText(d.selectTimeSlot))[0]).toBeInTheDocument();   // title + phone bar
    expect(await screen.findByText(i18n.t('doctorDetails.slotsLeft', { count: 1 }))).toBeInTheDocument();
    expect(screen.getAllByText(d.consultationFee)[0]).toBeInTheDocument();
    expect(screen.getByText(d.selectSlotFirst)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /09:00 AM/ }));
    expect(screen.getAllByText(d.payAndBook)[0]).toBeInTheDocument();
    // The money lines under the button, in this language.
    expect(screen.getByText(d.feesAtCheckout, { exact: false })).toBeInTheDocument();
    expect(screen.getByText(d.refundNote, { exact: false })).toBeInTheDocument();

    const text = visibleText() + attrText();
    for (const english of ENGLISH) expect(text).not.toContain(english);
  });

  test('a walk-in doctor: hours, days and the call button carry no English', async () => {
    act(() => { i18n.changeLanguage(lang); });
    serve({ ...DOCTOR, slots: [] });
    show();
    expect(await screen.findByText(d.walkInLead)).toBeInTheDocument();
    expect(screen.getByText(d.visitHospital)).toBeInTheDocument();
    // Called on the hospital's landline first, in this language.
    expect(screen.getAllByText(i18n.t('doctorDetails.call', { number: '08556000000' })).length).toBeGreaterThan(0);

    const text = visibleText() + attrText();
    for (const english of ENGLISH) expect(text).not.toContain(english);
  });
});
