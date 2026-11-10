import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import StaffManager from './StaffManager';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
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
  await userEvent.type(screen.getByLabelText('WhatsApp number'), '9222222222');
  await userEvent.type(screen.getByLabelText('4-digit PIN'), '4321');
  await userEvent.click(screen.getByRole('button', { name: 'Add person' }));
  expect(API.post).toHaveBeenCalledWith('/hospitals/3/staff/', {
    name: 'Latha', upi: 'latha@okhdfc', phone: '9222222222', active: true,
    start_time: null, end_time: null, pin: '4321',
  });
});

test('a server error is shown against its field', async () => {
  API.post.mockRejectedValue({ response: { data: { upi: ['Enter a valid UPI ID (e.g. name@bank).'] } } });
  render(<StaffManager hospitalId={3} />);
  await screen.findByText('Sita');
  await userEvent.click(screen.getByRole('button', { name: /add a person/i }));
  await userEvent.type(screen.getByLabelText('Name'), 'X');
  await userEvent.type(screen.getByLabelText('WhatsApp number'), '9222222222');
  await userEvent.type(screen.getByLabelText('4-digit PIN'), '1234');
  await userEvent.click(screen.getByRole('button', { name: 'Add person' }));
  expect(await screen.findByText(/valid UPI ID/)).toBeInTheDocument();
});

test('editing leaves the PIN out unless a new one is typed', async () => {
  API.patch.mockResolvedValue({ data: {} });
  render(<StaffManager hospitalId={3} />);
  await userEvent.click(await screen.findByRole('button', { name: 'Edit' }));
  await userEvent.type(screen.getByLabelText('WhatsApp number'), '9111111111');
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
  expect(API.patch).toHaveBeenCalledWith('/hospitals/3/staff/8/', expect.not.objectContaining({ pin: expect.anything() }));
});

test('the PIN is shown once after saving, and Reset PIN sends only a new PIN-bearing edit', async () => {
  API.post.mockResolvedValue({ data: {} });
  API.patch.mockResolvedValue({ data: {} });
  render(<StaffManager hospitalId={3} />);
  await screen.findByText('Sita');
  expect(screen.getByText('add a number')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Reset PIN' }));
  await userEvent.type(screen.getByLabelText('WhatsApp number'), '9111111111');
  await userEvent.type(screen.getByLabelText('New PIN (leave blank to keep)'), '5678');
  await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
  expect(API.patch).toHaveBeenCalledWith('/hospitals/3/staff/8/', expect.objectContaining({ pin: '5678', phone: '9111111111' }));
  expect(await screen.findByRole('status')).toHaveTextContent("Sita's PIN is 5678");
  await userEvent.click(screen.getByRole('button', { name: 'Hide PIN' }));
  expect(screen.queryByText(/PIN is 5678/)).toBeNull();
});

// ROADMAP 71: mobile number rules and Delete.
const openAdd = async () => {
  render(<StaffManager hospitalId={3} />);
  await screen.findByText('Sita');
  await userEvent.click(screen.getByRole('button', { name: /add a person/i }));
};

test('a pasted +91 number is cleaned to 10 digits, and the box has no maxLength to clip it', async () => {
  await openAdd();
  const box = screen.getByLabelText('WhatsApp number');
  expect(box).not.toHaveAttribute('maxLength');
  userEvent.paste(box, '+91 98765 43210');
  expect(box).toHaveValue('9876543210');
  expect(screen.getByRole('button', { name: 'Add person' })).toBeEnabled();
});

test('letters are dropped, and a short or wrong-start number blocks Save with a reason', async () => {
  await openAdd();
  const box = screen.getByLabelText('WhatsApp number');
  await userEvent.type(box, 'ab98765');
  expect(box).toHaveValue('98765');
  expect(screen.getByRole('button', { name: 'Add person' })).toBeDisabled();
  await userEvent.clear(box);
  await userEvent.type(box, '5876543210');
  expect(screen.getByText(/starts with 6, 7, 8 or 9/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Add person' })).toBeDisabled();
  expect(API.post).not.toHaveBeenCalled();
});

test('Delete asks first, then says when earned money is kept for payouts', async () => {
  const confirm = jest.spyOn(window, 'confirm');
  confirm.mockReturnValueOnce(false);
  API.delete.mockResolvedValue({ data: { deleted: true, kept_for_payouts: true } });
  render(<StaffManager hospitalId={3} />);
  await userEvent.click(await screen.findByRole('button', { name: 'Delete' }));
  expect(API.delete).not.toHaveBeenCalled();
  confirm.mockReturnValueOnce(true);
  await userEvent.click(screen.getByRole('button', { name: 'Delete' }));
  expect(API.delete).toHaveBeenCalledWith('/hospitals/3/staff/8/');
  expect(await screen.findByText(/still paid to them/)).toBeInTheDocument();
  confirm.mockRestore();
});
