/**
 * Seen on a real phone (Oppo, Chrome, 2026-11-30):
 * - Home's "Available Near You" row: a three-line specialization stretched every
 *   card in the row and left an empty gap above Book Now in the others. Every card
 *   now gets the same two lines, the rest ends in "…", and the full text is the tooltip.
 * - Footer: the Google Play badge sat beside the "Live in" pill at a different
 *   height. It is its own line now.
 */
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import Hero from './Hero';
import Footer from './Footer';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const LONG = 'G.M(General Medicine), Cardiologist and Diabetologist';

const cssOf = (container) => [...container.querySelectorAll('style')].map((s) => s.textContent).join('\n');

test('a long specialization is capped at two lines, with the full text as its tooltip', async () => {
  API.get.mockImplementation((url) => Promise.resolve({
    data: url.startsWith('/payment/pass') ? { enabled: false } : [{
      id: 7, name: 'M. Naik', specialization: LONG, city: 'Hindupur', hospital: 10,
      hospital_name: 'Jathin Hospital', experience: 20, available: true, image: '',
    }],
  }));
  const { container } = render(<MemoryRouter><Hero /></MemoryRouter>);
  const spec = await screen.findByText(LONG, { selector: '.hm-doc-spec' });
  expect(spec).toHaveAttribute('title', LONG);
  const css = cssOf(container).replace(/\s+/g, ' ');
  expect(css).toMatch(/\.hm-doc-spec \{[^}]*-webkit-line-clamp: 2;[^}]*\}/);
  expect(css).toMatch(/\.hm-doc-spec \{[^}]*min-height: calc\(2 \* 1\.35em\)[^}]*\}/);
});

test('the Google Play badge is on its own line, not beside the "Live in" pill', () => {
  render(<MemoryRouter><Footer /></MemoryRouter>);
  const play = screen.getByAltText('Get it on Google Play').closest('a');
  expect(play).toHaveStyle({ display: 'block' });
});
