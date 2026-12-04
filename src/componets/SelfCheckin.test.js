/**
 * /checkin/:id — the page the reception poster's QR opens (ROADMAP 59).
 * Pick today's doctor and time, OTP the mobile (a signed-in patient skips it),
 * a new number is asked for its name only when the server says so, and the
 * token page opens with the booking.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import SelfCheckin from './SelfCheckin';

const mockNavigate = jest.fn();
jest.mock('react-router', () => ({ ...jest.requireActual('react-router'), useNavigate: () => mockNavigate }));
jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() } }));

const INFO = { hospital: { id: 4, name: 'Sri Sarwodhaya', city: 'Hindupur' }, enabled: true,
  doctors: [{ id: 7, name: 'Anita Rao', fee: 300, specialization: 'Ortho', slots: ['10:00 AM', '11:00 AM'] }] };
const BOOKING = { id: 1, token: 'TW-9', date: '2026-11-24', slot: '11:00 AM', doctor_name: 'Anita Rao',
  hospital_name: 'Sri Sarwodhaya', patient_name: 'Ravi', queue_access: true };

const show = () => render(
  <MemoryRouter initialEntries={['/checkin/4']}>
    <Routes><Route path="/checkin/:id" element={<SelfCheckin />} /></Routes>
  </MemoryRouter>,
);
const pick = async () => {
  await userEvent.click(await screen.findByRole('button', { name: /Anita Rao/ }));
  await userEvent.click(screen.getByRole('button', { name: '11:00 AM' }));
};

const SPOT = { lat: 13.8283, lng: 77.493 };
const phoneAt = (coords) => { global.navigator.geolocation = coords
  ? { getCurrentPosition: (ok) => ok({ coords: { latitude: coords.lat, longitude: coords.lng } }) }
  : { getCurrentPosition: (ok, no) => no(new Error('denied')) }; };

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.clear();
  phoneAt(SPOT);
  API.get.mockResolvedValue({ data: INFO });
});

test('lists today\'s doctors and their times from the hospital\'s page', async () => {
  show();
  expect(await screen.findByText(/Sri Sarwodhaya/)).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledWith('/bookings/self-checkin/4/');
  await userEvent.click(await screen.findByRole('button', { name: /Anita Rao/ }));
  expect(screen.getByRole('button', { name: '10:00 AM' })).toBeInTheDocument();
});

test('switched off, it says ask at the desk and offers nothing', async () => {
  API.get.mockResolvedValue({ data: { ...INFO, enabled: false, doctors: [] } });
  show();
  expect(await screen.findByText(/Please ask at the reception desk/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /Anita/ })).toBeNull();
});

test('a new number: OTP, then the name the server asks for, then the token page', async () => {
  API.post.mockImplementation((url, body) => {
    if (url === '/auth/otp/request/') return Promise.resolve({ data: { retry_after: 10 } });
    if (url === '/auth/otp/verify/') return Promise.resolve({ data: { otp_token: 'NONCE' } });
    if (!body.name) return Promise.reject({ response: { status: 400, data: { code: 'name_required' } } });
    return Promise.resolve({ data: { booking: BOOKING, access: 'A', refresh: 'R', user: { role: 'patient' } } });
  });
  show();
  await pick();
  await userEvent.type(screen.getByLabelText('Your mobile number'), '9876500011');
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));
  expect(await screen.findByRole('button', { name: /Resend in 10s/ })).toBeDisabled();
  await userEvent.type(screen.getByLabelText(/Enter the OTP/), '123456');
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  await userEvent.type(await screen.findByLabelText('Your name'), 'Ravi Kumar');
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));

  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/booking-token', expect.objectContaining({
    state: expect.objectContaining({ token: 'TW-9', slot: '11:00 AM', offlineDoctorFee: 300 }) })));
  const last = API.post.mock.calls.filter(([u]) => u === '/bookings/self-checkin/').pop()[1];
  expect(last).toEqual({ doctor_id: 7, slot: '11:00 AM', whatsapp_consent: false, ...SPOT,
                         mobile: '9876500011', otp_token: 'NONCE', name: 'Ravi Kumar' });
  expect(API.post.mock.calls.filter(([u]) => u === '/auth/otp/verify/')).toHaveLength(1); // the proof is reused
  expect(localStorage.getItem('access')).toBe('A');
});

test('a signed-in patient takes the token in one tap, no OTP', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockResolvedValue({ data: { booking: BOOKING } });
  show();
  await pick();
  expect(screen.queryByLabelText('Your mobile number')).toBeNull();
  await userEvent.click(screen.getByLabelText('Send my token on WhatsApp'));
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  expect(API.post).toHaveBeenCalledWith('/bookings/self-checkin/', { doctor_id: 7, slot: '11:00 AM', whatsapp_consent: true, ...SPOT });
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/booking-token', expect.anything()));
});

test('a second scan opens the token they already hold', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockRejectedValue({ response: { status: 409, data: { code: 'already', booking: BOOKING } } });
  show();
  await pick();
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/booking-token',
    expect.objectContaining({ state: expect.objectContaining({ token: 'TW-9' }) })));
});

test('a refusal shows the server\'s words', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockRejectedValue({ response: { status: 409, data: { code: 'slot_full', message: 'That time is full or over. Pick another.' } } });
  show();
  await pick();
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('That time is full or over');
});

test('the age box is optional and goes with the token when filled', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockResolvedValue({ data: { booking: BOOKING } });
  show();
  await pick();
  await userEvent.type(screen.getByLabelText('Your age (optional)'), '4a2');
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  expect(API.post).toHaveBeenCalledWith('/bookings/self-checkin/', expect.objectContaining({ patient_age: 42 }));
});

test('sends the phone\'s place with the token', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockResolvedValue({ data: { booking: BOOKING } });
  show();
  await pick();
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  expect(API.post).toHaveBeenCalledWith('/bookings/self-checkin/', expect.objectContaining(SPOT));
  expect(API.post.mock.calls[0][1]).not.toHaveProperty('patient_age');
});

test('location refused: says to scan at the hospital and asks the server for nothing', async () => {
  phoneAt(null);
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  show();
  await pick();
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Please scan this at the hospital.');
  expect(API.post).not.toHaveBeenCalled();
});

test('too far away shows the server\'s plain words', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockRejectedValue({ response: { status: 403, data: { code: 'too_far', message: 'Please scan this at the hospital.' } } });
  show();
  await pick();
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Please scan this at the hospital.');
});

test('the token page is opened with the day number', async () => {
  localStorage.setItem('user', JSON.stringify({ role: 'patient' }));
  localStorage.setItem('access', 'X');
  API.post.mockResolvedValue({ data: { booking: { ...BOOKING, day_number: 7 } } });
  show();
  await pick();
  await userEvent.click(screen.getByRole('button', { name: 'Get my token' }));
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/booking-token',
    expect.objectContaining({ state: expect.objectContaining({ dayNumber: 7 }) })));
});
