import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import NotificationSettings, { NOTIFICATION_TYPES } from '../../components/NotificationSettings';
import PushOffer from '../../components/shell/PushOffer';
import { useAuth } from '../../context/AuthContext';
import { apiCall } from '../../util/api/typed';
import { getNotificationPreferencesAPICall, updateNotificationPreferencesAPICall } from '../../util/api/inbox.api';
import { isPushOn, pushSupport, reminderSet, syncPush } from '../../util/push';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/typed', () => ({ apiCall: vi.fn() }));
vi.mock('../../util/api/inbox.api', () => ({ getNotificationPreferencesAPICall: vi.fn(), updateNotificationPreferencesAPICall: vi.fn() }));

const PROFILE = { _id: 'u1', token: 't' };
const KEY = 'AQID';                                            // bytes 1, 2, 3
const ENDPOINT = 'https://fcm.googleapis.com/fcm/send/x';
let browser;
let serverKey;
let apiCalls;

/** A browser with (or without) push, whose dialog answers `answer`. */
function installBrowser({ answer = 'granted', permission = 'default', push = true } = {}) {
  const listeners = {};
  let subscription = null;
  const make = (applicationServerKey) => ({
    options: { applicationServerKey: applicationServerKey.buffer }, toJSON: () => ({ endpoint: ENDPOINT, keys: { p256dh: 'p', auth: 'a' } }),
    unsubscribe: vi.fn(async () => { subscription = null; return true; }),
  });
  browser = {
    listeners,
    subscribe: vi.fn(async ({ applicationServerKey }) => { subscription = make(applicationServerKey); return subscription; }),
    current: () => subscription,
  };
  const pushManager = { getSubscription: async () => subscription, subscribe: browser.subscribe };
  Object.defineProperty(navigator, 'serviceWorker', { configurable: true, value: {
    getRegistration: async () => ({ pushManager }),
    addEventListener: (type, fn) => { listeners[type] = fn; }, removeEventListener: vi.fn(),
  } });
  if (push) window.PushManager = function PushManager() {}; else delete window.PushManager;
  window.Notification = { permission, requestPermission: vi.fn(async () => { window.Notification.permission = answer; return answer; }) };
}

const asIphone = () => vi.spyOn(navigator, 'userAgent', 'get').mockReturnValue('Mozilla/5.0 (iPhone; CPU iPhone OS 19_0)');
const renderOffer = () => render(
  <MemoryRouter initialEntries={['/app']}><FeedbackProvider><PushOffer />
    <Routes><Route path="/app" element={<p>Today</p>} /><Route path="/app/report" element={<p>Report</p>} /></Routes>
  </FeedbackProvider></MemoryRouter>);
const offer = () => screen.queryByRole('region', { name: 'Browser notifications' });
const posts = () => apiCalls.filter(([method]) => method === 'post');

beforeEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
  serverKey = KEY;
  apiCalls = [];
  installBrowser();
  useAuth.mockReturnValue({ profile: PROFILE });
  apiCall.mockImplementation(async (method, path, options) => {
    apiCalls.push([method, path, options]);
    if (path === '/api/v1/push/config') return { enabled: !!serverKey, public_key: serverKey };
    return method === 'post' ? { _id: 'd1' } : null;
  });
  const prefs = { types: Object.fromEntries(NOTIFICATION_TYPES.map((t) => [t, { in_app: true, push: true, email: 'off' }])), quiet_hours: null, morning_summary: null };
  getNotificationPreferencesAPICall.mockImplementation((id, token, ok) => ok(prefs));
});
afterEach(() => { delete window.PushManager; delete window.Notification; delete navigator.serviceWorker; });

