/**
 * Shop pages, stationery and medical (ROADMAP 72, 72d): sign-up, the dashboard's banners, the
 * booking wizard's bill (₹5 saving comes from the SERVER, never computed here),
 * the print slip, and the admin's Approve.
 */
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import ShopRegister from './ShopRegister';
import ShopDashboard from './ShopDashboard';
import ShopBook from './ShopBook';
import ShopSlip from './ShopSlip';
import Shops from '../ADMIN/Shops';
import loadRazorpay from '../services/razorpay';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));
// A stable navigate, created once: a fresh jest.fn per render re-fires effects forever.
const mockNavigate = jest.fn();
jest.mock('react-router', () => ({ ...jest.requireActual('react-router'), useNavigate: () => mockNavigate }));
jest.mock('../services/razorpay', () => ({
  __esModule: true, default: jest.fn(),
  CHECKOUT_CONFIG: jest.requireActual('../services/razorpay').CHECKOUT_CONFIG,
}));

const ME = { shop_name: 'Sri Xerox', owner_name: 'Ravi', city: 'Hindupur', status: 'active',
  discount_enabled: true, whatsapp_mobile: '9111100001', whatsapp_mobile_is_login: true,
  stats: { today: 2, month: 9, saved_month: '45.00' } };
const ROW = { id: 5, token: 'TW-111-ABC', status: 'CONFIRMED', patient_name: 'Lakshmi', patient_mobile: '9876500001',
  doctor_name: 'Dr Rao', hospital_name: 'Apollo', date: '2026-12-01', slot: '09:00 AM', paid: '20.37', refund_preview: '11.03', whatsapp_to: 'shop' };

const at = (path, ui, route = path) => render(
  <MemoryRouter initialEntries={[path]}><Routes><Route path={route} element={ui} /></Routes></MemoryRouter>);

// CRA resets every mock before each test, so the implementation is set here.
beforeEach(() => { localStorage.clear(); loadRazorpay.mockResolvedValue(true); });

