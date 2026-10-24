/**
 * ROADMAP 53 slice 2: a long test menu gets a search box. A CSV import can land
 * hundreds of rows, and a patient who wants "sugar" should not scroll for it.
 * Synonyms (`keywords`) are typed on the dashboard and match here, so "brain
 * scan" finds "MRI Brain" although those words are not in its name.
 */
import '../i18n';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import API from '../services/api';
import ScanCenterDetails from './ScanCenterDetails';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), post: jest.fn() },
}));

const CENTRE = { id: 7, name: 'Vijaya Diagnostics', city: 'Hindupur', kind: 'SCAN_CENTER', mobile: '9000000001' };
const row = (id, name, extra = {}) => ({
  id, name, modality: 'XRAY', price: 300, duration_minutes: 10, slots: [], days: [], keywords: '', ...extra,
});
const SIX = [
  row(1, 'MRI Brain', { modality: 'MRI', keywords: 'brain scan, headache' }),
  row(2, 'X-Ray Chest'), row(3, 'X-Ray Knee'), row(4, 'CT Abdomen', { modality: 'CT' }),
  row(5, 'Ultrasound Pelvis', { modality: 'USG' }), row(6, 'ECG', { modality: 'ECG' }),
];

const show = (scans) => {
  API.post.mockImplementation(() => Promise.resolve({}));
  API.get.mockImplementation((url) => {
    if (url === '/hospitals/7/') return Promise.resolve({ data: CENTRE });
    if (url === '/scans/') return Promise.resolve({ data: scans });
    return Promise.resolve({ data: {} });
  });
  render(
    <MemoryRouter initialEntries={['/scan-center/7']}>
      <Routes><Route path="/scan-center/:id" element={<ScanCenterDetails />} /></Routes>
    </MemoryRouter>,
  );
};

beforeEach(() => jest.clearAllMocks());

test('typing narrows the menu by name, type or synonyms, and clearing brings it back', async () => {
  show(SIX);
  const box = await screen.findByRole('searchbox', { name: /search scans/i });
  expect(screen.getAllByRole('button', { expanded: false })).toHaveLength(6);

  await userEvent.type(box, 'x-ray');
  expect(screen.getAllByRole('button', { expanded: false })).toHaveLength(2);

  // Not in the name or type: only the synonyms say "headache".
  await userEvent.clear(box);
  await userEvent.type(box, 'brain headache');
  expect(screen.getByText('MRI Brain')).toBeInTheDocument();
  expect(screen.queryByText('X-Ray Chest')).not.toBeInTheDocument();

  await userEvent.clear(box);
  expect(screen.getAllByRole('button', { expanded: false })).toHaveLength(6);
});

test('a search that matches nothing says so instead of showing an empty page', async () => {
  show(SIX);
  await userEvent.type(await screen.findByRole('searchbox'), 'zzz');
  expect(screen.getByText('No scan matches your search.')).toBeInTheDocument();
  expect(screen.queryByText('MRI Brain')).not.toBeInTheDocument();
});

test('a short menu has no search box', async () => {
  show(SIX.slice(0, 5));
  await screen.findByText('MRI Brain');
  expect(screen.queryByRole('searchbox')).not.toBeInTheDocument();
});

describe('arriving from a test result (?scan=ID)', () => {
  const showAt = (scans, search) => {
    API.post.mockImplementation(() => Promise.resolve({}));
    API.get.mockImplementation((url) => {
      if (url === '/hospitals/7/') return Promise.resolve({ data: CENTRE });
      if (url === '/scans/') return Promise.resolve({ data: scans });
      return Promise.resolve({ data: {} });
    });
    render(
      <MemoryRouter initialEntries={[`/scan-center/7${search}`]}>
        <Routes><Route path="/scan-center/:id" element={<ScanCenterDetails />} /></Routes>
      </MemoryRouter>,
    );
  };

  test('opens that test, scrolls it into view and counts the view', async () => {
    const scrollIntoView = jest.fn();
    Element.prototype.scrollIntoView = scrollIntoView;
    showAt(SIX, '?scan=4');

    const open = await screen.findByRole('button', { name: /CT Abdomen/, expanded: true });
    expect(open).toBeInTheDocument();
    expect(screen.getAllByRole('button', { expanded: true })).toHaveLength(1);
    await waitFor(() => expect(scrollIntoView).toHaveBeenCalledTimes(1));
    expect(scrollIntoView.mock.instances[0].id).toBe('scan-4');
    expect(API.post).toHaveBeenCalledWith('/scans/4/view/');
  });

  test('an unknown or missing id changes nothing', async () => {
    showAt(SIX, '?scan=999');
    await screen.findByText('MRI Brain');
    expect(screen.queryAllByRole('button', { expanded: true })).toHaveLength(0);
    expect(API.post).not.toHaveBeenCalled();
  });
});
