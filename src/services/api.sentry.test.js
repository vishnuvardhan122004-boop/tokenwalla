// Every request that fails goes past reportUnreachable (which decides whether to report).
jest.mock('./errorReport', () => ({ reportUnreachable: jest.fn() }));

test('a request that fails is handed to Sentry', async () => {
  const { reportUnreachable } = require('./errorReport');
  const API = require('./api').default;
  const err = Object.assign(new Error('Network Error'), { code: 'ERR_NETWORK' });
  await expect(API.get('/doctors/', { adapter: (config) => Promise.reject(Object.assign(err, { config })) }))
    .rejects.toBe(err);
  expect(reportUnreachable).toHaveBeenCalledWith(err);
});
