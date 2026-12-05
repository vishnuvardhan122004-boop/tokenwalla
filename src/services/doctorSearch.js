/**
 * What a patient types into the doctor search, matched the way they mean it
 * (ROADMAP 102). Every remaining word must still match, but filler words are
 * dropped and everyday words reach the clinical terms doctors are listed under:
 * English, Telugu and Hindi, in their own script or typed in English letters
 * ("kanti doctor", "daant"). Before this, "skin doctor", "dentist" and
 * "కంటి డాక్టర్" all found nothing.
 *
 * A specialty word is matched only against the doctor's specialization and
 * keywords, and only at the start of a word: "ent" must not find "Dental" or an
 * address "near the bus stand", and "sugar" must not find every doctor at a
 * "General Hospital". Any other word (a name, a place) matches anywhere.
 *
 * An insurance word ("aarogyasri", "star health") finds doctors at hospitals
 * that tick that scheme, and the hospital's own "Other" text is searched like
 * any other word (ROADMAP 109). It also still matches the listing's own text,
 * so a hospital called "Star Hospital" is found by "star" as before.
 *
 * Mirrored in the app (utils/doctorSearch.ts) with the same test cases.
 */
import { acceptsInsurance, splitInsurance } from './insurance';

// Group → the word-starts a doctor's listing uses. The hero chips link with these keys.
export const SPEC_SYNONYMS = {
  general:  ['general', 'physician', 'family', 'medicine', 'mbbs'],
  heart:    ['heart', 'cardio'],
  skin:     ['skin', 'dermat'],
  dental:   ['dental', 'dentist', 'tooth', 'teeth', 'oral', 'bds'],
  child:    ['child', 'pediatric', 'paediatric', 'paed', 'neonat'],
  bones:    ['bone', 'ortho', 'joint'],
  eye:      ['eye', 'ophthal', 'optom', 'vision'],
  ent:      ['ent', 'ear', 'nose', 'throat', 'otolar'],
  women:    ['gyn', 'gyna', 'obstet', 'women', 'maternity'],
  neuro:    ['neuro', 'nuro'],
  mental:   ['psych', 'mental'],
  diabetes: ['diabet', 'endocrin'],
  kidney:   ['nephro', 'kidney', 'renal'],
  stomach:  ['gastro', 'stomach', 'digest', 'liver', 'hepat'],
  lungs:    ['pulmon', 'lung', 'chest', 'respir'],
  physio:   ['physio', 'rehab', 'physical'],
};

// What people actually type → a group above, or several (a GP treats sugar and BP).
const A = (groups, words) => Object.fromEntries(words.map(w => [w, groups]));
const ALIASES = {
  ...A('dental', ['dentist', 'teeth', 'tooth', 'pallu', 'pandlu', 'daant', 'dant', 'danth',
    'పళ్ళు', 'పంటి', 'పళ్ళ', 'దంత', 'दांत', 'दाँत']),
  ...A('women', ['gynic', 'gynec', 'gynaec', 'gyno', 'lady', 'ladies', 'pregnancy', 'pregnant',
    'stree', 'mahila', 'garbham', 'aadavalla', 'స్త్రీ', 'గర్భం', 'ఆడవాళ్ళ', 'महिला']),
  ...A('child', ['children', 'kids', 'kid', 'baby', 'pillala', 'pillalu', 'pilla', 'bacche', 'bachon',
    'bacha', 'bachcha', 'పిల్లల', 'పిల్లలు', 'बच्चों', 'बच्चा', 'बच्चे']),
  ...A('bones', ['bone', 'bones', 'fracture', 'emuka', 'emukalu', 'emukala', 'haddi',
    'ఎముక', 'ఎముకల', 'हड्डी']),
  ...A('eye', ['eyes', 'kanti', 'kannu', 'kallu', 'aankh', 'ankh', 'కంటి', 'కన్ను', 'కళ్ళు', 'आंख', 'आँख']),
  ...A('skin', ['charma', 'charmam', 'chamdi', 'twacha', 'చర్మ', 'చర్మం', 'त्वचा']),
  ...A('heart', ['gunde', 'dil', 'గుండె', 'दिल']),
  ...A('ent', ['chevi', 'kaan', 'mukku', 'gonthu', 'చెవి', 'ముక్కు', 'గొంతు', 'कान']),
  ...A('stomach', ['kadupu', 'pet', 'కడుపు', 'पेट']),
  ...A(['diabetes', 'general'], ['sugar', 'madhumeham', 'షుగర్', 'शुगर']),
  ...A(['heart', 'general'], ['bp']),
  ...A('general', ['fever', 'cold', 'cough', 'jwaram', 'jvaram', 'jalubu', 'daggu', 'bukhar', 'bukar',
    'జ్వరం', 'జలుబు', 'దగ్గు', 'बुखार']),
};

// Words that say nothing about which doctor: dropped before matching.
const FILLER = new Set([
  'doctor', 'doctors', 'dr', 'dr.', 'daktar', 'doctoru', 'vaidyudu', 'specialist', 'specialists',
  'near', 'me', 'nearby', 'hospital', 'aspatri', 'aaspatri', 'clinic', 'best', 'good', 'top',
  'in', 'at', 'for', 'the', 'a', 'ka', 'ki', 'ke', 'kosam', 'appointment', 'consultation', 'book',
  'డాక్టర్', 'డాక్టరు', 'వైద్యుడు', 'వైద్యులు', 'హాస్పిటల్', 'ఆసుపత్రి',
  'डॉक्टर', 'डाक्टर', 'अस्पताल', 'का', 'की', 'के',
]);

/** The words that still mean something, lower-cased. */
export const searchWords = (query) =>
  (query || '').toLowerCase().split(/\s+/).filter(w => w && !FILLER.has(w));

const startsAWord = (text, term) => {
  const at = text.indexOf(term);
  return at !== -1 && (at === 0 || !/[a-z]/.test(text[at - 1])
    || startsAWord(text.slice(at + 1), term));
};

/**
 * One typed word. `spec` is the doctor's specialization + keywords; `haystack`
 * is everything searchable (name, hospital, place too).
 */
export function wordMatches(word, haystack, spec = haystack) {
  const groups = ALIASES[word] ?? (SPEC_SYNONYMS[word] ? word : null);
  if (groups === null) return haystack.includes(word);
  const terms = [word, ...[].concat(groups).flatMap(g => SPEC_SYNONYMS[g] || [])];
  return terms.some(t => startsAWord(spec, t));
}

/**
 * Every meaningful word matches (no words = everything matches). `schemes` is
 * the hospital's ticked insurance list; its "Other" text belongs in `haystack`.
 */
export function matchesSearch(query, haystack, spec = haystack, schemes = []) {
  const { terms, rest } = splitInsurance(searchWords(query));
  return rest.every(w => wordMatches(w, haystack, spec))
    && terms.every(t => acceptsInsurance(schemes, t.code) || haystack.includes(t.text));
}
