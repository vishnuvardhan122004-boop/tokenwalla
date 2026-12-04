import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import WalkInForm, { currentSlot } from './WalkInForm';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
  logoutUser: jest.fn(),
}));

const at = (h, m) => new Date(2026, 9, 16, h, m);
const SLOTS = ['02:00 PM', '09:00 AM', '11:00 AM'];   // unsorted on purpose

describe('currentSlot', () => {
  it('is the latest slot already started', () => {
    expect(currentSlot(SLOTS, at(11, 40))).toBe('11:00 AM');
    expect(currentSlot(SLOTS, at(15, 0))).toBe('02:00 PM');
  });
  it('is the first slot before the day starts, and blank with no slots', () => {
    expect(currentSlot(SLOTS, at(7, 0))).toBe('09:00 AM');
    expect(currentSlot([], at(10, 0))).toBe('');
  });
});

describe('WalkInForm', () => {
  const doctors = [
    { id: 7, name: 'Anita Rao', slots: ['09:00 AM'], available: true },
    { id: 8, name: 'Off Today', slots: ['09:00 AM'], available: false },
  ];

  const fill = async () => {
    await userEvent.click(screen.getByRole('button', { name: /add walk-in/i }));
    await userEvent.selectOptions(screen.getByLabelText('Doctor'), '7');
    await userEvent.type(screen.getByLabelText('Patient name'), 'Ravi Kumar');
    const mobile = screen.getByLabelText('Mobile');
    await userEvent.paste(mobile, '+91 98765 43210');
    return mobile;
  };

  beforeEach(() => API.post.mockReset());

  it('posts the walk-in, with a pasted mobile cleaned and no maxLength', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-1', patient_name: 'Ravi Kumar', slot: '09:00 AM' } });
    const onAdded = jest.fn();
    render(<WalkInForm doctors={doctors} onAdded={onAdded} />);

    const mobile = await fill();
    expect(mobile).toHaveValue('9876543210');
    expect(mobile).not.toHaveAttribute('maxLength');
    expect(screen.queryByRole('option', { name: /off today/i })).toBeNull();

    await userEvent.click(screen.getByRole('button', { name: /give token/i }));

    expect(API.post).toHaveBeenCalledWith('/bookings/walk-in/', {
      doctor_id: 7, slot: '09:00 AM', name: 'Ravi Kumar', mobile: '9876543210',
      whatsapp_consent: true, override_full: false,
    });
    expect(await screen.findByRole('status')).toHaveTextContent('TW-1');
    expect(onAdded).toHaveBeenCalled();
  });

  it('sends the optional age (digits only) and leaves it out when blank', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-3', slot: '09:00 AM' } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    await userEvent.type(screen.getByLabelText('Age (optional)'), '6a1');
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(API.post).toHaveBeenLastCalledWith('/bookings/walk-in/', expect.objectContaining({ patient_age: 61 }));
  });

  it('says the day number the desk gave, not the long token', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-143205-A1B2C3', day_number: 5, slot: '09:00 AM' } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(await screen.findByRole('status')).toHaveTextContent('Token 5');
  });

  it('leaves the age out when the box is blank', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-4', slot: '09:00 AM' } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(API.post.mock.calls.pop()[1]).not.toHaveProperty('patient_age');
  });

  it('offers "Add anyway" on a full slot and retries with the override', async () => {
    API.post
      .mockRejectedValueOnce({ response: { status: 409, data: { code: 'slot_full', message: '09:00 AM is full (10 of 10).' } } })
      .mockResolvedValueOnce({ data: { token: 'TW-2', slot: '09:00 AM' } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);

    await fill();
    await userEvent.click(screen.getByRole('checkbox'));     // patient said no to WhatsApp
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    await userEvent.click(await screen.findByRole('button', { name: /add anyway/i }));

    expect(API.post).toHaveBeenLastCalledWith('/bookings/walk-in/', expect.objectContaining({
      override_full: true, whatsapp_consent: false,
    }));
  });

  it('renders nothing when no doctor can take walk-ins', () => {
    const { container } = render(<WalkInForm doctors={[doctors[1]]} onAdded={jest.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });
});
