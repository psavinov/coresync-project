import { act, renderHook, waitFor } from '@testing-library/react';
import {
  AuthProvider, FALLBACK_TOKEN_TTL, REFRESH_MARGIN, SESSION_HINT_KEY, tokenExpiry, useAuth,
} from '../../context/AuthContext';
import * as userApi from '../../util/api/user.api';
import { ApiError, request } from '../../util/api/client';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../util/api/user.api');

const MINUTE = 60 * 1000;

/** A JWT-shaped token whose `exp` is `minutes` from now. */
function jwt(minutes = 15, sub = 'u1') {
  const encode = (obj) => btoa(JSON.stringify(obj)).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
  return `${encode({ alg: 'HS256' })}.${encode({ sub, exp: Math.floor((Date.now() + minutes * MINUTE) / 1000) })}.sig`;
}

const profileWith = (token) => ({ ...PROFILE, token });

const wrapper = ({ children }) => <AuthProvider>{children}</AuthProvider>;
const setup = () => renderHook(() => useAuth(), { wrapper });

/** Nothing secret may ever be written to web storage (plans/03). */
function expectNothingSecretStored(token) {
  const dump = JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage });
  expect(dump).not.toContain(token);
  expect(dump).not.toContain(PROFILE.email);
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.spyOn(console, 'log').mockImplementation(() => {});
});

describe('tokenExpiry', () => {
  test('reads `exp` from the JWT payload', () => {
    expect(Math.abs(tokenExpiry(jwt(10)) - (Date.now() + 10 * MINUTE))).toBeLessThan(1500);
  });

  test('falls back to the server TTL for unreadable tokens', () => {
    expect(tokenExpiry('not-a-jwt', 1000)).toBe(1000 + FALLBACK_TOKEN_TTL);
  });
});

describe('restoring a session after reload', () => {
  test('anonymous visitor: no hint, no refresh call, not initializing', () => {
    const { result } = setup();
    expect(result.current.profile).toBeNull();
    expect(result.current.initializing).toBe(false);
    expect(userApi.refreshTokenAPICall).not.toHaveBeenCalled();
  });

  test('with the hint, the session is restored from the httpOnly cookie', async () => {
    localStorage.setItem(SESSION_HINT_KEY, '1');
    const profile = profileWith(jwt());
    userApi.refreshTokenAPICall.mockImplementation((ok) => ok(profile));
    const { result } = setup();
    await waitFor(() => expect(result.current.initializing).toBe(false));
    expect(userApi.refreshTokenAPICall).toHaveBeenCalledWith(expect.any(Function), expect.any(Function));
    expect(result.current.profile).toEqual(profile);
    expectNothingSecretStored(profile.token);
  });

  test('a rejected cookie (401) clears the hint', async () => {
    localStorage.setItem(SESSION_HINT_KEY, '1');
    userApi.refreshTokenAPICall.mockImplementation((ok, err) => err(new ApiError('Not logged in.', { status: 401 })));
    const { result } = setup();
    await waitFor(() => expect(result.current.initializing).toBe(false));
    expect(result.current.profile).toBeNull();
    expect(localStorage.getItem(SESSION_HINT_KEY)).toBeNull();
  });

  test('a network failure keeps the hint for the next attempt', async () => {
    localStorage.setItem(SESSION_HINT_KEY, '1');
    userApi.refreshTokenAPICall.mockImplementation((ok, err) => err(new ApiError('offline', { status: 0 })));
    const { result } = setup();
    await waitFor(() => expect(result.current.initializing).toBe(false));
    expect(result.current.profile).toBeNull();
    expect(localStorage.getItem(SESSION_HINT_KEY)).toBe('1');
  });

  test('the legacy sessionStorage token is deleted', () => {
    sessionStorage.setItem('coreSyncProfile', JSON.stringify({ profile: PROFILE }));
    setup();
    expect(sessionStorage.getItem('coreSyncProfile')).toBeNull();
  });
});

