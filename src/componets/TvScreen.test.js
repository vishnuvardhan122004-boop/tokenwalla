/**
 * /tv/:key — the hospital's waiting-room TV (ROADMAP 104). Numbers only; the
 * QR shows only while self check-in is open; a dead link says so.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import axios from 'axios';
import TvScreen from './TvScreen';

jest.mock('axios', () => {
  const instance = { get: jest.fn(), post: jest.fn(), interceptors: { request: { use: jest.fn() }, response: { use: jest.fn() } } };
  return { __esModule: true, default: { ...instance, create: () => instance, get: jest.fn() } };
});
jest.mock('qrcode.react', () => ({ QRCodeSVG: ({ value }) => <svg data-testid="qr" data-value={value} /> }));

const DATA = {
  hospital: { name: 'Sri Sarwodhaya', city: 'Hindupur' },
  self_checkin_open: true, checkin_path: '/checkin/4',
  doctors: [
    { name: 'Anita Rao', specialization: 'Ortho', now_calling: 'A1B2C3', next: ['D4E5F6', 'G7H8I9', 'J1K2L3'], waiting: 3 },
    { name: 'Ravi Kumar', specialization: '', now_calling: null, next: [], waiting: 0 },
  ],
};
const show = () => render(
  <MemoryRouter initialEntries={['/tv/KEY']}><Routes><Route path="/tv/:key" element={<TvScreen />} /></Routes></MemoryRouter>,
);

beforeEach(() => jest.clearAllMocks());

test('a column per doctor: now calling big, the next numbers after it', async () => {
  axios.get.mockResolvedValue({ data: DATA });
  show();
  expect(await screen.findByText('Sri Sarwodhaya')).toBeInTheDocument();
  expect(screen.getByText('Dr. Anita Rao')).toBeInTheDocument();
  expect(screen.getByText('A1B2C3')).toBeInTheDocument();
  ['D4E5F6', 'G7H8I9', 'J1K2L3'].forEach((n) => expect(screen.getByText(n)).toBeInTheDocument());
  expect(screen.getByText('Dr. Ravi Kumar')).toBeInTheDocument();
  expect(axios.get).toHaveBeenCalledWith(expect.stringMatching(/\/hospitals\/tv\/KEY\/$/));
});

test('shows the self check-in QR while it is open, pointing at the production check-in page', async () => {
  axios.get.mockResolvedValue({ data: DATA });
  show();
  expect(await screen.findByTestId('qr')).toHaveAttribute('data-value', 'https://www.tokenwalla.com/checkin/4');
});

test('hides the QR when self check-in is closed', async () => {
  axios.get.mockResolvedValue({ data: { ...DATA, self_checkin_open: false, checkin_path: '' } });
  show();
  await screen.findByText('Sri Sarwodhaya');
  expect(screen.queryByTestId('qr')).toBeNull();
});

test('a dead link says so', async () => {
  axios.get.mockRejectedValue({ response: { status: 404 } });
  show();
  expect(await screen.findByText('This TV link is no longer active.')).toBeInTheDocument();
});

test('a dropped connection keeps the numbers on screen', async () => {
  axios.get.mockResolvedValueOnce({ data: DATA }).mockRejectedValue(new Error('offline'));
  show();
  await screen.findByText('A1B2C3');
  expect(screen.queryByText(/no longer active/)).toBeNull();
});
