// The Sentry chunk is fetched only with a DSN in a production build, and
// nothing is reported until it has loaded.
jest.mock('./sentry', () => ({ initSentry: jest.fn(), reportUnreachable: jest.fn() }));

const DSN = 'https://key@o1.ingest.sentry.io/1';

function load(env = 'production') {
  const prev = process.env.NODE_ENV;
  process.env.NODE_ENV = env;
  let mod;
  jest.isolateModules(() => { mod = require('./errorReport'); });
  return { mod, heavy: require('./sentry'), restore: () => { process.env.NODE_ENV = prev; } };
}

test('no DSN, or a dev build: the Sentry chunk is never loaded', async () => {
  let t = load();
  await expect(t.mod.startErrorReporting('')).resolves.toBe(false);
  t.restore();
  t = load('development');
  await expect(t.mod.startErrorReporting(DSN)).resolves.toBe(false);
  t.restore();
  expect(t.heavy.initSentry).not.toHaveBeenCalled();
});

test('with a DSN it loads, and only then forwards failed requests', async () => {
  const t = load();
  t.heavy.initSentry.mockReturnValue(true);
  const err = { code: 'ERR_NETWORK' };
  t.mod.reportUnreachable(err);                       // not loaded yet: dropped
  await expect(t.mod.startErrorReporting(DSN)).resolves.toBe(true);
  t.restore();
  expect(t.heavy.initSentry).toHaveBeenCalledWith(DSN);
  t.mod.reportUnreachable(err);
  expect(t.heavy.reportUnreachable).toHaveBeenCalledTimes(1);
  expect(t.heavy.reportUnreachable).toHaveBeenCalledWith(err);
});

test('if Sentry fails to start, nothing is forwarded and the page carries on', async () => {
  const t = load();
  t.heavy.initSentry.mockImplementation(() => { throw new Error('blocked'); });
  await expect(t.mod.startErrorReporting(DSN)).resolves.toBe(false);
  t.restore();
  t.mod.reportUnreachable({ code: 'ERR_NETWORK' });
  expect(t.heavy.reportUnreachable).not.toHaveBeenCalled();
});
