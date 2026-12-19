import * as actionApi from '../../util/api/action.api';
import * as goalApi from '../../util/api/goal.api';
import * as valueApi from '../../util/api/value.api';
import * as userApi from '../../util/api/user.api';
import * as notificationApi from '../../util/api/notification.api';
import * as reportApi from '../../util/api/report.api';
import {
  ApiError, NETWORK_ERROR_MESSAGE, request, setUnauthorizedHandler, utf8ToBase64, versionedPath, withCallbacks,
} from '../../util/api/client';
import { TIMEZONE } from '../../util/dates';
import { flushPromises, jsonResponse } from '../../test-utils';

const API = 'http://api.test/api/v1';   // I-15.01: the client calls /api/v1
const T = 'tok';

// [name, fn, args-before-callbacks, expected url, method, auth header?, body]
const CASES = [
  ['addActionAPICall', actionApi.addActionAPICall, ['u1', { a: 1 }, T], `${API}/users/u1/actions`, 'POST', true, { a: 1 }],
  ['updateActionAPICall', actionApi.updateActionAPICall, ['u1', 'a1', T, { s: 1 }], `${API}/users/u1/actions/a1`, 'PATCH', true, { s: 1 }],
  ['deleteActionAPICall', actionApi.deleteActionAPICall, ['u1', 'a1', T], `${API}/users/u1/actions/a1`, 'DELETE', true, undefined],
  ['getActionsAPICall', actionApi.getActionsAPICall, ['u1', T], `${API}/users/u1/actions?all=true`, 'GET', true, undefined],
  ['addGoalAPICall', goalApi.addGoalAPICall, ['u1', { g: 1 }, T], `${API}/users/u1/goals`, 'POST', true, { g: 1 }],
  ['updateGoalAPICall', goalApi.updateGoalAPICall, ['u1', 'g1', T, { g: 2 }], `${API}/users/u1/goals/g1`, 'PATCH', true, { g: 2 }],
  ['deleteGoalAPICall', goalApi.deleteGoalAPICall, ['u1', 'g1', T], `${API}/users/u1/goals/g1`, 'DELETE', true, undefined],
  ['getGoalsAPICall', goalApi.getGoalsAPICall, ['u1', T], `${API}/users/u1/goals?all=true`, 'GET', true, undefined],
  ['addValueAPICall', valueApi.addValueAPICall, ['u1', { v: 1 }, T], `${API}/users/u1/values`, 'POST', true, { v: 1 }],
  ['updateValueAPICall', valueApi.updateValueAPICall, ['u1', 'v1', T, { v: 2 }], `${API}/users/u1/values/v1`, 'PATCH', true, { v: 2 }],
  ['deleteValueAPICall', valueApi.deleteValueAPICall, ['u1', 'v1', T], `${API}/users/u1/values/v1`, 'DELETE', true, undefined],
  ['getValuesAPICall', valueApi.getValuesAPICall, ['u1', T], `${API}/users/u1/values?all=true`, 'GET', true, undefined],
  ['getNotificationsAPICall', notificationApi.getNotificationsAPICall, ['u1', T], `${API}/users/u1/actions/due-today`, 'GET', true, undefined],
  ['setNotificationModeAPICall', notificationApi.setNotificationModeAPICall, ['u1', 'a1', 2, T], `${API}/users/u1/actions/a1/notifications`, 'PATCH', true, { mode: 2 }],
  ['getReportV2APICall', reportApi.getReportV2APICall, ['u1', T], `${API}/users/u1/report`, 'GET', true, undefined],
  ['listReportSnapshotsAPICall', reportApi.listReportSnapshotsAPICall, ['u1', 1, T], `${API}/users/u1/reports?limit=1`, 'GET', true, undefined],
  ['loginWithGoogleAPICall', userApi.loginWithGoogleAPICall, [{ credential: 'c' }], `${API}/auth/google`, 'POST', false, { credential: 'c' }],
  ['refreshTokenAPICall', userApi.refreshTokenAPICall, [], `${API}/auth/refresh`, 'POST', false, undefined],
  ['logoutAPICall', userApi.logoutAPICall, [], `${API}/auth/logout`, 'POST', false, undefined],
  ['logoutAllAPICall', userApi.logoutAllAPICall, [T], `${API}/auth/logout-all`, 'POST', true, undefined],
  ['profileUpdateAPICall', userApi.profileUpdateAPICall, ['u1', T, { name: 'n' }], `${API}/users/u1`, 'PATCH', true, { name: 'n' }],
  ['signupAPICall', userApi.signupAPICall, [{ email: 'e' }], `${API}/users`, 'POST', false, { email: 'e' }],
];

