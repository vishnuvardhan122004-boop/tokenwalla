/**
 * index.css loads BEFORE Bootstrap (index.js imports it ahead of App), so a
 * plain `.badge-green { color }` lost to Bootstrap's `.badge { color: #fff }`
 * and My Bookings showed white status text on pale green and red (found live
 * 2026-11-14). jsdom does not apply stylesheets, so guard the selector itself.
 */
const fs = require('fs');
const path = require('path');

const css = fs.readFileSync(path.join(__dirname, 'index.css'), 'utf8');

it.each(['blue', 'green', 'amber', 'red'])('.badge-%s keeps its text colour over Bootstrap', (c) => {
  expect(css).toMatch(new RegExp(`\\.badge\\.badge-${c}\\s*,\\s*\\.badge-${c}\\s*\\{[^}]*color:`));
});
