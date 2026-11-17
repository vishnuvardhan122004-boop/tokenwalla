/** Doctor cards keep the doctor's face in the photo, and on a phone the filter bar doesn't cover it. */
import '../i18n';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import AllDoctor from './AllDoctor';

jest.mock('../services/api', () => ({
  __esModule: true, default: { get: jest.fn() },
}));

const css = () => [...document.querySelectorAll('style')].map(s => s.textContent).join('\n').replace(/\s+/g, ' ');

test("a doctor's photo is framed on the face, and the phone filter bar scrolls away", async () => {
  API.get.mockImplementation((url) => Promise.resolve({ data: url === '/doctors/' ? [{
    id: 1, name: 'Amy', specialization: 'General', city: 'Hindupur', experience: 5, slots: [],
    fee: 200, available: true, hospital_name: 'City Care', image: 'https://img.example/amy.jpg',
  }] : [] }));
  render(<MemoryRouter><AllDoctor /></MemoryRouter>);

  const photo = await screen.findByAltText('Dr. Amy');
  expect(photo.parentElement).toHaveClass('card-img-wrap', 'face');
  expect(css()).toContain('.card-img-wrap.face .card-img { object-position: center 20%; }');
  expect(css()).toMatch(/@media \(max-width: 600px\) \{[^}]*\}[^@]*\.ad-filters \{ position: static; \}/);
});
