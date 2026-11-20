/**
 * A doctor's page address: /doctor/dr-bharath-kanth-n-mds-31. The name is for
 * people and search engines; the number on the end is what the page looks the
 * doctor up by, so two doctors with one name never clash and a changed name
 * never breaks a link. Old /doctor/31 links, printed QR posters and the mobile
 * app's shares keep working. scripts/sitemap.js carries a copy (plain Node,
 * outside the bundle); src/sitemapScript.test.js fails if the two disagree.
 */
import { providerLabel } from './providerLabel';

export function doctorPath({ id, name }) {
  const slug = providerLabel(name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60).replace(/-$/, '');
  return `/doctor/${slug ? `${slug}-` : ''}${id}`;
}

/** The doctor id out of the :id part of the URL ("dr-x-31" or "31"), '' if none. */
export function doctorIdFromParam(param) {
  const m = /(\d+)$/.exec(String(param ?? ''));
  return m ? m[1] : '';
}

export default doctorPath;
