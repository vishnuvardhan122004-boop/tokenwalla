/**
 * Runs after `react-scripts build` (see the "build" script), with the public
 * doctor and scan lists it fetches once:
 *
 * 1. adds a URL for every doctor, city, specialty page, hospital and scan
 *    centre to build/sitemap.xml, so Google finds pages the checked-in list
 *    cannot know about. public/sitemap.xml stays the fallback: with no API
 *    configured, or the API down, the build ships it as is.
 * 2. writes build/<path>/index.html for those pages and for the static ones
 *    (about, contact, ...): the app shell with that page's own title,
 *    description, canonical, share tags, JSON-LD and text. Vercel serves a file
 *    before the SPA rewrite, so a crawler that runs no JavaScript (ChatGPT's
 *    OAI-SearchBot, often Bingbot, WhatsApp's link preview) reads the doctor
 *    instead of the home page. React replaces the text on load (createRoot, not
 *    hydrate), so nothing has to match the rendered page exactly.
 *
 * List-page titles, descriptions, specialty matching and the static pages'
 * text come from src/services/seoPages.js, the module the React pages use.
 * Doctor-page strings copy DoctorsDetails.js; scan-centre strings come from
 * src/i18n/en.json, as on ScanCenterDetails.js.
 *
 * Only fields the public API already returns go in. The consultation fee and
 * the days a doctor sees patients are shown as text (a page with only a name
 * and an address was too thin for Google to index); the structured data still
 * claims no price, rating, hours or qualification. Everything from the API is
 * escaped: it is text hospitals typed.
 *
 * Plain Node, outside the bundle, so it carries copies of citySlug(),
 * doctorPath(), providerLabel() and the [TEST]-hospital rule; src/sitemapScript.test.js
 * fails if they drift.
 */
const fs = require('fs');
const path = require('path');
const {
  listPageText, specialtiesIn, matchesSpecialty, STATIC_PAGES,
} = require('../src/services/seoPages');
const en = require('../src/i18n/en.json');

const ORIGIN = 'https://www.tokenwalla.com';

const citySlug = (city) =>
  String(city == null ? '' : city).trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const isTest = (name) => !!name && name.toUpperCase().includes('[TEST]');
const providerLabel = (name) => {
  const n = String(name ?? '').trim();
  return !n || /^dr(\.|\s)/i.test(n) ? n : `Dr. ${n}`;
};

// Copy of doctorPath() in src/services/doctorPath.js.
const doctorPath = ({ id, name }) => {
  const slug = providerLabel(name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60).replace(/-$/, '');
  return `/doctor/${slug ? `${slug}-` : ''}${id}`;
};

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
// JSON inside <script>: a "</script>" in a hospital's text must not end the tag.
const ldJson = (obj) => JSON.stringify(obj).replace(/</g, '\\u003c');
const clean = (s) => String(s ?? '').trim().replace(/[\s,]+$/, '');
const isId = (id) => /^\d+$/.test(String(id));
const live = (doctors) => doctors.filter((d) => !isTest(d.hospital_name) && isId(d.id));
const suffix = (title) => `${title} | TokenWalla`;
// A real uploaded photo, not the stock placeholder a hospital gets before it uploads one.
const realImage = (url) => /^https:\/\//.test(url || '') && !/placehold/i.test(url);

const byCity = (doctors) => {
  const m = new Map();
  live(doctors).forEach((d) => {
    const s = citySlug(d.city);
    if (s) m.set(s, [...(m.get(s) || []), d]);
  });
  return m;
};
const byHospital = (docs) => {
  const m = new Map();
  docs.filter((d) => isId(d.hospital)).forEach((d) => m.set(d.hospital, [...(m.get(d.hospital) || []), d]));
  return m;
};

/** Every page path the doctor list gives: cities, their specialties, hospitals, doctors. */
function doctorPaths(doctors) {
  const paths = [];
  byCity(doctors).forEach((docs, slug) => {
    paths.push(`/doctors/${slug}`);
    specialtiesIn(docs).forEach((s) => paths.push(`/doctors/${slug}/${s.slug}`));
  });
  byHospital(live(doctors)).forEach((_, id) => paths.push(`/hospital/${id}`));
  // City-less doctors still get their own page, as before.
  doctors.filter((d) => !isTest(d.hospital_name)).forEach((d) => paths.push(doctorPath(d)));
  return paths;
}

