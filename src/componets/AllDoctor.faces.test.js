/** Doctor list: cards keep the doctor's face in the photo, the phone filter bar doesn't cover it, and hospitals' search keywords are suggested. */
import '../i18n';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const css = () => [...document.querySelectorAll('style')].map(s => s.textContent).join('\n').replace(/\s+/g, ' ');

test("a doctor's photo is framed on the face, and the phone filter bar scrolls away", async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [{
    id: 1, name: 'Amy', specialization: 'General', city: 'Hindupur', experience: 5, slots: [],
    fee: 200, available: true, hospital_name: 'City Care', image: 'https://img.example/amy.jpg',
  }] : [] }));
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);

  const photo = await screen.findByAltText('Dr. Amy');
  expect(photo.parentElement).toHaveClass('card-img-wrap', 'face');
  expect(css()).toContain('.card-img-wrap.face .card-img { object-position: center 20%; }');
  expect(css()).toMatch(/@media \(max-width: 600px\) \{[^}]*\}[^@]*\.ad-filters \{ position: static; \}/);
});

test("a hospital's search keywords show up in the suggestions under the search box", async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [{
    id: 1, name: 'Amy', specialization: 'Orthopedic Surgeon', city: 'Hindupur', experience: 5, slots: [],
    fee: 200, available: true, hospital_name: 'City Care', keywords: 'fracture, knee pain',
  }] : [] }));
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  await screen.findByText(/Amy/);
  const box = screen.getByPlaceholderText(/search by doctor/i);
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: 'knee' } });
  expect(await screen.findByText('knee pain')).toBeTruthy();
});

// ROADMAP 89, slice 1: most hospitals have not uploaded a photo. A 200px empty
// box per card meant about one doctor per phone screen; the home page already
// shows initials instead.
test('a doctor with no photo gets initials in a short band, not an empty photo box', async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [{
    id: 2, name: 'Dr. Ravi Kumar', specialization: 'General', city: 'Hindupur', experience: 5, slots: [],
    fee: 200, available: true, hospital_name: 'City Care', image: null,
  }] : [] }));
  const { container } = render(<MemoryRouter><AllDoctor /></MemoryRouter>);

  const band = (await screen.findByText('RK')).closest('.card-img-wrap');
  expect(band).toHaveClass('no-photo');
  expect(band).not.toHaveClass('face');
  expect(container.querySelector('.card-img-placeholder')).toBeNull();
  expect(css()).toMatch(/\.card-img-wrap\.no-photo \{[^}]*height: 96px/);
});

test("a doctor whose fee is 0 is listed at ₹0, as on their own page, never an invented ₹15", async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [{
    id: 3, name: 'Amy', specialization: 'General', city: 'Hindupur', experience: 5, slots: [],
    fee: 0, available: true, hospital_name: 'City Care', image: null,
  }] : [] }));
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  expect(await screen.findByText('₹0')).toBeTruthy();
  expect(screen.queryByText('₹15')).toBeNull();
});

test('on a phone the header is shorter and the Doctors / Scan Centres / Blood Tests switch stays on one line', async () => {
  API.get.mockImplementation(() => Promise.resolve({ data: [] }));
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  await screen.findByRole('button', { name: /Scan Centres/ });
  const phone = css().match(/@media \(max-width: 600px\) \{ \.doc-grid[^@]*/)[0];
  expect(phone).toContain('.ad-header .tw-section-label { display: none; }');
  expect(phone).toContain('.mode-btn { flex: 1 1 auto; min-width: 0; white-space: nowrap;');
});
