/**
 * The policy pages say what the product really does: the refund tiers match
 * backend/payments/refunds.py, About makes no invented numbers, and the YouTube
 * channel is linked.
 */
import { render, screen } from '@testing-library/react';
import About from './About';
import Refund from './Refund';
import Terms from './Terms';
import Contact from './Contact';
import Privacy from './Privacy';

const YT = 'https://www.youtube.com/@tokenwalla-2026';
const show = (ui) => render(ui);

test('About shows how it works with no made-up numbers, and links YouTube', () => {
  const { container } = show(<About />);
  expect(container.textContent).not.toMatch(/2,400|94%|4\.8/);
  expect(screen.getByText('Track your turn live')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: /Watch on YouTube/ })).toHaveAttribute('href', YT);
});

test('Refund policy states the real tiers and what is never refunded', () => {
  const { container } = show(<Refund />);
  expect(container.textContent).toContain('24 hours or more, 70%');
  expect(container.textContent).toContain('12 to 24 hours, 60%');
  expect(container.textContent).toContain('2 to 12 hours, 50%');
  expect(container.textContent).toMatch(/payment-gateway fee and GST are never refunded/);
});

test('Terms point at the same refund tiers and link YouTube', () => {
  const { container } = show(<Terms />);
  expect(container.textContent).toContain('70% at 24 hours or more');
  expect(screen.getByRole('link', { name: /Know more on YouTube/ })).toHaveAttribute('href', YT);
});

test('Contact links the YouTube channel', () => {
  show(<Contact />);
  expect(screen.getByRole('link', { name: /TokenWalla on YouTube/ })).toHaveAttribute('href', YT);
});

test('Privacy states the real token lifetime and hosting, not Render', () => {
  const { container } = show(<Privacy />);
  expect(container.textContent).toContain('Access tokens expire after 1 day');
  expect(container.textContent).not.toMatch(/Render/);
  expect(container.textContent).toMatch(/WhatsApp/);
});

test('Terms and Refund each open with one main heading (search and screen readers)', () => {
  const { unmount } = show(<Terms />);
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Terms & Conditions');
  unmount();
  show(<Refund />);
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Refund Policy');
});
