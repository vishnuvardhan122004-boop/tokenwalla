/** Send booking link (ROADMAP 104): opens WhatsApp on the desk's own phone, frontend only. */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import SendBookingLink, { bookingLinkUrl } from './SendBookingLink';

const DOCTORS = [{ id: 31, name: 'Anita Rao', available: true }, { id: 32, name: 'Off', available: false }];

test('builds the wa.me address with the doctor\'s page link', () => {
  const url = bookingLinkUrl({ mobile: '9876543210', doctor: DOCTORS[0], hospitalName: 'City Care' });
  expect(url.startsWith('https://wa.me/919876543210?text=')).toBe(true);
  const text = decodeURIComponent(url.split('?text=')[1]);
  expect(text).toBe('Book Dr. Anita Rao at City Care on TokenWalla and skip the queue: https://www.tokenwalla.com/doctor/dr-anita-rao-31');
});

test('needs a 10-digit mobile and a doctor, then opens WhatsApp and calls no server', async () => {
  const open = jest.spyOn(window, 'open').mockImplementation(() => null);
  render(<SendBookingLink doctors={DOCTORS} hospitalName="City Care" />);
  await userEvent.click(screen.getByRole('button', { name: /Send booking link/ }));
  await userEvent.click(screen.getByLabelText("Caller's mobile"));
  const go = screen.getByRole('button', { name: 'Open WhatsApp' });
  expect(go).toBeDisabled();
  await userEvent.paste(screen.getByLabelText("Caller's mobile"), '+91 98765 43210');
  await userEvent.selectOptions(screen.getByLabelText('Doctor'), '31');
  expect(go).toBeEnabled();
  await userEvent.click(go);
  expect(open).toHaveBeenCalledWith(expect.stringContaining('https://wa.me/919876543210?text='), '_blank', 'noopener');
  open.mockRestore();
});

test('a doctor who is off is not offered', async () => {
  render(<SendBookingLink doctors={DOCTORS} hospitalName="X" />);
  await userEvent.click(screen.getByRole('button', { name: /Send booking link/ }));
  expect(screen.queryByRole('option', { name: /Off/ })).toBeNull();
});
