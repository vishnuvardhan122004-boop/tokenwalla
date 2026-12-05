/**
 * ROADMAP 109: which insurance a hospital takes. The app mirrors these cases
 * (utils/insurance.test.ts) so the two can't drift.
 */
import { INSURANCE, acceptsInsurance, insuranceLabel, insuranceNames, splitInsurance } from './insurance';
import { matchesSearch } from './doctorSearch';

test('the fixed list is the same six government schemes the server accepts, no private insurer, each with a plain label', () => {
  expect(INSURANCE.map(i => i.code)).toEqual([
    'AAROGYASRI', 'PMJAY', 'CMCHIS', 'EHS', 'CGHS', 'ESI',
  ]);
  INSURANCE.forEach(i => expect(i.label).not.toMatch(/_/));
  expect(insuranceLabel('PMJAY')).toBe('Ayushman Bharat (PM-JAY)');
  expect(insuranceLabel('STAR')).toBe('');
  expect(insuranceLabel('NOPE')).toBe('');
});

test('names are plain labels in list order, then Other; nothing for nothing', () => {
  expect(insuranceNames(['PMJAY', 'AAROGYASRI'], '  Star Health, HDFC Ergo ')).toEqual(['Aarogyasri', 'Ayushman Bharat (PM-JAY)', 'Star Health, HDFC Ergo']);
  expect(insuranceNames(['STAR'])).toEqual([]);
  expect(insuranceNames([], '')).toEqual([]);
  expect(insuranceNames(undefined, undefined)).toEqual([]);
  expect(insuranceNames(['MADE_UP'])).toEqual([]);
  expect(acceptsInsurance(undefined, 'PMJAY')).toBe(false);
  expect(acceptsInsurance(['PMJAY'], 'PMJAY')).toBe(true);
});

test.each([
  ['aarogyasri', 'AAROGYASRI'], ['arogyasri', 'AAROGYASRI'], ['ysr', 'AAROGYASRI'],
  ['ఆరోగ్యశ్రీ', 'AAROGYASRI'], ['आरोग्यश्री', 'AAROGYASRI'],
  ['ಆರೋಗ್ಯಶ್ರೀ', 'AAROGYASRI'], ['ಆರೋಗ್ಯ ಶ್ರೀ', 'AAROGYASRI'],
  ['ஆரோக்கியஸ்ரீ', 'AAROGYASRI'], ['ஆரோக்யஸ்ரீ', 'AAROGYASRI'], ['ஆரோக்கிய ஸ்ரீ', 'AAROGYASRI'],
  ['ayushman', 'PMJAY'], ['pmjay', 'PMJAY'], ['modi card', 'PMJAY'], ['ఆయుష్మాన్', 'PMJAY'], ['आयुष्मान भारत', 'PMJAY'],
  ['cmchis', 'CMCHIS'], ['cm insurance', 'CMCHIS'], ['chief minister insurance', 'CMCHIS'],
  ['முதலமைச்சர் காப்பீடு', 'CMCHIS'], ['முதல்வர் காப்பீடு', 'CMCHIS'],
  ['esic', 'ESI'], ['cghs', 'CGHS'], ['ehs', 'EHS'],
])('"%s" is recognised as %s', (typed, code) => {
  expect(splitInsurance(typed.split(' ')).terms.map(t => t.code)).toEqual([code]);
});

test('a private insurer is no scheme here (its words search the hospital\'s Other text), the rest is left alone', () => {
  expect(splitInsurance(['star', 'health'])).toEqual({ terms: [], rest: ['star', 'health'] });
  expect(splitInsurance(['aarogyasri', 'kanti'])).toEqual({
    terms: [{ code: 'AAROGYASRI', text: 'aarogyasri' }], rest: ['kanti'],
  });
  // Ordinary words in hospital names are not insurance.
  expect(splitInsurance(['heart', 'care', 'national', 'oriental']).terms).toEqual([]);
  // "cm" alone is not CMCHIS.
  expect(splitInsurance(['cm']).terms).toEqual([]);
});

