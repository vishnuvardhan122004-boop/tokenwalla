/** Doctor list order: available beats popular; views break ties between equals. */
import '../i18n';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const doc = (id, name, extra) => ({
  id, name, specialization: 'General', city: 'Hindupur', experience: 5,
  slots: [], fee: 200, available: true, hospital_name: 'City Care', view_count: 0, ...extra,
});

const order = async (doctors) => {
  API.get.mockImplementation((url) =>
    Promise.resolve({ data: url === '/doctors/' ? doctors : [] }));
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);
  await screen.findByText(/Zed/);
  return screen.getAllByText(/Dr\. (Zed|Amy|Bob)/).map(e => e.textContent.replace(/^Dr\.\s*/, ''));
};

test('an available doctor outranks a far more viewed unavailable one', async () => {
  const names = await order([
    doc(1, 'Amy', { available: false, view_count: 100000 }),
    doc(2, 'Zed', { available: true, view_count: 0 }),
  ]);
  expect(names).toEqual(['Zed', 'Amy']);
});

test('between equals, more views ranks first', async () => {
  const names = await order([
    doc(1, 'Amy', { view_count: 0 }),
    doc(2, 'Zed', { view_count: 1000 }),
  ]);
  expect(names).toEqual(['Zed', 'Amy']);
});

test('a much-tapped doctor outranks a newly added one with more experience and slots', async () => {
  const names = await order([
    doc(1, 'Zed', { experience: 30, slots: ['9', '10', '11', '12', '1', '2', '3', '4', '5', '6'], view_count: 0 }),
    doc(2, 'Amy', { experience: 5, slots: ['9', '10'], view_count: 200 }),
  ]);
  expect(names).toEqual(['Amy', 'Zed']);
});

test('completed bookings lift a doctor above one with the same taps', async () => {
  const names = await order([
    doc(1, 'Amy', { view_count: 10, booking_count: 0 }),
    doc(2, 'Zed', { view_count: 10, booking_count: 100 }),
  ]);
  expect(names).toEqual(['Zed', 'Amy']);
});
