/**
 * What Google and link previews fetch lives in public/, outside every React
 * test, so it rotted unseen: og:image pointed at a file that was never there
 * (the SPA rewrite answered 200 with index.html, so nothing looked broken), the
 * favicon was a 1408x768 banner, and the structured data carried a placeholder
 * phone and a rating nobody gave.
 */
const fs = require('fs');
const path = require('path');

const PUBLIC = path.join(__dirname, '..', 'public');
const ORIGIN = 'https://www.tokenwalla.com/';
const read = (f) => fs.readFileSync(path.join(PUBLIC, f), 'utf8');
const html = read('index.html');

// PNG header: width and height are the two big-endian ints at byte 16 and 20.
const pngSize = (f) => {
  const b = fs.readFileSync(path.join(PUBLIC, f));
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
};

describe('public/ search and share assets', () => {
  it('has a file behind every own-origin share image the meta tags name', () => {
    const urls = [...html.matchAll(/(?:og|twitter):image"\s+content="([^"]+)"/g)].map((m) => m[1]);
    expect(urls.length).toBeGreaterThan(0);
    urls.forEach((u) => {
      expect(u.startsWith(ORIGIN)).toBe(true);
      expect(fs.existsSync(path.join(PUBLIC, u.slice(ORIGIN.length)))).toBe(true);
    });
  });

  it('sizes the share image 1200x630 and the favicon square', () => {
    expect(pngSize('og-image.png')).toEqual([1200, 630]);
    const [w, h] = pngSize('favicon.png');
    expect(w).toBe(h);
  });

  it('ships structured data that parses and claims nothing invented', () => {
    const blocks = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map((m) => m[1]);
    expect(blocks.length).toBeGreaterThan(0);
    blocks.forEach((b) => JSON.parse(b));
    // No real rating system exists; Google can penalise a made-up one.
    expect(html).not.toMatch(/aggregateRating/);
    expect(html).not.toMatch(/9000000001/);
  });

  it('points robots.txt and the sitemap at the canonical host', () => {
    expect(read('robots.txt')).toContain(`Sitemap: ${ORIGIN}sitemap.xml`);
    const locs = [...read('sitemap.xml').matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
    expect(locs.length).toBeGreaterThan(0);
    locs.forEach((l) => expect(l.startsWith(ORIGIN)).toBe(true));
  });
});

test('the IndexNow key file is served from public/ and holds the key the script sends', () => {
  const { KEY } = require('../scripts/indexnow');
  expect(KEY).toMatch(/^[a-f0-9]{32}$/);
  expect(read(`${KEY}.txt`)).toBe(KEY);
});

test('robots.txt keeps signed-in pages out and lets search bots in', () => {
  const robots = read('robots.txt');
  ['/Adashboard', '/Hdashboard', '/payment', '/booking-token', '/my-bookings', '/my-documents', '/Hprofile']
    .forEach((p) => expect(robots).toContain(`Disallow: ${p}`));
  expect(robots).toMatch(/User-agent: \*\nAllow: \//);
  expect(robots).not.toMatch(/Disallow: \/\s*$/m); // never the whole site
  expect(read('llms.txt')).toContain('https://www.tokenwalla.com/doctors/hindupur');
});

test("Bing's site-ownership file is served from public/ and holds the code Bing issued", () => {
  expect(read('BingSiteAuth.xml')).toMatch(/^<\?xml version="1\.0"\?>\s*<users>\s*<user>E5478CA5CB60CE39EBCB11F1FD072503<\/user>\s*<\/users>\s*$/);
});

test("the home page carries Bing's ownership meta tag, with the same code as BingSiteAuth.xml", () => {
  const code = read('BingSiteAuth.xml').match(/<user>([A-F0-9]+)<\/user>/)[1];
  expect(html).toContain(`<meta name="msvalidate.01" content="${code}" />`);
});

test('the hospital TV screen is not advertised: no sitemap entry, no robots.txt line (ROADMAP 104)', () => {
  expect(read('sitemap.xml')).not.toContain('/tv');
  expect(read('robots.txt')).not.toMatch(/\/tv\b/);
  expect(read('../scripts/sitemap.js')).not.toMatch(/['"`]\/tv\b/);
});
