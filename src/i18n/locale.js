// Dates and day names in the reader's language, for the booking pages.

// Base language only, plus India for the calendar: "en-US-IN" would throw a
// RangeError inside toLocaleDateString and blank the page.
export const pageLocale = (i18n) =>
  `${(i18n.resolvedLanguage || i18n.language || 'en').split('-')[0]}-IN`;

// Days are stored as English short names ("Mon"), typed free-hand on the
// hospital dashboard; show them in the page's language. 2024-01-07 was a
// Sunday, so 7 + index lands on the right weekday. Anything unrecognised shows
// as typed.
const DAY_INDEX = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
export const dayName = (d, locale) => {
  const k = String(d).charAt(0).toUpperCase() + String(d).slice(1).toLowerCase();
  return Object.prototype.hasOwnProperty.call(DAY_INDEX, k)  // not Object.hasOwn: older phones
    ? new Date(2024, 0, 7 + DAY_INDEX[k]).toLocaleDateString(locale, { weekday: 'short' })
    : d;
};
