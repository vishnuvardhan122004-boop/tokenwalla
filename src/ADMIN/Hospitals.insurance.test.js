/** ROADMAP 109: the admin edits a hospital's insurance from the hospital list. */
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hospitals from './Hospitals';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), patch: jest.fn(), delete: jest.fn(), post: jest.fn() },
}));

const hospital = {
  id: 7, name: 'Multi Care', city: 'Hindupur', mobile: '9111100101', address: 'Main Road',
  status: 'active', kind: 'HOSPITAL', capabilities: {}, insurance_schemes: ['ESI'], insurance_other: '',
};

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [] : [hospital] }));
});

test('the Insurance button opens the boxes for that hospital and Save sends them', async () => {
  API.patch.mockResolvedValue({ data: { insurance_schemes: ['ESI', 'CGHS'], insurance_other: 'X' } });
  render(<MemoryRouter><Hospitals /></MemoryRouter>);
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());
  fireEvent.click(screen.getByRole('button', { name: /insurance/i }));
  expect(screen.getByRole('checkbox', { name: 'ESI' })).toBeChecked();
  fireEvent.click(screen.getByRole('checkbox', { name: 'CGHS' }));
  fireEvent.change(screen.getByLabelText(/^Other insurance you accept/), { target: { value: 'X' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save insurance' }));
  await waitFor(() => expect(screen.getByText('Insurance saved.')).toBeInTheDocument());
  expect(API.patch).toHaveBeenCalledWith('/hospitals/7/', { insurance_schemes: ['ESI', 'CGHS'], insurance_other: 'X' });
  expect(screen.queryByLabelText(/^Other insurance you accept/)).not.toBeInTheDocument();
});

test('Cancel sends nothing', async () => {
  render(<MemoryRouter><Hospitals /></MemoryRouter>);
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());
  fireEvent.click(screen.getByRole('button', { name: /insurance/i }));
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
  expect(API.patch).not.toHaveBeenCalled();
  expect(screen.queryByLabelText(/^Other insurance you accept/)).not.toBeInTheDocument();
});
