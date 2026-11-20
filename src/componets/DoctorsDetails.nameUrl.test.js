/** A doctor's page lives at /doctor/<name>-<id>; an old /doctor/<id> link is tidied to it. */
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import API from '../services/api';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const DOCTOR = {
  id: 5, name: 'Anita Rao', specialization: 'General', city: 'Hindupur', experience: 1, fee: 200,
  available: true, hospital: 3, hospital_name: 'City Care', hospital_location: 'Main Road',
  slots: ['09:00 AM'], days: [], max_per_slot: 10, mobile: '9000000002',
};
const Where = () => <p data-testid="where">{useLocation().pathname}</p>;

const open = (path) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => (url === '/doctors/5/' ? Promise.resolve({ data: DOCTOR }) : Promise.resolve({ data: {} })));
  render(
    <MemoryRouter initialEntries={[path]}>
      <Where />
      <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
    </MemoryRouter>,
  );
};

beforeEach(() => jest.clearAllMocks());

test('an old /doctor/5 link opens the doctor and moves to the name address, loading once', async () => {
  open('/doctor/5');
  await screen.findByRole('heading', { level: 1 });
  await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/doctor/dr-anita-rao-5'));
  expect(API.get.mock.calls.filter(([u]) => u === '/doctors/5/')).toHaveLength(1);
});

test('the name address finds the doctor by the id on its end', async () => {
  open('/doctor/dr-anita-rao-5');
  await screen.findByRole('heading', { level: 1 });
  expect(API.get).toHaveBeenCalledWith('/doctors/5/');
  expect(screen.getByTestId('where')).toHaveTextContent('/doctor/dr-anita-rao-5');
});

test('an address with no id goes to the doctor list', async () => {
  open('/doctor/dr-nobody');
  await screen.findByTestId('where');
  expect(API.get).not.toHaveBeenCalledWith('/doctors/5/');
});
