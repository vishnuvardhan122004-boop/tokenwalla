/** Share my queue's buttons (ROADMAP 84): only with a live_key; today's and a later message. */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '../i18n';
import ShareQueue, { liveLink } from './ShareQueue';

const pad = (n) => String(n).padStart(2, '0');
const d = new Date();
const TODAY = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const B = { live_key: 'K1', doctor_name: 'Anita Rao', provider_kind: 'DOCTOR', hospital_name: 'City Care',
            date: TODAY, slot: '10:00 AM' };

beforeEach(() => { window.open = jest.fn(); });

test('no key, no buttons', () => {
  const { container } = render(<ShareQueue booking={{ ...B, live_key: null }} />);
  expect(container).toBeEmptyDOMElement();
});

test('today: "follow my place in the queue" with the link, on WhatsApp', async () => {
  render(<ShareQueue booking={B} />);
  await userEvent.click(screen.getByRole('button', { name: /Share my queue/ }));
  const url = decodeURIComponent(window.open.mock.calls[0][0]);
  expect(url).toContain("I'm at City Care with Dr. Anita Rao. Follow my place in the queue: https://www.tokenwalla.com/q/K1");
});

test('a later date says when', async () => {
  render(<ShareQueue booking={{ ...B, date: '2099-01-05' }} />);
  await userEvent.click(screen.getByRole('button', { name: /Share my queue/ }));
  expect(decodeURIComponent(window.open.mock.calls[0][0])).toContain('I have a token with Dr. Anita Rao on 2099-01-05, 10:00 AM');
});

test('a token booked for family names that person, today and later', async () => {
  render(<ShareQueue booking={{ ...B, booked_for_name: 'Amma' }} />);
  await userEvent.click(screen.getByRole('button', { name: /Share my queue/ }));
  expect(decodeURIComponent(window.open.mock.calls[0][0])).toContain(
    'Token for Amma at City Care with Dr. Anita Rao. Follow the queue live: https://www.tokenwalla.com/q/K1');
  window.open.mockClear();
  render(<ShareQueue booking={{ ...B, booked_for_name: 'Amma', date: '2099-01-05' }} />);
  await userEvent.click(screen.getAllByRole('button', { name: /Share my queue/ })[1]);
  expect(decodeURIComponent(window.open.mock.calls[0][0])).toContain('Amma has a token with Dr. Anita Rao on 2099-01-05, 10:00 AM');
});

test('the link carries a non-English language', () => {
  expect(liveLink('K1', 'te')).toBe('https://www.tokenwalla.com/q/K1?lang=te');
  expect(liveLink('K1', 'en')).toBe('https://www.tokenwalla.com/q/K1');
});

test('Copy link copies the link', async () => {
  const writeText = jest.fn().mockResolvedValue();
  Object.assign(navigator, { clipboard: { writeText } });
  render(<ShareQueue booking={B} />);
  await userEvent.click(screen.getByRole('button', { name: 'Copy link' }));
  expect(writeText).toHaveBeenCalledWith('https://www.tokenwalla.com/q/K1');
  expect(await screen.findByRole('button', { name: 'Link copied' })).toBeInTheDocument();
});
