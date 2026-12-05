import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import WalkInForm from './WalkInForm';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
  logoutUser: jest.fn(),
}));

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
      doctor_id: 7, name: 'Ravi Kumar', mobile: '9876543210', whatsapp_consent: true,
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

  it('tells the desk how the patient can follow the queue on their phone', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-1', day_number: 5 } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(await screen.findByRole('status')).toHaveTextContent('sign in at tokenwalla.com');
  });

  it('leaves the age out when the box is blank', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-4', slot: '09:00 AM' } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(API.post.mock.calls.pop()[1]).not.toHaveProperty('patient_age');
  });

  it('asks no time: no slot box, and no slot or day_number is sent when blank', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-2', day_number: 4, patient_name: 'Ravi Kumar', slot: 'Walk-in' } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    expect(screen.queryByLabelText('Slot')).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    const body = API.post.mock.calls.pop()[1];
    expect(body).not.toHaveProperty('slot');
    expect(body).not.toHaveProperty('day_number');
    expect(body).not.toHaveProperty('override_full');
    expect(await screen.findByRole('status')).toHaveTextContent('Token 4 for Ravi Kumar.');
    expect(screen.getByRole('status')).not.toHaveTextContent('Walk-in');
  });

  it('sends a typed token number (digits only, no maxLength) as day_number', async () => {
    API.post.mockResolvedValue({ data: { token: 'TW-5', day_number: 15 } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    const box = screen.getByLabelText('Token number (optional)');
    expect(box).not.toHaveAttribute('maxLength');
    await userEvent.type(box, '1x5');
    expect(box).toHaveValue('15');
    expect(screen.getByText('Leave blank for the next number.')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(API.post).toHaveBeenLastCalledWith('/bookings/walk-in/', expect.objectContaining({ day_number: 15 }));
  });

  it("shows the server's words when the number is taken", async () => {
    const message = 'Token 15 is already given today. Leave it blank for the next number.';
    API.post.mockRejectedValue({ response: { status: 400, data: { code: 'number_taken', message } } });
    render(<WalkInForm doctors={doctors} onAdded={jest.fn()} />);
    await fill();
    await userEvent.type(screen.getByLabelText('Token number (optional)'), '15');
    await userEvent.click(screen.getByRole('button', { name: /give token/i }));
    expect(await screen.findByText(message)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /add anyway/i })).toBeNull();
  });

  it('renders nothing when no doctor can take walk-ins', () => {
    const { container } = render(<WalkInForm doctors={[doctors[1]]} onAdded={jest.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });
});