function addUrls(xml, doctors, today, extra = []) {
  const fresh = [...new Set(doctorPaths(doctors).concat(extra))]
    .filter((p) => !xml.includes(`<loc>${ORIGIN}${p}</loc>`));
  const entries = fresh
    .map((p) => `  <url>\n    <loc>${ORIGIN}${p}</loc>\n    <lastmod>${today}</lastmod>\n  </url>\n`)
    .join('\n');
  return fresh.length ? xml.replace('</urlset>', `${entries}\n</urlset>`) : xml;
}

/** The app shell with one page's head tags and body text. Throws if the shell changed shape. */
function renderPage(shell, { title, description, url, jsonld, body = '' }) {
  let html = shell;
  const swap = (re, to) => {
    if (!re.test(html)) throw new Error(`shell has no ${re}`);
    html = html.replace(re, to);
  };
  swap(/<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`);
  [['name', 'description', description], ['property', 'og:title', title],
    ['property', 'og:description', description], ['name', 'twitter:title', title],
    ['name', 'twitter:description', description]]
    .forEach(([attr, key, val]) => swap(
      new RegExp(`(<meta\\s+${attr}="${key}"\\s+content=")[^"]*"`),
      `$1${esc(val)}"`,
    ));
  swap(/<\/head>/, `<link rel="canonical" href="${esc(url)}"/>`
    + `<meta property="og:url" content="${esc(url)}"/>`
    + (jsonld ? `<script type="application/ld+json">${ldJson(jsonld)}</script>` : '')
    + '</head>');
  swap(/<div id="root"><\/div>/, `<div id="root">${body}</div>`);
  return html;
}

const postal = (address, city) => ({
  '@type': 'PostalAddress',
  ...(clean(address) && { streetAddress: clean(address) }),
  ...(city && { addressLocality: city }),
  addressCountry: 'IN',
});
const crumbs = (items) => ({
  '@type': 'BreadcrumbList',
  itemListElement: items.map(([name, item], i) => ({ '@type': 'ListItem', position: i + 1, name, item })),
});
const crumbNav = (items) => `<nav aria-label="Breadcrumb">${items
  .map(([name, item], i) => (i === items.length - 1 ? esc(name) : `<a href="${esc(item)}">${esc(name)}</a>`))
  .join(' › ')}</nav>`;
const wrap = (inner) => `<main style="font-family:system-ui,sans-serif;max-width:720px;margin:0 auto;padding:16px;line-height:1.5">${inner}</main>`;
const org = (d, city) => ({
  '@type': 'MedicalOrganization',
  name: clean(d.hospital_name),
  ...(isId(d.hospital) && { url: `${ORIGIN}/hospital/${d.hospital}` }),
  address: postal(d.hospital_address, city),
});
const doctorItems = (docs) => ({
  '@type': 'ItemList',
  itemListElement: docs.map((d, i) => ({
    '@type': 'ListItem', position: i + 1, url: `${ORIGIN}${doctorPath(d)}`, name: providerLabel(d.name),
  })),
});
const WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const daysText = (days) => {
  const on = WEEK.filter((w) => (days || []).includes(w));
  return on.length === 7 ? 'Every day' : on.join(', ');
};
// A ₹0 fee is a doctor with no fee set, not a free visit: say nothing.
const feeText = (fee) => (Number(fee) > 0 ? `₹${Number(fee)}` : '');
const doctorLi = (x) => `<li><a href="${doctorPath(x)}">${esc(providerLabel(x.name))}</a>`
  + [clean(x.specialization), feeText(x.fee), daysText(x.days)].filter(Boolean).map((t) => `, ${esc(t)}`).join('')
  + '</li>';
const howTo = 'Pick a slot, pay online and track your live queue position.';