describe('the offer after the first reminder', () => {
  test('nothing before a reminder; then the app asks, and only a tap opens the browser dialog', async () => {
    const { container } = renderOffer();
    expect(offer()).toBeNull();
    act(() => reminderSet());
    await waitFor(() => expect(offer()).toBeInTheDocument());
    expect(window.Notification.requestPermission).not.toHaveBeenCalled();
    expect(await axeViolations(container)).toEqual([]);
    userEvent.click(screen.getByRole('button', { name: 'Turn on' }));
    expect(await screen.findByText('Notifications are on in this browser.')).toBeInTheDocument();
    expect(offer()).toBeNull();
    expect([...browser.subscribe.mock.calls[0][0].applicationServerKey]).toEqual([1, 2, 3]);
    expect(posts()[0][2]).toMatchObject({ path: { user_id: 'u1' }, token: 't', body: { platform: 'web', token: ENDPOINT, keys: { p256dh: 'p', auth: 'a' } } });
    expect(isPushOn(PROFILE)).toBe(true);
    expect(isPushOn({ _id: 'u2' })).toBe(false);               // another account here doesn't inherit it
  });

  test('"Not now" is remembered; a refusal in the browser is explained', async () => {
    const first = renderOffer();
    act(() => reminderSet());
    userEvent.click(await screen.findByRole('button', { name: 'Not now' }));
    first.unmount();
    act(() => reminderSet());
    renderOffer();
    await act(async () => {});
    expect(offer()).toBeNull();
    localStorage.clear();
    installBrowser({ answer: 'denied' });
    act(() => reminderSet());
    userEvent.click(await screen.findByRole('button', { name: 'Turn on' }));
    expect(await screen.findByText(/Your browser didn't allow notifications/)).toBeInTheDocument();
    expect(browser.subscribe).not.toHaveBeenCalled();
  });

  test('not offered while the server has no key', async () => {
    serverKey = null;
    renderOffer();
    act(() => reminderSet());
    await waitFor(() => expect(apiCalls).toHaveLength(1));
    expect(offer()).toBeNull();
  });

  test('iPhone in the browser: add to the Home Screen first, no "Turn on"', async () => {
    installBrowser({ push: false });
    asIphone();
    renderOffer();
    act(() => reminderSet());
    expect(await screen.findByText(/first add CoreSync to your Home Screen/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Turn on' })).toBeNull();
    userEvent.click(screen.getByRole('button', { name: 'Got it' }));
    expect(offer()).toBeNull();
  });

  test('a notification tapped while the app is open routes without a reload', async () => {
    renderOffer();
    act(() => browser.listeners.message({ data: { type: 'open-url', url: '/app/report' } }));
    expect(await screen.findByText('Report')).toBeInTheDocument();
  });
});

describe('keeping the browser registered', () => {
  test('on start only where it is on; a new server key makes a new subscription', async () => {
    await syncPush(PROFILE);
    expect(apiCalls).toEqual([]);
    localStorage.setItem('coresync.push', JSON.stringify({ user: 'u1', device: 'd0' }));
    window.Notification.permission = 'granted';
    await syncPush(PROFILE);
    await syncPush(PROFILE);
    expect(browser.subscribe).toHaveBeenCalledTimes(1);
    expect(posts()).toHaveLength(2);
    const old = browser.current();
    serverKey = 'BAUG';
    await syncPush(PROFILE);
    expect(old.unsubscribe).toHaveBeenCalled();
    expect(browser.subscribe).toHaveBeenCalledTimes(2);
  });

  test('support: blocked in the browser, unsupported', () => {
    installBrowser({ permission: 'denied' });
    expect(pushSupport()).toBe('blocked');
    installBrowser({ push: false });
    expect(pushSupport()).toBe('unsupported');
  });
});

describe('Settings › Notifications', () => {
  test('the switch turns it on and off here; the Browser column saves per type', async () => {
    const { container } = render(<NotificationSettings />);
    const here = await screen.findByLabelText('Notifications in this browser');
    expect(here).not.toBeChecked();
    userEvent.click(here);
    await waitFor(() => expect(here).toBeChecked());
    expect(await axeViolations(container)).toEqual([]);
    userEvent.click(screen.getByLabelText('Chat messages in the browser'));
    expect(updateNotificationPreferencesAPICall.mock.calls.at(-1)[2]).toEqual({ types: { 'message.received': { push: false } } });
    userEvent.click(here);
    await waitFor(() => expect(here).not.toBeChecked());
    expect(apiCalls.at(-1)).toMatchObject(['delete', '/api/v1/users/{user_id}/devices/{device_id}', { path: { user_id: 'u1', device_id: 'd1' } }]);
    expect(browser.current()).toBeNull();
  });

  test('no key on the server: no switch and no column', async () => {
    serverKey = null;
    render(<NotificationSettings />);
    await screen.findByRole('table');
    await act(async () => {});
    expect(screen.queryByLabelText('Notifications in this browser')).toBeNull();
    expect(screen.queryByRole('columnheader', { name: 'Browser' })).toBeNull();
  });

  test('blocked: says so and stays off; a failure is said', async () => {
    installBrowser({ permission: 'denied' });
    const { unmount } = render(<NotificationSettings />);
    expect(await screen.findByLabelText('Notifications in this browser')).toBeDisabled();
    expect(screen.getByText(/blocked in your browser/)).toBeInTheDocument();
    unmount();
    installBrowser();
    browser.subscribe.mockRejectedValue(new Error('push service down'));
    render(<NotificationSettings />);
    userEvent.click(await screen.findByLabelText('Notifications in this browser'));
    expect(await screen.findByRole('alert')).toHaveTextContent("We couldn't change notifications in this browser.");
    expect(screen.getByLabelText('Notifications in this browser')).not.toBeChecked();
  });
});

describe('service worker', () => {
  function loadWorker(windows = []) {
    const listeners = {};
    const self = {
      location: new URL('https://coresync.example/sw.js'), addEventListener: (type, fn) => { listeners[type] = fn; },
      registration: { showNotification: vi.fn(async () => {}) },
      clients: { matchAll: async () => windows, openWindow: vi.fn(async () => {}) },
    };
    // eslint-disable-next-line no-new-func
    new Function('self', 'caches', 'fetch', readFileSync(resolve(__dirname, '../../../public/sw.js'), 'utf8'))(self, {}, vi.fn());
    const fire = async (type, event) => { let work; listeners[type]({ ...event, waitUntil: (p) => { work = p; } }); await work; };
    const tap = (url) => fire('notificationclick', { notification: { close: vi.fn(), data: { url } } });
    return { self, fire, tap };
  }

  test('shows the message, and something even when it is unreadable', async () => {
    const { self, fire } = loadWorker();
    await fire('push', { data: { json: () => ({ id: 'n1', title: 'CoreSync', body: 'Reminder: Run', url: '/app' }) } });
    expect(self.registration.showNotification).toHaveBeenCalledWith('CoreSync', expect.objectContaining({ body: 'Reminder: Run', tag: 'n1', data: { url: '/app' } }));
    await fire('push', { data: null });
    expect(self.registration.showNotification).toHaveBeenLastCalledWith('CoreSync', expect.objectContaining({ body: '' }));
  });

  test('a tap opens the page: in an open app window, else a new one; never another site', async () => {
    const other = { url: 'https://coresync.example/pricing', focus: vi.fn(), postMessage: vi.fn() };
    const app = { url: 'https://coresync.example/app/values', focus: vi.fn(async () => {}), postMessage: vi.fn() };
    const open = loadWorker([other, app]);
    await open.tap('/app/report/r1?x=1');
    expect(app.focus).toHaveBeenCalled();
    expect(app.postMessage).toHaveBeenCalledWith({ type: 'open-url', url: '/app/report/r1?x=1' });
    expect(open.self.clients.openWindow).not.toHaveBeenCalled();
    const closed = loadWorker([other]);
    await closed.tap('/settings/security');
    await closed.tap('https://evil.example/app');
    await closed.tap('//evil.example/app');
    await closed.tap(undefined);
    expect(closed.self.clients.openWindow.mock.calls.map(([url]) => url)).toEqual(['/settings/security', '/app', '/app', '/app']);
  });
});
