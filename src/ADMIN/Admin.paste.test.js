/**
 * Pasting a number into the admin login / create-admin forms.
 *
 * Both mobile boxes filtered digits with /\D/ — no g flag — so a pasted
 * "+91 98765 43210" became "91 98765 4". The create-admin field is the worse
 * of the two: it SAVES, so a plausible-but-wrong ten digits becomes the
 * account's mobile for good, and the login box that reads it will never match.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import Admin from './Admin';

jest.mock('../services/api', () => ({ __esModule: true, default: { post: jest.fn() } }));

const CASES = [
  ['+91 98765 43210', '9876543210'],   // the way a contact card shows it
  ['(98765) 43210',   '9876543210'],
  ['98765-43210',     '9876543210'],
  ['9198765432',      '9198765432'],   // a real mobile starting 91 survives
];

test('the login mobile keeps only its digits, country code dropped', async () => {
  render(<MemoryRouter><Admin /></MemoryRouter>);
  const box = () => screen.getByPlaceholderText('10-digit mobile');

  for (const [pasted, expected] of CASES) {
    await userEvent.clear(box());
    await userEvent.paste(box(), pasted);
    expect(box().value).toBe(expected);
  }
});

test('the create-admin mobile does too', async () => {
  render(<MemoryRouter><Admin /></MemoryRouter>);
  await userEvent.click(screen.getByRole('button', { name: /create admin/i }));
  const box = () => screen.getByPlaceholderText('10-digit mobile number');

  for (const [pasted, expected] of CASES) {
    await userEvent.clear(box());
    await userEvent.paste(box(), pasted);
    expect(box().value).toBe(expected);
  }
});