describe.each(CASES)('%s', (name, fn, args, url, method, authed, payload) => {
  test('sends the expected request', () => {
    fetch.mockReturnValue(jsonResponse({ ok: 1 }));
    fn(...args, vi.fn(), vi.fn());
    expect(fetch).toHaveBeenCalledTimes(1);
    const [calledUrl, init] = fetch.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.headers['X-Timezone']).toBe(TIMEZONE);
    expect(init.headers['User-Agent']).toBeUndefined();
    // plans/03: the refresh cookie travels with credentials, the custom header is the CSRF guard
    expect(init.credentials).toBe('include');
    expect(init.headers['X-CoreSync-Client']).toBe('web');
    if (authed) {
      expect(init.headers.Authorization).toBe(`Bearer ${T}`);
    } else {
      expect(init.headers.Authorization).toBeUndefined();
    }
    if (payload === undefined) {
      expect(init.body).toBeUndefined();
      expect(init.headers['Content-Type']).toBeUndefined();
    } else {
      expect(JSON.parse(init.body)).toEqual(payload);
      expect(init.headers['Content-Type']).toBe('application/json');
    }
  });

  test('routes a successful JSON body to successCallback', async () => {
    fetch.mockReturnValue(jsonResponse({ _id: 'x' }));
    const ok = vi.fn();
    const err = vi.fn();
    fn(...args, ok, err);
    await flushPromises();
    expect(ok).toHaveBeenCalledWith({ _id: 'x' });
    expect(err).not.toHaveBeenCalled();
  });

  test('routes API errors to errorCallback as ApiError', async () => {
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'nope' }, { ok: false, status: 400 }));
    const ok = vi.fn();
    const err = vi.fn();
    fn(...args, ok, err);
    await flushPromises();
    const error = err.mock.calls[0][0];
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ message: 'nope', error: 'Bad Request', status: 400 });
    expect(ok).not.toHaveBeenCalled();
  });

  test('routes network failures to errorCallback', async () => {
    fetch.mockReturnValue(Promise.reject(new TypeError('Failed to fetch')));
    const err = vi.fn();
    fn(...args, vi.fn(), err);
    await vi.waitFor(() => expect(err).toHaveBeenCalled(), { timeout: 2000 });   // creates retry once (I-15.05)
    expect(err.mock.calls[0][0]).toMatchObject({ status: 0, message: NETWORK_ERROR_MESSAGE });
  });
});

describe('loginAPICall', () => {
  test('sends HTTP Basic credentials', () => {
    fetch.mockReturnValue(jsonResponse({}));
    userApi.loginAPICall('ada@example.com', 'p:ss', vi.fn(), vi.fn());
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe(`${API}/auth/login`);
    expect(init.method).toBe('POST');
    expect(init.headers.Authorization).toBe(`Basic ${btoa('ada@example.com:p:ss')}`);
  });

  test('[I-05.22] "Remember me" goes as a JSON body next to the credentials; no choice, no body', () => {
    fetch.mockReturnValue(jsonResponse({}));
    userApi.loginAPICall('a@b.c', 'pw', vi.fn(), vi.fn(), { remember: false });
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ remember: false });
    expect(fetch.mock.calls[0][1].headers.Authorization).toMatch(/^Basic /);
    userApi.loginAPICall('a@b.c', 'pw', vi.fn(), vi.fn());
    expect(fetch.mock.calls[1][1].body).toBeUndefined();
    userApi.loginWithGoogleAPICall({ credential: 'c' }, vi.fn(), vi.fn(), { remember: true });
    expect(JSON.parse(fetch.mock.calls[2][1].body)).toEqual({ credential: 'c', remember: true });
  });

  test('[FE-07] non-ASCII passwords are UTF-8 encoded', () => {
    fetch.mockReturnValue(jsonResponse({}));
    expect(() => userApi.loginAPICall('a@b.c', 'пароль', vi.fn(), vi.fn())).not.toThrow();
    const header = fetch.mock.calls[0][1].headers.Authorization;
    const decoded = decodeURIComponent(Array.from(atob(header.slice(6)), (c) => `%${c.charCodeAt(0).toString(16).padStart(2, '0')}`).join(''));
    expect(decoded).toBe('a@b.c:пароль');
  });
});

