/**
 * ROADMAP 33: the server now 404s a pending, rejected or [TEST] centre for
 * everyone but its owner and admins. That is "not public", not "offline", so
 * the page says so and offers the way back instead of implying a retry helps.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import ScanCenterDetails from './ScanCenterDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(() => Promise.resolve({})) },
}));

const show = () => render(
  <MemoryRouter initialEntries={['/scan-center/7']}>
    <Routes><Route path="/scan-center/:id" element={<ScanCenterDetails />} /></Routes>
  </MemoryRouter>,
);
const failWith = (status) => {
  const err = Object.assign(new Error('x'), status ? { response: { status } } : {});
  API.get.mockImplementation((url) =>
    url.startsWith('/hospitals/') ? Promise.reject(err) : Promise.resolve({ data: [] }));
};

beforeEach(() => jest.clearAllMocks());

test('a 404 reads as not available, with the way back', async () => {
  failWith(404);
  show();
  expect(await screen.findByText(/not available on TokenWalla right now/)).toBeInTheDocument();
  expect(screen.getByText('← Back to browse')).toBeInTheDocument();
  expect(screen.queryByText(/could not load/)).not.toBeInTheDocument();
});

test('a network failure still reads as a load failure', async () => {
  failWith(null);
  show();
  expect(await screen.findByText('We could not load this centre.')).toBeInTheDocument();
});
