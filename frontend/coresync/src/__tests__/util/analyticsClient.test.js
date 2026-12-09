import {
  ANON_KEY, ENDPOINT, FLUSH_INTERVAL, MAX_BATCH, anonymousId, flush, resetAnalytics, setAnalyticsContext, trackEvent,
} from '../../analytics/client';
import { setCookieConsent } from '../../privacy/cookieConsent';

function sent(call = 0) {
  const [url, init] = global.fetch.mock.calls[call];
  return { url, init, body: JSON.parse(init.body) };
}

describe('analytics client (I-14.03)', () => {
  beforeEach(() => {
    resetAnalytics();
    sessionStorage.clear();
    localStorage.clear();
    setCookieConsent({ analytics: true });
    vi.useFakeTimers();
    global.fetch = vi.fn(() => Promise.resolve({ ok: true }));
  });
  afterEach(() => vi.useRealTimers());

  it('batches events and flushes after the interval', () => {
    setAnalyticsContext({ locale: 'es', theme: 'dark' });
    trackEvent('onboarding_step_viewed', { step: 'values' });
    trackEvent('theme_changed', { theme: 'dark' });
    expect(global.fetch).not.toHaveBeenCalled();
    vi.advanceTimersByTime(FLUSH_INTERVAL);
    expect(global.fetch).toHaveBeenCalledTimes(1);
    const { url, init, body } = sent();
    expect(url).toBe(`http://api.test${ENDPOINT}`);
    expect(init.keepalive).toBe(true);
    expect(init.credentials).toBe('omit');
    expect(body).toEqual({
      anonymous_id: sessionStorage.getItem(ANON_KEY),
      locale: 'es',
      theme: 'dark',
      events: [{ name: 'onboarding_step_viewed', props: { step: 'values' } },
        { name: 'theme_changed', props: { theme: 'dark' } }],
    });
  });

  it('flushes immediately when a batch is full', () => {
    for (let i = 0; i < MAX_BATCH; i += 1) trackEvent('theme_changed', { theme: 'light' });
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(sent().body.events).toHaveLength(MAX_BATCH);
  });

  it('flushes when the page is hidden', () => {
    trackEvent('report_viewed', { section: 'summary' });
    Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
    expect(global.fetch).toHaveBeenCalledTimes(1);
    Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
    trackEvent('report_viewed', { section: 'wins' });
    window.dispatchEvent(new Event('pagehide'));
    expect(global.fetch).toHaveBeenCalledTimes(2);
  });

  it('rejects invalid events in development', () => {
    expect(() => trackEvent('user_signed_up', { method: 'password' })).toThrow(/server event/);
    expect(() => trackEvent('suggestion_shown', { title: 'x' })).toThrow(/unknown properties/);
    expect(flush()).toBe(false);
  });

  it('stores nothing without analytics consent: the id lasts one page load (SF-039)', () => {
    setCookieConsent({ analytics: false });
    const id = anonymousId();
    expect(sessionStorage.getItem(ANON_KEY)).toBeNull();
    expect(anonymousId()).toBe(id);
    resetAnalytics();
    expect(anonymousId()).not.toBe(id);
  });

  it('forgets the stored id when analytics consent is withdrawn', () => {
    anonymousId();
    expect(sessionStorage.getItem(ANON_KEY)).not.toBeNull();
    setCookieConsent({ analytics: false });
    expect(sessionStorage.getItem(ANON_KEY)).toBeNull();
  });

  it('keeps one anonymous id per browser session', () => {
    const id = anonymousId();
    expect(id).toMatch(/^[A-Za-z0-9-]{8,64}$/);
    expect(anonymousId()).toBe(id);
    sessionStorage.clear();
    expect(anonymousId()).not.toBe(id);
  });

  it('never throws when fetch fails', () => {
    global.fetch = vi.fn(() => { throw new Error('offline'); });
    trackEvent('theme_changed', { theme: 'dark' });
    expect(() => flush()).not.toThrow();
  });
});

describe('identified analytics (I-14.05)', () => {
  beforeEach(() => {
    resetAnalytics();
    global.fetch = vi.fn(() => Promise.resolve({ ok: true }));
  });

  it('sends the token only after consent was handed over', async () => {
    const { setAnalyticsUser } = await import('../../analytics/client');
    trackEvent('theme_changed', { theme: 'dark' });
    flush();
    expect(sent(0).init.headers.Authorization).toBeUndefined();
    setAnalyticsUser('tok');
    trackEvent('theme_changed', { theme: 'light' });
    flush();
    expect(sent(1).init.headers.Authorization).toBe('Bearer tok');
    setAnalyticsUser(null);
    trackEvent('theme_changed', { theme: 'system' });
    flush();
    expect(sent(2).init.headers.Authorization).toBeUndefined();
  });
});
