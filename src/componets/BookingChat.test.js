/**
 * The thread both sides read.
 *
 * The one thing this component must never get wrong is WHOSE message is whose.
 * It aligns on the `side` the SERVER reports, not on the cached user object —
 * a cached role can be stale (a shared browser, a logout that didn't clear),
 * and a transcript that attributes the hospital's words to the patient is worse
 * than no transcript.
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import BookingChat from './BookingChat';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn() },
}));

const msg = (over) => ({
  id: 1, booking: 9, sender_role: 'PATIENT', sender_name: 'Rahul',
  body: 'Do I need to fast?', read_at: null,
  created: '2026-10-04T09:00:00Z', ...over,
});

const thread = (over) => ({
  booking: { id: 9, token: 'TW-9', status: 'CONFIRMED', date: '2026-10-05',
             slot: '09:00 AM', patient_name: 'Rahul',
             hospital_name: 'City Hospital', provider_name: 'Rao' },
  side: 'PATIENT',
  messages: [msg()],
  can_post: true,
  closed_reason: '',
  ...over,
});

beforeEach(() => jest.clearAllMocks());

const bubbleClass = (text) =>
  screen.getByText(text, { selector: '.bc-msg' }).className;

test('my own messages and the other side\'s get different bubbles', async () => {
  API.get.mockResolvedValue({ data: thread({
    messages: [msg(), msg({ id: 2, sender_role: 'HOSPITAL', sender_name: 'City Hospital', body: 'No fasting needed.' })],
  }) });

  render(<BookingChat bookingId={9} side="patient" />);

  await screen.findByText('Do I need to fast?');
  expect(bubbleClass('Do I need to fast?')).toContain('mine');
  expect(bubbleClass('No fasting needed.')).toContain('theirs');
  // The hospital signs as the hospital; my own bubble says "You".
  expect(screen.getByText(/City Hospital/)).toBeTruthy();
});

test('the same payload read by the hospital flips the alignment', async () => {
  // Same two messages, read by the hospital. Prop and payload agree here, as
  // they do in production — the disagreement case is the test below.
  API.get.mockResolvedValue({ data: thread({
    side: 'HOSPITAL',
    messages: [msg(), msg({ id: 2, sender_role: 'HOSPITAL', body: 'No fasting needed.' })],
  }) });

  render(<BookingChat bookingId={9} side="hospital" />);

  await screen.findByText('No fasting needed.');
  expect(bubbleClass('No fasting needed.')).toContain('mine');
  expect(bubbleClass('Do I need to fast?')).toContain('theirs');
});

test('when the cached role disagrees with the server, the SERVER wins', async () => {
  // The case the two tests above cannot prove, because there the prop and the
  // payload agree: a stale cached user (shared browser, a logout that left the
  // key behind) renders this as side="patient" while the session is actually
  // the hospital's. Align on the prop and the transcript credits the hospital's
  // words to the patient — attribution is the one thing a chat log must not
  // get wrong.
  API.get.mockResolvedValue({ data: thread({
    side: 'HOSPITAL',
    messages: [msg(), msg({ id: 2, sender_role: 'HOSPITAL', body: 'No fasting needed.' })],
  }) });

  render(<BookingChat bookingId={9} side="patient" />);

  await screen.findByText('No fasting needed.');
  expect(bubbleClass('No fasting needed.')).toContain('mine');
  expect(bubbleClass('Do I need to fast?')).toContain('theirs');
});

test('sending posts the body and appends the row the server returned', async () => {
  API.get.mockResolvedValue({ data: thread({ messages: [] }) });
  API.post.mockResolvedValue({ data: msg({ id: 5, body: 'Is Dr. Rao on time?' }) });

  render(<BookingChat bookingId={9} side="patient" />);

  const box = await screen.findByLabelText(/ask the hospital/i);
  await userEvent.type(box, 'Is Dr. Rao on time?');
  await userEvent.click(screen.getByRole('button', { name: /send/i }));

  await waitFor(() => expect(API.post).toHaveBeenCalledWith(
    '/bookings/9/messages/', { body: 'Is Dr. Rao on time?' }));
  // The appended row is the SERVER's, so it cannot duplicate on the next poll.
  expect(await screen.findByText('Is Dr. Rao on time?')).toBeTruthy();
  expect(box.value).toBe('');
});

test('send is refused while the box is empty or whitespace', async () => {
  API.get.mockResolvedValue({ data: thread({ messages: [] }) });
  render(<BookingChat bookingId={9} side="patient" />);

  const button = await screen.findByRole('button', { name: /send/i });
  expect(button).toBeDisabled();

  await userEvent.type(screen.getByLabelText(/ask the hospital/i), '   ');
  expect(button).toBeDisabled();
  expect(API.post).not.toHaveBeenCalled();
});

test('a closed thread is readable but has no input at all', async () => {
  API.get.mockResolvedValue({ data: thread({
    can_post: false,
    closed_reason: 'This conversation closed 14 days after the appointment.',
  }) });

  render(<BookingChat bookingId={9} side="patient" />);

  expect(await screen.findByText(/closed 14 days after/i)).toBeTruthy();
  expect(screen.getByText('Do I need to fast?')).toBeTruthy();   // still readable
  expect(screen.queryByRole('button', { name: /send/i })).toBeNull();
});

test('a 429 says to wait rather than looking like a failure to send', async () => {
  API.get.mockResolvedValue({ data: thread({ messages: [] }) });
  API.post.mockRejectedValue({ response: { status: 429 } });

  render(<BookingChat bookingId={9} side="patient" />);

  await userEvent.type(await screen.findByLabelText(/ask the hospital/i), 'hi');
  await userEvent.click(screen.getByRole('button', { name: /send/i }));

  expect(await screen.findByText(/too many messages/i)).toBeTruthy();
});

test('a 403 (the thread closed under us) hides the box instead of looping', async () => {
  // The window can lapse between the GET and the POST. Keeping the input live
  // would let a patient retype the same message into the same 403 forever.
  API.get.mockResolvedValue({ data: thread({ messages: [] }) });
  API.post.mockRejectedValue({ response: { status: 403, data: { message: 'This conversation closed.' } } });

  render(<BookingChat bookingId={9} side="patient" />);

  await userEvent.type(await screen.findByLabelText(/ask the hospital/i), 'hi');
  await userEvent.click(screen.getByRole('button', { name: /send/i }));

  await waitFor(() => expect(screen.queryByRole('button', { name: /send/i })).toBeNull());
  expect(screen.getByText('This conversation closed.')).toBeTruthy();
});

test('reading the thread tells the parent its unread badge is now stale', async () => {
  // The GET marks the other side read SERVER-side, so a badge that is not
  // refreshed here keeps showing a count for messages already read.
  API.get.mockResolvedValue({ data: thread() });
  const onRead = jest.fn();

  render(<BookingChat bookingId={9} side="patient" onRead={onRead} />);

  await waitFor(() => expect(onRead).toHaveBeenCalled());
});

test('a thread that cannot be loaded says so instead of rendering an empty chat', async () => {
  API.get.mockRejectedValue({ response: { status: 404 } });
  render(<BookingChat bookingId={9} side="patient" />);
  expect(await screen.findByText(/not available/i)).toBeTruthy();
});
