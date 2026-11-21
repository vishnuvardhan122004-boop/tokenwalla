/**
 * The admin Support page used to show made-up numbers (+91-9000000001…) as
 * TokenWalla's phone support and as staff contacts. It shows the real support
 * number and only real admin accounts.
 */
import { render, screen } from '@testing-library/react';
import API from '../services/api';
import Support from './Support';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

test('shows the real support number and no placeholder contacts', async () => {
  API.get.mockResolvedValue({ data: [] });
  render(<Support />);
  expect(await screen.findByText('Support Contacts (0)')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: '+91-7286995933' })).toHaveAttribute('href', 'tel:+917286995933');
  expect(document.body.textContent).not.toMatch(/9000000/);
});
