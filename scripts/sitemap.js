/**
 * Runs after `react-scripts build` (see the "build" script), with the public
 * doctor list it fetches once:
 *
 * 1. adds a URL for every doctor and every city that has one to
 *    build/sitemap.xml, so Google finds pages the checked-in list cannot know
 *    about. public/sitemap.xml stays the fallback: with no API configured, or
 *    the API down, the build ships it as is.
 * 2. writes build/doctor/<id>/index.html and build/doctors/<city>/index.html:
 *    the app shell with that page's own title, description, canonical, share
 *    tags, JSON-LD and text. Vercel serves a file before the SPA rewrite, so a
 *    crawler that runs no JavaScript (ChatGPT's OAI-SearchBot, often Bingbot,
 *    WhatsApp's link preview) reads the doctor instead of the home page. React
 *    replaces the text on load (createRoot, not hydrate), so nothing has to
 *    match the rendered page exactly. Titles and descriptions copy the strings
 *    the pages set (DoctorsDetails.js, CityDoctors.js).
 *
 * Only fields the public /api/doctors/ already returns go in; no fee, rating,
 * hours or qualification is added. Everything from the API is escaped: it is
 * text hospitals typed.
 *
 * Plain Node, outside the bundle, so it carries copies of citySlug(),
 * providerLabel() and the [TEST]-hospital rule; src/sitemapScript.test.js
 * fails if they drift.
 */
const fs = require('fs');
const path = require('path');

const ORIGIN = 'https://www.tokenwalla.com';

const citySlug = (city) =>
  String(city == null ? '' : city).trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const isTest = (name) => !!name && name.toUpperCase().includes('[TEST]');
const providerLabel = (name) => {
  const n = String(name ?? '').trim();
  return !n || /^dr\.?\s/i.test(n) ? n : `Dr. ${n}`;
};

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
// JSON inside <script>: a "</script>" in a hospital's text must not end the tag.
const ldJson = (obj) => JSON.stringify(obj).replace(/</g, '\\u003c');
const clean = (s) => String(s ?? '').trim().replace(/[\s,]+$/, '');

function addUrls(xml, doctors, today) {
  const live = doctors.filter((d) => !isTest(d.hospital_name));
  const paths = [
    ...new Set(live.map((d) => citySlug(d.city)).filter(Boolean)),
  ].map((s) => `/doctors/${s}`).concat(live.map((d) => `/doctor/${d.id}`));

  const fresh = paths.filter((p) => !xml.includes(`<loc>${ORIGIN}${p}</loc>`));
  const entries = fresh
    .map((p) => `  <url>\n    <loc>${ORIGIN}${p}</loc>\n    <lastmod>${today}</lastmod>\n  </url>\n`)
    .join('\n');
  return fresh.length ? xml.replace('</urlset>', `${entries}\n</urlset>`) : xml;
}

/** The app shell with one page's head tags and body text. Throws if the shell changed shape. */
function renderPage(shell, { title, description, url, jsonld, body }) {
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
    + `<script type="application/ld+json">${ldJson(jsonld)}</script></head>`);
  swap(/<div id="root"><\/div>/, `<div id="root">${body}</div>`);
  return html;
}

const postal = (d, city) => ({
  '@type': 'PostalAddress',
  ...(clean(d.hospital_address) && { streetAddress: clean(d.hospital_address) }),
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

// The most common spelling of a city ("Hindupur" over "hindupur").
const cityName = (docs) => {
  const n = new Map();
  docs.forEach((d) => { const c = clean(d.city); n.set(c, (n.get(c) || 0) + 1); });
  return [...n].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))[0][0];
};

function doctorPage(shell, d, city) {
  const name = providerLabel(d.name);
  const spec = clean(d.specialization);
  const url = `${ORIGIN}/doctor/${d.id}`;
  const cityUrl = `${ORIGIN}/doctors/${citySlug(d.city)}`;
  const trail = [['Home', `${ORIGIN}/`], [`Doctors in ${city}`, cityUrl], [name, url]];
  const hospital = { '@type': 'MedicalOrganization', name: clean(d.hospital_name), address: postal(d, city) };
  return renderPage(shell, {
    title: `${[name, d.specialization, d.city].filter(Boolean).join(' — ')} | TokenWalla`,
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
          ...(/^https:\/\//.test(d.image || '') && { image: d.image }),
          address: postal(d, city),
          practicesAt: hospital,
        },
        crumbs(trail),
      ],
    },
    body: wrap(`${crumbNav(trail)}<h1>${esc(name)}</h1>`
      + (spec ? `<p>${esc(spec)}</p>` : '')
      + `<p>${esc(hospital.name)}${clean(d.hospital_address) ? `, ${esc(clean(d.hospital_address))}` : ''}</p>`
      + `<p>Book an appointment token with ${esc(name)} on TokenWalla: pick a slot, pay online and track your live queue position, so you arrive when your turn is close.</p>`
      + `<p><a href="${esc(cityUrl)}">All doctors in ${esc(city)}</a></p>`),
  });
}

