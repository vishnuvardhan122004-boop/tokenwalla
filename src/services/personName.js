/**
 * A person's name as typed (ROADMAP 102): any language's letters and vowel
 * signs (Telugu needs \p{M}), spaces, and the dots, apostrophes and hyphens of
 * initials ("K. Ramesh", "B.Sai Kumar"). Starts with a letter, 2+ characters.
 * The server never restricted names; only the website's sign-up did.
 */
export const NAME_RE = /^\p{L}[\p{L}\p{M}\s.'-]+$/u;
