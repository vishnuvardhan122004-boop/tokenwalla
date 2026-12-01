// An influencer logs in like any patient; the menu links their /partner
// dashboard the way an admin's links the Admin Panel.
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import '../i18n';
import Navbar from './Navbar';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(() => Promise.reject(new Error('no'))), post: jest.fn() },
  logoutUser: jest.fn(),
}));

const asPatient = (extra = {}) => {
  localStorage.setItem('access', 'tok');
  localStorage.setItem('user', JSON.stringify({ name: 'Sita', role: 'patient', ...extra }));
  render(<MemoryRouter><Navbar /></MemoryRouter>);
};

afterEach(() => localStorage.clear());

test('an influencer gets Partner Dashboard in the menu', async () => {
  asPatient({ is_influencer: true });
  await userEvent.click(screen.getAllByRole('button', { name: /Sita/ })[0]);
  const links = screen.getAllByRole('link', { name: /Partner Dashboard/ });
  expect(links.length).toBeGreaterThan(0);
  links.forEach((l) => expect(l).toHaveAttribute('href', '/partner'));
});

test('a plain patient does not', async () => {
  asPatient();
  await userEvent.click(screen.getAllByRole('button', { name: /Sita/ })[0]);
  expect(screen.queryByRole('link', { name: /Partner Dashboard/ })).toBeNull();
});
