/**
 * The approval card has to show what the provider ticked.
 *
 * ROADMAP 28, claim 1. Registration wrote the chosen capabilities straight to
 * ACTIVE, justified by a comment claiming the approving admin saw the full
 * registration. This card rendered no capabilities at all, and the capability
 * queue beside it filters on `state === 'PENDING'`, so an ACTIVE-at-birth
 * capability appeared in neither place and went live unreviewed.
 *
 * The backend now files `also_offers` as PENDING; this pins the other half —
 * that a reviewer can actually see it. Both assertions fail without the
 * capabilities line in Hospitals.js.
 */
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hospitals from './Hospitals';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), patch: jest.fn(), delete: jest.fn(), post: jest.fn() },
}));

const hospital = (over = {}) => ({
  id: 1, name: 'Multi Care', city: 'Hindupur', mobile: '9111100101',
  address: 'Main Road', status: 'pending', kind: 'HOSPITAL',
  capabilities: { CONSULT: 'ACTIVE', SCAN: 'PENDING', BLOOD: 'OFF' },
  ...over,
});

const mountWith = (h) => {
  API.get.mockImplementation((url) =>
    Promise.resolve({ data: url === '/doctors/' ? [] : [h] }));
  return render(<MemoryRouter><Hospitals /></MemoryRouter>);
};

test('a pending hospital shows the capability it requested, marked as awaiting', async () => {
  mountWith(hospital());
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());

  // The requested one is visible AND distinguishable from the live one, which
  // is the whole point: approving the account must not silently approve this.
  const caps = document.querySelector('.hp-hosp-caps');
  expect(caps).not.toBeNull();
  expect(caps.textContent).toMatch(/Scans \(awaiting approval\)/);
  expect(caps.textContent).toMatch(/Doctor consultations/);
  expect(caps.textContent).not.toMatch(/Doctor consultations \(awaiting/);
});

test('a capability the provider never ticked is not listed', async () => {
  mountWith(hospital());
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());
  expect(document.querySelector('.hp-hosp-caps').textContent)
    .not.toMatch(/Blood tests/);
});

test('an account selling nothing says so rather than rendering an empty line', async () => {
  mountWith(hospital({ capabilities: { CONSULT: 'OFF', SCAN: 'OFF', BLOOD: 'OFF' } }));
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());
  expect(document.querySelector('.hp-hosp-caps').textContent)
    .toMatch(/Nothing selected/);
});

test('an old payload with no capabilities key does not crash the card', async () => {
  // `/hospitals/admin/all/` has always sent `capabilities`, but a cached or
  // replayed response without it must degrade, not blank the admin screen.
  const { capabilities, ...withoutCaps } = hospital();
  mountWith(withoutCaps);
  await waitFor(() => expect(screen.getByText('Multi Care')).toBeInTheDocument());
  expect(document.querySelector('.hp-hosp-caps').textContent)
    .toMatch(/Nothing selected/);
});
