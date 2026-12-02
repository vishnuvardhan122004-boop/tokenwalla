/**
 * ROADMAP 102: the doctor search takes what patients really type. Each of these
 * found nothing before: one filler word emptied the list, and everyday, Telugu
 * and Hindi words had no synonym.
 */
import { matchesSearch, searchWords } from './doctorSearch';

const listing = (spec) => `dr. rao ${spec} sri sai hospital hindupur`.toLowerCase();

test.each([
  ['skin doctor', 'Dermatologist'],
  ['dermatologist near me', 'Dermatologist'],
  ['dentist', 'BDS, Dental Surgeon'],
  ['teeth', 'BDS, Dental Surgeon'],
  ['gynic', 'Gynecologist'],
  ['child specialist', 'Paediatrics'],
  ['children doctor', 'Paediatrics'],
  ['sugar', 'General Physician'],
  ['కంటి డాక్టర్', 'Ophthalmologist'],
  ['పిల్లల డాక్టర్', 'Paediatrics'],
  ['दांत डॉक्टर', 'Dental Surgeon'],
])('"%s" finds a %s', (query, spec) => {
  expect(matchesSearch(query, listing(spec))).toBe(true);
});

test('a real word still narrows: "skin" does not find a dentist', () => {
  expect(matchesSearch('skin doctor', listing('Dental Surgeon'))).toBe(false);
});

test('a name or place still works, and only filler matches everything', () => {
  expect(matchesSearch('rao hindupur', listing('Dermatologist'))).toBe(true);
  expect(searchWords('Doctor near me')).toEqual([]);
  expect(matchesSearch('doctor', listing('Dermatologist'))).toBe(true);
});