describe('API client (FE-07)', () => {
  test('HTTP errors with a non-JSON body report the status code', async () => {
    fetch.mockReturnValue(Promise.resolve({ ok: false, status: 500, json: () => Promise.reject(new SyntaxError('Unexpected token <')) }));
    await expect(request('GET', '/x')).rejects.toMatchObject({ status: 500, message: 'Something went wrong (error 500). Please try again.' });
  });

  test('server errors carry the request id as an Error ID (I-12.11)', async () => {
    fetch.mockReturnValue(jsonResponse(
      { error: 'Internal Server Error', message: 'Something went wrong.', request_id: 'rid123' },
      { ok: false, status: 500 },
    ));
    await expect(request('GET', '/x')).rejects.toMatchObject({
      status: 500, requestId: 'rid123', message: 'Something went wrong. (Error ID: rid123)',
    });
  });

  test('client errors keep the request id but not in the message', async () => {
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'Nope.', request_id: 'r4' }, { ok: false, status: 400 }));
    await expect(request('GET', '/x')).rejects.toMatchObject({ requestId: 'r4', message: 'Nope.' });
  });

  test('request id falls back to the response header', async () => {
    fetch.mockReturnValue(Promise.resolve({
      ok: false, status: 503, headers: { get: (h) => (h === 'X-Request-ID' ? 'hdr1' : null) },
      json: () => Promise.reject(new SyntaxError('html')),
    }));
    await expect(request('GET', '/x')).rejects.toMatchObject({ requestId: 'hdr1', message: 'Something went wrong (error 503). Please try again. (Error ID: hdr1)' });
  });

  test('non-2xx responses never resolve', async () => {
    fetch.mockReturnValue(jsonResponse({ some: 'thing' }, { ok: false, status: 502 }));
    await expect(request('GET', '/x')).rejects.toBeInstanceOf(ApiError);
  });

  test('2xx responses with an empty body resolve to null', async () => {
    fetch.mockReturnValue(Promise.resolve({ ok: true, status: 204, json: () => Promise.reject(new SyntaxError('empty')) }));
    await expect(request('DELETE', '/x')).resolves.toBeNull();
  });

  test('arrays are never mistaken for error bodies', async () => {
    fetch.mockReturnValue(jsonResponse([{ error: 'not an error, just data' }]));
    await expect(request('GET', '/x')).resolves.toHaveLength(1);
  });

  test('401 on an authenticated call notifies the unauthorized handler', async () => {
    const handler = vi.fn();
    const unregister = setUnauthorizedHandler(handler);
    fetch.mockReturnValue(jsonResponse({ error: 'Unauthorized', message: 'expired' }, { ok: false, status: 401 }));
    await expect(request('GET', '/x', { token: 't' })).rejects.toMatchObject({ status: 401 });
    expect(handler).toHaveBeenCalledTimes(1);

    // anonymous calls (e.g. a wrong password) must not log anybody out
    await expect(request('POST', '/auth/login', { authorization: 'Basic x' })).rejects.toMatchObject({ status: 401 });
    expect(handler).toHaveBeenCalledTimes(1);

    unregister();
    await expect(request('GET', '/x', { token: 't' })).rejects.toBeInstanceOf(ApiError);
    expect(handler).toHaveBeenCalledTimes(1);
  });

  test('unregistering a stale handler keeps the current one', async () => {
    const first = vi.fn();
    const second = vi.fn();
    const unregisterFirst = setUnauthorizedHandler(first);
    const unregisterSecond = setUnauthorizedHandler(second);
    unregisterFirst();
    fetch.mockReturnValue(jsonResponse({ error: 'Unauthorized' }, { ok: false, status: 401 }));
    await expect(request('GET', '/x', { token: 't' })).rejects.toBeInstanceOf(ApiError);
    expect(second).toHaveBeenCalled();
    expect(first).not.toHaveBeenCalled();
    unregisterSecond();
  });

  test('withCallbacks tolerates missing callbacks', async () => {
    await expect(withCallbacks(Promise.resolve(1))).resolves.toBe(1);
    const rejected = withCallbacks(Promise.reject(new Error('x')));
    await expect(rejected).rejects.toThrow('x');
  });

  test('falls back to same-origin URLs when REACT_APP_CORESYNC_SERVER is unset', async () => {
    vi.stubEnv('REACT_APP_CORESYNC_SERVER', '');
    fetch.mockReturnValue(jsonResponse({}));
    await request('GET', '/ping');
    vi.unstubAllEnvs();
    expect(fetch.mock.calls[0][0]).toBe('/api/v1/ping');
  });

  test('utf8ToBase64', () => {
    expect(utf8ToBase64('abc')).toBe(btoa('abc'));
  });
});

