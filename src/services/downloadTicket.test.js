/**
 * The doctor's "Before you come" note on the downloaded ticket is wrapped, never
 * cut: the ticket grows to fit it. A fake ctx where every character is 10px wide.
 */
import { wrapLines } from './downloadTicket';

const ctx = { measureText: (t) => ({ width: t.length * 10 }) };

test('wraps on words and keeps every word', () => {
  expect(wrapLines(ctx, 'Come fasting and bring reports', 100))
    .toEqual(['Come', 'fasting', 'and bring', 'reports']);
});

test("keeps the doctor's own line breaks", () => {
  expect(wrapLines(ctx, 'Fast 8h.\nBring X-ray.', 200)).toEqual(['Fast 8h.', 'Bring X-ray.']);
});

test('splits a word too long for one line instead of dropping it', () => {
  expect(wrapLines(ctx, 'ab abcdefghijkl', 50)).toEqual(['ab', 'abcde', 'fghij', 'kl']);
});

test('a long note is kept in full', () => {
  const note = 'word '.repeat(200).trim();
  expect(wrapLines(ctx, note, 528).join(' ')).toBe(note);
});
