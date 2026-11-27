import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, render, renderHook, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AuthProvider, OFFLINE_PROFILE_KEY, SESSION_HINT_KEY, useAuth } from '../../context/AuthContext';
import OfflineBanner from '../../components/shell/OfflineBanner';
import InstallPrompt, { DISMISSED_KEY, VISITS_KEY } from '../../components/shell/InstallPrompt';
import * as userApi from '../../util/api/user.api';
import { ApiError } from '../../util/api/client';
import { PROFILE } from '../../test-utils';

vi.mock('../../util/api/user.api');

const ROOT = resolve(__dirname, '../../..');
const setOnline = (value) => {
  Object.defineProperty(window.navigator, 'onLine', { configurable: true, get: () => value });
  window.dispatchEvent(new Event(value ? 'online' : 'offline'));
};

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  setOnline(true);
});

describe('offline start (I-04.24)', () => {
  const wrapper = ({ children }) => <AuthProvider>{children}</AuthProvider>;

  test('signing in keeps only id, name and language for offline use; no token or email', async () => {
    userApi.loginAPICall.mockImplementation((email, password, ok) => ok({ ...PROFILE, token: 'secret-token' }));
    const { result } = renderHook(() => useAuth(), { wrapper });
    await act(async () => { await new Promise((done) => result.current.login('a@example.com', 'pw', done, done)); });
    const saved = JSON.parse(localStorage.getItem(OFFLINE_PROFILE_KEY));
    expect(saved).toEqual({ _id: PROFILE._id, name: PROFILE.name, language: PROFILE.language });
    expect(localStorage.getItem(OFFLINE_PROFILE_KEY)).not.toContain('secret-token');
  });

  test('no network on reload: read-only session from the saved profile; back online refreshes', async () => {
    localStorage.setItem(SESSION_HINT_KEY, '1');
    localStorage.setItem(OFFLINE_PROFILE_KEY, JSON.stringify({ _id: 'u1', name: 'Ada' }));
    userApi.refreshTokenAPICall.mockImplementation((ok, err) => err(new ApiError('offline', { status: 0 })));
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.initializing).toBe(false));
    expect(result.current.profile).toEqual({ _id: 'u1', name: 'Ada', token: null, offline: true });
    userApi.refreshTokenAPICall.mockImplementation((ok) => ok({ ...PROFILE, token: 'fresh' }));
    act(() => setOnline(true));
    await waitFor(() => expect(result.current.profile.token).toBe('fresh'));
  });

  test('a rejected session clears the saved profile', async () => {
    localStorage.setItem(SESSION_HINT_KEY, '1');
    localStorage.setItem(OFFLINE_PROFILE_KEY, JSON.stringify({ _id: 'u1', name: 'Ada' }));
    userApi.refreshTokenAPICall.mockImplementation((ok, err) => err(new ApiError('Not logged in.', { status: 401 })));
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.initializing).toBe(false));
    expect(result.current.profile).toBeNull();
    expect(localStorage.getItem(OFFLINE_PROFILE_KEY)).toBeNull();
  });
});

describe('offline banner and install prompt', () => {
  test('the banner shows while offline', () => {
    render(<AuthProvider><OfflineBanner /></AuthProvider>);
    expect(screen.queryByRole('status')).toBeNull();
    act(() => setOnline(false));
    expect(screen.getByRole('status')).toHaveTextContent("You're offline.");
  });

  test('the install prompt waits for the third visit and "Not now" is remembered', async () => {
    const fire = () => {
      const event = new Event('beforeinstallprompt');
      event.prompt = vi.fn();
      event.userChoice = Promise.resolve({ outcome: 'accepted' });
      act(() => { window.dispatchEvent(event); });
      return event;
    };
    const first = render(<InstallPrompt />);
    fire();
    expect(screen.queryByRole('region', { name: 'Install CoreSync' })).toBeNull();     // visit 1
    first.unmount();
    localStorage.setItem(VISITS_KEY, '2');
    const third = render(<InstallPrompt />);
    const event = fire();
    userEvent.click(screen.getByRole('button', { name: 'Install' }));
    expect(event.prompt).toHaveBeenCalled();
    await waitFor(() => expect(localStorage.getItem(DISMISSED_KEY)).toBe('1'));
    third.unmount();
    render(<InstallPrompt />);
    fire();
    expect(screen.queryByRole('region', { name: 'Install CoreSync' })).toBeNull();     // installed / dismissed
  });
});

