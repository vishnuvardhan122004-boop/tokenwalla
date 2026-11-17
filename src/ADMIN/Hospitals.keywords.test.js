/**
 * The admin's doctor edit form has the same Search Keywords box as the
 * hospital's own form: chips that fit the specialization, tap to add, and the
 * box is sent on save. Before this the admin form had no keywords at all.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hospitals from './Hospitals';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), patch: jest.fn(), delete: jest.fn(), post: jest.fn() },
}));

const DOCTOR = {
  id: 9, name: 'Ravi', specialization: 'Orthopedic Surgeon', city: 'Hindupur',
  experience: 3, fee: 200, available: true, hospital: 1, hospital_name: 'Multi Care', keywords: 'bones',
};

test('an orthopedic doctor gets joint terms, a tap adds one, and save sends the keywords', async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data:
    url === '/doctors/' ? [DOCTOR] : url === '/doctors/9/' ? DOCTOR
      : [{ id: 1, name: 'Multi Care', city: 'Hindupur', status: 'approved', kind: 'HOSPITAL', capabilities: {} }] }));
  API.patch.mockResolvedValue({ data: DOCTOR });
  render(<MemoryRouter><Hospitals /></MemoryRouter>);

  const edits = await screen.findAllByRole('button', { name: /edit/i });
  await userEvent.click(edits.find(b => b.textContent.trim() === 'Edit'));
  const box = await screen.findByLabelText('Search Keywords');
  expect(box.value).toBe('bones');

  await userEvent.click(screen.getByRole('button', { name: '+ fracture' }));
  expect(box.value).toBe('bones, fracture, ');

  await userEvent.click(screen.getByRole('button', { name: /save|update/i }));
  await waitFor(() => expect(API.patch).toHaveBeenCalled());
  expect(API.patch.mock.calls[0][1].keywords).toBe('bones, fracture,');
});
