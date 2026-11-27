/**
 * scripts/sitemap.js runs in plain Node, outside the bundle, so it keeps its own
 * copy of citySlug() and the [TEST]-hospital rule. These tests are what stops
 * the copies drifting from the ones the pages use, and pin what it writes.
 */
import { citySlug } from './services/citySlug';
import { doctorPath } from './services/doctorPath';
import { filterTestDoctors } from './services/testHospitals';

const script = require('../scripts/sitemap');

const XML = '<urlset>\n  <url>\n    <loc>https://www.tokenwalla.com/</loc>\n  </url>\n</urlset>';
const ORIGIN = 'https://www.tokenwalla.com';

test('citySlug agrees with the script on messy city text', () => {
  ['Hindupur', ' Hindupur ', 'HINDUPUR', 'Sri Sathya Sai - Puttaparthi', '', null, undefined, 'హిందూపురం']
    .forEach((c) => expect(script.citySlug(c)).toBe(citySlug(c)));
});

test('doctorPath agrees with the script on messy names', () => {
  ['Bharath Kanth N MDS', 'Dr. Anita  Rao', '', null, 'హిందూపురం', 'A'.repeat(200), '<img src=x>']
    .forEach((name) => expect(script.doctorPath({ id: 7, name })).toBe(doctorPath({ id: 7, name })));
});

test('the old /doctor/<id> address still gets a page, canonical to the name address', () => {
  const out = script.prerender(SHELL, DOCS);
  expect(canonicals(out['doctor/12/index.html'])).toEqual([`${ORIGIN}/doctor/dr-harsha-12`]);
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
  ['Asha', 'Dr. Asha', 'dr asha', 'Dr.Asha', 'Drishti', '', null, '  Ravi '].forEach((n) => expect(script.providerLabel(n)).toBe(providerLabel(n)));
});

test('the shell itself claims no canonical, so unknown URLs are not passed off as the home page', () => {
  expect(canonicals(SHELL)).toEqual([]);
  expect(SHELL).not.toMatch(/property="og:url"/);
});

const STATIC = ['about', 'alldoctor', 'contact', 'Husercreate', 'login', 'privacy', 'profilecreate', 'refund', 'terms']
  .map((p) => `${p}/index.html`);

test('writes one page per live doctor, city and hospital, plus the static pages, none for test hospitals', () => {
  expect(Object.keys(script.prerender(SHELL, DOCS)).sort()).toEqual([
    ...STATIC, 'doctor/dr-harsha-12/index.html', 'doctor/dr-asha-13/index.html', 'doctor/12/index.html', 'doctor/13/index.html',
    'doctors/hindupur/index.html',
    'hospital/1/index.html', 'hospital/2/index.html',
  ].sort());
});

