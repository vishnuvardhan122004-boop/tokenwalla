/**
 * Continue with Google on the HOSPITAL login page, and a hospital-linked Google
 * account used on the patient page (ROADMAP 62 slice 2).
 *
 * Staff are linked from inside the dashboard, so on this page an unknown Google
 * account is told how to get linked — never offered a patient sign-up. Google's
 * script is stubbed as window.google.
 */
import { act, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import API from '../services/api';
import Hlogin from './Hlogin';
import Login from '../componets/Login';

jest.mock('../services/api', () => ({ __esModule: true, default: { post: jest.fn() } }));

// jsdom has no scrollIntoView, and useAuthKeyboard calls it on every focus.
Element.prototype.scrollIntoView = jest.fn();

const CLIENT_ID = 'web-client.apps.googleusercontent.com';
const HOSPITAL_SESSION = {
  user: { id: 1, name: 'Sri Sarwodhaya', mobile: '9333300101', role: 'hospital', hospital: { id: 3 } },
  access: 'hacc', refresh: 'href',
};
const PATIENT_SESSION = {
  user: { id: 8, name: 'Rahul', mobile: '9876543210', role: 'patient' },
  access: 'pacc', refresh: 'pref',
};

let googleCallback;
const Where = () => <div data-testid="where">{useLocation().pathname}</div>;

const mount = (path, element) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path={path} element={element} />
      <Route path="*" element={<Where />} />
    </Routes>
  </MemoryRouter>,
);

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.clear();
  process.env.REACT_APP_GOOGLE_CLIENT_ID = CLIENT_ID;
  window.google = { accounts: { id: {
    initialize: jest.fn(({ callback }) => { googleCallback = callback; }),
    renderButton: jest.fn(),
  } } };
});

afterEach(() => {
  delete process.env.REACT_APP_GOOGLE_CLIENT_ID;
  delete window.google;
  localStorage.clear();
});

const pick = async () => {
  await waitFor(() => expect(window.google.accounts.id.renderButton).toHaveBeenCalled());
  await act(async () => { await googleCallback({ credential: 'google.id.token' }); });
};

describe('hospital login page', () => {
  test('a linked staff account signs in and lands on the dashboard', async () => {
    API.post.mockResolvedValueOnce({ data: HOSPITAL_SESSION });
    mount('/Hlogin', <Hlogin />);
    await pick();
    expect(API.post).toHaveBeenCalledWith('/auth/google/', { credential: 'google.id.token' });
    expect(await screen.findByTestId('where')).toHaveTextContent('/Hdashboard');
    expect(localStorage.getItem('access')).toBe('hacc');
    expect(JSON.parse(localStorage.getItem('user')).role).toBe('hospital');
  });

  test('an unlinked Google account is told how to get linked, with no sign-up popup', async () => {
    API.post.mockResolvedValueOnce({ data: { needs_mobile: true, link_token: 'L', name: 'X', email: 'x@gmail.com' } });
    mount('/Hlogin', <Hlogin />);
    await pick();
    expect(await screen.findByRole('alert')).toHaveTextContent('Profile → Google sign-in');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(localStorage.getItem('access')).toBeNull();
  });

  test("a patient's Google account is not stored as a hospital session", async () => {
    API.post.mockResolvedValueOnce({ data: PATIENT_SESSION });
    mount('/Hlogin', <Hlogin />);
    await pick();
    expect(await screen.findByText(/patient account/)).toBeInTheDocument();
    expect(localStorage.getItem('access')).toBeNull();
    expect(screen.queryByTestId('where')).not.toBeInTheDocument();
  });

  test('a server refusal (pending hospital) is shown', async () => {
    API.post.mockImplementationOnce(() => Promise.reject({
      response: { status: 403, data: { message: 'Your hospital registration is under review.' } } }));
    mount('/Hlogin', <Hlogin />);
    await pick();
    expect(await screen.findByRole('alert')).toHaveTextContent('under review');
    expect(localStorage.getItem('access')).toBeNull();
  });
});

describe('patient login page', () => {
  test('a hospital-linked Google account still ends up on the dashboard', async () => {
    API.post.mockResolvedValueOnce({ data: HOSPITAL_SESSION });
    mount('/login', <Login />);
    await pick();
    expect(await screen.findByTestId('where')).toHaveTextContent('/Hdashboard');
  });

  test('a patient goes where patients go', async () => {
    API.post.mockResolvedValueOnce({ data: PATIENT_SESSION });
    mount('/login', <Login />);
    await pick();
    expect(await screen.findByTestId('where')).toHaveTextContent('/alldoctor');
  });
});