describe('login flows', () => {
  test.each([
    ['login', 'loginAPICall', (auth, ok, err) => auth.login('ada@example.com', 'pw', ok, err), ['ada@example.com', 'pw']],
    ['loginWithGoogle', 'loginWithGoogleAPICall', (auth, ok, err) => auth.loginWithGoogle({ credential: 'c' }, ok, err), [{ credential: 'c' }]],
    ['signup', 'signupAPICall', (auth, ok, err) => auth.signup({ email: 'e' }, ok, err), [{ email: 'e' }]],
  ])('%s keeps the session in memory only', (name, apiFn, call, args) => {
    const profile = profileWith(jwt());
    userApi[apiFn].mockImplementation((...a) => a[a.length - 2](profile));
    const { result } = setup();
    const ok = vi.fn();
    act(() => call(result.current, ok, vi.fn()));
    expect(userApi[apiFn]).toHaveBeenCalledWith(...args, expect.any(Function), expect.any(Function));
    expect(result.current.profile).toEqual(profile);
    expect(localStorage.getItem(SESSION_HINT_KEY)).toBe('1');
    expectNothingSecretStored(profile.token);
    expect(ok).toHaveBeenCalledWith(profile);
  });

  test('[I-05.22] the "Remember me" choice reaches the API call', () => {
    const profile = profileWith(jwt());
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profile));
    const { result } = setup();
    act(() => result.current.login('ada@example.com', 'pw', vi.fn(), vi.fn(), { remember: false }));
    expect(userApi.loginAPICall).toHaveBeenCalledWith('ada@example.com', 'pw', expect.any(Function), expect.any(Function),
      { remember: false });
    expect(result.current.profile).toEqual(profile);
  });

  test.each([
    ['login', 'loginAPICall', (auth, err) => auth.login('a', 'b', vi.fn(), err)],
    ['loginWithGoogle', 'loginWithGoogleAPICall', (auth, err) => auth.loginWithGoogle({}, vi.fn(), err)],
    ['signup', 'signupAPICall', (auth, err) => auth.signup({}, vi.fn(), err)],
  ])('%s forwards errors without a session', (name, apiFn, call) => {
    const error = new ApiError('Invalid credentials.', { status: 401 });
    userApi[apiFn].mockImplementation((...a) => a[a.length - 1](error));
    const { result } = setup();
    const err = vi.fn();
    act(() => call(result.current, err));
    expect(err).toHaveBeenCalledWith(error);
    expect(result.current.profile).toBeNull();
    expect(localStorage.getItem(SESSION_HINT_KEY)).toBeNull();
  });

  test('[FE-08] never logs the Google ID token to the console', () => {
    userApi.loginWithGoogleAPICall.mockImplementation(() => {});
    const { result } = setup();
    act(() => result.current.loginWithGoogle({ credential: 'secret-id-token' }, vi.fn(), vi.fn()));
    expect(console.log).not.toHaveBeenCalled();
  });
});

describe('access-token refresh', () => {
  function loggedIn(profile) {
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profile));
    const hook = setup();
    act(() => hook.result.current.login('a', 'b', vi.fn(), vi.fn()));
    return hook;
  }

  test('refreshes REFRESH_MARGIN before expiry via the cookie, then re-arms', () => {
    vi.useFakeTimers();
    const first = profileWith(jwt(15));
    const second = profileWith(jwt(15));
    userApi.refreshTokenAPICall.mockImplementation((ok) => ok(second));
    const { result } = loggedIn(first);

    act(() => { vi.advanceTimersByTime(15 * MINUTE - REFRESH_MARGIN - 1000); });
    expect(userApi.refreshTokenAPICall).not.toHaveBeenCalled();
    act(() => { vi.advanceTimersByTime(2000); });
    expect(userApi.refreshTokenAPICall).toHaveBeenCalledTimes(1);
    expect(result.current.profile.token).toBe(second.token);

    act(() => { vi.advanceTimersByTime(15 * MINUTE); });
    expect(userApi.refreshTokenAPICall).toHaveBeenCalledTimes(2);
  });

  test('a rejected refresh (401/403) ends the session; network errors keep it', () => {
    vi.useFakeTimers();
    const { result } = loggedIn(profileWith(jwt(3)));
    userApi.refreshTokenAPICall.mockImplementationOnce((ok, err) => err(new ApiError('offline', { status: 0 })));
    act(() => { vi.advanceTimersByTime(MINUTE + 1000); });
    expect(result.current.profile).not.toBeNull();

    userApi.refreshTokenAPICall.mockImplementationOnce((ok, err) => err(new ApiError('revoked', { status: 401 })));
    act(() => { window.dispatchEvent(new Event('focus')); });
    expect(result.current.profile).toBeNull();
  });

  test('focus refreshes a token that is about to expire, not a fresh one', () => {
    const { result } = loggedIn(profileWith(jwt(14)));
    act(() => { window.dispatchEvent(new Event('focus')); });
    expect(userApi.refreshTokenAPICall).not.toHaveBeenCalled();

    const fresh = profileWith(jwt(15));
    userApi.refreshTokenAPICall.mockImplementation((ok) => ok(fresh));
    vi.spyOn(Date, 'now').mockReturnValue(Date.now() + 13 * MINUTE);
    act(() => { window.dispatchEvent(new Event('focus')); });
    Date.now.mockRestore();
    expect(result.current.profile.token).toBe(fresh.token);
  });

  test('focus without a session does nothing', () => {
    setup();
    act(() => { window.dispatchEvent(new Event('focus')); });
    expect(userApi.refreshTokenAPICall).not.toHaveBeenCalled();
  });
});

