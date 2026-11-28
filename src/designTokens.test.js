/**
 * The site-wide look (ROADMAP 89, slice 1): colour variables that exist, a
 * bold body font that is really loaded, and menu icons that draw.
 */
import fs from 'fs';
import path from 'path';
import { fireEvent, render } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import './i18n';
import Navbar from './componets/Navbar';

const read = (p) => fs.readFileSync(path.join(__dirname, p), 'utf8');

const sources = () => {
  const out = [];
  const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).forEach((e) => {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p);
    else if (/\.(js|jsx|css)$/.test(e.name) && !e.name.includes('.test.')) out.push([e.name, fs.readFileSync(p, 'utf8')]);
  });
  walk(__dirname);
  return out;
};

test('every colour variable used without a fallback is defined somewhere', () => {
  // An undefined var() is invalid: a border falls back to the text colour
  // (near-black hover borders) or disappears. --blue-300 / --blue-500 did this.
  const files = sources();
  // A definition starts a declaration, so a BEM class like .btn--danger:hover is not one.
  const defined = new Set(files.flatMap(([, t]) => [...t.matchAll(/(?:^|[\s{;'"`])(--[\w-]+)\s*:/gm)].map((m) => m[1])));
  const missing = files.flatMap(([name, t]) => [...t.matchAll(/var\(\s*(--[\w-]+)\s*\)/g)]
    .map((m) => m[1])
    .filter((v) => !v.startsWith('--bs-') && !defined.has(v))
    .map((v) => `${v} in ${name}`));
  expect([...new Set(missing)]).toEqual([]);
});

test('DM Sans is loaded at 600 and 700, so bold labels are not browser-faked', () => {
  const dmSans = (s) => (s.match(/DM\+Sans:[^&"']*/) || [''])[0];
  for (const file of ['index.css', '../public/index.html']) {
    expect(dmSans(read(file))).toMatch(/,600;.*,700/);
  }
});

test("every phone menu row has an icon that draws (About's was an empty box)", () => {
  const { container } = render(<MemoryRouter><Navbar /></MemoryRouter>);
  fireEvent.click(container.querySelector('.hamburger')); // CSS hides it at desktop width
  const icons = [...container.querySelectorAll('.mobile-link-icon i')];
  expect(icons.length).toBeGreaterThan(0);
  icons.forEach((i) => expect(i.className).toMatch(/\bbi-[a-z0-9-]+/));
});
