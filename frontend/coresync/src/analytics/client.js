/**
 * Batched client analytics (plans/11 I-14.03).
 *
 *   import { trackEvent } from './analytics/client';
 *   trackEvent('onboarding_step_viewed', { step: 'values' });
 *
 * - Events are validated against the shared schema first (a bad call throws in
 *   development and tests, and is dropped in production).
 * - Queued and sent to `POST /api/v1/events` in batches: every FLUSH_INTERVAL ms,
 *   when MAX_BATCH events are waiting, and when the page is hidden or unloaded
 *   (`fetch` with `keepalive`, so the last batch survives navigation).
 * - The actor is an anonymous id. It's kept in sessionStorage (a new browser
 *   session gets a new id) only when the visitor allowed analytics storage in
 *   the cookie choice (SF-039, `privacy/cookieConsent.js`); otherwise it lives
 *   in memory for one page load and nothing is stored on the device. Only when the
 *   signed-in user turned on analytics consent (Settings › Privacy, I-14.05) does
 *   AuthContext hand over the access token via `setAnalyticsUser`, and batches are
 *   sent with it so the server can attribute them.
 * - No cookies are sent; failures are silent (analytics must never break the app).
 */
import { apiUrl } from '../util/api/client';
import { validateClientEvent } from './events';
import { hasCookieConsent, onCookieConsentChange } from '../privacy/cookieConsent';

export const ENDPOINT = '/api/v1/events';
export const MAX_BATCH = 20;          // server accepts up to 50
export const MAX_QUEUE = 200;         // offline: drop the oldest beyond this
export const FLUSH_INTERVAL = 10000;
export const ANON_KEY = 'coreSyncAnonId';

let queue = [];
let timer = null;
let context = { locale: null, theme: null };
let listening = false;
let userToken = null;

/** Access token of a user who consented to identified analytics, or null (I-14.05). */
export function setAnalyticsUser(token) {
  userToken = token || null;
}

function randomId() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) return crypto.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}

function pageId() {
  if (!context.fallbackId) context.fallbackId = randomId();   // per page load, never stored
  return context.fallbackId;
}

export function anonymousId() {
  if (!hasCookieConsent('analytics')) return pageId();
  try {
    let id = sessionStorage.getItem(ANON_KEY);
    if (!id) {
      id = randomId();
      sessionStorage.setItem(ANON_KEY, id);
    }
    return id;
  } catch (e) {
    return pageId();   // storage blocked
  }
}

// Withdrawing analytics storage forgets the stored id at once.
if (typeof window !== 'undefined') {
  onCookieConsentChange((choice) => {
    if (choice && !choice.analytics) {
      try { sessionStorage.removeItem(ANON_KEY); } catch (e) { /* storage blocked */ }
    }
  });
}

/** Locale/theme sent with every batch (set from the app when they change). */
export function setAnalyticsContext({ locale, theme } = {}) {
  if (locale !== undefined) context.locale = locale;
  if (theme !== undefined) context.theme = theme;
}

export function flush() {
  if (timer) {
    clearTimeout(timer);
    timer = null;
  }
  if (!queue.length) return false;
  const events = queue.slice(0, MAX_BATCH);
  queue = queue.slice(MAX_BATCH);
  try {
    fetch(apiUrl(ENDPOINT), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CoreSync-Client': 'web',
        ...(userToken ? { Authorization: `Bearer ${userToken}` } : {}),
      },
      body: JSON.stringify({
        anonymous_id: anonymousId(), locale: context.locale, theme: context.theme, events,
      }),
      credentials: 'omit',
      keepalive: true,
    }).catch(() => {});
  } catch (e) {
    // never break the app for analytics
  }
  if (queue.length) flush();
  return true;
}

function onHide() {
  if (document.visibilityState === 'hidden') flush();
}

function listen() {
  if (listening || typeof window === 'undefined') return;
  listening = true;
  document.addEventListener('visibilitychange', onHide);
  window.addEventListener('pagehide', flush);
}

export function trackEvent(name, props = {}) {
  let clean;
  try {
    clean = validateClientEvent(name, props);
  } catch (error) {
    if (!import.meta.env.PROD) throw error;
    return false;
  }
  listen();
  queue.push({ name, props: clean });
  if (queue.length > MAX_QUEUE) queue = queue.slice(-MAX_QUEUE);
  if (queue.length >= MAX_BATCH) flush();
  else if (!timer) timer = setTimeout(flush, FLUSH_INTERVAL);
  return true;
}

/** Test helper. */
export function resetAnalytics() {
  if (timer) clearTimeout(timer);
  timer = null;
  queue = [];
  context = { locale: null, theme: null };
  userToken = null;
  if (listening) {
    document.removeEventListener('visibilitychange', onHide);
    window.removeEventListener('pagehide', flush);
    listening = false;
  }
}
