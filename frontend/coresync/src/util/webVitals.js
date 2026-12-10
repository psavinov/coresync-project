/**
 * Real-user web vitals (OB-22): LCP, INP, CLS and TTFB of one page view, sent to `/api/v1/telemetry/vitals`.
 *
 * - **Consent first.** Reading the Performance API is access to the device (ePrivacy Art. 5(3)) and not needed to
 *   provide the service, so nothing happens without the `analytics` cookie choice (docs/privacy/business-metrics.md
 *   §7): the `web-vitals` library isn't even loaded before that. A choice made later in the page starts it; a
 *   withdrawn choice stops sending at once.
 * - **Sampled.** Only SAMPLE_RATE of page views report (VITE_WEB_VITALS_SAMPLE_RATE, default 0.25), to cap the load.
 * - **Once per page view.** Values are collected and sent together when the page is hidden (that's when the library
 *   finalises LCP, CLS and INP); each metric goes out at most once. A page restored from the back/forward cache is a
 *   new page view for the library and reports again.
 * - **Nothing identifying.** The body is the SPA section (`route_group`, one of ROUTE_GROUPS, never the path) and the
 *   numbers. `credentials: 'omit'`: no cookie, no token. Not-found pages don't report. Failures are silent.
 */
import { hasCookieConsent, onCookieConsentChange } from '../privacy/cookieConsent';
import { routeKey } from '../routes/routeTitles';
import { apiUrl } from './api/client';

export const ENDPOINT = '/api/v1/telemetry/vitals';
// SPA sections; the backend accepts exactly these (metrics/definitions.py WEB_VITALS_ROUTE_GROUPS, a test keeps them equal).
export const ROUTE_GROUPS = [
  'landing', 'today', 'values', 'goal', 'report', 'review', 'map', 'community', 'welcome',
  'settings', 'info', 'admin',
];
export const METRICS = ['LCP', 'INP', 'CLS', 'TTFB'];

const configured = Number(import.meta.env.VITE_WEB_VITALS_SAMPLE_RATE);
export const SAMPLE_RATE = Number.isFinite(configured) && configured >= 0 && configured <= 1 ? configured : 0.25;

const GROUP_OF_KEY = {
  value: 'values',
  accessibility: 'info',
  help: 'info',
  whatsNew: 'info',
  privacy: 'info',
  terms: 'info',
  cookies: 'info',
  adminKpis: 'admin',
};

/** SPA section of a pathname, or null when it isn't one we report (not-found pages). */
export function routeGroup(pathname) {
  const key = routeKey(pathname || '/');
  const group = GROUP_OF_KEY[key] || key;
  return ROUTE_GROUPS.includes(group) ? group : null;
}

let state = null;          // {group, pending, sent} once started for this page load
let decided = false;       // the sampling draw happens once per page load

function flush() {
  if (!state || !hasCookieConsent('analytics')) return false;
  const metrics = {};
  Object.entries(state.pending).forEach(([name, value]) => {
    if (!state.sent.has(name)) {
      metrics[name] = value;
      state.sent.add(name);
    }
  });
  state.pending = {};
  if (!Object.keys(metrics).length) return false;
  try {
    fetch(apiUrl(ENDPOINT), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ route_group: state.group, metrics }),
      credentials: 'omit',
      keepalive: true,
    }).catch(() => {});
    return true;
  } catch (e) {
    return false;
  }
}

function onHidden() {
  if (document.visibilityState === 'hidden') flush();
}

/**
 * Start reporting for this page load if the visitor consented and the page view is sampled. Resolves to true when
 * the reporter runs. `load` and `random` are for tests.
 */
export async function startWebVitals({
  sampleRate = SAMPLE_RATE,
  random = Math.random,
  load = () => import('web-vitals'),
} = {}) {
  if (state || decided || !hasCookieConsent('analytics')) return false;
  decided = true;
  const group = routeGroup(window.location.pathname);
  if (!group || !(random() < sampleRate)) return false;
  let lib;
  try {
    lib = await load();
  } catch (e) {
    return false;
  }
  state = { group, pending: {}, sent: new Set() };
  const record = ({ name, value }) => {
    if (state && METRICS.includes(name) && Number.isFinite(value)) state.pending[name] = value;
  };
  lib.onLCP(record);
  lib.onINP(record);
  lib.onCLS(record);
  lib.onTTFB(record);
  document.addEventListener('visibilitychange', onHidden);
  window.addEventListener('pagehide', flush);
  return true;
}

/** Start now if allowed, or as soon as the visitor allows analytics. Returns the unsubscribe function. */
export function installWebVitals(options) {
  startWebVitals(options);
  return onCookieConsentChange((choice) => {
    if (choice && choice.analytics) startWebVitals(options);
  });
}

/** Test helpers. */
export function flushWebVitals() {
  return flush();
}

export function resetWebVitals() {
  document.removeEventListener('visibilitychange', onHidden);
  window.removeEventListener('pagehide', flush);
  state = null;
  decided = false;
}
