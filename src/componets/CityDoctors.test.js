/**
 * /doctors/:city is the page a search for "doctor appointment Hindupur" can land
 * on. What matters is the part Google reads: the doctors it lists and links to,
 * the canonical and title it gets, and that a city with nobody in it is noindex
 * instead of a second copy of the home page.
 */
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import CityDoctors from './CityDoctors';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const DOCS = [
  { id: 1, name: 'Anita Rao',  specialization: 'Pediatrician', city: 'Hindupur',  hospital: 3, hospital_name: 'City Care' },
  { id: 2, name: 'Dr. Ravi K', specialization: 'Dentist',      city: 'Hindupur ', hospital: 4, hospital_name: 'Smile Dental' },
  { id: 5, name: 'Meena',      specialization: 'Dentist,',     city: 'Hindupur',  hospital: 4, hospital_name: 'Smile Dental' },
  { id: 3, name: 'Sunil',      specialization: 'ENT',          city: 'Kadiri',    hospital: 5, hospital_name: 'Kadiri Clinic' },
  { id: 4, name: 'Tester',     specialization: 'General',      city: 'Hindupur',  hospital: 6, hospital_name: '[TEST] Demo Hospital' },
];

const show = (path) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/doctors/:city" element={<CityDoctors />} />
      <Route path="/doctors/:city/:specialty" element={<CityDoctors />} />
      <Route path="/hospital/:id" element={<CityDoctors />} />
    </Routes>
  </MemoryRouter>,
);
const head = (sel, attr) => document.querySelector(sel)?.getAttribute(attr);

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockResolvedValue({ data: DOCS });
});

test("lists the city's doctors grouped by hospital, each linked to its page", async () => {
  show('/doctors/hindupur');
  expect(await screen.findByRole('heading', { level: 2, name: 'City Care' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { level: 1, name: 'Doctors in Hindupur' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { level: 2, name: 'Smile Dental' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Dr. Anita Rao' })).toHaveAttribute('href', '/doctor/dr-anita-rao-1');
  // The stored "Dr." is not doubled, another city is left out, and so is a [TEST] hospital.
  expect(screen.getByRole('link', { name: 'Dr. Ravi K' })).toHaveAttribute('href', '/doctor/dr-ravi-k-2');
  expect(screen.queryByText(/Sunil/)).not.toBeInTheDocument();
  expect(screen.queryByText(/Tester/)).not.toBeInTheDocument();
});

test('gives Google its own title, description and canonical', async () => {
  show('/doctors/hindupur');
  await screen.findByRole('link', { name: 'Dr. Anita Rao' });
  await waitFor(() => expect(document.title).toBe('Doctor Appointment Token in Hindupur | TokenWalla'));
  expect(head('link[rel="canonical"]', 'href')).toBe('https://www.tokenwalla.com/doctors/hindupur');
  expect(head('meta[name="description"]', 'content')).toMatch(/3 doctors at 2 hospitals in Hindupur: Dentist, Pediatrician\./);
  expect(head('meta[name="robots"]', 'content')).toBe('index, follow');
});

test('a mis-cased URL still works and canonicalises to the lowercase one', async () => {
  show('/doctors/Hindupur');
  await screen.findByRole('link', { name: 'Dr. Anita Rao' });
  await waitFor(() => expect(head('link[rel="canonical"]', 'href')).toBe('https://www.tokenwalla.com/doctors/hindupur'));
});

test('a city with no doctors says so and is noindex', async () => {
  show('/doctors/hyderabad');
  expect(await screen.findByText("We don't have any doctors in Hyderabad yet.")).toBeInTheDocument();
  await waitFor(() => expect(head('meta[name="robots"]', 'content')).toBe('noindex, nofollow'));
});

test('a failed load is noindex too, not a "nobody here" claim', async () => {
  API.get.mockRejectedValue(new Error('down'));
  show('/doctors/hindupur');
  expect(await screen.findByText("Couldn't load doctors")).toBeInTheDocument();
  expect(screen.queryByText(/don't have any doctors/)).not.toBeInTheDocument();
  await waitFor(() => expect(head('meta[name="robots"]', 'content')).toBe('noindex, nofollow'));
});

// ── Specialty and hospital pages (ROADMAP 74) ──

test('the city page links each hospital and every specialty with enough doctors', async () => {
  show('/doctors/hindupur');
  expect(await screen.findByRole('link', { name: 'City Care' })).toHaveAttribute('href', '/hospital/3');
  // Two dentists make a page; one pediatrician does not (a thin page).
  expect(screen.getByRole('link', { name: 'Dentists' })).toHaveAttribute('href', '/doctors/hindupur/dentists');
  expect(screen.queryByRole('link', { name: 'Pediatricians' })).not.toBeInTheDocument();
});

test("a specialty page lists only that specialty's doctors, with its own title and canonical", async () => {
  show('/doctors/hindupur/dentists');
  expect(await screen.findByRole('link', { name: 'Dr. Ravi K' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { level: 1, name: 'Dentists in Hindupur' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Dr. Meena' })).toBeInTheDocument();
  expect(screen.queryByText(/Anita Rao/)).not.toBeInTheDocument();
  expect(screen.getByRole('navigation', { name: 'Breadcrumb' })).toHaveTextContent('Home › Doctors in Hindupur');
  await waitFor(() => expect(document.title).toBe('Dentists in Hindupur: Book an Appointment Token | TokenWalla'));
  expect(head('link[rel="canonical"]', 'href')).toBe('https://www.tokenwalla.com/doctors/hindupur/dentists');
  expect(head('meta[name="description"]', 'content')).toBe(
    'Book an appointment token with 2 dentists at 1 hospital in Hindupur. Pick a slot online and track your live queue position.');
  expect(head('meta[name="robots"]', 'content')).toBe('index, follow');
});

test('a specialty with one doctor, or an unknown one, is an empty noindex page', async () => {
  show('/doctors/hindupur/pediatricians');
  expect(await screen.findByText('No doctors to show on this page yet.')).toBeInTheDocument();
  expect(screen.queryByText(/Anita Rao/)).not.toBeInTheDocument();
  await waitFor(() => expect(head('meta[name="robots"]', 'content')).toBe('noindex, nofollow'));
});

test("a hospital page lists that hospital's doctors and its address", async () => {
  API.get.mockResolvedValue({ data: DOCS.map((d) => (d.hospital === 4 ? { ...d, hospital_address: 'RPGT Road' } : d)) });
  show('/hospital/4');
  expect(await screen.findByRole('heading', { level: 1, name: 'Smile Dental' })).toBeInTheDocument();
  expect(screen.getByText('RPGT Road')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Dr. Meena' })).toBeInTheDocument();
  expect(screen.queryByText(/Anita Rao/)).not.toBeInTheDocument();
  await waitFor(() => expect(document.title).toBe('Smile Dental, Hindupur: Doctors and Appointment Tokens | TokenWalla'));
  expect(head('link[rel="canonical"]', 'href')).toBe('https://www.tokenwalla.com/hospital/4');
});

test('an unknown or [TEST] hospital is an empty noindex page', async () => {
  show('/hospital/6');
  expect(await screen.findByRole('heading', { level: 1, name: 'No doctors to show on this page yet.' })).toBeInTheDocument();
  await waitFor(() => expect(head('meta[name="robots"]', 'content')).toBe('noindex, nofollow'));
});
