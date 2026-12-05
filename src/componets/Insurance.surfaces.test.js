/**
 * ROADMAP 109: what a patient sees of a hospital's insurance. The search bar
 * finds it, the filter on the doctor list narrows to it, and the doctor and
 * hospital pages say it in one plain line (hidden when empty).
 */
import '../i18n';
import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';
import CityDoctors from './CityDoctors';
import DoctorDetails from './DoctorsDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const doc = (id, name, spec, hospital, extra = {}) => ({
  id, name, specialization: spec, city: 'Hindupur', experience: 5, slots: ['09:00 AM'], fee: 200,
  available: true, hospital, hospital_name: `Hospital ${hospital}`, mobile: `900000000${id}`, ...extra,
});
const DOCS = [
  doc(1, 'Anita Rao', 'Ophthalmologist', 1, { hospital_insurance_schemes: ['AAROGYASRI', 'PMJAY'], hospital_insurance_other: 'Star Health, HDFC Ergo' }),
  doc(2, 'Ravi Kumar', 'Dental Surgeon', 2, { hospital_insurance_schemes: ['PMJAY'], hospital_insurance_other: '' }),
  doc(3, 'Meena Das', 'Ophthalmologist', 3, { hospital_insurance_schemes: [], hospital_insurance_other: '' }),
];


const names = () => ['Anita Rao', 'Ravi Kumar', 'Meena Das'].filter(n => screen.queryByText(new RegExp(n)));

beforeEach(() => {
  jest.clearAllMocks();
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? DOCS : [] }));
});

describe('doctor list', () => {
  const open = async () => {
    render(<MemoryRouter><AllDoctor /></MemoryRouter>);
    await screen.findByText(/Anita Rao/);
  };
  const search = (text) => fireEvent.change(screen.getByPlaceholderText(/search by doctor/i), { target: { value: text } });

  test('the search bar finds a doctor by the insurance the hospital takes', async () => {
    await open();
    search('aarogyasri');
    expect(names()).toEqual(['Anita Rao']);
    search('ayushman');
    expect(names()).toEqual(['Anita Rao', 'Ravi Kumar']);
    search('aarogyasri kanti doctor');
    expect(names()).toEqual(['Anita Rao']);
    search('cghs');
    expect(names()).toEqual([]);
  });

  test('a private insurer the hospital typed in Other is found by its words', async () => {
    await open();
    search('star health');
    expect(names()).toEqual(['Anita Rao']);
    search('hdfc');
    expect(names()).toEqual(['Anita Rao']);
    search('hdfc kanti doctor');
    expect(names()).toEqual(['Anita Rao']);
    search('niva bupa');
    expect(names()).toEqual([]);
  });

  test('the Insurance filter lists only schemes someone takes and narrows the list', async () => {
    await open();
    const pick = screen.getByRole('combobox', { name: 'Insurance accepted' });
    expect(within(pick).getAllByRole('option').map(o => o.textContent)).toEqual(['Insurance: any', 'Aarogyasri', 'Ayushman Bharat (PM-JAY)']);
    await userEvent.selectOptions(pick, 'Ayushman Bharat (PM-JAY)');
    expect(names()).toEqual(['Anita Rao', 'Ravi Kumar']);
    await userEvent.selectOptions(pick, 'Aarogyasri');
    expect(names()).toEqual(['Anita Rao']);
    await userEvent.selectOptions(pick, 'Insurance: any');
    expect(names()).toEqual(['Anita Rao', 'Ravi Kumar', 'Meena Das']);
  });

  test('no filter when no hospital has ticked anything, or the server is too old to say', async () => {
    API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? DOCS.map(d => doc(d.id, d.name, d.specialization, d.hospital)) : [] }));
    await open();
    expect(screen.queryByRole('combobox', { name: 'Insurance accepted' })).toBeNull();
    expect(names()).toHaveLength(3);
  });
});

describe('the line on the pages', () => {
  const serveDoctor = (extra) => {
    API.get.mockImplementation((url) => {
      if (url === '/doctors/1/') return Promise.resolve({ data: { ...DOCS[0], days: [], max_per_slot: 10, ...extra } });
      return Promise.resolve({ data: url.includes('slot-availability') ? {} : { id: 1 } });
    });
    render(
      <MemoryRouter initialEntries={['/doctor/1']}>
        <Routes><Route path="/doctor/:id" element={<DoctorDetails />} /></Routes>
      </MemoryRouter>,
    );
  };

  test('the doctor page says it in plain words, with the check-first note', async () => {
    serveDoctor({});
    expect(await screen.findByText('Insurance accepted:')).toBeInTheDocument();
    expect(screen.getByText(/Aarogyasri, Ayushman Bharat \(PM-JAY\), Star Health, HDFC Ergo/)).toBeInTheDocument();
    expect(screen.getByText('Check with the hospital before you come.')).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/AAROGYASRI|PMJAY/);
  });

  test('the doctor page shows nothing when the hospital ticked nothing', async () => {
    serveDoctor({ hospital_insurance_schemes: [], hospital_insurance_other: '' });
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByText(/Insurance accepted/)).toBeNull();
  });

  test('the hospital page has the same line', async () => {
    render(
      <MemoryRouter initialEntries={['/hospital/1']}>
        <Routes><Route path="/hospital/:id" element={<CityDoctors />} /></Routes>
      </MemoryRouter>,
    );
    expect(await screen.findByText('Insurance accepted:')).toBeInTheDocument();
    expect(screen.getByText(/Aarogyasri, Ayushman Bharat \(PM-JAY\), Star Health, HDFC Ergo/)).toBeInTheDocument();
  });

  test('a hospital with nothing ticked has no line on its page', async () => {
    render(
      <MemoryRouter initialEntries={['/hospital/3']}>
        <Routes><Route path="/hospital/:id" element={<CityDoctors />} /></Routes>
      </MemoryRouter>,
    );
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByText(/Insurance accepted/)).toBeNull();
  });
});
