/** Profile → Self check-in at reception (ROADMAP 59): one switch, saved on tap. */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import SelfCheckinCard from './SelfCheckinCard';

jest.mock('../services/api', () => ({ __esModule: true, default: { patch: jest.fn() } }));

const H = { id: 4, segments: ['CONSULT'], self_checkin_enabled: false };

test('off by default; a tap turns it on and saves it', async () => {
  const onSaved = jest.fn();
  API.patch.mockResolvedValue({ data: { self_checkin_enabled: true } });
  render(<SelfCheckinCard hospital={H} onSaved={onSaved} />);
  const sw = screen.getByRole('switch');
  expect(sw).not.toBeChecked();
  await userEvent.click(sw);
  expect(API.patch).toHaveBeenCalledWith('/hospitals/4/', { self_checkin_enabled: true });
  await waitFor(() => expect(onSaved).toHaveBeenCalledWith({ ...H, self_checkin_enabled: true }));
});

test('the poster link prints the check-in poster', () => {
  render(<SelfCheckinCard hospital={H} />);
  expect(screen.getByRole('link', { name: /check-in poster/ })).toHaveAttribute('href', '/poster/checkin/4');
});

test('a scan or blood centre gets no card (doctors only)', () => {
  const { container } = render(<SelfCheckinCard hospital={{ ...H, segments: ['SCAN'] }} />);
  expect(container).toBeEmptyDOMElement();
});
