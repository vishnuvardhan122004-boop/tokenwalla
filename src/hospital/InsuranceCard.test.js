/**
 * ROADMAP 109: Profile → "Insurance you accept", and the same boxes in the
 * admin's hospital list. Saves through the existing PATCH /hospitals/<id>/.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import InsuranceCard from './InsuranceCard';

jest.mock('../services/api', () => ({ __esModule: true, default: { patch: jest.fn() } }));

const H = { id: 4, segments: ['CONSULT'], insurance_schemes: ['PMJAY'], insurance_other: 'Star Health, HDFC Ergo' };
beforeEach(() => jest.clearAllMocks());

test('shows the saved ticks and Other, and saves exactly what is chosen', async () => {
  API.patch.mockResolvedValue({ data: { insurance_schemes: ['PMJAY', 'AAROGYASRI'], insurance_other: 'Star Health, HDFC Ergo' } });
  const onSaved = jest.fn();
  const showToast = jest.fn();
  render(<InsuranceCard hospital={H} onSaved={onSaved} showToast={showToast} />);
  expect(screen.getByRole('checkbox', { name: 'Ayushman Bharat (PM-JAY)' })).toBeChecked();
  expect(screen.getByRole('checkbox', { name: 'Aarogyasri' })).not.toBeChecked();
  expect(screen.getByLabelText(/^Other insurance you accept/)).toHaveValue('Star Health, HDFC Ergo');

  await userEvent.click(screen.getByRole('checkbox', { name: 'Aarogyasri' }));
  await userEvent.clear(screen.getByLabelText(/^Other insurance you accept/));
  await userEvent.type(screen.getByLabelText(/^Other insurance you accept/), '  Jeevan  ');
  await userEvent.click(screen.getByRole('button', { name: 'Save insurance' }));

  expect(API.patch).toHaveBeenCalledWith('/hospitals/4/', { insurance_schemes: ['PMJAY', 'AAROGYASRI'], insurance_other: 'Jeevan' });
  await waitFor(() => expect(onSaved).toHaveBeenCalled());
  expect(showToast).toHaveBeenCalledWith('Insurance saved.');
});

test('a private insurer saved before the list was cut is not shown or sent back', async () => {
  API.patch.mockResolvedValue({ data: {} });
  render(<InsuranceCard hospital={{ ...H, insurance_schemes: ['STAR', 'PMJAY'] }} />);
  expect(screen.getByRole('checkbox', { name: 'Ayushman Bharat (PM-JAY)' })).toBeChecked();
  await userEvent.click(screen.getByRole('button', { name: 'Save insurance' }));
  expect(API.patch).toHaveBeenCalledWith('/hospitals/4/', { insurance_schemes: ['PMJAY'], insurance_other: 'Star Health, HDFC Ergo' });
});

test("a refusal shows the server's words and keeps the ticks", async () => {
  API.patch.mockRejectedValue({ response: { data: { message: 'One of the insurance choices is not on our list. Please pick from the list.' } } });
  render(<InsuranceCard hospital={H} />);
  await userEvent.click(screen.getByRole('button', { name: 'Save insurance' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('not on our list');
  expect(screen.getByRole('checkbox', { name: 'Ayushman Bharat (PM-JAY)' })).toBeChecked();
});

test('nothing ticked saves an empty list, and an old server record starts empty', async () => {
  API.patch.mockResolvedValue({ data: {} });
  render(<InsuranceCard hospital={{ id: 4, segments: ['CONSULT'] }} />);
  expect(screen.getAllByRole('checkbox').every(c => !c.checked)).toBe(true);
  await userEvent.click(screen.getByRole('button', { name: 'Save insurance' }));
  expect(API.patch).toHaveBeenCalledWith('/hospitals/4/', { insurance_schemes: [], insurance_other: '' });
  await waitFor(() => expect(screen.getByRole('button', { name: 'Save insurance' })).toBeEnabled());
});

test('a scan or blood centre gets no card', () => {
  const { container } = render(<InsuranceCard hospital={{ ...H, segments: ['SCAN'] }} />);
  expect(container).toBeEmptyDOMElement();
});