describe('logout', () => {
  test('ends the server session (cookie) and clears memory and the hint', () => {
    vi.useFakeTimers();
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profileWith(jwt())));
    const { result } = setup();
    act(() => result.current.login('a', 'b', vi.fn(), vi.fn()));
    const cb = vi.fn();
    act(() => result.current.logout(cb));
    expect(userApi.logoutAPICall).toHaveBeenCalledWith(expect.any(Function), expect.any(Function));
    expect(userApi.logoutAllAPICall).not.toHaveBeenCalled();
    expect(result.current.profile).toBeNull();
    expect(localStorage.getItem(SESSION_HINT_KEY)).toBeNull();
    expect(cb).toHaveBeenCalled();
    act(() => { vi.advanceTimersByTime(60 * MINUTE); });
    expect(userApi.refreshTokenAPICall).not.toHaveBeenCalled();
  });

  test('logout everywhere uses the access token', () => {
    const profile = profileWith(jwt());
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profile));
    const { result } = setup();
    act(() => result.current.login('a', 'b', vi.fn(), vi.fn()));
    act(() => result.current.logout(undefined, { everywhere: true }));
    expect(userApi.logoutAllAPICall).toHaveBeenCalledWith(profile.token, expect.any(Function), expect.any(Function));
    expect(result.current.profile).toBeNull();
  });

  test('any 401 from an authenticated API call logs the user out', async () => {
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profileWith(jwt())));
    const { result } = setup();
    act(() => result.current.login('a', 'b', vi.fn(), vi.fn()));
    fetch.mockReturnValue(jsonResponse({ error: 'Unauthorized', message: 'revoked' }, { ok: false, status: 401 }));
    await act(async () => {
      await request('GET', '/users/u1/values', { token: 'x' }).catch(() => {});
    });
    expect(result.current.profile).toBeNull();
  });
});

describe('other tabs', () => {
  const storageEvent = (newValue) => new StorageEvent('storage', { key: SESSION_HINT_KEY, newValue });

  test('logout in another tab logs out this one', () => {
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profileWith(jwt())));
    const { result } = setup();
    act(() => result.current.login('a', 'b', vi.fn(), vi.fn()));
    act(() => { window.dispatchEvent(storageEvent(null)); });
    expect(result.current.profile).toBeNull();
    expect(userApi.logoutAPICall).not.toHaveBeenCalled(); // the other tab already did it
  });

  test('login in another tab restores the session here', () => {
    const profile = profileWith(jwt());
    userApi.refreshTokenAPICall.mockImplementation((ok) => ok(profile));
    const { result } = setup();
    act(() => { window.dispatchEvent(storageEvent('1')); });
    expect(result.current.profile).toEqual(profile);
  });

  test('unrelated storage keys are ignored', () => {
    const { result } = setup();
    act(() => { window.dispatchEvent(new StorageEvent('storage', { key: 'other', newValue: '1' })); });
    expect(userApi.refreshTokenAPICall).not.toHaveBeenCalled();
    expect(result.current.profile).toBeNull();
  });
});

describe('updateProfile', () => {
  test('[FE-08] keeps the token and updates state', () => {
    const profile = profileWith(jwt());
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profile));
    userApi.profileUpdateAPICall.mockImplementation((id, token, update, ok) => ok({ ...profile, name: 'New', token: undefined }));
    const { result } = setup();
    act(() => result.current.login('a', 'b', vi.fn(), vi.fn()));
    const ok = vi.fn();
    act(() => result.current.updateProfile('u1', profile.token, { name: 'New' }, ok, vi.fn()));
    expect(result.current.profile).toMatchObject({ name: 'New', token: profile.token });
    expect(ok).toHaveBeenCalledWith(expect.objectContaining({ name: 'New' }));
    expectNothingSecretStored(profile.token);
  });

  test('propagates errors', () => {
    userApi.profileUpdateAPICall.mockImplementation((id, token, update, ok, err) => err({ message: 'bad' }));
    const { result } = setup();
    const err = vi.fn();
    act(() => result.current.updateProfile('u1', 't', {}, vi.fn(), err));
    expect(err).toHaveBeenCalledWith({ message: 'bad' });
  });

  test('setProfile stores a full profile, and null clears it', () => {
    const { result } = setup();
    const profile = profileWith(jwt());
    act(() => result.current.setProfile(profile));
    expect(result.current.profile).toEqual(profile);
    act(() => result.current.setProfile(null));
    expect(result.current.profile).toBeNull();
  });

  test('web storage being unavailable does not break login', () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    userApi.loginAPICall.mockImplementation((e, p, ok) => ok(profileWith(jwt())));
    const { result } = setup();
    act(() => result.current.login('a', 'b', vi.fn(), vi.fn()));
    expect(result.current.profile).not.toBeNull();
    setItem.mockRestore();
  });
});