// The most common spelling of a city ("Hindupur" over "hindupur").
const cityName = (docs) => {
  const n = new Map();
  docs.forEach((d) => { const c = clean(d.city); n.set(c, (n.get(c) || 0) + 1); });
  return [...n].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))[0][0];
};

function doctorPage(shell, d, city) {
  const name = providerLabel(d.name);
  const spec = clean(d.specialization);
  const url = `${ORIGIN}${doctorPath(d)}`;
  const cityUrl = `${ORIGIN}/doctors/${citySlug(d.city)}`;
  const trail = [['Home', `${ORIGIN}/`], [`Doctors in ${city}`, cityUrl], [name, url]];
  const hospital = org(d, city);
  const hospitalLink = isId(d.hospital) ? `<a href="/hospital/${d.hospital}">${esc(hospital.name)}</a>` : esc(hospital.name);
  return renderPage(shell, {
    title: suffix([name, d.specialization, d.city].filter(Boolean).join(' — ')),
    description: `Book a token with ${name}${d.specialization ? ` (${d.specialization})` : ''} at ${d.hospital_name}${d.city ? `, ${d.city}` : ''}. Pick a slot and track your live queue position.`,
    url,
    jsonld: {
      '@context': 'https://schema.org',
      '@graph': [
        {
          '@type': 'IndividualPhysician',
          name,
          url,
          ...(spec && { description: `${spec} at ${hospital.name}, ${city}` }),
          ...(realImage(d.image) && { image: d.image }),
          address: hospital.address,
          practicesAt: hospital,
        },
        crumbs(trail),
      ],
    },
    body: wrap(`${crumbNav(trail)}<h1>${esc(name)}</h1>`
      + (spec ? `<p>${esc(spec)}</p>` : '')
      + `<p>${hospitalLink}${clean(d.hospital_address) ? `, ${esc(clean(d.hospital_address))}` : ''}</p>`
      // Wording copies DoctorsDetails.js: the fee is the doctor's, the rest is added at checkout.
      + (feeText(d.fee) ? `<p>Consultation fee: ${feeText(d.fee)} (platform fee and GST shown at checkout)</p>` : '')
      + (daysText(d.days) ? `<p>Sees patients: ${daysText(d.days)}</p>` : '')
      + `<p>Book an appointment token with ${esc(name)} on TokenWalla: pick a slot, pay online and track your live queue position, so you arrive when your turn is close.</p>`
      + `<p><a href="${esc(cityUrl)}">All doctors in ${esc(city)}</a></p>`),
  });
}

/** /doctors/<city> and /doctors/<city>/<specialty>: doctors grouped by hospital. */
function listPage(shell, { slug, city, docs, specialty, cityDocs }) {
  const url = `${ORIGIN}/doctors/${slug}${specialty ? `/${specialty.slug}` : ''}`;
  const cityUrl = `${ORIGIN}/doctors/${slug}`;
  const heading = specialty ? `${specialty.name} in ${city}` : `Doctors in ${city}`;
  const trail = [['Home', `${ORIGIN}/`], [`Doctors in ${city}`, cityUrl]].concat(specialty ? [[heading, url]] : []);
  const groups = [...byHospital(docs).values()].concat(docs.filter((d) => !isId(d.hospital)).map((d) => [d]))
    .sort((a, b) => String(a[0].hospital_name).localeCompare(String(b[0].hospital_name)));
  const browse = specialty ? [] : specialtiesIn(cityDocs);
  const { title, description } = listPageText({ city, docs, specialty });
  return renderPage(shell, {
    title: suffix(title),
    description,
    url,
    jsonld: {
      '@context': 'https://schema.org',
      '@graph': [
        { '@type': 'CollectionPage', name: heading, url, mainEntity: doctorItems(docs) },
        ...groups.map(([d]) => org(d, city)),
        crumbs(trail),
      ],
    },
    body: wrap(`${crumbNav(trail)}<h1>${esc(heading)}</h1>`
      + `<p>${specialty ? `${esc(heading)} who take bookings on TokenWalla.` : `Book a token with a doctor in ${esc(city)}.`} ${howTo}</p>`
      + `<p>${docs.length} doctors at ${groups.length} hospitals.</p>`
      + (browse.length ? `<p>Browse by specialty: ${browse.map((s) => `<a href="/doctors/${slug}/${s.slug}">${esc(s.name)}</a>`).join(' · ')}</p>` : '')
      + groups.map((g) => `<section><h2>${isId(g[0].hospital) ? `<a href="/hospital/${g[0].hospital}">${esc(clean(g[0].hospital_name))}</a>` : esc(clean(g[0].hospital_name))}</h2>`
        + (clean(g[0].hospital_address) ? `<p>${esc(clean(g[0].hospital_address))}</p>` : '')
        + `<ul>${g.map(doctorLi).join('')}</ul></section>`).join('')),
  });
}

