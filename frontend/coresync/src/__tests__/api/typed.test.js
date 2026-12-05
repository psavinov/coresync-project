import { apiCall } from '../../util/api/typed';
import { jsonResponse } from '../../test-utils';

beforeEach(() => { fetch.mockReset(); });

describe('apiCall (I-15.07)', () => {
  test('fills path parameters (encoded), adds the query and passes the options to request()', async () => {
    fetch.mockReturnValue(jsonResponse({ _id: 'v/1', color: '#fff' }));
    const value = await apiCall('patch', '/api/v1/users/{user_id}/values/{value_id}',
      { path: { user_id: 'u1', value_id: 'v/1' }, body: { title: 'Health' }, token: 'tok', ifMatch: '"2"' });
    expect(value.color).toBe('#fff');
    const [url, init] = fetch.mock.calls[0];
    expect(url).toMatch(/\/api\/v1\/users\/u1\/values\/v%2F1$/);
    expect(init.method).toBe('PATCH');
    expect(init.headers.Authorization).toBe('Bearer tok');
    expect(init.headers['If-Match']).toBe('"2"');
    expect(JSON.parse(init.body)).toEqual({ title: 'Health' });
  });

  test('query values are encoded and undefined ones dropped', async () => {
    fetch.mockReturnValue(jsonResponse({ items: [] }));
    await apiCall('get', '/api/v1/users/{user_id}/values', { path: { user_id: 'u1' }, query: { all: 'true', q: 'a b', skip: undefined } });
    expect(fetch.mock.calls[0][0]).toMatch(/\/api\/v1\/users\/u1\/values\?all=true&q=a\+b$/);
  });

  test('a missing path parameter is a programming error', () => {
    expect(() => apiCall('get', '/api/v1/users/{user_id}/values', { path: {} })).toThrow('missing path parameter user_id');
  });
});
