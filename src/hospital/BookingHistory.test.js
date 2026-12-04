/**
 * The hospital's booking history tab (ROADMAP 105): the period buttons ask the
 * server for the right dates, From / To work, the Download is a quoted CSV with
 * a BOM, and a refusal shows the server's words.
 */
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import API from '../services/api';
import BookingHistory, { buildHistoryCsv, periodRange } from './BookingHistory';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn() } }));

const ROW = {
  date: '2026-12-02', slot: '09:00 AM', provider: 'Dr. Rao', number: '7', patient_name: 'లక్ష్మి "Amma" K',
  patient_mobile: '9876543210', patient_age: 41, status: 'COMPLETED', booked_via: 'Walk-in',
  paid_online: '26.00', to_collect: '200.00', handled_by: 'Lata',
};
const reply = (bookings = [ROW], extra = {}) => ({
  data: {
    from: '2026-12-02', to: '2026-12-02', truncated: false, bookings,
    summary: {
      total: bookings.length, paid_online: '26.00', to_collect: '200.00',
      by_status: { COMPLETED: bookings.length, CANCELLED: 0, NO_SHOW: 0 },
    },
    ...extra,
  },
});
const lastParams = () => API.get.mock.calls[API.get.mock.calls.length - 1][1].params;

beforeEach(() => {
  API.get.mockReset();
  API.get.mockResolvedValue(reply());
});

describe('periodRange', () => {
  test('today, the Monday-to-Sunday week, and the whole month', () => {
    const wed = new Date(2026, 11, 2);                                 // Wed 2 Dec 2026
    expect(periodRange('today', wed)).toEqual(['2026-12-02', '2026-12-02']);
    expect(periodRange('week', wed)).toEqual(['2026-11-30', '2026-12-06']);
    expect(periodRange('week', new Date(2026, 11, 6))).toEqual(['2026-11-30', '2026-12-06']);   // a Sunday
    expect(periodRange('month', wed)).toEqual(['2026-12-01', '2026-12-31']);
    expect(periodRange('month', new Date(2028, 1, 10))).toEqual(['2028-02-01', '2028-02-29']);
  });
});

test('opens on Today and asks the server for that day of this hospital only', async () => {
  render(<BookingHistory hospitalId={5} />);
  await screen.findByText('Dr. Rao');
  expect(API.get.mock.calls[0][0]).toBe('/bookings/history/5/');
  const [from, to] = periodRange('today');
  expect(lastParams()).toEqual({ from, to });
});

test('This week and This month ask for their dates', async () => {
  render(<BookingHistory hospitalId={5} />);
  await screen.findByText('Dr. Rao');
  fireEvent.click(screen.getByRole('button', { name: 'This week' }));
  await waitFor(() => expect(lastParams()).toEqual(Object.fromEntries([['from', periodRange('week')[0]], ['to', periodRange('week')[1]]])));
  fireEvent.click(screen.getByRole('button', { name: 'This month' }));
  await waitFor(() => expect(lastParams().from).toBe(periodRange('month')[0]));
  expect(lastParams().to).toBe(periodRange('month')[1]);
});

test('Pick dates shows From and To and asks for what was typed', async () => {
  render(<BookingHistory hospitalId={5} />);
  await screen.findByText('Dr. Rao');
  expect(screen.queryByLabelText('From')).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Pick dates' }));
  fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-11-10' } });
  fireEvent.change(screen.getByLabelText('To'), { target: { value: '2026-11-20' } });
  await waitFor(() => expect(lastParams()).toEqual({ from: '2026-11-10', to: '2026-11-20' }));
});

test('a cleared date box asks nothing', async () => {
  render(<BookingHistory hospitalId={5} />);
  await screen.findByText('Dr. Rao');
  fireEvent.click(screen.getByRole('button', { name: 'Pick dates' }));
  const calls = API.get.mock.calls.length;
  fireEvent.change(screen.getByLabelText('From'), { target: { value: '' } });
  expect(API.get.mock.calls.length).toBe(calls);
});

test('summary tiles and the rows', async () => {
  render(<BookingHistory hospitalId={5} />);
  await screen.findByText('Dr. Rao');
  expect(screen.getByText('₹26.00', { selector: 'b' })).toBeInTheDocument();
  expect(screen.getByText('₹200.00', { selector: 'b' })).toBeInTheDocument();
  const table = screen.getByRole('table', { hidden: true });
  expect(within(table).getByText('Walk-in')).toBeInTheDocument();
  expect(within(table).getByText('Completed')).toBeInTheDocument();
  expect(within(screen.getByTestId('bh-cards')).getByText(/Handled by Lata/)).toBeInTheDocument();
});

describe('Download', () => {
  let blobs;
  beforeEach(() => {
    blobs = [];
    global.URL.createObjectURL = jest.fn((b) => { blobs.push(b); return 'blob:x'; });
    global.URL.revokeObjectURL = jest.fn();
  });
  const text = (blob) => new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsText(blob); });

  test('saves the CSV named for the dates, with a BOM and quoting', async () => {
    const names = [];
    const click = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function () { names.push(this.download); });
    render(<BookingHistory hospitalId={5} />);
    await screen.findByText('Dr. Rao');
    fireEvent.click(screen.getByRole('button', { name: /Download/ }));
    expect(names).toEqual(['tokenwalla-bookings-2026-12-02-to-2026-12-02.csv']);
    const csv = await text(blobs[0]);
    // FileReader strips a leading BOM when decoding, so check the raw bytes too.
    expect(buildHistoryCsv([ROW]).charCodeAt(0)).toBe(0xfeff);
    const lines = csv.split('\r\n');
    expect(lines[0]).toContain('"Date","Slot","Doctor / test"');
    expect(lines[1]).toBe('"2026-12-02","09:00 AM","Dr. Rao","7","లక్ష్మి ""Amma"" K","9876543210","41","Completed","Walk-in","26.00","200.00","Lata"');
    click.mockRestore();
  });

  test('a formula typed as a name is neutralised', () => {
    const csv = buildHistoryCsv([{ ...ROW, patient_name: '=HYPERLINK("x")', to_collect: null, patient_age: null }]);
    expect(csv).toContain(`"'=HYPERLINK(""x"")"`);
    expect(csv).toContain('"Walk-in","26.00","","Lata"');
  });

  test('is disabled when there is nothing to save', async () => {
    API.get.mockResolvedValue(reply([]));
    render(<BookingHistory hospitalId={5} />);
    expect(await screen.findByText('No bookings on these dates.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Download/ })).toBeDisabled();
  });
});

test('a truncated list says so', async () => {
  API.get.mockResolvedValue(reply([ROW], { truncated: true }));
  render(<BookingHistory hospitalId={5} />);
  expect(await screen.findByText(/Showing the first 1 bookings only/)).toBeInTheDocument();
});

test('a refusal shows the server\'s words and no old list', async () => {
  render(<BookingHistory hospitalId={5} />);
  await screen.findByText('Dr. Rao');
  API.get.mockRejectedValue({ response: { data: { message: 'Please pick at most one year at a time.' } } });
  fireEvent.click(screen.getByRole('button', { name: 'This month' }));
  expect(await screen.findByText('Please pick at most one year at a time.')).toBeInTheDocument();
  expect(screen.queryByText('Dr. Rao')).not.toBeInTheDocument();
});

test('a dropped connection says something plain', async () => {
  API.get.mockRejectedValue(new Error('Network Error'));
  render(<BookingHistory hospitalId={5} />);
  expect(await screen.findByText('Could not load the bookings. Please try again.')).toBeInTheDocument();
});
