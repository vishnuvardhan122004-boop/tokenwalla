import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import StaffManager from './StaffManager';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockResolvedValue({ data: [{ id: 8, name: 'Sita', upi: '', phone: '', start_time: '20:00:00', end_time: '08:00:00', active: true }] });
});

test('lists people, shows hours, and flags a missing UPI', async () => {
  render(<StaffManager hospitalId={3} />);
  expect(await screen.findByText('Sita')).toBeInTheDocument();
  expect(screen.getByText('20:00–08:00')).toBeInTheDocument();
  expect(screen.getByText('no UPI yet')).toBeInTheDocument();
});

test('adding a person posts name, UPI, PIN and hours', async () => {
  API.post.mockResolvedValue({ data: {} });
  render(<StaffManager hospitalId={3} />);
  await screen.findByText('Sita');
  await userEvent.click(screen.getByRole('button', { name: /add a person/i }));
  await userEvent.type(screen.getByLabelText('Name'), 'Latha');
  await userEvent.type(screen.getByLabelText('UPI ID'), 'latha@okhdfc');
  await userEvent.type(screen.getByLabelText('4-digit PIN'), '4321');
  await userEvent.click(screen.getByRole('button', { name: 'Add person' }));
  expect(API.post).toHaveBeenCalledWith('/hospitals/3/staff/', {
    name: 'Latha', upi: 'latha@okhdfc', phone: '', active: true,
    start_time: null, end_time: null, pin: '4321',
  });
});

test('a server error is shown against its field', async () => {
  API.post.mockRejectedValue({ response: { data: { upi: ['Enter a valid UPI ID (e.g. name@bank).'] } } });
  render(<StaffManager hospitalId={3} />);
  await screen.findByText('Sita');
  await userEvent.click(screen.getByRole('button', { name: /add a person/i }));
  await userEvent.type(screen.getByLabelText('Name'), 'X');
  await userEvent.type(screen.getByLabelText('4-digit PIN'), '1234');
  await userEvent.click(screen.getByRole('button', { name: 'Add person' }));
  expect(await screen.findByText(/valid UPI ID/)).toBeInTheDocument();
});

test('editing leaves the PIN out unless a new one is typed', async () => {
  API.patch.mockResolvedValue({ data: {} });
  render(<StaffManager hospitalId={3} />);
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
  expect(API.patch).toHaveBeenCalledWith('/hospitals/3/staff/8/', expect.not.objectContaining({ pin: expect.anything() }));
});
