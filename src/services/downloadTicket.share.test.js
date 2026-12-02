/**
 * Send the ticket on WhatsApp: a phone shares the picture itself; a computer,
 * which can't share pictures, saves it and opens WhatsApp with the words.
 */
import { saveOrShare, shareText } from './downloadTicket';

const blob = new Blob(['png'], { type: 'image/png' });
let click;

beforeEach(() => {
  URL.createObjectURL = jest.fn(() => 'blob:x');
  URL.revokeObjectURL = jest.fn();
  window.open = jest.fn();
  click = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
});
afterEach(() => { delete navigator.canShare; delete navigator.share; click.mockRestore(); });

test('a phone sends the picture through the share sheet, nothing saved', async () => {
  navigator.canShare = jest.fn(() => true);
  navigator.share = jest.fn(() => Promise.resolve());
  await saveOrShare(blob, 'Tokenwalla-TW-1.png', 'hi');
  const sent = navigator.share.mock.calls[0][0];
  expect(sent.text).toBe('hi');
  expect(sent.files[0].name).toBe('Tokenwalla-TW-1.png');
  expect(click).not.toHaveBeenCalled();
  expect(window.open).not.toHaveBeenCalled();
});

test('closing the share sheet is not an error', async () => {
  navigator.canShare = jest.fn(() => true);
  navigator.share = jest.fn(() => Promise.reject(Object.assign(new Error('x'), { name: 'AbortError' })));
  await expect(saveOrShare(blob, 'a.png', 'hi')).resolves.toBeUndefined();
});

test('a computer saves the picture and opens WhatsApp with the words', async () => {
  await saveOrShare(blob, 'a.png', 'Show the QR');
  expect(click).toHaveBeenCalled();
  expect(window.open).toHaveBeenCalledWith('https://wa.me/?text=Show%20the%20QR', '_blank', 'noopener');
});

test('a plain download opens no WhatsApp', async () => {
  await saveOrShare(blob, 'a.png', null);
  expect(click).toHaveBeenCalled();
  expect(window.open).not.toHaveBeenCalled();
});

test('the words say the token, where, when, and to show the QR', () => {
  expect(shareText({ token: 'TW-1', doctorName: 'Dr. Rao', hospital: 'City Care', date: '2026-12-02', slot: '09:00 AM' }))
    .toBe('My TokenWalla token TW-1: Dr. Rao, City Care, 2026-12-02 at 09:00 AM. Show the QR code at the reception desk.');
});

// ROADMAP 101 #5: booked for family, we only message the payer, so the payer
// sends it on to that person.
test('booked for family, a computer opens WhatsApp on their number', async () => {
  await saveOrShare(blob, 'a.png', 'hi', '9876543210');
  expect(window.open).toHaveBeenCalledWith('https://wa.me/919876543210?text=hi', '_blank', 'noopener');
});

test('booked for family, the words speak to that person', () => {
  expect(shareText({ token: 'TW-1', doctorName: 'Dr. Rao', forName: 'Amma' }))
    .toMatch(/^Amma, your TokenWalla token TW-1: Dr\. Rao/);
});
