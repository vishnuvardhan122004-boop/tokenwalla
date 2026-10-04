/**
 * src/i18n/keys.test.js
 *
 * Guards the four dictionaries against the failure you cannot see in review: a
 * key present in en and missing from te, which `t()` then renders in English
 * mid-page with no error anywhere.
 *
 * It had already happened. te.json shipped with 117 of en's 137 keys — the
 * homepage search bar, the "browse by specialty" label and all sixteen
 * specialty chips, plus the hospital-login link. Telugu is the pilot language
 * (Hindupur), so that is the one audience the gap actually reached, and nothing
 * failed to tell anyone.
 *
 * The mobile app has carried this guard for a while
 * (services/i18n.keys.test.ts). The website had none, which is the whole
 * reason the gap survived. Deliberately the same shape, so a reader of one
 * recognises the other.
 */
const en = require('./en.json');
const hi = require('./hi.json');
const te = require('./te.json');
const kn = require('./kn.json');

const DICTS = { hi, te, kn };

function flatten(obj, prefix = '') {
  return Object.entries(obj).reduce((out, [k, v]) => {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      return { ...out, ...flatten(v, key) };
    }
    return { ...out, [key]: v };
  }, {});
}

const flatEn = flatten(en);
const enKeys = Object.keys(flatEn);

describe('website translation dictionaries', () => {
  it('en is non-trivial, so an empty dictionary cannot pass the tests below', () => {
    expect(enKeys.length).toBeGreaterThan(100);
  });

  describe.each(Object.keys(DICTS))('%s', (lang) => {
    const flat = flatten(DICTS[lang]);

    it('has every key en has', () => {
      const missing = enKeys.filter((k) => !(k in flat));
      expect(missing).toEqual([]);
    });

    it('has no key en does not have', () => {
      // An extra key is dead weight at best, and usually a typo of a real one
      // that is therefore silently falling back to English.
      const extra = Object.keys(flat).filter((k) => !(k in flatEn));
      expect(extra).toEqual([]);
    });

    it('keeps every {placeholder} en uses', () => {
      // A dropped or misspelled {count} renders a literal brace to a patient.
      const vars = (s) =>
        (String(s).match(/\{[a-zA-Z0-9_]+\}/g) || []).sort();
      const mismatched = enKeys
        .filter((k) => k in flat)
        .map((k) => ({ k, want: vars(flatEn[k]), got: vars(flat[k]) }))
        .filter(({ want, got }) => want.join(',') !== got.join(','))
        .map(({ k, want, got }) => `${k}: expected ${want.join(' ')} got ${got.join(' ')}`);
      expect(mismatched).toEqual([]);
    });

    it('leaves no value empty', () => {
      const blank = enKeys.filter((k) => k in flat && String(flat[k]).trim() === '');
      expect(blank).toEqual([]);
    });
  });
});
