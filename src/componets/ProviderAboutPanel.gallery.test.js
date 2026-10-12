/**
 * Tapping a facility photo opens the full-screen viewer on THAT photo.
 *
 * The off-by-one is the thing worth pinning: the viewer opens by setting
 * scrollLeft on a scroll-snap strip, so "open on photo 3" is arithmetic, not a
 * prop, and nothing else in the UI would show it was wrong.
 *
 * jsdom has no dialog methods and no layout, so showModal and clientWidth are
 * stubbed. Its <dialog> is also a shell that never reports itself as open, which
 * hides the viewer's own controls from getByRole — those are queried by label
 * instead. The thumbnails, which are ordinary buttons, still assert their role.
 */
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ProviderAboutPanel from './ProviderAboutPanel';

const SLIDE_WIDTH = 400;

const info = {
  description: 'A hospital.',
  gallery: [
    { id: 1, url: 'http://img/one.jpg' },
    { id: 2, url: 'http://img/two.jpg' },
    { id: 3, url: 'http://img/three.jpg' },
  ],
};

beforeAll(() => {
  // jsdom has the element but none of its methods. The stub must set `open`
  // the way a browser does — a closed <dialog> is hidden from the accessibility
  // tree, so without it every getByRole below looks for a button nobody can see.
  HTMLDialogElement.prototype.showModal = jest.fn();
  HTMLDialogElement.prototype.close     = jest.fn();
  // Width of a slide — jsdom lays nothing out, so clientWidth is 0 without this.
  Object.defineProperty(HTMLElement.prototype, 'clientWidth',
    { configurable: true, value: SLIDE_WIDTH });
  HTMLElement.prototype.scrollBy = jest.fn();
});

test('a photo is a button, not just an image', () => {
  render(<ProviderAboutPanel info={info} />);
  expect(screen.getByRole('button', { name: 'Open photo 1 of 3' })).toBeInTheDocument();
});

test('tapping the third photo opens the viewer scrolled to it', async () => {
  render(<ProviderAboutPanel info={info} />);
  await userEvent.click(screen.getByRole('button', { name: 'Open photo 3 of 3' }));

  expect(HTMLDialogElement.prototype.showModal).toHaveBeenCalled();
  const strip = document.querySelector('.plb-strip');
  expect(strip.scrollLeft).toBe(2 * SLIDE_WIDTH);   // index 2, not 3
  expect(strip.querySelectorAll('img')).toHaveLength(3);
});

test('the close button dismisses the viewer', async () => {
  render(<ProviderAboutPanel info={info} />);
  await userEvent.click(screen.getByRole('button', { name: 'Open photo 1 of 3' }));
  expect(document.querySelector('.plb-strip')).toBeInTheDocument();

  await userEvent.click(screen.getByLabelText('Close'));
  expect(document.querySelector('.plb-strip')).not.toBeInTheDocument();
});

test('tapping the dark area closes it, tapping the photo does not', async () => {
  // Regression: this handler used to sit on the <dialog>, where it never fired —
  // the scroll strip covers the dialog edge to edge, so a tap beside the photo
  // lands on the slide and the dialog element is never the target.
  render(<ProviderAboutPanel info={info} />);
  await userEvent.click(screen.getByRole('button', { name: 'Open photo 1 of 3' }));

  await userEvent.click(document.querySelector('.plb-slide img'));
  expect(document.querySelector('.plb-strip')).toBeInTheDocument();

  await userEvent.click(document.querySelector('.plb-slide'));
  expect(document.querySelector('.plb-strip')).not.toBeInTheDocument();
});

test('the arrows slide by exactly one photo', async () => {
  render(<ProviderAboutPanel info={info} />);
  await userEvent.click(screen.getByRole('button', { name: 'Open photo 1 of 3' }));

  await userEvent.click(screen.getByLabelText('Next photo'));
  expect(HTMLElement.prototype.scrollBy).toHaveBeenLastCalledWith(
    { left: SLIDE_WIDTH, behavior: 'smooth' });

  await userEvent.click(screen.getByLabelText('Previous photo'));
  expect(HTMLElement.prototype.scrollBy).toHaveBeenLastCalledWith(
    { left: -SLIDE_WIDTH, behavior: 'smooth' });
});

test('a single photo gets no arrows or counter', async () => {
  render(<ProviderAboutPanel info={{ ...info, gallery: [info.gallery[0]] }} />);
  await userEvent.click(screen.getByRole('button', { name: 'Open photo 1 of 1' }));

  expect(screen.queryByLabelText('Next photo')).not.toBeInTheDocument();
  expect(screen.getByLabelText('Close')).toBeInTheDocument();
});
