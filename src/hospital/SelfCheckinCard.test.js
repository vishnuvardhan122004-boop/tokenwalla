/**
 * Profile → Self check-in at reception (ROADMAP 59). The Railway switch
 * SELF_CHECKIN decides: off = no card, optional = the hospital's own switch,
 * on = on for everyone with no switch.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import SelfCheckinCard from './SelfCheckinCard';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), patch: jest.fn() } }));

const H = { id: 4, segments: ['CONSULT'] };
const PIN = { latitude: 13.8283, longitude: 77.493 };
const serve = (mode, enabled = false, pin = PIN) => API.get.mockResolvedValue({ data: { self_checkin_mode: mode, self_checkin_enabled: enabled, ...pin } });

beforeEach(() => jest.clearAllMocks());

test('Railway off: no card at all', async () => {
  serve('off');
  const { container } = render(<SelfCheckinCard hospital={H} />);
  await waitFor(() => expect(API.get).toHaveBeenCalledWith('/hospitals/4/'));
  expect(container).toBeEmptyDOMElement();
});

test('optional: off until the hospital taps the switch, which saves it', async () => {
  serve('optional');
  API.patch.mockResolvedValue({ data: { self_checkin_enabled: true } });
  render(<SelfCheckinCard hospital={H} />);
  const sw = await screen.findByRole('switch');
  expect(sw).not.toBeChecked();
  await userEvent.click(sw);
  expect(API.patch).toHaveBeenCalledWith('/hospitals/4/', { self_checkin_enabled: true });
  await waitFor(() => expect(screen.getByRole('switch')).toBeChecked());
});

test('on: on for the hospital, no switch, the poster to print', async () => {
  serve('on');
  render(<SelfCheckinCard hospital={H} />);
  expect(await screen.findByText('On for your hospital')).toBeInTheDocument();
  expect(screen.queryByRole('switch')).toBeNull();
  expect(screen.getByRole('link', { name: /check-in poster/ })).toHaveAttribute('href', '/poster/checkin/4');
});

test('a scan or blood centre gets no card (doctors only)', () => {
  const { container } = render(<SelfCheckinCard hospital={{ ...H, segments: ['SCAN'] }} />);
  expect(container).toBeEmptyDOMElement();
  expect(API.get).not.toHaveBeenCalled();
});

test('on with no map pin: says patients cannot check in yet and where to add the pin', async () => {
  serve('on', false, {});
  render(<SelfCheckinCard hospital={H} />);
  expect(await screen.findByRole('alert')).toHaveTextContent(/no map pin/);
  expect(screen.getByRole('alert')).toHaveTextContent(/Pin exact location on map/);
});

test('optional and switched on with no pin warns too; switched off does not', async () => {
  serve('optional', true, {});
  const { unmount } = render(<SelfCheckinCard hospital={H} />);
  expect(await screen.findByRole('alert')).toHaveTextContent(/no map pin/);
  unmount();
  serve('optional', false, {});
  render(<SelfCheckinCard hospital={H} />);
  await screen.findByRole('switch');
  expect(screen.queryByRole('alert')).toBeNull();
});

test('with a pin there is no warning', async () => {
  serve('on');
  render(<SelfCheckinCard hospital={H} />);
  await screen.findByText('On for your hospital');
  expect(screen.queryByRole('alert')).toBeNull();
});

test('a pin just saved on the profile clears the warning without a reload', async () => {
  serve('on', false, {});
  const { rerender } = render(<SelfCheckinCard hospital={H} />);
  expect(await screen.findByRole('alert')).toBeInTheDocument();
  rerender(<SelfCheckinCard hospital={{ ...H, ...PIN }} />);
  expect(screen.queryByRole('alert')).toBeNull();
});
