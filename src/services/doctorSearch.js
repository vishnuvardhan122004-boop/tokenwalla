/**
 * What a patient types into the doctor search, matched the way they mean it
 * (ROADMAP 102). Every remaining word must still match, but filler words are
 * dropped and everyday / Telugu / Hindi words reach the clinical terms doctors
 * are listed under. Before this, "skin doctor", "dentist" and "కంటి డాక్టర్"
 * all found nothing.
 */

// Group → the stems a doctor's listing uses. The hero chips link with these keys.
export const SPEC_SYNONYMS = {
  general:  ['general', 'physician', 'family', 'medicine'],
  heart:    ['heart', 'cardio'],
  skin:     ['skin', 'dermat'],
  dental:   ['dental', 'dentist', 'tooth', 'teeth', 'oral', 'bds'],
  child:    ['child', 'pediatric', 'paediatric', 'paed', 'neonat'],
  bones:    ['bone', 'ortho', 'joint'],
  eye:      ['eye', 'ophthal', 'optom', 'vision'],
  ent:      ['ent', 'ear', 'nose', 'throat', 'otolar'],
  women:    ['gyn', 'obstet', 'women', 'maternity'],
  neuro:    ['neuro', 'nuro'],
  mental:   ['psych', 'mental'],
  diabetes: ['diabet', 'endocrin'],
  kidney:   ['nephro', 'kidney', 'renal'],
  stomach:  ['gastro', 'stomach', 'digest', 'liver', 'hepat'],
  lungs:    ['pulmon', 'lung', 'chest', 'respir'],
  physio:   ['physio', 'rehab', 'physical'],
};

// What people actually type → a group above, or several (a GP treats sugar and BP).
const ALIASES = {
  dentist: 'dental', teeth: 'dental', tooth: 'dental', పళ్ళు: 'dental', పంటి: 'dental', దంత: 'dental', दांत: 'dental', दाँत: 'dental',
  gynic: 'women', gynec: 'women', gynaec: 'women', gyno: 'women', lady: 'women', ladies: 'women',
  pregnancy: 'women', స్త్రీ: 'women', గర్భం: 'women', महिला: 'women',
  children: 'child', kids: 'child', baby: 'child', పిల్లల: 'child', పిల్లలు: 'child', बच्चों: 'child', बच्चा: 'child',
  bone: 'bones', fracture: 'bones', ఎముక: 'bones', ఎముకల: 'bones', हड्डी: 'bones',
  eyes: 'eye', కంటి: 'eye', కన్ను: 'eye', आंख: 'eye', आँख: 'eye',
  చర్మ: 'skin', చర్మం: 'skin', त्वचा: 'skin',
  గుండె: 'heart', दिल: 'heart',
  sugar: ['diabetes', 'general'], షుగర్: ['diabetes', 'general'], शुगर: ['diabetes', 'general'],
  bp: ['heart', 'general'],
  fever: 'general', cold: 'general', cough: 'general', జ్వరం: 'general', बुखार: 'general',
};

// Words that say nothing about which doctor: dropped before matching.
const FILLER = new Set([
  'doctor', 'doctors', 'dr', 'dr.', 'specialist', 'specialists', 'near', 'me', 'nearby',
  'hospital', 'clinic', 'best', 'good', 'top', 'in', 'at', 'for', 'the', 'a',
  'appointment', 'consultation', 'book',
  'డాక్టర్', 'డాక్టరు', 'వైద్యుడు', 'వైద్యులు', 'హాస్పిటల్', 'ఆసుపత్రి',
  'डॉक्टर', 'डाक्टर', 'अस्पताल',
]);

/** The words that still mean something, lower-cased. */
export const searchWords = (query) =>
  (query || '').toLowerCase().split(/\s+/).filter(w => w && !FILLER.has(w));

/** Does this one typed word match the listing's text? */
export function wordMatches(word, haystack) {
  const groups = [].concat(ALIASES[word] || word);
  const terms = [word, ...groups.flatMap(g => SPEC_SYNONYMS[g] || [])];
  return terms.some(t => haystack.includes(t));
}

/** Every meaningful word matches (no words = everything matches). */
export const matchesSearch = (query, haystack) =>
  searchWords(query).every(w => wordMatches(w, haystack));
