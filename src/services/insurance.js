/**
 * Which insurance a hospital says it takes (ROADMAP 109). The hospital ticks
 * these on its Profile; patients see them on the doctor and hospital pages,
 * as a filter on the doctor list, and can find them from the search box.
 * It is the hospital's own word, never checked by TokenWalla.
 *
 * Codes match backend/hospitals/models.py INSURANCE_SCHEMES. Mirrored in the
 * app (utils/insurance.ts) with the same test cases: add a scheme in all three.
 */

export const INSURANCE = [
  { code: 'AAROGYASRI',    label: 'Aarogyasri' },
  { code: 'PMJAY',         label: 'Ayushman Bharat (PM-JAY)' },
  { code: 'CMCHIS',        label: "CMCHIS (Tamil Nadu Chief Minister's scheme)" },
  { code: 'EHS',           label: 'Employees Health Scheme (EHS)' },
  { code: 'CGHS',          label: 'CGHS' },
  { code: 'ESI',           label: 'ESI' },
];

const LABELS = Object.fromEntries(INSURANCE.map(i => [i.code, i.label]));

// What people type for each scheme, lower-case, words separated by one space.
// Only the government schemes are fixed. A private insurer (Star Health, HDFC
// Ergo...) is typed by the hospital in "Other", and search finds those words in
// that text, so it needs no alias here.
const ALIASES = {
  AAROGYASRI: ['aarogyasri', 'arogyasri', 'aarogya sri', 'arogya sri', 'aarogyashri', 'aarogya shri',
    'ysr', 'ysr aarogyasri', 'ysr aarogya sri',
    'ఆరోగ్యశ్రీ', 'ఆరోగ్య శ్రీ', 'आरोग्यश्री', 'आरोग्य श्री',
    'ಆರೋಗ್ಯಶ್ರೀ', 'ಆರೋಗ್ಯ ಶ್ರೀ', 'ஆரோக்கியஸ்ரீ', 'ஆரோக்யஸ்ரீ', 'ஆரோக்கிய ஸ்ரீ'],
  PMJAY: ['ayushman', 'ayushman bharat', 'aayushman', 'pmjay', 'pm-jay', 'pm jay', 'modi card',
    'ఆయుష్మాన్', 'ఆయుష్మాన్ భారత్', 'आयुष्मान', 'आयुष्मान भारत'],
  // No bare "cm": too short, it would match any stray word.
  CMCHIS: ['cmchis', 'cm insurance', 'chief minister insurance', 'முதலமைச்சர் காப்பீடு', 'முதல்வர் காப்பீடு'],
  EHS: ['ehs', 'employees health scheme', 'employee health scheme'],
  CGHS: ['cghs'],
  ESI: ['esi', 'esic', 'e.s.i'],
};

const PHRASES = Object.entries(ALIASES).flatMap(([code, list]) =>
  list.map(text => ({ code, text, words: text.split(' ') })))
  .sort((a, b) => b.words.length - a.words.length);  // the longest phrase first

/** A scheme's plain label; '' for a code this build doesn't know. */
export const insuranceLabel = (code) => LABELS[code] || '';

/**
 * The hospital's list as people read it: plain labels in the list's own order
 * (never raw codes), then the hospital's "Other" text. A code this build does
 * not know is skipped. '' when there is nothing to say.
 */
export function insuranceNames(schemes, other = '') {
  const have = new Set(Array.isArray(schemes) ? schemes : []);
  const names = INSURANCE.filter(i => have.has(i.code)).map(i => i.label);
  const extra = String(other || '').trim();
  return extra ? [...names, extra] : names;
}

/** Does this hospital tick that scheme? (a missing list, from an old server, is no.) */
export const acceptsInsurance = (schemes, code) =>
  Array.isArray(schemes) && schemes.includes(code);

/**
 * Pulls insurance names out of the typed words: ['aarogyasri', 'kanti'] →
 * { terms: [{ code: 'AAROGYASRI', text: 'aarogyasri' }], rest: ['kanti'] }.
 * Longest phrase first, so "star health" is one term, not "star" + "health".
 */
export function splitInsurance(words) {
  const terms = [];
  const rest = [];
  for (let i = 0; i < words.length;) {
    const hit = PHRASES.find(p => p.words.every((w, k) => words[i + k] === w));
    if (hit) {
      terms.push({ code: hit.code, text: hit.text });
      i += hit.words.length;
    } else {
      rest.push(words[i]);
      i += 1;
    }
  }
  return { terms, rest };
}
