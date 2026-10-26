/**
 * Tapping a city on the home page asks one question — what are you looking
 * for there? — and the answer only chooses which list opens. Nothing is stored
 * or sent, so these tests read the links the dialog offers and follow one.
 */
import '../i18n';
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';
import Hero from './Hero';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const DOCTORS = [
  { id: 1, name: 'Asha Rao', specialization: 'Cardiologist', city: 'Hindupur', hospital: 10,
    hospital_name: 'Sri Sai Hospital', experience: 8, available: true, slots: [], fee: 200,
    image: 'https://placehold.co/150x150?text=Doctor' },
  { id: 2, name: 'Dr. Naidu', specialization: 'Eye', city: 'Anantapur', hospital: 12,
    hospital_name: 'Lotus Clinic', experience: 5, available: true, slots: [], fee: 200,
    image: 'https://placehold.co/150x150?text=Doctor' },
];
const CENTRES = [
  { id: 5, name: 'Vijaya Diagnostics', city: 'Hindupur', kind: 'SCAN_CENTER', segments: ['SCAN'] },
  { id: 6, name: 'Sri Scans', city: 'Anantapur', kind: 'SCAN_CENTER', segments: ['SCAN'] },
];

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockImplementation((url) => {
    if (url.startsWith('/payment/pass')) return Promise.resolve({ data: { enabled: false } });
    if (url === '/hospitals/') return Promise.resolve({ data: CENTRES });
    if (url === '/scans/') return Promise.resolve({ data: [] });
    return Promise.resolve({ data: DOCTORS });
  });
});

const show = (entry = '/') => render(
  <MemoryRouter initialEntries={[entry]}>
    <Routes>
      <Route path="/" element={<Hero />} />
      <Route path="/alldoctor" element={<AllDoctor />} />
    </Routes>
  </MemoryRouter>,
);

const cityLink = async (name) => {
  const group = await screen.findByLabelText('Choose your city');
  return (await within(group).findByText(name)).closest('a');
};
const dialog = () => screen.getByRole('dialog', { name: 'What are you looking for in Hindupur?' });

test('a plain tap on a city asks the question instead of leaving the page', async () => {
  show();
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

  await userEvent.click(await cityLink('Hindupur'));

  const d = within(dialog());
  expect(d.getByRole('link', { name: 'Doctor' })).toHaveAttribute('href', '/alldoctor?q=Hindupur');
  expect(d.getByRole('link', { name: 'Scan or test' }))
    .toHaveAttribute('href', '/alldoctor?kind=SCAN_CENTER&q=Hindupur');
  expect(d.getByRole('link', { name: 'Hospital' })).toHaveAttribute('href', '/doctors/hindupur');
  // Still the home page behind it.
  expect(screen.getByRole('search')).toBeInTheDocument();
});

test("the city link keeps its real href, and a ctrl-click skips the question", async () => {
  show();
  const link = await cityLink('Hindupur');
  expect(link).toHaveAttribute('href', '/doctors/hindupur');

  fireEvent.click(link, { ctrlKey: true });
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});

test('Esc, the close button and the backdrop all close it', async () => {
  show();
  await userEvent.click(await cityLink('Hindupur'));
  await userEvent.keyboard('{Escape}');
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

  await userEvent.click(await cityLink('Hindupur'));
  await userEvent.click(screen.getByRole('button', { name: 'Close' }));
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

  await userEvent.click(await cityLink('Hindupur'));
  await userEvent.click(dialog().parentElement);          // the backdrop
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});

test('the question is about the tapped city, not the busiest one', async () => {
  show();
  await userEvent.click(await cityLink('Anantapur'));
  const d = within(screen.getByRole('dialog', { name: 'What are you looking for in Anantapur?' }));
  expect(d.getByRole('link', { name: 'Hospital' })).toHaveAttribute('href', '/doctors/anantapur');
});

test('Scan or test opens the Scan Centres tab with that city already searched', async () => {
  show();
  await userEvent.click(await cityLink('Hindupur'));
  // The route change lands in a transition, after the click's own act() ends.
  await act(async () => {
    await userEvent.click(within(dialog()).getByRole('link', { name: 'Scan or test' }));
  });

  expect(await screen.findByText('Vijaya Diagnostics')).toBeInTheDocument();
  await screen.findByRole('option', { name: 'Hindupur' });   // the doctor list has landed too
  expect(screen.getByRole('button', { name: /Scan Centres/ })).toHaveAttribute('aria-pressed', 'true');
  expect(screen.getByPlaceholderText(/search/i)).toHaveValue('Hindupur');
  expect(screen.queryByText('Sri Scans')).not.toBeInTheDocument();   // another city's centre
});

test('Doctor opens the doctor list for the city; an unknown ?kind= is ignored', async () => {
  show('/alldoctor?kind=HOSPITAL&q=Hindupur');
  expect(await screen.findByText('Dr. Asha Rao')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Doctors/ })).toHaveAttribute('aria-pressed', 'true');
  expect(screen.queryByText('Dr. Naidu')).not.toBeInTheDocument();
});
