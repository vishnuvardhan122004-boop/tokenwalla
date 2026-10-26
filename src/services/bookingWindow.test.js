import { MAX_DAYS_AHEAD, stripLength } from './bookingWindow';

test('no limit, or a provider not loaded yet, shows the full week', () => {
  expect(stripLength({ max_days_ahead: null })).toBe(7);
  expect(stripLength({})).toBe(7);
  expect(stripLength(null)).toBe(7);
  expect(stripLength(undefined)).toBe(7);
});

test('a window of N shows today plus N days', () => {
  expect(stripLength({ max_days_ahead: 1 })).toBe(2);   // today and tomorrow
  expect(stripLength({ max_days_ahead: 3 })).toBe(4);
  expect(stripLength({ max_days_ahead: MAX_DAYS_AHEAD })).toBe(7);
});

test('a value past the cap, or one that is not a window, never shows more than a week', () => {
  expect(stripLength({ max_days_ahead: 30 })).toBe(7);
  expect(stripLength({ max_days_ahead: 0 })).toBe(7);
  expect(stripLength({ max_days_ahead: 'x' })).toBe(7);
});

test('the cap mirrors the server (tokenwalla.utils.MAX_DAYS_AHEAD)', () => {
  expect(MAX_DAYS_AHEAD).toBe(6);
});
