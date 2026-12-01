/**
 * /partner — the private influencer page (ROADMAP 81). The server decides
 * everything; these cover what the page asks and what it shows.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import Partner from './Partner';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

const ME = {
  registered: true, status: 'active', code: 'STAR5', instagram_id: 'insta_star',
  upi_id: 'star@okaxis', bank_details: '', codes_live: true, commission: '5.00', min_payout: '100.00',
  stats: { bookings: 7, completed: 4, waiting: 2, coming: '10.00', earned: '20.00', paid: '5.00', owed: '15.00' },
  recent: [{ date: '2026-11-18', status: 'COMPLETED', earned: '5.00' },
           { date: '2026-11-19', status: 'CONFIRMED', earned: '0' }],
};

const login = (role = 'patient') => {
  localStorage.setItem('access', 'a');
  localStorage.setItem('user', JSON.stringify({ name: 'Sita', role }));
};

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });

test('an approved influencer sees the code, the numbers and the payout rule', async () => {
  login();
  API.get.mockResolvedValue({ data: ME });
  render(<Partner />);
  expect(await screen.findByText('STAR5')).toBeInTheDocument();
  expect(screen.getByText('₹20.00')).toBeInTheDocument();     // earned
  expect(screen.getByText('₹15.00')).toBeInTheDocument();     // to be paid
  expect(screen.getByText('₹10.00')).toBeInTheDocument();     // coming
  expect(screen.getByText('Coming (visits not done yet)')).toBeInTheDocument();
  expect(screen.getByText(/once you have ₹100.00 to be paid/)).toBeInTheDocument();
  expect(screen.getByText(/2 booked, waiting for the visit/)).toBeInTheDocument();
  expect(screen.getByText('2026-11-18 · Completed')).toBeInTheDocument();
});

test('the earning rule says up to N visits per patient (INFLUENCER_CODE_USES)', async () => {
  login();
  API.get.mockResolvedValue({ data: { ...ME, code_uses: 5 } });
  render(<Partner />);
  expect(await screen.findByText(/for each completed visit booked with your code, up to 5 per patient/)).toBeInTheDocument();
});

test('an older server, or the number set to 1, keeps the first-visit wording', async () => {
  login();
  API.get.mockResolvedValue({ data: ME });
  render(<Partner />);
  expect(await screen.findByText(/for each patient's first visit/)).toBeInTheDocument();
});

test('a pending influencer sees the code, says it works once approved, and no numbers', async () => {
  login();
  API.get.mockResolvedValue({ data: { ...ME, status: 'pending' } });
  render(<Partner />);
  expect(await screen.findByText(/We are checking your Instagram/)).toBeInTheDocument();
  expect(screen.getByText('STAR5')).toBeInTheDocument();
  expect(screen.getByText(/works once you are approved/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Change code' })).toBeInTheDocument();
  expect(screen.queryByText('₹20.00')).not.toBeInTheDocument();
});

test('an influencer changes the code and the page reloads with it', async () => {
  login();
  API.get.mockResolvedValueOnce({ data: ME })
    .mockResolvedValueOnce({ data: { ...ME, code: 'SITA2026', old_codes: ['STAR5'] } });
  API.post.mockResolvedValue({ data: {} });
  render(<Partner />);
  await userEvent.click(await screen.findByRole('button', { name: 'Change code' }));
  await userEvent.type(screen.getByLabelText(/New code/), 'sita2026');
  await userEvent.click(screen.getByRole('button', { name: 'Save' }));
  expect(API.post).toHaveBeenCalledWith('/influencers/me/code/', { code: 'SITA2026' });
  expect(await screen.findByText('SITA2026')).toBeInTheDocument();
  expect(screen.getByText('Your old code still works: STAR5')).toBeInTheDocument();
});

test("a refused code shows the server's words and keeps the old code", async () => {
  login();
  API.get.mockResolvedValue({ data: ME });
  API.post.mockRejectedValue({ response: { data: { message: 'This code is taken. Please choose another.' } } });
  render(<Partner />);
  await userEvent.click(await screen.findByRole('button', { name: 'Change code' }));
  await userEvent.type(screen.getByLabelText(/New code/), 'RAVI10');
  await userEvent.click(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('This code is taken. Please choose another.');
  expect(screen.getByText('STAR5')).toBeInTheDocument();
  expect(API.get).toHaveBeenCalledTimes(1);
});

test('a rejected influencer cannot change the code', async () => {
  login();
  API.get.mockResolvedValue({ data: { ...ME, status: 'rejected' } });
  render(<Partner />);
  expect(await screen.findByText(/could not approve/)).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Change code' })).not.toBeInTheDocument();
});

test('payout details can be changed from the dashboard', async () => {
  login();
  API.get.mockResolvedValue({ data: ME });
  API.patch.mockResolvedValue({ data: ME });
  render(<Partner />);
  const upi = await screen.findByLabelText('UPI ID');
  await userEvent.clear(upi);
  await userEvent.type(upi, 'new@oksbi');
  await userEvent.click(screen.getByRole('button', { name: 'Save payout details' }));
  expect(API.patch).toHaveBeenCalledWith('/influencers/me/', { upi_id: 'new@oksbi', bank_details: '' });
  expect(await screen.findByText('Saved.')).toBeInTheDocument();
});

test('a logged-in patient who has not applied sends the details and then sees the dashboard', async () => {
  login();
  API.get.mockResolvedValueOnce({ data: { registered: false } })
    .mockResolvedValueOnce({ data: { ...ME, status: 'pending' } });
  API.post.mockResolvedValue({ data: { status: 'pending' } });
  render(<Partner />);
  await userEvent.type(await screen.findByLabelText('Instagram ID'), 'sita.reels');
  await userEvent.type(screen.getByLabelText('UPI ID'), 'sita@oksbi');
  await userEvent.click(screen.getByRole('button', { name: 'Apply' }));
  expect(API.post).toHaveBeenCalledWith('/influencers/apply/',
    { instagram_id: 'sita.reels', upi_id: 'sita@oksbi', bank_details: '' });
  expect(await screen.findByText(/We are checking your Instagram/)).toBeInTheDocument();
});

test('someone who is not logged in can log in and land on the dashboard', async () => {
  API.post.mockResolvedValue({ data: { access: 'a', refresh: 'r', user: { name: 'Sita', role: 'patient' } } });
  API.get.mockResolvedValue({ data: ME });
  render(<Partner />);
  await userEvent.click(await screen.findByRole('button', { name: 'I have an account' }));
  await userEvent.type(screen.getByLabelText('Mobile'), '9222200001');
  await userEvent.type(screen.getByLabelText('Password'), 'Sunrise123');
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }));
  expect(API.post).toHaveBeenCalledWith('/auth/login/', { mobile: '9222200001', password: 'Sunrise123' });
  expect(await screen.findByText('STAR5')).toBeInTheDocument();
  expect(localStorage.getItem('access')).toBe('a');
});

test('a new person must verify their mobile before registering', async () => {
  render(<Partner />);
  await userEvent.type(await screen.findByLabelText('Your name'), 'Insta Star');
  await userEvent.type(screen.getByLabelText('Instagram ID'), 'insta_star');
  await userEvent.type(screen.getByLabelText('UPI ID'), 'star@okaxis');
  await userEvent.click(screen.getByRole('button', { name: 'Apply' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Please verify your mobile number first.');
  expect(API.post).not.toHaveBeenCalled();
});

test('a hospital or shop login is told to use a patient account', async () => {
  login('shop');
  API.get.mockResolvedValue({ data: { registered: false } });
  render(<Partner />);
  expect(await screen.findByText(/log in with a patient account/i)).toBeInTheDocument();
});

test('a failed login shows the server\'s words', async () => {
  API.post.mockRejectedValue({ response: { data: { message: 'Invalid credentials' } } });
  render(<Partner />);
  await userEvent.click(await screen.findByRole('button', { name: 'I have an account' }));
  await userEvent.type(screen.getByLabelText('Mobile'), '9222200001');
  await userEvent.type(screen.getByLabelText('Password'), 'x');
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid credentials');
});

test('the sign-up pitch makes no first-booking-only promise (a code works on up to INFLUENCER_CODE_USES bookings)', () => {
  render(<Partner />);
  expect(screen.getByText(/When a patient books with your code, they save ₹5, and you earn ₹5 once the visit is done\./)).toBeInTheDocument();
  expect(screen.queryByText(/first doctor token/)).not.toBeInTheDocument();
});

test('a registered influencer is remembered so the site menu shows Partner dashboard', async () => {
  login();
  API.get.mockResolvedValue({ data: ME });
  render(<Partner />);
  await screen.findByText('STAR5');
  expect(JSON.parse(localStorage.getItem('user'))).toEqual({ name: 'Sita', role: 'patient', is_influencer: true });
});

test('someone who has not applied is not marked', async () => {
  login();
  API.get.mockResolvedValue({ data: { registered: false } });
  render(<Partner />);
  await screen.findByText('Earn with TokenWalla');
  expect(JSON.parse(localStorage.getItem('user')).is_influencer).toBeUndefined();
});
