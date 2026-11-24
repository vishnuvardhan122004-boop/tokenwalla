/**
 * ROADMAP 85a: the staff reward is a card, not a one-line toast that ran off a
 * phone screen. Same words as the app's components/RewardCard.tsx.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import RewardCard, { rewardLines } from './RewardCard';

test('the ₹ each, the name, and the day', () => {
  expect(rewardLines({ name: 'Lata', count: 5, amount: 35, per_booking: 7 }))
    .toEqual({ amount: '+₹7', name: 'Lata', line: '5 patients today · ₹35' });
});

test('one patient is singular', () => {
  expect(rewardLines({ name: 'Lata', count: 1, amount: 7 }).line).toBe('1 patient today · ₹7');
});

test('no ₹ promise while the incentive is off', () => {
  expect(rewardLines({ name: 'Lata', count: 2, amount: 0 }))
    .toEqual({ amount: null, name: 'Lata', line: '2 patients today' });
});

test('the card shows the amount big, the name, the day, and Change', async () => {
  const onChange = jest.fn();
  render(<RewardCard today={{ name: 'Lata', count: 5, amount: 35, per_booking: 7 }} onChange={onChange} />);
  expect(screen.getByRole('status', { name: '+₹7 for Lata. 5 patients today · ₹35' })).toBeInTheDocument();
  expect(screen.getByText('+₹7')).toBeInTheDocument();
  expect(screen.getByText('Lata')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Change' }));
  expect(onChange).toHaveBeenCalled();
});

test('no Change once it is too late to move', () => {
  render(<RewardCard today={{ name: 'Lata', count: 1, amount: 7 }} />);
  expect(screen.queryByRole('button', { name: 'Change' })).toBeNull();
});
