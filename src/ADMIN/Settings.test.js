import { render, screen } from '@testing-library/react';
import Settings from './Settings';

afterEach(() => localStorage.clear());

test('shows the admin details and no buttons that pretend to do something', () => {
  localStorage.setItem('user', JSON.stringify({ role: 'admin', name: 'Boss', mobile: '9000000009' }));
  render(<Settings />);
  expect(screen.getByLabelText('Mobile Number')).toHaveValue('9000000009');
  expect(screen.getByLabelText('Full Name')).toHaveValue('Boss');
  // Save, Update Password, Clear Cache and Export Data did nothing.
  expect(screen.queryByRole('button')).toBeNull();
  expect(screen.queryByText(/v1\.0\.0/)).toBeNull();
});
