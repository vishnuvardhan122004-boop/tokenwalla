/**
 * The landing page's way into doctors, hospitals and cities.
 *
 * Every city, hospital and count on it is derived from the public doctor list,
 * so these tests feed that list and read the page back. They also pin the
 * numbers and claims the page used to hard-code ("2,400+ tokens", "94%
 * on-time", a 4.8 rating, a fake queue) — on a product with a handful of real
 * bookings those were not marketing, they were false.
 */
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hero from './Hero';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const doc = (over) => ({
  id: 1, name: 'Asha Rao', specialization: 'Cardiologist', city: 'Hindupur',
  hospital: 10, hospital_name: 'Sri Sai Hospital', experience: 8, available: true,
  image: 'https://placehold.co/150x150?text=Doctor', ...over,
});

const DOCTORS = [
  doc({ id: 1, name: 'Asha Rao',   hospital: 10, hospital_name: 'Sri Sai Hospital', available: false }),
  doc({ id: 2, name: 'Ravi Kumar', hospital: 10, hospital_name: 'Sri Sai Hospital', specialization: 'Dentist' }),
  doc({ id: 3, name: 'Meena Iyer', hospital: 11, hospital_name: 'City Care Hospital', specialization: 'Child' }),
  doc({ id: 4, name: 'Dr. Naidu',  hospital: 12, hospital_name: 'Lotus Clinic', city: 'Anantapur', specialization: 'Eye' }),
  doc({ id: 5, name: 'Hidden',     hospital: 13, hospital_name: '[TEST] Demo Hospital' }),
];

const serve = (doctors, pass = { enabled: false }) => {
  API.get.mockImplementation((url) => {
    if (url.startsWith('/payment/pass')) return Promise.resolve({ data: pass });
    if (doctors instanceof Error) return Promise.reject(doctors);
    return Promise.resolve({ data: doctors });
  });
};

const show = () => render(<MemoryRouter><Hero /></MemoryRouter>);

// The doctor cards print the city too, so a bare getByText('Hindupur') is
// ambiguous: read the city card on its own, once the list has arrived.
const cityCard = async () => {
  const card = await screen.findByLabelText('Choose your city');
  await within(card).findByText('Hindupur');
  return within(card);
};

beforeEach(() => jest.clearAllMocks());

describe('cities', () => {
  test('each city with doctors is a button to its own page, with real counts', async () => {
    serve(DOCTORS);
    show();

    const card = await cityCard();
    const hindupur = card.getByText('Hindupur').closest('a');
    expect(hindupur).toHaveAttribute('href', '/doctors/hindupur');
    // 3 doctors in 2 hospitals; the [TEST] hospital's doctor is not counted.
    expect(hindupur).toHaveTextContent('3 doctors · 2 hospitals');

    const anantapur = card.getByText('Anantapur').closest('a');
    expect(anantapur).toHaveAttribute('href', '/doctors/anantapur');
    // Singular where it is one, not "1 doctors".
    expect(anantapur).toHaveTextContent('1 doctor · 1 hospital');
  });

  test('the busiest city is listed first', async () => {
    serve(DOCTORS);
    show();
    await cityCard();
    const names = Array.from(document.querySelectorAll('.hm-city-name')).map(n => n.textContent);
    expect(names).toEqual(['Hindupur', 'Anantapur']);
  });

  test('no doctors, or a failed fetch, means no city card — and the rest still renders', async () => {
    serve(new Error('network'));
    show();
    await waitFor(() => expect(API.get).toHaveBeenCalledWith('/doctors/'));
    await waitFor(() => expect(screen.queryByLabelText('Choose your city')).not.toBeInTheDocument());
    expect(screen.getByRole('search')).toBeInTheDocument();
    expect(screen.getByText('Heart')).toBeInTheDocument();   // specialty tiles need no data
    expect(screen.queryByRole('button', { name: /Hospitals/ })).not.toBeInTheDocument();
  });
});