describe('service worker (public/sw.js)', () => {
  function loadWorker(api = 'https://api.example') {
    const listeners = {};
    const stores = {};
    const cache = (name) => {
      stores[name] = stores[name] || new Map();
      const map = stores[name];
      const key = (r) => (typeof r === 'string' ? r : r.url);
      return {
        match: async (r) => map.get(key(r)), put: async (r, res) => { map.set(key(r), res); },
        addAll: async (urls) => urls.forEach((u) => map.set(u, { ok: true, url: u })),
      };
    };
    const self = {
      location: new URL(`https://coresync.example/sw.js?api=${encodeURIComponent(api)}`),
      addEventListener: (type, fn) => { listeners[type] = fn; },
      skipWaiting: vi.fn(), clients: { claim: vi.fn() },
    };
    const caches = { open: async (n) => cache(n), keys: async () => Object.keys(stores), delete: async (n) => delete stores[n] };
    const fetchMock = vi.fn();
    // eslint-disable-next-line no-new-func
    new Function('self', 'caches', 'fetch', readFileSync(resolve(ROOT, 'public/sw.js'), 'utf8'))(self, caches, fetchMock);
    const request = (url, extra = {}) => ({ url, method: 'GET', mode: 'cors', clone() { return this; }, ...extra });
    const handle = (req) => {
      let responded = null;
      listeners.fetch({ request: req, respondWith: (p) => { responded = p; } });
      return responded;
    };
    return { listeners, stores, fetchMock, request, handle };
  }

  test('Today data: network first, the cached copy when offline; other API calls and writes pass through', async () => {
    const sw = loadWorker();
    const url = 'https://api.example/users/u1/actions/due-today';
    sw.fetchMock.mockResolvedValueOnce({ ok: true, clone() { return this; }, body: 'fresh' });
    expect((await sw.handle(sw.request(url))).body).toBe('fresh');
    sw.fetchMock.mockRejectedValueOnce(new TypeError('offline'));
    expect((await sw.handle(sw.request(url))).body).toBe('fresh');                    // from the cache
    expect(sw.handle(sw.request('https://api.example/users/u1/profile'))).toBeNull();
    expect(sw.handle(sw.request(url, { method: 'POST' }))).toBeNull();
    expect(sw.handle(sw.request('https://elsewhere.example/users/u1/values'))).toBeNull();
  });

  test('navigations fall back to the cached shell; logout clears the data cache', async () => {
    const sw = loadWorker();
    await new Promise((done) => sw.listeners.install({ waitUntil: (p) => p.then(done) }));
    sw.fetchMock.mockRejectedValue(new TypeError('offline'));
    const page = await sw.handle(sw.request('https://coresync.example/app/values', { mode: 'navigate' }));
    expect(page.url).toBe('/');
    sw.stores['coresync-data-v1'] = new Map([['x', {}]]);
    await new Promise((done) => sw.listeners.message({ data: { type: 'clear-data' }, waitUntil: (p) => Promise.resolve(p).then(done) }));
    expect(sw.stores['coresync-data-v1']).toBeUndefined();
  });

  test('the manifest is installable: start URL, standalone, 192 and 512 px icons incl. maskable', () => {
    const manifest = JSON.parse(readFileSync(resolve(ROOT, 'public/manifest.json'), 'utf8'));
    expect(manifest).toMatchObject({ id: '/', start_url: '/app', scope: '/', display: 'standalone' });
    const sizes = manifest.icons.map((i) => `${i.sizes}${i.purpose === 'maskable' ? '-m' : ''}`);
    expect(sizes).toEqual(expect.arrayContaining(['192x192', '512x512', '192x192-m', '512x512-m']));
  });
});
