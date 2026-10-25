/**
 * scripts/sitemap.js runs in plain Node, outside the bundle, so it keeps its own
 * copy of citySlug() and the [TEST]-hospital rule. These tests are what stops
 * the copies drifting from the ones the pages use, and pin what it writes.
 */
import { citySlug } from './services/citySlug';
import { filterTestDoctors } from './services/testHospitals';

const script = require('../scripts/sitemap');

const XML = '<urlset>\n  <url>\n    <loc>https://www.tokenwalla.com/</loc>\n  </url>\n</urlset>';
const ORIGIN = 'https://www.tokenwalla.com';

test('citySlug agrees with the script on messy city text', () => {
  ['Hindupur', ' Hindupur ', 'HINDUPUR', 'Sri Sathya Sai - Puttaparthi', '', null, undefined, 'హిందూపురం']
    .forEach((c) => expect(script.citySlug(c)).toBe(citySlug(c)));
});

test('the script drops the same [TEST] doctors the pages do', () => {
  const docs = ['City Care', '[TEST] Demo Hospital', '[test] lower', '', undefined]
    .map((hospital_name, id) => ({ id, hospital_name }));
  const live = docs.filter((d) => !script.isTest(d.hospital_name)).map((d) => d.id);
  expect(live).toEqual(filterTestDoctors(docs).map((d) => d.id));
});

test('adds one URL per city and per doctor, and none for test or city-less rows', () => {
  const out = script.addUrls(XML, [
    { id: 1, city: 'Hindupur',  hospital_name: 'City Care' },
    { id: 2, city: 'Hindupur ', hospital_name: 'Smile Dental' },
    { id: 3, city: 'Hindupur',  hospital_name: '[TEST] Demo' },
    { id: 4, city: '',          hospital_name: 'No City Clinic' },
  ], '2026-10-26');
  const locs = [...out.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  expect(locs).toEqual([
    `${ORIGIN}/`,
    `${ORIGIN}/doctors/hindupur`,
    `${ORIGIN}/doctor/1`,
    `${ORIGIN}/doctor/2`,
    `${ORIGIN}/doctor/4`,
  ]);
  expect(out).toContain('<lastmod>2026-10-26</lastmod>');
  expect(out.endsWith('</urlset>')).toBe(true);
});

test('leaves the file alone when there is nothing new, and never repeats a URL', () => {
  expect(script.addUrls(XML, [], '2026-10-26')).toBe(XML);
  const once = script.addUrls(XML, [{ id: 1, city: 'Hindupur', hospital_name: 'A' }], '2026-10-26');
  expect(script.addUrls(once, [{ id: 1, city: 'Hindupur', hospital_name: 'A' }], '2026-10-27')).toBe(once);
});