describe('hospitals', () => {
  test('lists each hospital once with its doctor count, searching the doctor list on tap', async () => {
    serve(DOCTORS);
    show();

    const section = (await screen.findByText('Browse by Hospital')).closest('section');
    const sai = within(section).getByText('Sri Sai Hospital').closest('a');
    expect(sai).toHaveAttribute('href', `/alldoctor?q=${encodeURIComponent('Sri Sai Hospital')}`);
    expect(sai).toHaveTextContent('2 doctors');
    expect(within(section).getByText('City Care Hospital')).toBeInTheDocument();
    expect(within(section).queryByText(/Demo Hospital/)).not.toBeInTheDocument();
    // "All hospitals with their doctors" is the biggest city's page.
    expect(within(section).getByRole('link', { name: /View All/ })).toHaveAttribute('href', '/doctors/hindupur');
  });

  test('the hospitals button scrolls to the section instead of navigating', async () => {
    Element.prototype.scrollIntoView = jest.fn();
    serve(DOCTORS);
    show();
    await userEvent.click(await screen.findByRole('button', { name: /Hospitals/ }));
    expect(Element.prototype.scrollIntoView).toHaveBeenCalled();
    expect(document.getElementById('hospitals')).toBeInTheDocument();
  });
});

describe('doctors', () => {
  test('shows bookable doctors first, each linking to its page', async () => {
    serve(DOCTORS);
    show();
    await screen.findByText('Dr. Ravi Kumar');
    const links = Array.from(document.querySelectorAll('a.hm-doc')).map(a => a.getAttribute('href'));
    // Asha Rao (id 1) is unavailable, so she sorts after the three who can be booked.
    expect(links).toEqual(['/doctor/dr-ravi-kumar-2', '/doctor/dr-meena-iyer-3', '/doctor/dr-naidu-4', '/doctor/dr-asha-rao-1']);
    expect(screen.queryByText(/Hidden/)).not.toBeInTheDocument();
  });

  test('a name typed "Dr.Keerthi S" gets no second Dr. and its own initials', async () => {
    serve([doc({ id: 30, name: 'Dr.Keerthi S' })]);
    show();
    await screen.findByText('Dr.Keerthi S');
    expect(screen.queryByText(/Dr\. Dr\./)).not.toBeInTheDocument();
    expect(document.querySelector('a.hm-doc')).toHaveAttribute('href', '/doctor/dr-keerthi-s-30');
    expect(document.querySelector('.hm-doc-initials')).toHaveTextContent('KS');
  });
});

describe('what the page no longer claims', () => {
  test('no invented stats, fake queue or "thousands of patients"', async () => {
    serve(DOCTORS);
    show();
    await cityCard();
    for (const claim of [
      /2,400/, /Tokens Issued/i, /94\s*%/, /On-time Rate/i, /Patient Rating/i, /4\.8/,
      /Ravi K\./, /Priya S\./, /Arjun M\./, /thousands of patients/i,
    ]) {
      expect(screen.queryByText(claim)).not.toBeInTheDocument();
    }
  });
});

describe('hospitals and centres can reach their own side', () => {
  test('hospital login and all three registrations are one tap away', async () => {
    serve(DOCTORS);
    show();
    expect(await screen.findByRole('link', { name: 'Hospital Login' })).toHaveAttribute('href', '/Hlogin');
    expect(screen.getByRole('link', { name: 'Register Your Hospital' })).toHaveAttribute('href', '/Husercreate');
    expect(screen.getByRole('link', { name: 'Register Your Scanning Centre' }))
      .toHaveAttribute('href', '/Husercreate?kind=SCAN_CENTER');
    expect(screen.getByRole('link', { name: 'Register Your Blood Centre' }))
      .toHaveAttribute('href', '/Husercreate?kind=BLOOD_CENTER');
  });
});
