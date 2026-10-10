// A hospital's nav is Dashboard + Scanner — in the site navbar, and in the
// dashboard's own header (/Hdashboard is standalone: App.js renders no Navbar
// there). Scanner is the dashboard's scanner tab, kept in the URL as ?tab=.
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import '../i18n';
import API from '../services/api';
import Hdashboard from '../hospital/Hdashboard';
import Navbar from './Navbar';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));
jest.mock('../hospital/QRScanner', () => () => <div>scanner-stub</div>);

const asHospital = () => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 1, name: 'City Hospital' } }));
  API.get.mockImplementation((url) => {
    if (url.startsWith('/doctors/?hospital=')) return Promise.resolve({ data: [] });
    if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
    return Promise.reject(new Error('not found'));
  });
};

// Mirrors App.js: the site Navbar on public pages, none on /Hdashboard.
const app = (path) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/" element={<Navbar />} />
      <Route path="/Hdashboard" element={<Hdashboard />} />
    </Routes>
  </MemoryRouter>
);

afterEach(() => { localStorage.clear(); jest.clearAllMocks(); });

test('the site navbar gives a hospital Dashboard and Scanner, not the patient nav', () => {
  asHospital();
  app('/');
  expect(screen.getByRole('link', { name: 'Dashboard' })).toHaveAttribute('href', '/Hdashboard');
  expect(screen.getByRole('link', { name: 'Scanner' })).toHaveAttribute('href', '/Hdashboard?tab=scanner');
  expect(screen.queryByRole('link', { name: 'Find Doctors' })).toBeNull();
  // On phones the pill shows only initials; its name must still be the hospital.
  expect(screen.getByRole('button', { name: 'City Hospital' })).toHaveAttribute('aria-haspopup', 'menu');
});

test("the navbar's Scanner opens the dashboard on its scanner tab", async () => {
  asHospital();
  app('/');
  await userEvent.click(screen.getByRole('link', { name: 'Scanner' }));
  expect(await screen.findByText('scanner-stub')).toBeInTheDocument();
});

test("the dashboard header's Dashboard | Scanner replace its home button", async () => {
  asHospital();
  app('/Hdashboard');
  const header    = within(await screen.findByRole('navigation'));
  const dashboard = header.getByRole('button', { name: 'Dashboard' });
  const scanner   = header.getByRole('button', { name: 'Scanner' });
  expect(header.queryByRole('button', { name: /back to home/i })).toBeNull();
  expect(header.getByRole('button', { name: /profile/i })).toBeInTheDocument();
  expect(dashboard).toHaveAttribute('aria-current', 'page');

  await userEvent.click(scanner);
  expect(await screen.findByText('scanner-stub')).toBeInTheDocument();
  expect(scanner).toHaveAttribute('aria-current', 'page');

  await userEvent.click(dashboard);
  expect(screen.queryByText('scanner-stub')).toBeNull();
  expect(dashboard).toHaveAttribute('aria-current', 'page');
});

test('a patient does not get the hospital links', () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient', name: 'Asha' }));
  app('/');
  expect(screen.queryByRole('link', { name: 'Scanner' })).toBeNull();
  expect(screen.getByRole('link', { name: 'Find Doctors' })).toHaveAttribute('href', '/alldoctor');
});