describe('ShopRegister', () => {
  it('has no maxLength on the mobile box, needs OTP first, then shows the thanks state', async () => {
    API.post.mockImplementation(url => ({
      '/auth/otp/request/': Promise.resolve({ data: {} }),
      '/auth/otp/verify/': Promise.resolve({ data: { verified: true, otp_token: 'proof' } }),
      '/shops/register/': Promise.resolve({ data: { message: 'Thanks! TokenWalla will check your shop and approve it within 24 hours.' } }),
    }[url]));
    at('/shop/register', <ShopRegister />);
    expect(screen.getByText('Register your shop')).toBeInTheDocument();
    const mobile = screen.getByLabelText('Mobile');
    expect(mobile).toHaveAttribute('type', 'tel');
    expect(mobile).not.toHaveAttribute('maxLength');

    await userEvent.type(screen.getByLabelText('Shop name'), 'New Xerox');
    await userEvent.type(screen.getByLabelText('Owner name'), 'Suresh');
    await userEvent.type(mobile, '98765432109999');           // sliced to 10 digits
    expect(mobile).toHaveValue('9876543210');
    await userEvent.type(screen.getByLabelText('Password'), 'Strong1pass');
    await userEvent.type(screen.getByLabelText('Shop address'), 'Main road');
    await userEvent.type(screen.getByLabelText('City'), 'Hindupur');

    await userEvent.click(screen.getByRole('button', { name: 'Register shop' }));
    expect(await screen.findByText(/verify your mobile/i)).toBeInTheDocument();
    expect(API.post).not.toHaveBeenCalledWith('/shops/register/', expect.anything());

    await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));
    await userEvent.type(await screen.findByLabelText('OTP'), '123456');
    await userEvent.click(screen.getByRole('button', { name: 'Verify OTP' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Register shop' }));

    expect(await screen.findByText(/approve it within 24 hours/)).toBeInTheDocument();
    expect(API.post).toHaveBeenCalledWith('/shops/register/', expect.objectContaining({
      shop_name: 'New Xerox', mobile: '9876543210', otp_token: 'proof', shop_type: 'stationery' }));
    // The role is never something the client sends.
    expect(API.post.mock.calls.find(c => c[0] === '/shops/register/')[1]).not.toHaveProperty('role');
  });
});

it('ShopRegister: a medical store picks its type and it is sent (ROADMAP 72d)', async () => {
  API.post.mockImplementation(url => ({
    '/auth/otp/request/': Promise.resolve({ data: {} }),
    '/auth/otp/verify/': Promise.resolve({ data: { verified: true, otp_token: 'proof' } }),
    '/shops/register/': Promise.resolve({ data: { message: 'Thanks!' } }),
  }[url]));
  at('/shop/register', <ShopRegister />);
  const stationery = screen.getByRole('radio', { name: 'Stationery / Xerox' });
  expect(stationery).toBeChecked();
  await userEvent.click(screen.getByRole('radio', { name: 'Medical store' }));
  expect(screen.getByRole('radio', { name: 'Medical store' })).toBeChecked();
  expect(stationery).not.toBeChecked();
  for (const [label, v] of [['Shop name', 'Sai Medicals'], ['Owner name', 'Suresh'], ['Mobile', '9876543210'],
    ['Password', 'Strong1pass'], ['Shop address', 'Main road'], ['City', 'Hindupur']]) {
    await userEvent.type(screen.getByLabelText(label), v);
  }
  await userEvent.click(screen.getByRole('button', { name: 'Get OTP' }));
  await userEvent.type(await screen.findByLabelText('OTP'), '123456');
  await userEvent.click(screen.getByRole('button', { name: 'Verify OTP' }));
  await userEvent.click(await screen.findByRole('button', { name: 'Register shop' }));
  await waitFor(() => expect(API.post).toHaveBeenCalledWith('/shops/register/', expect.objectContaining({
    shop_name: 'Sai Medicals', shop_type: 'medical' })));
});

describe('ShopDashboard', () => {
  const load = (me, rows = [ROW]) => {
    API.get.mockImplementation(url => (url === '/shops/me/'
      ? Promise.resolve({ data: me })
      : Promise.resolve({ data: { count: rows.length, next: null, results: rows } })));
    at('/shop', <ShopDashboard />);
  };

  it('pending: amber banner and the Book button disabled', async () => {
    load({ ...ME, status: 'pending' }, []);
    expect(await screen.findByText(/waiting for approval/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '+ Book a token' })).toBeDisabled();
  });

  it('shows the shop type beside the city', async () => {
    load({ ...ME, shop_type: 'medical' });
    expect(await screen.findByText('Medical store · Hindupur')).toBeInTheDocument();
  });

  it('a profile with no type reads Stationery / Xerox', async () => {
    load(ME);
    expect(await screen.findByText('Stationery / Xerox · Hindupur')).toBeInTheDocument();
  });

  it('rejected: red banner', async () => {
    load({ ...ME, status: 'rejected' }, []);
    expect(await screen.findByText(/wasn't approved/)).toBeInTheDocument();
  });

  it('active with the flag on: no banner, the green pill, the stats and the bookings', async () => {
    load(ME);
    expect(await screen.findByRole('heading', { name: 'Sri Xerox' })).toBeInTheDocument();
    expect(screen.queryByText(/waiting for approval/)).toBeNull();
    expect(screen.getByText('₹5 off every booking')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '+ Book a token' })).toHaveAttribute('href', '/shop/book');
    expect(screen.getByText('45.00')).toBeInTheDocument();
    expect(screen.getAllByText('TW-111-ABC').length).toBeGreaterThan(0);
  });

  it('flag off: the pill says the discount is paused', async () => {
    load({ ...ME, discount_enabled: false });
    expect(await screen.findByText('Shop discount paused')).toBeInTheDocument();
    expect(screen.queryByText('₹5 off every booking')).toBeNull();
  });

  it('the WhatsApp number card: edit with a tel box, save, toast, then use the login number again', async () => {
    API.patch.mockImplementation((u, body) => Promise.resolve({ data: {
      whatsapp_mobile: body.whatsapp_mobile || '9111100001', whatsapp_mobile_is_login: !body.whatsapp_mobile } }));
    load(ME);
    expect(await screen.findByText('9111100001')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Use my login number' })).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: 'Edit' }));
    const box = screen.getByLabelText('WhatsApp number');
    expect(box).toHaveAttribute('type', 'tel');
    expect(box).not.toHaveAttribute('maxLength');
    await userEvent.clear(box);
    await userEvent.type(box, '922220000299');                // sliced to 10 digits
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(API.patch).toHaveBeenCalledWith('/shops/me/', { whatsapp_mobile: '9222200002' });
    expect(await screen.findByText('WhatsApp number saved')).toBeInTheDocument();
    expect(screen.getByText('9222200002')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Use my login number' }));
    expect(API.patch).toHaveBeenLastCalledWith('/shops/me/', { whatsapp_mobile: '' });
    expect(await screen.findByText('9111100001')).toBeInTheDocument();
  });

  it('each booking says who gets its WhatsApp', async () => {
    load(ME, [ROW, { ...ROW, id: 6, token: 'TW-2', whatsapp_to: 'both' }]);
    await screen.findByRole('heading', { name: 'Sri Xerox' });
    expect(screen.getAllByText('WhatsApp: Shop').length).toBeGreaterThan(0);
    expect(screen.getAllByText('WhatsApp: Both').length).toBeGreaterThan(0);
  });

  it('cancel states the refund the server worked out, and only a confirmed booking has the button', async () => {
    const confirm = jest.spyOn(window, 'confirm').mockReturnValue(true);
    API.patch.mockResolvedValue({ data: {} });
    load(ME, [ROW, { ...ROW, id: 6, status: 'COMPLETED', token: 'TW-DONE' }]);
    await screen.findByRole('heading', { name: 'Sri Xerox' });
    const cancels = screen.getAllByRole('button', { name: 'Cancel' });
    expect(cancels).toHaveLength(2);                 // table row + phone card of the one confirmed booking
    await userEvent.click(cancels[0]);
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('₹11.03'));
    await waitFor(() => expect(API.patch).toHaveBeenCalledWith('/bookings/cancel/5/'));
    confirm.mockRestore();
  });
});

describe('ShopBook', () => {
  const DOCTOR = { id: 3, name: 'Dr Rao', specialization: 'GP', hospital_name: 'Apollo', city: 'Hindupur',
    available: true, slots: ['09:00 AM', '10:00 AM'], days: [] };
  const orderWith = saving => ({ order_id: 'order_1', key: 'rzp_test_x', amount: saving === '5.00' ? '20.37' : '25.37',
    currency: 'INR', breakdown: { collection_mode: 'SERVICE_ONLY', doctor_fee: '0.00', offline_doctor_fee: '200.00',
      platform_fee: saving === '5.00' ? '15.76' : '20.00', gateway_fee: '1.50', gst_amount: saving === '5.00' ? '3.11' : '3.87',
      final_amount: saving === '5.00' ? '20.37' : '25.37', shop_saving: saving },
    customer_breakdown: { collection_mode: 'SERVICE_ONLY', doctor_fee: '0.00', offline_doctor_fee: '200.00',
      platform_fee: '20.00', gateway_fee: '1.50', gst_amount: '3.87', final_amount: '25.37', shop_saving: '0.00' } });

  const walk = async (saving, me = ME) => {
    API.get.mockImplementation(url => {
      if (url === '/shops/me/') return Promise.resolve({ data: me });
      if (url === '/doctors/') return Promise.resolve({ data: [DOCTOR, { ...DOCTOR, id: 4, name: 'Dr Far', city: 'Anantapur' }] });
      return Promise.resolve({ data: { '10:00 AM': { full: true, booked: 5, max: 5 } } });
    });
    API.post.mockResolvedValue({ data: orderWith(saving) });
    at('/shop/book', <ShopBook />);
    expect(await screen.findByText('Dr Rao')).toBeInTheDocument();
    expect(screen.queryByText('Dr Far')).toBeNull();            // city defaults to the shop's
    await userEvent.click(screen.getByText('Dr Rao'));
    const full = await screen.findByRole('button', { name: /10:00 AM · Full/ });
    expect(full).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: '09:00 AM' }));
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));

    const mobile = screen.getByLabelText('Customer mobile');
    expect(mobile).not.toHaveAttribute('maxLength');
    expect(screen.queryByRole('checkbox')).toBeNull();          // Shop only is the default: no consent to tick
    await userEvent.type(screen.getByLabelText('Customer name'), 'Lakshmi');
    await userEvent.type(mobile, '98765000019999');
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
  };

  it('step 3 shows the server bill and "You save ₹5.00", sending no amount', async () => {
    await walk('5.00');
    expect(await screen.findByText('You save ₹5.00')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Pay ₹20.37' })).toBeInTheDocument();
    // ROADMAP 72c: the normal bill, then the stationery discount, then what the shop pays.
    const row = label => screen.getByText(label).closest('tr').textContent;
    expect(row('Platform fee')).toContain('₹20.00');
    expect(row('Customer price')).toContain('₹25.37');
    expect(row('Stationery discount')).toContain('−₹5.00');
    expect(row('You pay')).toContain('₹20.37');
    expect(screen.getByText('Charge the customer ₹25.37')).toBeInTheDocument();
    expect(screen.getByText(/pay at clinic/)).toBeInTheDocument();
    const body = API.post.mock.calls.find(c => c[0] === '/payment/create-order/')[1];
    expect(body).toEqual({ doctorId: 3, date: expect.any(String), slot: '09:00 AM',
      patient_name: 'Lakshmi', patient_mobile: '9876500001', whatsapp_to: 'shop', whatsapp_consent: false });
  });

  it('Customer and Both need the consent tick before Continue; the choice is sent and summarised', async () => {
    API.get.mockImplementation(url => (url === '/shops/me/' ? Promise.resolve({ data: ME })
      : url === '/doctors/' ? Promise.resolve({ data: [DOCTOR] }) : Promise.resolve({ data: {} })));
    API.post.mockResolvedValue({ data: orderWith('5.00') });
    at('/shop/book', <ShopBook />);
    await userEvent.click(await screen.findByText('Dr Rao'));
    await userEvent.click(await screen.findByRole('button', { name: '09:00 AM' }));
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
    await userEvent.type(screen.getByLabelText('Customer name'), 'Lakshmi');
    await userEvent.type(screen.getByLabelText('Customer mobile'), '9876500001');
    expect(screen.getByLabelText(/Shop only \(your number ••••0001\)/)).toBeChecked();
    expect(screen.getByRole('button', { name: 'Continue' })).toBeEnabled();
    for (const choice of ['Customer', 'Both']) {
      await userEvent.click(screen.getByLabelText(choice));
      expect(screen.getByText('Ask the customer first.')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled();
    }
    await userEvent.click(screen.getByRole('checkbox'));
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(await screen.findByText('WhatsApp updates: Shop and customer')).toBeInTheDocument();
    expect(API.post.mock.calls.find(c => c[0] === '/payment/create-order/')[1])
      .toMatchObject({ whatsapp_to: 'both', whatsapp_consent: true });
  });

  it('a medical store sees "Medical store discount" (ROADMAP 72d)', async () => {
    await walk('5.00', { ...ME, shop_type: 'medical' });
    const row = await screen.findByText('Medical store discount');
    expect(row.closest('tr').textContent).toContain('−₹5.00');
    expect(screen.queryByText('Stationery discount')).toBeNull();
  });

  it('flag off: no saving line, the normal price', async () => {
    await walk('0.00');
    expect(await screen.findByRole('button', { name: 'Pay ₹25.37' })).toBeInTheDocument();
    expect(screen.queryByText(/You save/)).toBeNull();
    expect(screen.queryByText('Stationery discount')).toBeNull();
    expect(screen.getByText('Total')).toBeInTheDocument();
  });

  it('a passed slot says Closed, and re-tapping the doctor keeps it closed', async () => {
    API.get.mockImplementation(url => {
      if (url === '/shops/me/') return Promise.resolve({ data: ME });
      if (url === '/doctors/') return Promise.resolve({ data: [DOCTOR] });
      return Promise.resolve({ data: { '09:00 AM': { full: true, too_soon: true } } });
    });
    at('/shop/book', <ShopBook />);
    await userEvent.click(await screen.findByText('Dr Rao'));
    expect(await screen.findByRole('button', { name: /09:00 AM · Closed/ })).toBeDisabled();
    await userEvent.click(screen.getByText('Dr Rao'));
    expect(screen.getByRole('button', { name: /09:00 AM · Closed/ })).toBeDisabled();
  });

  it('a successful payment verifies the ORDER only and opens the slip', async () => {
    await walk('5.00');
    window.Razorpay = jest.fn(function (opts) { this.on = jest.fn(); this.open = () => opts.handler({}); });
    API.post.mockResolvedValueOnce({ data: { success: true, booking: { id: 77 } } });
    await userEvent.click(await screen.findByRole('button', { name: 'Pay ₹20.37' }));
    await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/shop/slip/77'));
    expect(window.Razorpay.mock.calls[0][0].amount).toBe(2037);
    // The UPI app buttons, not one pre-picked UPI app (ROADMAP 97).
    expect(window.Razorpay.mock.calls[0][0].config.display.sequence).toEqual(['block.upi']);
    expect(API.post).toHaveBeenLastCalledWith('/payment/verify/', {
      order_id: 'order_1', booking: { doctorId: 3, date: expect.any(String), slot: '09:00 AM' } });
    delete window.Razorpay;
  });
});

