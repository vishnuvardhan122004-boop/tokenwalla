/**
 * Which specialty page a doctor lands on, checked against the free text
 * hospitals really typed (the live /api/doctors/ list, 2026-11-16).
 */
const { SPECIALTIES, specialtiesIn, specialtyBySlug, matchesSpecialty } = require('./seoPages');

const pagesFor = (specialization) =>
  SPECIALTIES.filter((s) => matchesSpecialty(s, { specialization })).map((s) => s.slug);

test.each([
  ['Pediatrician', ['pediatricians']],
  ['Obstetrician & Gynecologist', ['gynecologists']],
  ['Gynaecologist', ['gynecologists']],
  ['Dentist', ['dentists']],
  ['Periodontist and Implantologist', ['dentists']],
  ['Oral and maxillofacial surgeon', ['dentists']],
  ['ENT Specialist', ['ent-specialists']],
  ['General Physician,', ['general-physicians']],
  ['G.M(General Medicine), Cardiologist and Diabetologist', ['general-physicians', 'cardiologists', 'diabetologists']],
  ['General Physician & Cardiologist', ['general-physicians', 'cardiologists']],
  ['Orthopedic Surgeon', ['orthopedic-doctors']],
  ['Duty Doctor', []],
  ['Nuro', []],
  ['', []],
])('%s → %j', (spec, slugs) => expect(pagesFor(spec)).toEqual(slugs));

test('a specialty needs two doctors before it gets a page', () => {
  const docs = [{ specialization: 'Pediatrician' }, { specialization: 'Dentist' }, { specialization: 'Dentist' }];
  expect(specialtiesIn(docs).map((s) => s.slug)).toEqual(['dentists']);
});

test('slugs are unique and URL-safe', () => {
  const slugs = SPECIALTIES.map((s) => s.slug);
  expect(new Set(slugs).size).toBe(slugs.length);
  slugs.forEach((s) => expect(s).toMatch(/^[a-z]+(-[a-z]+)*$/));
  expect(specialtyBySlug('nope')).toBeUndefined();
});
