/** The dashboard's TV screen card (ROADMAP 104): show, copy, open, New TV link. */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import API from '../services/api';
import TvLinkCard from './TvLinkCard';

jest.mock('../services/api', () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() } }));

beforeEach(() => jest.clearAllMocks());

test('nothing is fetched until the button is tapped; a hospital with no key gets one made', async () => {
  API.get.mockResolvedValue({ data: { tv_key: null } });
  API.post.mockResolvedValue({ data: { tv_key: 'KEY1' } });
  render(<TvLinkCard hospitalId={4} />);
  expect(API.get).not.toHaveBeenCalled();
  await userEvent.click(screen.getByRole('button', { name: /TV screen/ }));
  expect(await screen.findByLabelText('TV link')).toHaveValue(`${window.location.origin}/tv/KEY1`);
  expect(API.post).toHaveBeenCalledWith('/hospitals/4/tv-key/');
  expect(screen.getByRole('link', { name: /Open TV screen/ })).toHaveAttribute('href', `${window.location.origin}/tv/KEY1`);
});

test('an existing key is shown, not replaced', async () => {
  API.get.mockResolvedValue({ data: { tv_key: 'OLD' } });
  render(<TvLinkCard hospitalId={4} />);
  await userEvent.click(screen.getByRole('button', { name: /TV screen/ }));
  expect(await screen.findByLabelText('TV link')).toHaveValue(`${window.location.origin}/tv/OLD`);
  expect(API.post).not.toHaveBeenCalled();
});

test('New TV link asks first, then swaps the link; saying no changes nothing', async () => {
  API.get.mockResolvedValue({ data: { tv_key: 'OLD' } });
  API.post.mockResolvedValue({ data: { tv_key: 'NEW' } });
  const confirm = jest.spyOn(window, 'confirm');
  render(<TvLinkCard hospitalId={4} showToast={jest.fn()} />);
  await userEvent.click(screen.getByRole('button', { name: /TV screen/ }));
  await screen.findByLabelText('TV link');
  confirm.mockReturnValueOnce(false);
  await userEvent.click(screen.getByRole('button', { name: 'New TV link' }));
  expect(API.post).not.toHaveBeenCalled();
  confirm.mockReturnValueOnce(true);
  await userEvent.click(screen.getByRole('button', { name: 'New TV link' }));
  await waitFor(() => expect(screen.getByLabelText('TV link')).toHaveValue(`${window.location.origin}/tv/NEW`));
  confirm.mockRestore();
});
