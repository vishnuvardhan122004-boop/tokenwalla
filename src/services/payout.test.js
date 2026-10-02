import { normaliseIfsc } from './payout';

// Mirrors utils/payout.test.ts in the app, case for case. If these two ever
// disagree, the same pasted IFSC is accepted on one surface and refused on the
// other.
const IFSC_RE = /^[A-Za-z]{4}0[A-Za-z0-9]{6}$/;   // the rule both forms validate against

describe('normaliseIfsc', () => {
  it('keeps a clean code unchanged', () => {
    expect(normaliseIfsc('HDFC0001234')).toBe('HDFC0001234');
  });

  it('upper-cases what was typed in lower case', () => {
    expect(normaliseIfsc('hdfc0001234')).toBe('HDFC0001234');
  });

  it('drops the packaging a pasted code arrives with', () => {
    expect(normaliseIfsc(' HDFC0001234 ')).toBe('HDFC0001234');
    expect(normaliseIfsc('HDFC 0001234')).toBe('HDFC0001234');
    expect(normaliseIfsc('HDFC-0001234')).toBe('HDFC0001234');
    expect(normaliseIfsc('\nHDFC0001234\n')).toBe('HDFC0001234');
  });

  it('caps at 11', () => {
    expect(normaliseIfsc('HDFC0001234EXTRA')).toBe('HDFC0001234');
  });

  it('handles empty and junk input without throwing', () => {
    expect(normaliseIfsc('')).toBe('');
    expect(normaliseIfsc('   ')).toBe('');
    expect(normaliseIfsc(undefined)).toBe('');
    expect(normaliseIfsc(null)).toBe('');
  });

  it('turns the pastes the form used to refuse into ones it accepts', () => {
    // Only the ones that really were refused. The form validates on .trim(),
    // so surrounding whitespace already got through, and IFSC_RE is [A-Za-z],
    // so a lower-case code did too. What it refused was a separator INSIDE the
    // code — which is exactly how a bank statement prints one.
    for (const pasted of ['HDFC 0001234', 'HDFC-0001234', 'HDFC 000 1234']) {
      expect(IFSC_RE.test(pasted.trim())).toBe(false);          // before
      expect(IFSC_RE.test(normaliseIfsc(pasted))).toBe(true);   // after
    }
  });
});
