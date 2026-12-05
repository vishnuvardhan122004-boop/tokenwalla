/**
 * The profile asks for the hospital's place by pinning it on the map, never by
 * pasting a Google Maps link.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hprofile from './Hprofile';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
  logoutUser: jest.fn(),
}));

const H = { id: 1, name: 'City Hospital', mobile: '9000000601', landline: '', city: 'Hindupur' };

beforeEach(() => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: H }));
  API.get.mockImplementation((url) =>
    url.includes('/payment-details/') ? Promise.reject(new Error('none'))
      : url.startsWith('/doctors/')   ? Promise.resolve({ data: [] })
      : Promise.resolve({ data: H }));
});
afterEach(() => localStorage.clear());

test('the edit form has the map pin button and no Google Maps link box', async () => {
  render(<MemoryRouter><Hprofile /></MemoryRouter>);
  await userEvent.click(await screen.findByRole('button', { name: /^edit$/i }));
  expect(await screen.findByRole('button', { name: /pin exact location on map/i })).toBeInTheDocument();
  expect(screen.queryByPlaceholderText(/maps\.google\.com/i)).toBeNull();
  expect(screen.queryByText(/google maps link/i)).toBeNull();
});
