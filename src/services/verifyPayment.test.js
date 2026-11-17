import API from './api';
import verifyPayment from './verifyPayment';

jest.mock('./api', () => ({ __esModule: true, default: { post: jest.fn() } }));

const body = { order_id: 'order_1' };
const ok = { data: { success: true } };

beforeEach(() => API.post.mockReset());

test('a dropped connection after paying is retried until verify answers', async () => {
  API.post.mockRejectedValueOnce(new Error('Network Error')).mockResolvedValueOnce(ok);
  await expect(verifyPayment(body, [0, 0])).resolves.toBe(ok);
  expect(API.post).toHaveBeenCalledTimes(2);
  expect(API.post).toHaveBeenCalledWith('/payment/verify/', body);
});

test('a 502 is retried', async () => {
  API.post.mockRejectedValueOnce({ response: { status: 502 } }).mockResolvedValueOnce(ok);
  await expect(verifyPayment(body, [0, 0])).resolves.toBe(ok);
});

test("a 4xx is the server's answer and is not retried", async () => {
  const refused = { response: { status: 409, data: { retryable: true } } };
  API.post.mockRejectedValueOnce(refused);
  await expect(verifyPayment(body, [0, 0])).rejects.toBe(refused);
  expect(API.post).toHaveBeenCalledTimes(1);
});

test('gives up after the last retry', async () => {
  API.post.mockRejectedValue(new Error('Network Error'));
  await expect(verifyPayment(body, [0, 0])).rejects.toThrow('Network Error');
  expect(API.post).toHaveBeenCalledTimes(3);
});