// A doctor's listing, as AllDoctor builds it.
const doctor = (spec, hospital = 'Sri Sai Hospital', other = '') => {
  const s = spec.toLowerCase();
  return [`dr. rao ${s} ${hospital} ${other} hindupur`.toLowerCase(), s];
};
const finds = (query, schemes, spec = 'Ophthalmologist', ...rest) =>
  matchesSearch(query, ...doctor(spec, ...rest), schemes);

test('searching an insurance finds doctors at hospitals that take it, not others', () => {
  expect(finds('aarogyasri', ['AAROGYASRI'])).toBe(true);
  expect(finds('aarogyasri', ['PMJAY'])).toBe(false);
  expect(finds('aarogyasri', [])).toBe(false);
  expect(finds('aarogyasri', undefined)).toBe(false);
  expect(finds('ayushman', ['PMJAY'])).toBe(true);
  expect(finds('ఆరోగ్యశ్రీ', ['AAROGYASRI'])).toBe(true);
});

test('an insurance word and a specialty together: "aarogyasri kanti doctor"', () => {
  expect(finds('aarogyasri kanti doctor', ['AAROGYASRI'], 'Ophthalmologist')).toBe(true);
  expect(finds('aarogyasri kanti doctor', ['AAROGYASRI'], 'Dental Surgeon')).toBe(false);
  expect(finds('aarogyasri kanti doctor', ['PMJAY'], 'Ophthalmologist')).toBe(false);
});

test('a CMCHIS hospital is found by cmchis and the Tamil words, never by a bare cm', () => {
  expect(finds('cmchis', ['CMCHIS'])).toBe(true);
  expect(finds('முதலமைச்சர் காப்பீடு', ['CMCHIS'])).toBe(true);
  expect(finds('முதல்வர் காப்பீடு', ['CMCHIS'])).toBe(true);
  expect(finds('cmchis', ['PMJAY'])).toBe(false);
  expect(finds('cm', ['CMCHIS'])).toBe(false);
});

test('the hospital\'s own "Other" text matches like any word', () => {
  expect(finds('jeevan', [], 'Ophthalmologist', 'Sri Sai Hospital', 'Jeevan Arogya')).toBe(true);
  expect(finds('jeevan', [], 'Ophthalmologist')).toBe(false);
});

test('"star" still finds a hospital called Star, and plain searches are unchanged', () => {
  expect(finds('star', [], 'Dermatologist', 'Star Hospital')).toBe(true);
  expect(finds('star', [], 'Dermatologist')).toBe(false);
  expect(finds('skin doctor', [], 'Dermatologist')).toBe(true);
  expect(finds('rao hindupur', [])).toBe(true);
  expect(finds('doctor', [])).toBe(true);
});

// A private insurer is typed by the hospital in Other; the patient's words find it there.
test('a hospital that types "Star Health, HDFC Ergo" in Other is found by star health, hdfc and star', () => {
  const o = (q, other = 'Star Health, HDFC Ergo') => finds(q, [], 'Ophthalmologist', 'Sri Sai Hospital', other);
  expect(o('star health')).toBe(true);
  expect(o('hdfc')).toBe(true);
  expect(o('hdfc ergo')).toBe(true);
  expect(o('star')).toBe(true);
  expect(o('niva bupa')).toBe(false);
  expect(o('star health', '')).toBe(false);
  // …and still combines with a specialty.
  expect(finds('hdfc kanti doctor', [], 'Ophthalmologist', 'Sri Sai Hospital', 'Star Health, HDFC Ergo')).toBe(true);
  expect(finds('hdfc kanti doctor', [], 'Dental Surgeon', 'Sri Sai Hospital', 'Star Health, HDFC Ergo')).toBe(false);
});
