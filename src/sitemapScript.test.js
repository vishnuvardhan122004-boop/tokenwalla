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

// ── Pre-built pages for crawlers that run no JavaScript ──
const fs = require('fs');
const path = require('path');
const { providerLabel } = require('./services/providerLabel');

const SHELL = fs.readFileSync(path.join(__dirname, '..', 'public', 'index.html'), 'utf8');
const DOCS = [
  { id: 12, name: 'Harsha', specialization: 'Pediatrician', hospital: 1, hospital_name: 'City Care',
    hospital_address: 'RPGT Road, Hindupur', city: 'Hindupur', image: 'https://res.cloudinary.com/x.jpg', fee: 300, mobile: '9999999999' },
  { id: 13, name: 'Dr. Asha', specialization: 'Dentist,', hospital: 2, hospital_name: 'Smile Dental',
    hospital_address: '', city: 'hindupur ', image: '' },
  { id: 14, name: 'Nobody', specialization: '', hospital: 3, hospital_name: '[TEST] Demo', city: 'Hindupur' },
];
const jsonld = (html) => [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)]
  .map((m) => JSON.parse(m[1]));
const canonicals = (html) => [...html.matchAll(/<link rel="canonical" href="([^"]+)"/g)].map((m) => m[1]);

test('providerLabel agrees with the script', () => {
  ['Asha', 'Dr. Asha', 'dr asha', 'Dr.Asha', '', null, '  Ravi '].forEach((n) => expect(script.providerLabel(n)).toBe(providerLabel(n)));
});

test('the shell itself claims no canonical, so unknown URLs are not passed off as the home page', () => {
  expect(canonicals(SHELL)).toEqual([]);
  expect(SHELL).not.toMatch(/property="og:url"/);
});

test('writes one page per live doctor and per city, none for test hospitals', () => {
  expect(Object.keys(script.prerender(SHELL, DOCS)).sort())
    .toEqual(['doctor/12/index.html', 'doctor/13/index.html', 'doctors/hindupur/index.html']);
});

test("a doctor's page carries its own title, canonical, text and structured data", () => {
  const html = script.prerender(SHELL, DOCS)['doctor/12/index.html'];
  expect(html).toContain('<title>Dr. Harsha — Pediatrician — Hindupur | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/doctor/12`]);
  expect(html).toContain(`<meta property="og:url" content="${ORIGIN}/doctor/12"/>`);
  expect(html).toMatch(/<meta name="description"\s+content="Book a token with Dr. Harsha \(Pediatrician\) at City Care, Hindupur\./);
  expect(html).toContain('<h1>Dr. Harsha</h1>');
  const graph = jsonld(html).pop()['@graph'];
  const doc = graph.find((g) => g['@type'] === 'IndividualPhysician');
  expect(doc).toMatchObject({
    name: 'Dr. Harsha', url: `${ORIGIN}/doctor/12`, image: 'https://res.cloudinary.com/x.jpg',
    practicesAt: { '@type': 'MedicalOrganization', name: 'City Care' },
    address: { streetAddress: 'RPGT Road, Hindupur', addressLocality: 'Hindupur', addressCountry: 'IN' },
  });
  expect(graph.find((g) => g['@type'] === 'BreadcrumbList').itemListElement.map((i) => i.item))
    .toEqual([`${ORIGIN}/`, `${ORIGIN}/doctors/hindupur`, `${ORIGIN}/doctor/12`]);
  // Nothing beyond what the page shows: no price, rating, phone.
  const own = JSON.stringify(jsonld(html).pop()) + html.split('<div id="root">')[1];
  expect(html).not.toContain('9999999999');
  expect(own).not.toMatch(/price|300|rating|offers/i);
});

test('the city page lists every hospital and doctor as links', () => {
  const html = script.prerender(SHELL, DOCS)['doctors/hindupur/index.html'];
  expect(html).toContain('<title>Doctor Appointment Token in Hindupur | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/doctors/hindupur`]);
  expect(html).toContain('<h2>City Care</h2>');
  expect(html).toContain('<a href="/doctor/13">Dr. Asha</a>, Dentist</li>');
  expect(html).not.toContain('[TEST]');
  const graph = jsonld(html).pop()['@graph'];
  const orgs = graph.filter((g) => g['@type'] === 'MedicalOrganization');
  expect(orgs.map((g) => g.name)).toEqual(['City Care', 'Smile Dental']);
  expect(orgs.map((g) => g.address.addressLocality)).toEqual(['Hindupur', 'Hindupur']); // one spelling, not the row's 'hindupur '
  expect(graph[0].mainEntity.itemListElement).toHaveLength(2);
});

test("a hospital's typed text can't inject markup into the page or end the JSON-LD", () => {
  const evil = [{ id: 9, name: '<img src=x onerror=alert(1)>', specialization: '"><script>x</script>',
    hospital: 1, hospital_name: '</script><script>alert(1)</script>', city: 'Hindupur' }];
  const html = script.prerender(SHELL, evil)['doctor/9/index.html'];
  expect(html).not.toContain('<img src=x');
  expect(html).not.toContain('<script>alert(1)');
  expect(html).not.toContain('<script>x</script>');
  expect(jsonld(html).pop()['@graph'][0].practicesAt.name).toBe('</script><script>alert(1)</script>');
});

test('fails loudly, not silently, if the shell loses a tag it rewrites', () => {
  expect(() => script.renderPage('<html><head></head><body></body></html>', {
    title: 't', description: 'd', url: 'u', jsonld: {}, body: '',
  })).toThrow(/shell has no/);
});

test('each pre-built page has exactly one h1, its own', () => {
  Object.values(script.prerender(SHELL, DOCS)).forEach((html) => expect(html.match(/<h1[\s>]/g)).toHaveLength(1));
});
