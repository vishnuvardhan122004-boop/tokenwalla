// Website error reporting (Sentry). Off unless REACT_APP_SENTRY_DSN is set at
// build time, and only in a production build — never from `npm start`.
//
// What it catches: a screen that crashes (React's root error hooks), any other
// uncaught error, and a button whose request never reached the server at all
// (offline, timeout, server down). A 5xx the server DID answer is already
// reported by the backend (tokenwalla/error_alerts.py), so it isn't sent twice.
//
// Privacy, the same rules as the backend's SENTRY_OPTIONS: no IP or user, no
// query strings anywhere (a shop's search carries a patient's mobile), no
// console lines, no tracing, no session replay. Every call is wrapped so error
// reporting can never break the page itself (as in the app's services/sentry.ts).
import * as Sentry from '@sentry/react';

let on = false;

const noQuery = (u) => (typeof u === 'string' ? u.split(/[?#]/)[0] : u);

export function scrubEvent(event) {
  const req = event.request;
  if (req) {
    req.url = noQuery(req.url);
    delete req.query_string;
    delete req.cookies;
    if (req.headers) delete req.headers.Referer;
  }
  delete event.user;
  return event;
}

export function scrubBreadcrumb(crumb) {
  if (crumb.category === 'console') return null;
  const d = crumb.data;
  if (d) ['url', 'from', 'to'].forEach((k) => { if (d[k]) d[k] = noQuery(d[k]); });
  return crumb;
}

export function initSentry(dsn = process.env.REACT_APP_SENTRY_DSN) {
  if (on || !dsn || process.env.NODE_ENV !== 'production') return false;
  try {
    Sentry.init({
      dsn,
      sendDefaultPii: false,
      tracesSampleRate: 0,
      beforeSend: scrubEvent,
      beforeBreadcrumb: scrubBreadcrumb,
    });
    on = true;
  } catch { /* reporting must never break the page */ }
  return on;
}

// createRoot options: React 19's own crash hooks, reported to Sentry. Empty
// (React's defaults) while Sentry is off.
export function rootOptions() {
  if (!on) return {};
  return {
    onUncaughtError: Sentry.reactErrorHandler(),
    onCaughtError: Sentry.reactErrorHandler(),
    onRecoverableError: Sentry.reactErrorHandler(),
  };
}

// An axios error with no response: the request never reached the server.
// One Sentry issue for all of them (the fingerprint), so a patient on a weak
// network adds to a count instead of mailing a new alert each time.
export function reportUnreachable(err) {
  if (!on || !err || err.response || err.code === 'ERR_CANCELED') return;
  try {
    const c = err.config || {};
    Sentry.captureMessage(
      `Website could not reach the API: ${(c.method || '').toUpperCase()} ${noQuery(c.url)}`,
      { level: 'error', fingerprint: ['api-unreachable'] },
    );
  } catch { /* ignore */ }
}
