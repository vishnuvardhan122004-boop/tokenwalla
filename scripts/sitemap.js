/**
 * Runs after `react-scripts build` (see the "build" script): adds a URL for
 * every doctor and every city that has one to build/sitemap.xml, so Google finds
 * pages the checked-in list cannot know about. public/sitemap.xml stays the
 * fallback: with no API configured, or the API down, the build ships it as is.
 *
 * Plain Node, outside the bundle, so it carries copies of citySlug() and the
 * [TEST]-hospital rule; src/sitemapScript.test.js fails if they drift.
 */
const fs = require('fs');
const path = require('path');

const ORIGIN = 'https://www.tokenwalla.com';

const citySlug = (city) =>
  String(city == null ? '' : city).trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const isTest = (name) => !!name && name.toUpperCase().includes('[TEST]');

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

async function main() {
  const api = process.env.REACT_APP_API_URL;
  if (!api) return console.log('sitemap: REACT_APP_API_URL not set, shipping the static sitemap');
  const file = path.join(__dirname, '..', 'build', 'sitemap.xml');
  try {
    const res = await fetch(`${api.replace(/\/$/, '')}/doctors/`, { signal: AbortSignal.timeout(20000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    // ponytail: first page only, the endpoint returns a bare array today; follow `next` if it ever paginates
    const list = Array.isArray(data) ? data : (data.results || []);
    fs.writeFileSync(file, addUrls(fs.readFileSync(file, 'utf8'), list, new Date().toISOString().slice(0, 10)));
    console.log(`sitemap: added doctor and city URLs from ${list.length} doctors`);
  } catch (e) {
    console.warn(`sitemap: ${e.message}, shipping the static sitemap`);
  }
}

if (require.main === module) main();

module.exports = { addUrls, citySlug, isTest };