describe('API v1 paths (I-15.01)', () => {
  test('paths get the /api/v1 prefix unless they are versioned already or health checks', () => {
    expect(versionedPath('/users/u1/values')).toBe('/api/v1/users/u1/values');
    expect(versionedPath('/api/v1/admin/flags')).toBe('/api/v1/admin/flags');
    expect(versionedPath('/api/v1/storage/tok')).toBe('/api/v1/storage/tok');
    expect(versionedPath('/health/ready')).toBe('/health/ready');
    expect(versionedPath('/apiary')).toBe('/api/v1/apiary');
  });

  test('a session from before the switch refreshes once on the old /auth path', async () => {
    fetch
      .mockReturnValueOnce(jsonResponse({ code: 'UNAUTHORIZED', message: 'no session' }, { ok: false, status: 401 }))
      .mockReturnValueOnce(jsonResponse({ _id: 'u1', token: 'fresh' }));
    const ok = vi.fn();
    await userApi.refreshTokenAPICall(ok, vi.fn());
    await flushPromises();
    expect(fetch.mock.calls.map((call) => call[0])).toEqual(['http://api.test/api/v1/auth/refresh', 'http://api.test/auth/refresh']);
    expect(ok).toHaveBeenCalledWith({ _id: 'u1', token: 'fresh' });
  });

  test('other refresh failures are not retried', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ message: 'down' }, { ok: false, status: 503 }));
    const fail = vi.fn();
    await userApi.refreshTokenAPICall(vi.fn(), fail)?.catch?.(() => {});
    await flushPromises();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fail).toHaveBeenCalled();
  });
});

describe('Idempotency-Key on creates (I-15.05)', () => {
  const header = (call, name) => call[1].headers[name];

  test('a create sends a key and retries once with the same key after a network failure', async () => {
    fetch.mockReturnValueOnce(Promise.reject(new TypeError('Failed to fetch')))
      .mockReturnValueOnce(jsonResponse({ _id: 'g1' }));
    const ok = vi.fn();
    goalApi.addGoalAPICall('u1', { title: 'Run' }, 'tok', ok, vi.fn());
    await vi.waitFor(() => expect(ok).toHaveBeenCalledWith({ _id: 'g1' }), { timeout: 2000 });
    expect(fetch).toHaveBeenCalledTimes(2);
    const key = header(fetch.mock.calls[0], 'Idempotency-Key');
    expect(key).toMatch(/^[\x21-\x7e]{8,255}$/);
    expect(header(fetch.mock.calls[1], 'Idempotency-Key')).toBe(key);
  });

  test('each create gets its own key; an explicit key is reused', async () => {
    fetch.mockReturnValue(jsonResponse({}));
    valueApi.addValueAPICall('u1', { title: 'A' }, 'tok', vi.fn(), vi.fn());
    valueApi.addValueAPICall('u1', { title: 'B' }, 'tok', vi.fn(), vi.fn());
    await flushPromises();
    expect(header(fetch.mock.calls[0], 'Idempotency-Key')).not.toBe(header(fetch.mock.calls[1], 'Idempotency-Key'));
    await request('POST', '/users/u1/values', { token: 'tok', body: {}, idempotencyKey: 'queued-1' });
    expect(header(fetch.mock.calls[2], 'Idempotency-Key')).toBe('queued-1');
  });

  test('other POSTs send no key and never retry (a replayed refresh would trip reuse detection)', async () => {
    fetch.mockReturnValue(Promise.reject(new TypeError('Failed to fetch')));
    const err = vi.fn();
    userApi.refreshTokenAPICall(vi.fn(), err);
    await vi.waitFor(() => expect(err).toHaveBeenCalled());
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(header(fetch.mock.calls[0], 'Idempotency-Key')).toBeUndefined();
  });
});
