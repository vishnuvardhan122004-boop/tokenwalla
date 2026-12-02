/**
 * Admin changes a hospital's password when its OTP never arrives.
 * The Password button opens a box, Save sends only the password to that
 * hospital, and a refusal keeps the typed text with the server's words.
 */
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hospitals from './Hospitals';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), patch: jest.fn(), delete: jest.fn(), post: jest.fn() },
}));

const hospital = {
  id: 7, name: 'Multi Care', city: 'Hindupur', mobile: '9111100101',
  address: 'Main Road', status: 'active', kind: 'HOSPITAL', capabilities: {},
};

const openBox = async () => {
  API.get.mockImplementation((url) =>
    Promise.resolve({ data: url === '/doctors/' ? [] : [hospital] }));
  render(<MemoryRouter><Hospitals /></MemoryRouter>);
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());
  fireEvent.click(screen.getByRole('button', { name: /password/i }));
  fireEvent.change(screen.getByLabelText('New password'), { target: { value: 'Fresh#Gate7731' } });
};

beforeEach(() => jest.clearAllMocks());

test('Save sends the new password for that hospital and says it worked', async () => {
  API.post.mockResolvedValue({ data: { message: 'Password changed for "Multi Care". Their devices are signed out.' } });
  await openBox();
  expect(screen.getByText(/will be signed out/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Save password' }));
  await waitFor(() => expect(screen.getByText(/Password changed for "Multi Care"/)).toBeInTheDocument());
  expect(API.post).toHaveBeenCalledWith('/hospitals/7/set-password/', { password: 'Fresh#Gate7731' });
  expect(screen.queryByLabelText('New password')).not.toBeInTheDocument();
});

test('a refused password shows why and keeps what was typed', async () => {
  API.post.mockRejectedValue({ response: { data: { message: 'This password is too common.' } } });
  await openBox();
  fireEvent.click(screen.getByRole('button', { name: 'Save password' }));
  await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('This password is too common.'));
  expect(screen.getByLabelText('New password')).toHaveValue('Fresh#Gate7731');
});

test('Cancel sends nothing', async () => {
  await openBox();
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
  expect(API.post).not.toHaveBeenCalled();
  expect(screen.queryByLabelText('New password')).not.toBeInTheDocument();
});