test('a static page gets its own title, description and canonical from services/seoPages', () => {
  const { STATIC_PAGES } = require('./services/seoPages');
  const html = script.prerender(SHELL, [])['about/index.html'];
  expect(html).toContain(`<title>${STATIC_PAGES['/about'].title} | TokenWalla</title>`);
  expect(canonicals(html)).toEqual([`${ORIGIN}/about`]);
  expect(html).toMatch(/<meta name="description"\s+content="Learn about TokenWalla/);
});

test("a doctor's page carries its own title, canonical, text and structured data", () => {
  const html = script.prerender(SHELL, DOCS)['doctor/dr-harsha-12/index.html'];
  expect(html).toContain('<title>Dr. Harsha — Pediatrician — Hindupur | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/doctor/dr-harsha-12`]);
  expect(html).toContain(`<meta property="og:url" content="${ORIGIN}/doctor/dr-harsha-12"/>`);
  expect(html).toMatch(/<meta name="description"\s+content="Book a token with Dr. Harsha \(Pediatrician\) at City Care, Hindupur\./);
  expect(html).toContain('<h1>Dr. Harsha</h1>');
  const graph = jsonld(html).pop()['@graph'];
  const doc = graph.find((g) => g['@type'] === 'IndividualPhysician');
  expect(doc).toMatchObject({
    name: 'Dr. Harsha', url: `${ORIGIN}/doctor/dr-harsha-12`, image: 'https://res.cloudinary.com/x.jpg',
    practicesAt: { '@type': 'MedicalOrganization', name: 'City Care' },
    address: { streetAddress: 'RPGT Road, Hindupur', addressLocality: 'Hindupur', addressCountry: 'IN' },
  });
  expect(graph.find((g) => g['@type'] === 'BreadcrumbList').itemListElement.map((i) => i.item))
    .toEqual([`${ORIGIN}/`, `${ORIGIN}/doctors/hindupur`, `${ORIGIN}/doctor/dr-harsha-12`]);
  // The fee is on the page as text; structured data claims no price or rating, and no phone anywhere.
  expect(html).not.toContain('9999999999');
  expect(JSON.stringify(jsonld(html).pop())).not.toMatch(/price|300|rating|offers/i);
});

test("a doctor's page shows the consultation fee and the days they see patients", () => {
  const docs = [{ ...DOCS[0], fee: '300', days: ['Sat', 'Mon', 'Tue'] }, { ...DOCS[1], fee: '0', days: [] }];
  const body = (id) => script.prerender(SHELL, docs)[`${script.doctorPath(docs.find((d) => d.id === id)).slice(1)}/index.html`].split('<div id="root">')[1];
  expect(body(12)).toContain('<p>Consultation fee: ₹300 (platform fee and GST shown at checkout)</p>');
  expect(body(12)).toContain('<p>Sees patients: Mon, Tue, Sat</p>'); // week order, not the stored order
  expect(body(13)).not.toMatch(/Consultation fee|Sees patients/); // a ₹0 fee and no days say nothing
  const everyDay = [{ ...DOCS[0], days: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'] }];
  expect(script.prerender(SHELL, everyDay)['doctor/dr-harsha-12/index.html']).toContain('<p>Sees patients: Every day</p>');
});

test("a hospital's page gives each doctor's fee and days", () => {
  const docs = [{ ...DOCS[0], fee: '300', days: ['Mon', 'Wed'] },
    { ...DOCS[0], id: 16, name: 'Kiran', specialization: '', fee: '150.00', days: [] }];
  const html = script.prerender(SHELL, docs)['hospital/1/index.html'];
  expect(html).toContain('<li><a href="/doctor/dr-harsha-12">Dr. Harsha</a>, Pediatrician, ₹300, Mon, Wed</li>');
  expect(html).toContain('<li><a href="/doctor/dr-kiran-16">Dr. Kiran</a>, ₹150</li>');
});

test('the city page lists every hospital and doctor as links', () => {
  const html = script.prerender(SHELL, DOCS)['doctors/hindupur/index.html'];
  expect(html).toContain('<title>Doctor Appointment Token in Hindupur | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/doctors/hindupur`]);
  expect(html).toContain('<h2><a href="/hospital/1">City Care</a></h2>');
  expect(html).toContain('<a href="/doctor/dr-asha-13">Dr. Asha</a>, Dentist</li>');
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
  const html = script.prerender(SHELL, evil)[`${script.doctorPath(evil[0]).slice(1)}/index.html`];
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

test('each pre-built content page has exactly one h1, its own', () => {
  Object.entries(script.prerender(SHELL, DOCS)).filter(([f]) => !STATIC.includes(f))
    .forEach(([, html]) => expect(html.match(/<h1[\s>]/g)).toHaveLength(1));
});

const MORE = [
  ...DOCS,
  { id: 15, name: 'Ravi', specialization: 'Dentist', hospital: 2, hospital_name: 'Smile Dental', city: 'Hindupur' },
];

test('a specialty with two doctors gets a page, a link from the city page and a sitemap URL', () => {
  const files = script.prerender(SHELL, MORE);
  const html = files['doctors/hindupur/dentists/index.html'];
  expect(html).toContain('<title>Dentists in Hindupur: Book an Appointment Token | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/doctors/hindupur/dentists`]);
  expect(html).toContain('<a href="/doctor/dr-ravi-15">Dr. Ravi</a>');
  expect(html).not.toContain('Dr. Harsha'); // a pediatrician
  expect(files['doctors/hindupur/pediatricians/index.html']).toBeUndefined(); // one doctor: thin
  expect(files['doctors/hindupur/index.html']).toContain('<a href="/doctors/hindupur/dentists">Dentists</a>');
  const locs = [...script.addUrls(XML, MORE, '2026-11-17').matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  expect(locs).toEqual(expect.arrayContaining([`${ORIGIN}/doctors/hindupur/dentists`, `${ORIGIN}/hospital/2`]));
  expect(locs).not.toContain(`${ORIGIN}/doctors/hindupur/pediatricians`);
  expect(locs).not.toContain(`${ORIGIN}/hospital/3`); // the [TEST] hospital
});

test("a hospital's page lists its doctors with its address and structured data", () => {
  const html = script.prerender(SHELL, MORE)['hospital/2/index.html'];
  expect(html).toContain('<title>Smile Dental, Hindupur: Doctors and Appointment Tokens | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/hospital/2`]);
  expect(html).toContain('<h1>Smile Dental</h1>');
  const org = jsonld(html).pop()['@graph'][0];
  expect(org).toMatchObject({ '@type': 'MedicalOrganization', name: 'Smile Dental', url: `${ORIGIN}/hospital/2` });
  expect(org.employee.map((e) => e.name)).toEqual(['Dr. Asha', 'Dr. Ravi']);
  expect(org.image).toBeUndefined(); // no photo uploaded
  const withPlaceholder = MORE.map((d) => ({ ...d, hospital_image: 'https://placehold.co/1200x350?text=Hospital' }));
  expect(jsonld(script.prerender(SHELL, withPlaceholder)['hospital/2/index.html']).pop()['@graph'][0].image).toBeUndefined();
});

test('a scan centre page carries the en.json title and the centre address, no prices', () => {
  const centre = { id: 24, name: 'Bharathi Lab', city: 'Hindupur', address: 'RPGT Road', kind: 'BLOOD_CENTER', mobile: '9888888888' };
  const tests = [{ id: 1, center: 24, modality: 'Biochemistry', price: 250 }, { id: 2, center: 24, modality: 'Serology', price: 90 }];
  const html = script.prerender(SHELL, [], [{ centre, tests }])['scan-center/24/index.html'];
  expect(html).toContain('<title>Bharathi Lab — tests &#38; prices | TokenWalla</title>');
  expect(canonicals(html)).toEqual([`${ORIGIN}/scan-center/24`]);
  expect(jsonld(html).pop()['@graph'][0]).toMatchObject({ '@type': 'DiagnosticLab', name: 'Bharathi Lab' });
  const own = JSON.stringify(jsonld(html).pop()) + html.split('<div id="root">')[1];
  expect(own).not.toMatch(/250|9888888888|price/i);
  expect(script.addUrls(XML, [], '2026-11-17', ['/scan-center/24'])).toContain(`<loc>${ORIGIN}/scan-center/24</loc>`);
});
