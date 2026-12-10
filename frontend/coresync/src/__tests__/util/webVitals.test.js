import { setCookieConsent, COOKIE_CONSENT_KEY } from '../../privacy/cookieConsent';
import {
  ENDPOINT, ROUTE_GROUPS, flushWebVitals, installWebVitals, resetWebVitals, routeGroup, startWebVitals,
} from '../../util/webVitals';

function fakeLibrary() {
  const callbacks = {};
  const lib = {};
  ['LCP', 'INP', 'CLS', 'TTFB'].forEach((name) => {
    lib[`on${name}`] = vi.fn((cb) => { callbacks[name] = cb; });
  });
  return { lib, callbacks, report: (name, value) => callbacks[name]({ name, value }) };
}

function hide() {
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
  document.dispatchEvent(new Event('visibilitychange'));
}

describe('webVitals (OB-22)', () => {
  let fake;
  let load;

  beforeEach(() => {
    resetWebVitals();
    localStorage.removeItem(COOKIE_CONSENT_KEY);
    global.fetch = vi.fn(() => Promise.resolve({ ok: true }));
    window.history.pushState({}, '', '/app/goals/6650f0c1?token=secret#x');
    fake = fakeLibrary();
    load = vi.fn(() => Promise.resolve(fake.lib));
  });

  afterEach(() => {
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
  });

  it('maps paths to a closed list of sections, never the path itself', () => {
    expect(routeGroup('/app')).toBe('today');
    expect(routeGroup('/app/values/abc')).toBe('values');
    expect(routeGroup('/app/goals/abc')).toBe('goal');
    expect(routeGroup('/app/community/chat/xyz')).toBe('community');
    expect(routeGroup('/settings/privacy')).toBe('settings');
    expect(routeGroup('/help/getting-started')).toBe('info');
    expect(routeGroup('/admin/kpis')).toBe('admin');
    expect(routeGroup('/reset-password')).toBe('landing');
    expect(routeGroup('/no/such/page')).toBeNull();
    ['/', '/app/map', '/app/report/history', '/app/review', '/app/welcome', '/privacy']
      .forEach((p) => expect(ROUTE_GROUPS).toContain(routeGroup(p)));
  });

  it('without analytics consent loads nothing and sends nothing', async () => {
    expect(await startWebVitals({ load, random: () => 0 })).toBe(false);
    setCookieConsent({ analytics: false, media: true });
    expect(await startWebVitals({ load, random: () => 0 })).toBe(false);
    hide();
    expect(load).not.toHaveBeenCalled();
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it('page views outside the sample load nothing', async () => {
    setCookieConsent({ analytics: true });
    expect(await startWebVitals({ load, random: () => 0.9, sampleRate: 0.25 })).toBe(false);
    expect(load).not.toHaveBeenCalled();
  });

  it('sends the section and the values once per page view when the page is hidden, without credentials', async () => {
    setCookieConsent({ analytics: true });
    expect(await startWebVitals({ load, random: () => 0 })).toBe(true);
    fake.report('TTFB', 310.5);
    fake.report('LCP', 1800);
    fake.report('CLS', 0.04);
    hide();
    expect(global.fetch).toHaveBeenCalledTimes(1);
    const [url, init] = global.fetch.mock.calls[0];
    expect(url).toBe(`http://api.test${ENDPOINT}`);
    expect(init).toMatchObject({ method: 'POST', credentials: 'omit', keepalive: true });
    expect(JSON.parse(init.body)).toEqual({ route_group: 'goal', metrics: { TTFB: 310.5, LCP: 1800, CLS: 0.04 } });
    expect(init.body).not.toContain('6650f0c1');
    expect(init.body).not.toContain('token');

    fake.report('CLS', 0.09);      // already sent: not again
    fake.report('INP', 120);       // new: goes with the next hide
    hide();
    expect(global.fetch).toHaveBeenCalledTimes(2);
    expect(JSON.parse(global.fetch.mock.calls[1][1].body).metrics).toEqual({ INP: 120 });
  });

  it('starts when consent is given later and stops sending when it is withdrawn', async () => {
    const off = installWebVitals({ load, random: () => 0 });
    expect(load).not.toHaveBeenCalled();
    setCookieConsent({ analytics: true });
    await vi.waitFor(() => expect(load).toHaveBeenCalledTimes(1));
    await vi.waitFor(() => expect(fake.lib.onLCP).toHaveBeenCalled());
    fake.report('LCP', 900);
    setCookieConsent({ analytics: false });
    expect(flushWebVitals()).toBe(false);
    expect(global.fetch).not.toHaveBeenCalled();
    off();
  });

  it('does not report on not-found pages', async () => {
    setCookieConsent({ analytics: true });
    window.history.pushState({}, '', '/definitely/not/a/route');
    expect(await startWebVitals({ load, random: () => 0 })).toBe(false);
    expect(load).not.toHaveBeenCalled();
  });

  it('ignores bad values, sends nothing when nothing is pending and never throws', async () => {
    setCookieConsent({ analytics: true });
    expect(await startWebVitals({ load, random: () => 0 })).toBe(true);
    expect(await startWebVitals({ load, random: () => 0 })).toBe(false);      // once per page load
    fake.report('LCP', NaN);
    fake.callbacks.LCP({ name: 'FCP', value: 100 });     // a metric we don't send
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
    document.dispatchEvent(new Event('visibilitychange'));
    expect(flushWebVitals()).toBe(false);
    fake.report('TTFB', 200);
    global.fetch = vi.fn(() => { throw new Error('offline'); });
    expect(flushWebVitals()).toBe(false);
    expect(flushWebVitals()).toBe(false);      // counted as sent: no retry storm
  });

  it('flushes on pagehide and survives a failing library load', async () => {
    setCookieConsent({ analytics: true });
    expect(await startWebVitals({ load: () => Promise.reject(new Error('chunk')), random: () => 0 })).toBe(false);
    resetWebVitals();
    expect(await startWebVitals({ load, random: () => 0 })).toBe(true);
    fake.report('LCP', 700);
    window.dispatchEvent(new Event('pagehide'));
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(flushWebVitals()).toBe(false);
  });

  it('reads the sample rate from the build and falls back to 25 % on a bad value', async () => {
    for (const [raw, expected] of [['1', 1], ['0', 0], ['2', 0.25], ['abc', 0.25]]) {
      vi.resetModules();
      vi.stubEnv('VITE_WEB_VITALS_SAMPLE_RATE', raw);
      const mod = await import('../../util/webVitals');
      expect(mod.SAMPLE_RATE).toBe(expected);
    }
    vi.unstubAllEnvs();
  });

  it('uses the current location and the real library by default', async () => {
    setCookieConsent({ analytics: true });
    window.history.pushState({}, '', '/app');
    expect(await startWebVitals({ random: () => 0 })).toBe(true);
    expect(routeGroup('')).toBe('landing');
  });
});
