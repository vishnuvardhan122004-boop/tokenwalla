import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router';
import API from '../services/api';
import Adashboard from './Adashboard';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

beforeEach(() => {
  localStorage.setItem('user', JSON.stringify({ role: 'admin', name: 'Boss' }));
  API.get.mockImplementation(url => Promise.resolve({ data:
    url.startsWith('/payment/reports/') ? { total: 3, collected: '250.40', bookings: [] }
    : url.startsWith('/auth/users/') ? { results: [] }
    : {} }));
});
afterEach(() => localStorage.clear());

const open = path => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/Adashboard" element={<Adashboard />}>
        <Route path="reports" element={<div>Reports page</div>} />
      </Route>
    </Routes>
  </MemoryRouter>,
);

test('every admin page has a link back to the Overview', async () => {
  open('/Adashboard/reports');
  await screen.findByText('Reports page');
  // Sidebar and phone strip both carry it (jsdom treats the strip as hidden).
  const links = screen.getAllByRole('link', { name: /Overview/, hidden: true });
  expect(links).toHaveLength(2);
  links.forEach(l => {
    expect(l).toHaveAttribute('href', '/Adashboard');
    expect(l).not.toHaveClass('active');   // not lit on another page
  });
});

test("Overview's money card is the paid-after-refunds total", async () => {
  open('/Adashboard');
  expect(await screen.findByText('₹250')).toBeInTheDocument();   // whole rupees fit the card
  expect(screen.getByText('Paid online, after refunds')).toBeInTheDocument();
  screen.getAllByRole('link', { name: /Overview/, hidden: true }).forEach(l => expect(l).toHaveClass('active'));
});
