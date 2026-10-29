/**
 * The way into /poster/...: a Poster link on each doctor card, and one on a
 * centre's tests list. A link that points at the wrong id prints a poster for
 * somebody else's doctor, so the hrefs are the thing to pin.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const doctor = (id, name) => ({
  id, name, specialization: 'ENT', experience: 4, mobile: '9000000603', landline: '',
  whatsapp_number: '', available: true, running_delay_minutes: 0, days: ['Mon'], slots: [], max_per_slot: 10,
});

const setup = (hospital, { doctors = [], scans = [] } = {}) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: doctors });
    if (url === '/scans/') return Promise.resolve({ data: scans });
    if (url.startsWith('/doctors/')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
  render(<MemoryRouter initialEntries={['/?tab=doctors']}><Hdashboard /></MemoryRouter>);
};

beforeEach(() => jest.clearAllMocks());
afterEach(() => localStorage.clear());

test("each doctor card links to that doctor's poster, in a new tab", async () => {
  setup({ id: 1, name: 'City Hospital' }, { doctors: [doctor(7, 'Kumar'), doctor(9, 'Rao')] });
  await screen.findByText('Kumar');
  const links = screen.getAllByRole('link', { name: 'Poster' });
  expect(links.map(l => l.getAttribute('href'))).toEqual(['/poster/doctor/7', '/poster/doctor/9']);
  links.forEach(l => expect(l).toHaveAttribute('target', '_blank'));
});

test("a centre's tests list links to the centre's poster", async () => {
  setup({ id: 4, name: 'Lotus Lab', kind: 'BLOOD_CENTER' }, {
    scans: [{
      id: 1, name: 'Lipid Profile', modality: 'Blood Test', price: 400, duration_minutes: 15, max_per_slot: 1,
      available: true, slots: ['10:00 AM'], days: ['Mon'], prep_instructions: '',
      payment_collection_mode: 'SERVICE_ONLY', booking_cutoff_hours: null,
    }],
  });
  await screen.findByText('Lipid Profile');
  expect(screen.getByRole('link', { name: 'Poster' })).toHaveAttribute('href', '/poster/scan/4');
});

test('a hospital with no doctors has no Poster link to click', async () => {
  setup({ id: 1, name: 'City Hospital' });
  await screen.findByRole('button', { name: /doctors/i });
  expect(screen.queryByRole('link', { name: 'Poster' })).toBeNull();
});
