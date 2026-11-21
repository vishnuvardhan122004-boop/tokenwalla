// Website Sentry: off unless a DSN is built in, and never ships patient data.
jest.mock('@sentry/react', () => ({
  init: jest.fn(),
  captureMessage: jest.fn(),
  reactErrorHandler: jest.fn(),
}));

const DSN = 'https://key@o1.ingest.sentry.io/1';

// A fresh copy of the module each time, so `on` starts false.
function load(env = 'production') {
  const prev = process.env.NODE_ENV;
  process.env.NODE_ENV = env;
  let mod;
  jest.isolateModules(() => { mod = require('./sentry'); });
  const Sentry = require('@sentry/react');
  return { mod, Sentry, restore: () => { process.env.NODE_ENV = prev; } };
}

afterEach(() => jest.clearAllMocks());

test('stays off with no DSN, or outside a production build', () => {
  let t = load();
  expect(t.mod.initSentry('')).toBe(false);
  t.restore();
  t = load('development');
  expect(t.mod.initSentry(DSN)).toBe(false);
  t.restore();
  expect(t.Sentry.init).not.toHaveBeenCalled();
  expect(t.mod.rootOptions()).toEqual({});
  t.mod.reportUnreachable({ config: { url: '/x' } });
  expect(t.Sentry.captureMessage).not.toHaveBeenCalled();
});

test('a production build with a DSN turns on, with no PII and no tracing', () => {
  const t = load();
  expect(t.mod.initSentry(DSN)).toBe(true);
  t.restore();
  t.Sentry.reactErrorHandler.mockReturnValue('handler');   // CRA's resetMocks clears the factory's
  const opts = t.Sentry.init.mock.calls[0][0];
  expect(opts).toMatchObject({ dsn: DSN, sendDefaultPii: false, tracesSampleRate: 0 });
  expect(t.mod.rootOptions()).toEqual({
    onUncaughtError: 'handler', onCaughtError: 'handler', onRecoverableError: 'handler',
  });
});

test('events lose the query string, the Referer and any user', () => {
  const { mod, restore } = load(); restore();
  const ev = mod.scrubEvent({
    request: { url: 'https://tokenwalla.com/shop?q=9876543210#x', query_string: 'q=9876543210',
               cookies: { a: 1 }, headers: { Referer: 'https://tokenwalla.com/?m=9876543210', 'User-Agent': 'UA' } },
    user: { ip_address: '1.2.3.4' },
  });
  expect(JSON.stringify(ev)).not.toContain('9876543210');
  expect(ev.request.url).toBe('https://tokenwalla.com/shop');
  expect(ev.request.headers).toEqual({ 'User-Agent': 'UA' });
  expect(ev.user).toBeUndefined();
});

test('console lines are dropped and request/navigation crumbs lose their query', () => {
  const { mod, restore } = load(); restore();
  expect(mod.scrubBreadcrumb({ category: 'console', message: 'patient Ravi' })).toBeNull();
  expect(mod.scrubBreadcrumb({ category: 'xhr', data: { url: '/api/shops/bookings/?q=98765' } }).data.url)
    .toBe('/api/shops/bookings/');
  expect(mod.scrubBreadcrumb({ category: 'navigation', data: { from: '/a?x=1', to: '/b?y=2' } }).data)
    .toEqual({ from: '/a', to: '/b' });
});

test('a request that never reached the server is one Sentry issue; a server answer is not', () => {
  const t = load();
  t.mod.initSentry(DSN);
  t.restore();
  t.mod.reportUnreachable({ code: 'ERR_NETWORK', config: { method: 'patch', url: '/bookings/cancel/47/?a=98765' } });
  expect(t.Sentry.captureMessage).toHaveBeenCalledWith(
    'Website could not reach the API: PATCH /bookings/cancel/47/',
    { level: 'error', fingerprint: ['api-unreachable'] },
  );
  t.Sentry.captureMessage.mockClear();
  t.mod.reportUnreachable({ response: { status: 502 }, config: {} });   // the backend reports it
  t.mod.reportUnreachable({ response: { status: 400 }, config: {} });   // the user's mistake
  t.mod.reportUnreachable({ code: 'ERR_CANCELED', config: {} });        // we cancelled it
  expect(t.Sentry.captureMessage).not.toHaveBeenCalled();
});
