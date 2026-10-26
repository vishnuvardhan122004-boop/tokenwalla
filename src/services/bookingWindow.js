// How far ahead a patient may book. Mirrors tokenwalla.utils.MAX_DAYS_AHEAD:
// every date strip is today + 6, so a larger window would change nothing a
// patient can see. The server enforces it either way; this only shapes the strip.
export const MAX_DAYS_AHEAD = 6;

// Days a strip shows for a doctor or a test: today through today + N, or the
// full week when the provider set no limit (null / undefined / not loaded yet).
export function stripLength(provider) {
  const n = Number(provider?.max_days_ahead);
  return (n >= 1 ? Math.min(n, MAX_DAYS_AHEAD) : MAX_DAYS_AHEAD) + 1;
}