function hospitalPage(shell, id, docs, city) {
  const d = docs[0];
  const name = clean(d.hospital_name);
  const url = `${ORIGIN}/hospital/${id}`;
  const cityUrl = `${ORIGIN}/doctors/${citySlug(d.city)}`;
  const trail = [['Home', `${ORIGIN}/`], [`Doctors in ${city}`, cityUrl], [name, url]];
  const { title, description } = listPageText({ city, docs, hospital: name });
  return renderPage(shell, {
    title: suffix(title),
    description,
    url,
    jsonld: {
      '@context': 'https://schema.org',
      '@graph': [
        {
          ...org(d, city),
          ...(realImage(d.hospital_image) && { image: d.hospital_image }),
          employee: docs.map((x) => ({ '@type': 'Person', name: providerLabel(x.name), url: `${ORIGIN}${doctorPath(x)}` })),
        },
        crumbs(trail),
      ],
    },
    body: wrap(`${crumbNav(trail)}<h1>${esc(name)}</h1>`
      + (clean(d.hospital_address) ? `<p>${esc(clean(d.hospital_address))}</p>` : '')
      + `<p>Book a token with a doctor at ${esc(name)}. ${howTo}</p>`
      + `<h2>Doctors</h2><ul>${docs.map(doctorLi).join('')}</ul>`
      + `<p><a href="${esc(cityUrl)}">All doctors in ${esc(city)}</a></p>`),
  });
}

/** A scan or blood centre: `centre` is its public /hospitals/<id>/ record, `tests` its rows in /scans/. */
function centrePage(shell, centre, tests) {
  const kind = centre.kind === 'BLOOD_CENTER' ? 'blood' : 'scan';
  const name = clean(centre.name);
  const city = clean(centre.city);
  const url = `${ORIGIN}/scan-center/${centre.id}`;
  const fill = (s) => s.replace('{{name}}', name).replace('{{city}}', city);
  const kinds = [...new Set(tests.map((t) => clean(t.modality)).filter(Boolean))].sort();
  const trail = [['Home', `${ORIGIN}/`], [name, url]];
  return renderPage(shell, {
    title: suffix(fill(en.centreDetails[kind].seoTitle)),
    description: fill(en.centreDetails.seoDescription),
    url,
    jsonld: {
      '@context': 'https://schema.org',
      '@graph': [
        {
          '@type': kind === 'blood' ? 'DiagnosticLab' : 'MedicalOrganization',
          name, url, address: postal(centre.address, city),
        },
        crumbs(trail),
      ],
    },
    body: wrap(`${crumbNav(trail)}<h1>${esc(name)}</h1>`
      + (clean(centre.address) ? `<p>${esc(clean(centre.address))}${city ? `, ${esc(city)}` : ''}</p>` : '')
      + `<p>${tests.length} tests and scans can be booked here on TokenWalla. Pick a slot and pay online.</p>`
      + (kinds.length ? `<h2>Kinds of tests</h2><ul>${kinds.map((k) => `<li>${esc(k)}</li>`).join('')}</ul>` : '')),
  });
}

