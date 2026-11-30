/**
 * ROADMAP 89 slice 4: one sweep over the public pages. Borders are the grey
 * hairline, not the old blue #B5D4F4; no graph-paper backgrounds; About and
 * Contact draw icons, not emoji; Terms and Refund wear the Privacy design.
 */
import fs from 'fs';
import path from 'path';
import { render, screen } from '@testing-library/react';
import About from './componets/About';
import Contact from './componets/Contact';
import Terms from './componets/Terms';
import Refund from './componets/Refund';

// The public side: patient pages, the shop and partner pages, and the shared stylesheet.
const PUBLIC = ['componets', 'shop', 'influencer'];
const publicSources = () => {
  const out = [['index.css', fs.readFileSync(path.join(__dirname, 'index.css'), 'utf8')]];
  PUBLIC.forEach((dir) => fs.readdirSync(path.join(__dirname, dir))
    .filter((f) => /\.(js|jsx|css)$/.test(f) && !f.includes('.test.'))
    .forEach((f) => out.push([`${dir}/${f}`, fs.readFileSync(path.join(__dirname, dir, f), 'utf8')])));
  return out;
};
const EMOJI = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{25B6}\u{FE0F}]/u;

test('no public border uses the old blue #B5D4F4 (literal or var(--blue-100))', () => {
  const blue = /\bborder(?:-(?:top|bottom|left|right|color))?\s*:[^;{}\n]*(?:#B5D4F4|var\(--blue-100\))|\bborder(?:Top|Bottom|Left|Right|Color)?\s*:\s*['"][^'"\n]*(?:#B5D4F4|var\(--blue-100\))/i;
  const hits = publicSources().filter(([, t]) => t.split('\n').some((l) => blue.test(l))).map(([f]) => f);
  expect(hits).toEqual([]);
});

test('no public page draws a graph-paper background', () => {
  const grid = /linear-gradient\([^)]*\b1px, transparent 1px\)/;
  const hits = publicSources().filter(([, t]) => grid.test(t)).map(([f]) => f);
  expect(hits).toEqual([]);
});

test('About and Contact draw icons, not emoji', () => {
  for (const Page of [About, Contact]) {
    const { container, unmount } = render(<Page />);
    expect(container.textContent).not.toMatch(EMOJI);
    expect(container.querySelectorAll('i.bi').length).toBeGreaterThan(3);
    unmount();
  }
});

test.each([['Terms', Terms, 'Terms & Conditions', 'Eligibility'], ['Refund', Refund, 'Refund Policy', 'Cancelling a booking']])(
  "%s wears the Privacy page's design",
  (_name, Page, title, first) => {
    const { container } = render(<Page />);
    expect(screen.getByRole('heading', { level: 1, name: title })).toHaveClass('pp-hero-title');
    expect(screen.getByRole('heading', { level: 2, name: first })).toHaveClass('pp-section-title');
    expect(screen.getAllByText(/^Section \d+$/)[0]).toHaveTextContent('Section 1');
    expect(screen.getByText(/Last updated: November 2026/)).toBeInTheDocument();
    expect(container.querySelector('.pp-contact a[href="mailto:support@tokenwalla.com"]')).not.toBeNull();
  },
);
