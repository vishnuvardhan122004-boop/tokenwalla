// The search box on a centre's menu (patient page and the centre's own "Your
// tests"). Every typed word must appear somewhere in the test's name, type or
// synonyms, case-insensitive, so "brain scan" finds "MRI Brain" when its
// synonyms say so. The same rule as the centre filter in AllDoctor.js, and the
// app copies it.
export const matchesTest = (sc, query) => {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const text = [sc.name, sc.modality, sc.keywords].filter(Boolean).join(' ').toLowerCase();
  return words.every(w => text.includes(w));
};

// A short menu needs no search box; it only gets in the way. Past this many
// tests (a CSV import easily lands hundreds) the box appears.
export const SEARCH_ABOVE = 5;