/** { 'doctor/12/index.html': html, 'doctors/hindupur/index.html': html, ... } */
function prerender(shell, doctors, centres = []) {
  const files = {};
  const put = (p, html) => { files[`${p.slice(1)}/index.html`] = html; };
  const cities = byCity(doctors);
  const cityOf = (d) => { const docs = cities.get(citySlug(d.city)); return docs ? cityName(docs) : clean(d.city); };

  Object.entries(STATIC_PAGES).forEach(([p, { title, description }]) =>
    put(p, renderPage(shell, { title: suffix(title), description, url: `${ORIGIN}${p}` })));
  cities.forEach((docs, slug) => {
    const city = cityName(docs);
    put(`/doctors/${slug}`, listPage(shell, { slug, city, docs, cityDocs: docs }));
    specialtiesIn(docs).forEach((specialty) => put(`/doctors/${slug}/${specialty.slug}`, listPage(shell, {
      slug, city, specialty, docs: docs.filter((d) => matchesSpecialty(specialty, d)),
    })));
  });
  byHospital(live(doctors)).forEach((docs, id) => put(`/hospital/${id}`, hospitalPage(shell, id, docs, cityOf(docs[0]))));
  live(doctors).forEach((d) => {
    const html = doctorPage(shell, d, cityOf(d));
    put(doctorPath(d), html);
    // Links already shared and indexed (/doctor/31) keep their preview; the canonical tag points at the name address.
    if (doctorPath(d) !== `/doctor/${d.id}`) put(`/doctor/${d.id}`, html);
  });
  centres.filter(({ centre }) => isId(centre.id) && !isTest(centre.name))
    .forEach(({ centre, tests }) => put(`/scan-center/${centre.id}`, centrePage(shell, centre, tests)));
  return files;
}

async function main() {
  const api = process.env.REACT_APP_API_URL;
  if (!api) return console.log('sitemap: REACT_APP_API_URL not set, shipping the static sitemap');
  const base = api.replace(/\/$/, '');
  const get = async (p) => {
    const res = await fetch(`${base}${p}`, { signal: AbortSignal.timeout(20000) });
    if (!res.ok) throw new Error(`${p} HTTP ${res.status}`);
    const data = await res.json();
    // ponytail: first page only, these endpoints return bare arrays today; follow `next` if they ever paginate
    return Array.isArray(data) ? data : (data.results || data);
  };
  const build = path.join(__dirname, '..', 'build');
  const file = path.join(build, 'sitemap.xml');
  let list;
  try {
    list = await get('/doctors/');
  } catch (e) {
    return console.warn(`sitemap: ${e.message}, shipping the static sitemap`);
  }
  // Scan centres are a bonus: if their lists fail, the doctor pages still ship.
  let centres = [];
  try {
    const scans = await get('/scans/');
    const ids = [...new Set(scans.map((s) => s.center).filter(isId))];
    centres = await Promise.all(ids.map(async (id) => ({
      centre: await get(`/hospitals/${id}/`), tests: scans.filter((s) => s.center === id),
    })));
  } catch (e) {
    console.warn(`sitemap: scan centres skipped, ${e.message}`);
  }
  const centrePaths = centres.filter(({ centre }) => !isTest(centre.name)).map(({ centre }) => `/scan-center/${centre.id}`);
  fs.writeFileSync(file, addUrls(fs.readFileSync(file, 'utf8'), list, new Date().toISOString().slice(0, 10), centrePaths));
  console.log(`sitemap: added URLs from ${list.length} doctors and ${centres.length} scan centres`);
  try {
    const files = prerender(fs.readFileSync(path.join(build, 'index.html'), 'utf8'), list, centres);
    Object.entries(files).forEach(([rel, html]) => {
      fs.mkdirSync(path.dirname(path.join(build, rel)), { recursive: true });
      fs.writeFileSync(path.join(build, rel), html);
    });
    console.log(`prerender: wrote ${Object.keys(files).length} pages`);
  } catch (e) {
    // The site still works without these files: every URL falls back to the app shell.
    console.warn(`prerender: ${e.message}, skipped`);
  }
}

if (require.main === module) main();

module.exports = { addUrls, citySlug, doctorPath, isTest, providerLabel, renderPage, prerender };
