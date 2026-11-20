import { doctorPath, doctorIdFromParam } from './doctorPath';

test('a doctor\'s address is their name and id', () => {
  expect(doctorPath({ id: 31, name: 'Bharath Kanth N MDS' })).toBe('/doctor/dr-bharath-kanth-n-mds-31');
  expect(doctorPath({ id: 7, name: 'Dr. Anita  Rao' })).toBe('/doctor/dr-anita-rao-7');
});

test('no usable name falls back to the plain id, and a long one is cut', () => {
  expect(doctorPath({ id: 3, name: '' })).toBe('/doctor/3');
  expect(doctorPath({ id: 3, name: null })).toBe('/doctor/3');
  expect(doctorPath({ id: 3, name: 'హిందూపురం' })).toBe('/doctor/dr-3');
  const long = doctorPath({ id: 9, name: 'A'.repeat(200) });
  expect(long.length).toBeLessThan(80);
  expect(long.endsWith('-9')).toBe(true);
});

test('the id comes off the end of the address, old links included', () => {
  expect(doctorIdFromParam('dr-bharath-kanth-n-mds-31')).toBe('31');
  expect(doctorIdFromParam('31')).toBe('31');
  expect(doctorIdFromParam('dr-who')).toBe('');
  expect(doctorIdFromParam(undefined)).toBe('');
});