function cityPage(shell, slug, docs) {
  const city = cityName(docs);
  const url = `${ORIGIN}/doctors/${slug}`;
  const hospitals = new Map();
  docs.forEach((d) => {
    const h = hospitals.get(d.hospital) || { d, doctors: [] };
    h.doctors.push(d);
    hospitals.set(d.hospital, h);
  });
  const sorted = [...hospitals.values()].sort((a, b) => String(a.d.hospital_name).localeCompare(String(b.d.hospital_name)));
  const n = new Map();
  docs.forEach((d) => { const s = clean(d.specialization); if (s) n.set(s, (n.get(s) || 0) + 1); });
  const specs = [...n].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([s]) => s);
  const trail = [['Home', `${ORIGIN}/`], [`Doctors in ${city}`, url]];
  return renderPage(shell, {
    title: `Doctor Appointment Token in ${city} | TokenWalla`,
    description: `Book a doctor appointment token with ${docs.length} doctors at ${sorted.length} hospitals in ${city}${specs.length ? `: ${specs.join(', ')}` : ''}. Pick a slot online and track your live queue position.`,
    url,
    jsonld: {
      '@context': 'https://schema.org',
      '@graph': [
        {
          '@type': 'CollectionPage',
          name: `Doctors in ${city}`,
          url,
          mainEntity: {
            '@type': 'ItemList',
            itemListElement: docs.map((d, i) => ({
              '@type': 'ListItem', position: i + 1, url: `${ORIGIN}/doctor/${d.id}`, name: providerLabel(d.name),
            })),
          },
        },
        ...sorted.map(({ d }) => ({ '@type': 'MedicalOrganization', name: clean(d.hospital_name), address: postal(d, city) })),
        crumbs(trail),
      ],
    },
    body: wrap(`${crumbNav(trail)}<h1>Doctors in ${esc(city)}</h1>`
      + `<p>Book a token with a doctor in ${esc(city)}. Pick a slot, pay online and track your live queue position.</p>`
      + `<p>${docs.length} doctors at ${sorted.length} hospitals.</p>`
      + sorted.map(({ d, doctors }) => `<section><h2>${esc(clean(d.hospital_name))}</h2>`
        + (clean(d.hospital_address) ? `<p>${esc(clean(d.hospital_address))}</p>` : '')
        + `<ul>${doctors.map((x) => `<li><a href="/doctor/${x.id}">${esc(providerLabel(x.name))}</a>`
          + (clean(x.specialization) ? `, ${esc(clean(x.specialization))}` : '') + '</li>').join('')}</ul></section>`).join('')),
  });
}

/** { 'doctor/12/index.html': html, 'doctors/hindupur/index.html': html, ... } */
function prerender(shell, doctors) {
  const live = doctors.filter((d) => !isTest(d.hospital_name) && /^\d+$/.test(String(d.id)));
  const byCity = new Map();
  live.forEach((d) => {
    const s = citySlug(d.city);
    if (s) byCity.set(s, [...(byCity.get(s) || []), d]);
  });
  const files = {};
  byCity.forEach((docs, slug) => { files[`doctors/${slug}/index.html`] = cityPage(shell, slug, docs); });
  live.forEach((d) => {
    const docs = byCity.get(citySlug(d.city));
    files[`doctor/${d.id}/index.html`] = doctorPage(shell, d, docs ? cityName(docs) : clean(d.city));
  });
  return files;
}

async function main() {
  const api = process.env.REACT_APP_API_URL;
  if (!api) return console.log('sitemap: REACT_APP_API_URL not set, shipping the static sitemap');
  const build = path.join(__dirname, '..', 'build');
  const file = path.join(build, 'sitemap.xml');
  let list;
  try {
    const res = await fetch(`${api.replace(/\/$/, '')}/doctors/`, { signal: AbortSignal.timeout(20000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    // ponytail: first page only, the endpoint returns a bare array today; follow `next` if it ever paginates
    list = Array.isArray(data) ? data : (data.results || []);
    fs.writeFileSync(file, addUrls(fs.readFileSync(file, 'utf8'), list, new Date().toISOString().slice(0, 10)));
    console.log(`sitemap: added doctor and city URLs from ${list.length} doctors`);
  } catch (e) {
    return console.warn(`sitemap: ${e.message}, shipping the static sitemap`);
  }
  try {
    const files = prerender(fs.readFileSync(path.join(build, 'index.html'), 'utf8'), list);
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

module.exports = { addUrls, citySlug, isTest, providerLabel, renderPage, prerender };
