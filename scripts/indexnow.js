/**
 * Tells Bing (and the other IndexNow engines) which pages exist, so a new
 * doctor shows up there in hours instead of whenever Bing next crawls.
 *
 * Run it by hand after a deploy has gone live, never from the build (a build
 * runs before its pages are served, and for every preview too):
 *
 *   node scripts/indexnow.js
 *
 * It reads the LIVE sitemap and sends every URL in it. The key is not a
 * secret: IndexNow proves ownership by fetching it from the site
 * (public/<key>.txt), so it has to be public.
 */
const KEY = '0b8d1a4038735e2f27cd3993d7e55908';
const HOST = 'www.tokenwalla.com';

async function main() {
  const xml = await (await fetch(`https://${HOST}/sitemap.xml`)).text();
  const urlList = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  if (!urlList.length) throw new Error('the live sitemap has no URLs');
  const res = await fetch('https://api.indexnow.org/indexnow', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
    body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }),
  });
  // 200 and 202 both mean accepted; 403 means the key file is not live yet.
  console.log(`indexnow: sent ${urlList.length} URLs, HTTP ${res.status}`);
  if (res.status >= 300) process.exitCode = 1;
}

if (require.main === module) main().catch((e) => { console.error(`indexnow: ${e.message}`); process.exitCode = 1; });

module.exports = { KEY };
