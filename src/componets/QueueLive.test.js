/**
 * /q/:key — Share my queue's public page (ROADMAP 84). No login; it reads the
 * live endpoint with plain axios and shows a number only when the server sends one.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import axios from 'axios';
import i18n from '../i18n';
import QueueLive from './QueueLive';

jest.mock('axios', () => {
  const instance = { get: jest.fn(), post: jest.fn(), interceptors: { request: { use: jest.fn() }, response: { use: jest.fn() } } };
  return { __esModule: true, default: { ...instance, create: () => instance, get: jest.fn() } };
});

const show = (path = '/q/KEY') => render(
  <MemoryRouter initialEntries={[path]}><Routes><Route path="/q/:key" element={<QueueLive />} /></Routes></MemoryRouter>,
);
const reply = (d) => axios.get.mockResolvedValue({ data: { provider_name: 'Anita Rao', provider_kind: 'DOCTOR',
  hospital_name: 'City Care', date: '2026-11-24', slot: '10:00 AM', doctor_id: 7, queue_position: null,
  delay_minutes: 0, delay_reason: '', ...d } });

beforeEach(() => jest.clearAllMocks());
afterEach(() => i18n.changeLanguage('en'));

test('waiting with the desk live: how many are ahead, and the doctor late', async () => {
  reply({ state: 'waiting', queue_position: 3, delay_minutes: 20 });
  show();
  expect(await screen.findByText('2 people ahead')).toBeInTheDocument();
  expect(screen.getByText(/Dr\. Anita Rao · City Care/)).toBeInTheDocument();
  expect(screen.getByText(/running 20 min late/)).toBeInTheDocument();
  expect(axios.get).toHaveBeenCalledWith(expect.stringMatching(/\/bookings\/live\/KEY\/$/));
});

test('no number from the server: just the booked time', async () => {
  reply({ state: 'waiting' });
  show();
  expect(await screen.findByText('Booked for 10:00 AM')).toBeInTheDocument();
});

test('first in line, with the doctor, held, done', async () => {
  for (const [d, text] of [[{ state: 'waiting', queue_position: 1 }, 'Next in line'],
                           [{ state: 'with_doctor' }, 'With the doctor now'],
                           [{ state: 'on_hold' }, 'The desk has paused this token for now'],
                           [{ state: 'done' }, /This visit is over/]]) {
    reply(d);
    const { unmount } = show();
    expect(await screen.findByText(text)).toBeInTheDocument();
    unmount();
  }
});

test('a bad link says so; the sender\'s language is used', async () => {
  axios.get.mockRejectedValue({ response: { status: 404 } });
  show('/q/KEY?lang=hi');
  expect(await screen.findByText('यह लिंक सही नहीं है।')).toBeInTheDocument();
});
