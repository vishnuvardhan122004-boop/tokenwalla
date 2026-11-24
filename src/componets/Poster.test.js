/**
 * /poster/doctor/:id and /poster/scan/:id are the pages a clinic prints for its
 * wall. What has to hold: the QR points at the PRODUCTION booking page whatever
 * host the poster was opened on (jsdom's host is localhost here, so a QR built
 * from window.location would fail these), a hidden or missing provider gets no
 * poster, and Print and Share do what their buttons say.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import Poster from './Poster';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));
jest.mock('qrcode.react', () => {
  const React = require('react');
  return {
    QRCodeSVG: ({ value }) => React.createElement('div', { 'data-testid': 'qr', 'data-value': value }),
  };
});

const DOCTOR = { id: 7, name: 'Anita Rao', specialization: 'Pediatrician', hospital_name: 'City Care', city: 'Hindupur' };
const CENTRE = { id: 3, name: 'Lotus Lab', city: 'Hindupur' };

const show = (path) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/poster/doctor/:id" element={<Poster kind="doctor" />} />
      <Route path="/poster/scan/:id"   element={<Poster kind="scan" />} />
      <Route path="/poster/checkin/:id" element={<Poster kind="checkin" />} />
    </Routes>
  </MemoryRouter>,
);
const qr = () => screen.getByTestId('qr').getAttribute('data-value');
const robots = () => document.querySelector('meta[name="robots"]')?.getAttribute('content');

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockResolvedValue({ data: DOCTOR });
});

test("a doctor's poster names the doctor and the clinic, and the QR opens their booking page", async () => {
  show('/poster/doctor/7');
  expect(await screen.findByRole('heading', { level: 1, name: 'Dr. Anita Rao' })).toBeInTheDocument();
  expect(screen.getByText(/Pediatrician/)).toBeInTheDocument();
  expect(screen.getByText(/City Care/)).toBeInTheDocument();
  expect(screen.getByText('Scan to book. Skip the queue.')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/doctors/7/');
  // Production, not localhost; `src=poster` is a label nothing reads yet.
  expect(qr()).toBe('https://www.tokenwalla.com/doctor/7?src=poster');
  // The address is printed too, for a patient whose camera won't scan.
  expect(screen.getByText(/tokenwalla\.com\/doctor\/7$/)).toBeInTheDocument();
});

test("a centre's poster uses the centre page and never says Dr.", async () => {
  API.get.mockResolvedValue({ data: CENTRE });
  show('/poster/scan/3');
  expect(await screen.findByRole('heading', { level: 1, name: 'Lotus Lab' })).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/hospitals/3/');
  expect(qr()).toBe('https://www.tokenwalla.com/scan-center/3?src=poster');
});

test('a poster is never offered to Google', async () => {
  show('/poster/doctor/7');
  await screen.findByRole('heading', { level: 1 });
  await waitFor(() => expect(robots()).toBe('noindex, nofollow'));
});

test('an unknown id gets no poster and no QR', async () => {
  API.get.mockRejectedValue({ response: { status: 404 } });
  show('/poster/doctor/999');
  expect(await screen.findByText("We couldn't find this page.")).toBeInTheDocument();
  expect(screen.queryByTestId('qr')).toBeNull();
  expect(screen.queryByRole('button', { name: /print/i })).toBeNull();
});

test('a doctor at a [TEST] hospital gets no poster, as on the public pages', async () => {
  API.get.mockResolvedValue({ data: { ...DOCTOR, hospital_name: '[TEST] Demo Hospital' } });
  show('/poster/doctor/7');
  expect(await screen.findByText("We couldn't find this page.")).toBeInTheDocument();
  expect(screen.queryByTestId('qr')).toBeNull();
});

test('Print opens the print dialog', async () => {
  window.print = jest.fn();
  show('/poster/doctor/7');
  await userEvent.click(await screen.findByRole('button', { name: 'Print poster' }));
  expect(window.print).toHaveBeenCalledTimes(1);
});

test('Copy link copies the plain booking link and says so', async () => {
  const writeText = jest.fn().mockResolvedValue();
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
  show('/poster/doctor/7');
  await userEvent.click(await screen.findByRole('button', { name: 'Copy link' }));
  expect(writeText).toHaveBeenCalledWith('https://www.tokenwalla.com/doctor/7');
  expect(await screen.findByRole('button', { name: 'Link copied' })).toBeInTheDocument();
});

test('Share on WhatsApp sends the doctor and the link', async () => {
  window.open = jest.fn();
  show('/poster/doctor/7');
  await userEvent.click(await screen.findByRole('button', { name: 'Share on WhatsApp' }));
  expect(window.open).toHaveBeenCalledTimes(1);
  const [href, target] = window.open.mock.calls[0];
  expect(target).toBe('_blank');
  expect(href.startsWith('https://wa.me/?text=')).toBe(true);
  const text = decodeURIComponent(href.slice('https://wa.me/?text='.length));
  expect(text).toMatch(/Dr\. Anita Rao/);
  expect(text).toMatch(/https:\/\/www\.tokenwalla\.com\/doctor\/7$/);
});

test('the check-in poster points at the self check-in page (ROADMAP 59)', async () => {
  API.get.mockResolvedValue({ data: { ...CENTRE, self_checkin_enabled: true } });
  show('/poster/checkin/3');
  await screen.findByText('Lotus Lab');
  expect(qr()).toBe('https://www.tokenwalla.com/checkin/3?src=poster');
  expect(screen.getByText(/Scan to get your token/)).toBeInTheDocument();
  expect(screen.queryByRole('alert')).toBeNull();
});

test('the check-in poster warns staff while self check-in is off', async () => {
  API.get.mockResolvedValue({ data: { ...CENTRE, self_checkin_enabled: false } });
  show('/poster/checkin/3');
  expect(await screen.findByRole('alert')).toHaveTextContent(/Turn it on in Profile/);
});
