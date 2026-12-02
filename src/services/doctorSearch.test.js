/**
 * ROADMAP 102: the doctor search takes what patients really type. Each "finds"
 * case found nothing before: one filler word emptied the list, and everyday,
 * Telugu and Hindi words (in their script or in English letters) had no synonym.
 * The app mirrors these cases (utils/doctorSearch.test.ts).
 */
import { matchesSearch, searchWords } from './doctorSearch';

// A doctor's listing: everything searchable, and the specialization alone.
const doctor = (spec, hospital = 'Sri Sai Hospital', address = 'Near RTC bus stand, Hindupur') => {
  const s = spec.toLowerCase();
  return [`dr. rao ${s} ${hospital} ${address}`.toLowerCase(), s];
};
const finds = (query, spec, ...where) => matchesSearch(query, ...doctor(spec, ...where));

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
  ['kanti doctor', 'Ophthalmologist'],
  ['pillala doctor', 'Paediatrics'],
  ['pallu', 'Dental Surgeon'],
  ['gunde daktar', 'Cardiologist'],
  ['jwaram', 'General Physician'],
  ['daant ka doctor', 'Dental Surgeon'],
  ['bachon ka doctor', 'Paediatrics'],
  ['ent', 'ENT Specialist'],
])('"%s" finds a %s', (query, spec) => {
  expect(finds(query, spec)).toBe(true);
});

test.each([
  ['skin doctor', 'Dental Surgeon'],
  // "ent" sits inside "Dental" and the address's "near": neither is an ENT doctor.
  ['ent', 'Dental Surgeon'],
  // A specialty word is never matched against the hospital's name.
  ['sugar', 'Orthopedic Surgeon', 'Government General Hospital'],
  ['heart', 'Dermatologist', 'Heart Care Hospital'],
])('"%s" does not find a %s', (query, spec, ...where) => {
  expect(finds(query, spec, ...where)).toBe(false);
});

test('a name or place still works, and only filler matches everything', () => {
  expect(finds('rao hindupur', 'Dermatologist')).toBe(true);
  expect(finds('sri sai', 'Dermatologist')).toBe(true);
  expect(searchWords('Doctor near me')).toEqual([]);
  expect(finds('doctor', 'Dermatologist')).toBe(true);
});
