/**
 * The queue's staff-incentive card. While STAFF_NAMED_ONLY is on (ROADMAP 85b)
 * rewards go to each named person's own UPI, never the hospital's, so a missing
 * hospital UPI must not hide the figures or ask for that UPI.
 */
import { render, screen } from '@testing-library/react';
import API from '../services/api';
import StaffIncentiveCard from './StaffIncentiveCard';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const BASE = { enabled: true, month_count: 3, month_amount: '21.00', unpaid_amount: '14.00', payee_set: false };
const MAIN = { staff_id: null, name: 'Main desk' };
const show = (data) => {
  API.get.mockResolvedValue({ data });
  render(<StaffIncentiveCard hospitalId={1} onOpen={() => {}} />);
};

test('named-only with staff: the figures, no UPI request', async () => {
  show({ ...BASE, named_only: true, people: [MAIN, { staff_id: 4, name: 'Lata' }] });
  expect(await screen.findByText(/₹21.00 this month/)).toBeInTheDocument();
  expect(screen.queryByText(/Add a UPI/)).not.toBeInTheDocument();
});

test('named-only with nobody added: asks for staff', async () => {
  show({ ...BASE, named_only: true, people: [MAIN] });
  expect(await screen.findByText('Add staff in Payments')).toBeInTheDocument();
  expect(screen.queryByText(/Add a UPI/)).not.toBeInTheDocument();
});

// The hospital-level payee form is gone from Payments (2026-11-30), so the card
// never asks for a UPI it has nowhere to save: it asks for staff instead.
test('switch off, no hospital UPI: asks for staff, not a UPI', async () => {
  show({ ...BASE, named_only: false, people: [MAIN] });
  expect(await screen.findByText('Add staff in Payments')).toBeInTheDocument();
  expect(screen.queryByText(/Add a UPI/)).not.toBeInTheDocument();
});

test('switch off, staff added but no hospital UPI: the figures', async () => {
  show({ ...BASE, named_only: false, people: [MAIN, { staff_id: 4, name: 'Lata' }] });
  expect(await screen.findByText(/₹21.00 this month/)).toBeInTheDocument();
});
