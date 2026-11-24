/**
 * STAFF_NAMED_ONLY (ROADMAP 85b): no "main desk" in the picker, and a card that
 * lists the rewards held because nobody was named, so the desk can name them.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import DeskPicker from './DeskPicker';
import UnnamedRewards from './UnnamedRewards';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn(), patch: jest.fn() },
}));

const STAFF = [{ id: 8, name: 'Lata', active: true }, { id: 9, name: 'Ravi Kumar', active: true }];
const HELD = { window_days: 30, bookings: [
  { id: 41, token: 'T41', date: '2026-11-20', slot: '09:00 AM', patient_name: 'Anil', provider_name: 'Dr Rao' },
  { id: 42, token: 'T42', date: '2026-11-21', slot: '10:00 AM', patient_name: 'Meena', provider_name: 'Dr Rao' },
] };

beforeEach(() => { jest.clearAllMocks(); localStorage.clear(); });

describe('DeskPicker', () => {
  const pick = (namedOnly) => render(
    <DeskPicker hospitalId={1} staff={STAFF} mainName="City Clinic" namedOnly={namedOnly}
                onPick={jest.fn()} onCancel={jest.fn()} />);

  test('offers the main desk while the switch is off', () => {
    pick(false);
    expect(screen.getByRole('button', { name: /City Clinic \(main desk\)/ })).toBeInTheDocument();
  });

  test('offers only named staff while it is on', () => {
    pick(true);
    expect(screen.queryByRole('button', { name: /main desk/ })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Lata/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Ravi Kumar/ })).toBeInTheDocument();
  });
});

describe('UnnamedRewards', () => {
  test('shows nothing while the switch is off, and asks the server nothing', () => {
    const { container } = render(<UnnamedRewards hospitalId={1} staff={STAFF} namedOnly={false} />);
    expect(container).toBeEmptyDOMElement();
    expect(API.get).not.toHaveBeenCalled();
  });

  test('lists held rewards; naming one sends the person and takes it off the list', async () => {
    API.get.mockResolvedValue({ data: HELD });
    API.patch.mockResolvedValue({ data: { staff_today: { name: 'Lata', count: 1, amount: 0 } } });
    render(<UnnamedRewards hospitalId={1} staff={STAFF} namedOnly />);
    expect(await screen.findByText(/2 rewards need a name/)).toBeInTheDocument();
    expect(API.get).toHaveBeenCalledWith('/hospitals/1/staff/unnamed/');
    expect(screen.getByText(/Not named within 30 days, it is lost/)).toBeInTheDocument();

    await userEvent.click(screen.getAllByRole('button', { name: 'Name' })[0]);
    expect(screen.queryByRole('button', { name: /main desk/ })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /^Lata/ }));
    expect(API.patch).toHaveBeenCalledWith('/bookings/handled-by/41/', { staff_id: 8 });
    expect(await screen.findByText(/1 reward needs a name/)).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent('Saved. Lata gets the reward for Anil.');
    expect(screen.queryByText('Anil')).not.toBeInTheDocument();
  });

  test('tells the page after a name is saved, so admin totals reload', async () => {
    API.get.mockResolvedValue({ data: HELD });
    API.patch.mockResolvedValue({ data: {} });
    const onNamed = jest.fn();
    render(<UnnamedRewards hospitalId={1} staff={STAFF} namedOnly onNamed={onNamed} />);
    await userEvent.click((await screen.findAllByRole('button', { name: 'Name' }))[0]);
    await userEvent.click(screen.getByRole('button', { name: /^Lata/ }));
    await waitFor(() => expect(onNamed).toHaveBeenCalledTimes(1));
  });

  test('with no staff added it asks the hospital to add them', async () => {
    API.get.mockResolvedValue({ data: HELD });
    const onManage = jest.fn();
    render(<UnnamedRewards hospitalId={1} staff={[]} namedOnly onManage={onManage} />);
    await userEvent.click(await screen.findByRole('button', { name: 'Add your staff to reward them' }));
    expect(onManage).toHaveBeenCalled();
  });
});
