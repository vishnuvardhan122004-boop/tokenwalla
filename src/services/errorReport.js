// The light half of website error reporting: loads the Sentry chunk
// (services/sentry.js) only when a DSN is built in, after the page has started,
// so patients' phones never download the SDK up front. Until it has loaded,
// reportUnreachable does nothing.
let sentry = null;

export function startErrorReporting(dsn = process.env.REACT_APP_SENTRY_DSN) {
  if (!dsn || process.env.NODE_ENV !== 'production') return Promise.resolve(false);
  return import('./sentry')
    .then((m) => { if (m.initSentry(dsn)) sentry = m; return !!sentry; })
    .catch(() => false);   // a blocked or failed chunk must never break the page
}

export function reportUnreachable(err) {
  if (sentry) sentry.reportUnreachable(err);
}