describe('ShopSlip', () => {
  it('prints the token, QR, hospital, "Booked at" and the reception line', async () => {
    API.get.mockResolvedValue({ data: { id: 5, token: 'TW-111-ABC', patient_name: 'Lakshmi', doctor_name: 'Dr Rao',
      hospital_name: 'Apollo', hospital_address: '1 Main Rd', hospital_mobile: '9000000002', date: '2026-12-01',
      slot: '09:00 AM', paid: '20.37', customer_price: '25.37', shop_name: 'Sri Xerox' } });
    const print = jest.spyOn(window, 'print').mockImplementation(() => {});
    const { container } = at('/shop/slip/5', <ShopSlip />, '/shop/slip/:id');
    expect(await screen.findByText('TW-111-ABC')).toBeInTheDocument();
    expect(container.querySelector('svg')).not.toBeNull();            // the QR
    expect(screen.getByText('Booked at Sri Xerox')).toBeInTheDocument();
    expect(screen.getByText('Show this slip at the hospital reception.')).toBeInTheDocument();
    // The slip shows the normal price the customer is charged, never the shop's own price.
    expect(screen.getByText('Amount charged').nextSibling.textContent).toBe('₹25.37');
    expect(screen.queryByText('₹20.37')).toBeNull();
    expect(screen.getByText('1 Main Rd')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Print' }));
    expect(print).toHaveBeenCalled();
    expect(screen.getByRole('link', { name: 'Book another' })).toHaveAttribute('href', '/shop/book');
    print.mockRestore();
  });

  it("prints the doctor's Before you come note when there is one", async () => {
    API.get.mockResolvedValue({ data: { id: 5, token: 'TW-111-ABC', patient_name: 'Lakshmi', doctor_name: 'Dr Rao',
      hospital_name: 'Apollo', date: '2026-12-01', slot: '09:00 AM', paid: '20.37', customer_price: '25.37',
      shop_name: 'Sri Xerox', instructions: 'Come fasting.' } });
    at('/shop/slip/5', <ShopSlip />, '/shop/slip/:id');
    expect(await screen.findByText('Before you come:')).toBeInTheDocument();
    expect(screen.getByText(/Come fasting\./)).toHaveClass('note');
  });
});

describe('Admin Shops', () => {
  it('lists pending shops with counts and approves one', async () => {
    const shop = { id: 9, shop_name: 'New Xerox', owner_name: 'Suresh', mobile: '9444400001', city: 'Hindupur',
      address: 'Main road', status: 'pending', created: '2026-11-14T10:00:00Z', bookings: 0, shop_type: 'medical' };
    API.get.mockResolvedValue({ data: { counts: { pending: 1, active: 4, rejected: 0 }, results: [shop] } });
    API.post.mockResolvedValue({ data: { id: 9, status: 'active' } });
    render(<Shops />);
    expect(await screen.findByText('New Xerox')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Type' })).toBeInTheDocument();
    expect(within(screen.getByText('New Xerox').closest('tr')).getByText('Medical store')).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Pending (1)' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Active (4)' })).toBeInTheDocument();
    await userEvent.click(within(screen.getByText('New Xerox').closest('tr')).getByRole('button', { name: 'Approve' }));
    await waitFor(() => expect(API.post).toHaveBeenCalledWith('/shops/9/review/', { action: 'approve' }));
  });
});
