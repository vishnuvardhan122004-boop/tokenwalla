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

test('a token refresh that never reached the server is handed to Sentry too', async () => {
  const axios = require('axios');
  const { reportUnreachable } = require('./errorReport');
  const API = require('./api').default;
  localStorage.setItem('refresh', 'r');
  const netErr = Object.assign(new Error('Network Error'), { code: 'ERR_NETWORK' });
  const post = jest.spyOn(axios, 'post').mockRejectedValue(netErr);   // the refresh call
  const err401 = Object.assign(new Error('401'), { response: { status: 401 } });
  const quiet = jest.spyOn(console, 'error').mockImplementation(() => {});   // jsdom: no navigation
  await expect(API.get('/bookings/my/', { adapter: (config) => Promise.reject(Object.assign(err401, { config })) }))
    .rejects.toBe(err401);
  expect(reportUnreachable).toHaveBeenCalledWith(netErr);
  post.mockRestore(); quiet.mockRestore(); localStorage.clear();
});
