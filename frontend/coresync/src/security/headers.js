/**
 * Security headers for the SPA host (plans/11 I-13.02, plans/13 §13.3): one source for the nginx image
 * (scripts/write-nginx-headers.mjs, run in the Dockerfile) and `vite preview` (vite.config.js), so the E2E suite and
 * Lighthouse run under the same policy as production. The API sets its own, stricter headers
 * (backend/src/util/security_headers.py).
 *
 * No 'unsafe-inline' anywhere: the only inline script is the theme script in index.html, allowed by its hash; ALTCHA
 * uses its "external" build (stylesheet + worker file, no injected <style>, no blob: worker).
 *
 * Third parties, each tied to a feature:
 *  - Google Identity Services (sign-in, calendar token): script, style, frames and fetches under accounts.google.com/gsi/
 *  - Google Calendar API (ActionEditor): fetch www.googleapis.com
 *  - Google Maps embed on the landing contact block (B-016, kept by owner decision until I-13.04 consent)
 *  - Avatars (I-05.12): pictures load from the API (signed /api/v1/avatars/ URLs); with S3 storage the API redirects to
 *    the bucket's public endpoint (`storageUrl`, REACT_APP_STORAGE_SERVER), which uploads are also PUT to
 * Stripe (plan 10) is reached only by redirect to its hosted Checkout and Portal pages (no Stripe script, SF-041), and
 * Sentry is not used yet; add them here if that changes.
 *
 * Violations are reported to the API (I-13.03, POST /api/v1/csp-reports; staff read them at /api/v1/admin/csp-reports):
 * `report-to csp` + the Reporting-Endpoints header for current browsers, `report-uri` for Firefox / older Safari.
 */
import { THEME_SCRIPT_CSP_HASH } from '../theme/headScript.js';

const GSI = 'https://accounts.google.com/gsi/';

/** Origin of an absolute URL, or null for empty/relative values (same origin, covered by 'self'). */
export function originOf(url) {
  if (!url) return null;
  try { return new URL(url).origin; } catch (e) { return null; }
}

/** Where browsers send violation reports: the API's endpoint (relative to the SPA when the API URL is unset). */
export function cspReportUrl(apiUrl = '') {
  return `${(apiUrl || '').replace(/\/+$/, '')}/api/v1/csp-reports`;
}

export function cspDirectives({ apiUrl = '', eventsUrl = '', storageUrl = '' } = {}) {
  const backends = [...new Set([originOf(apiUrl), originOf(eventsUrl), originOf(storageUrl)].filter(Boolean))];
  const images = [...new Set([originOf(apiUrl), originOf(storageUrl)].filter(Boolean))];
  return {
    'default-src': ["'self'"],
    'script-src': ["'self'", `'${THEME_SCRIPT_CSP_HASH}'`, `${GSI}client`],
    'style-src': ["'self'", `${GSI}style`],
    'img-src': ["'self'", 'data:', ...images],
    'font-src': ["'self'"],
    'connect-src': ["'self'", ...backends, GSI, 'https://www.googleapis.com'],
    'frame-src': [GSI, 'https://www.google.com/maps/embed'],
    'worker-src': ["'self'"],
    'manifest-src': ["'self'"],
    'object-src': ["'none'"],
    'base-uri': ["'self'"],
    'form-action': ["'self'"],
    'frame-ancestors': ["'none'"],
    'report-uri': [cspReportUrl(apiUrl)],
    'report-to': ['csp'],
  };
}

export function buildCsp(options) {
  return Object.entries(cspDirectives(options)).map(([name, values]) => `${name} ${values.join(' ')}`).join('; ');
}

/**
 * All headers for HTML and asset responses. `enforce: false` sends the CSP as Content-Security-Policy-Report-Only
 * (violations are reported, not blocked).
 */
export function securityHeaders({ apiUrl = '', eventsUrl = '', storageUrl = '', enforce = true } = {}) {
  return {
    [enforce ? 'Content-Security-Policy' : 'Content-Security-Policy-Report-Only']: buildCsp({ apiUrl, eventsUrl, storageUrl }),
    'Reporting-Endpoints': `csp="${cspReportUrl(apiUrl)}"`,
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    // No geolocation anywhere: the city is picked from a list (I-05.19). Only features browsers still recognise: an
    // unknown one (e.g. the retired `browsing-topics` / `interest-cohort`) logs a console warning on every page (B-031).
    'Permissions-Policy': 'geolocation=(), camera=(), microphone=(), payment=(), usb=()',
    // Google sign-in opens a popup that must be able to post back to us.
    'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
    'Cross-Origin-Resource-Policy': 'same-origin',
    // Ignored over plain http (local); `preload` only after the domain is verified (plans/13 §13.3).
    'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
  };
}

/** nginx `add_header` lines (included in every location, since a location's add_header replaces inherited ones). */
export function nginxHeaderLines(options) {
  return Object.entries(securityHeaders(options))
    .map(([name, value]) => `add_header ${name} "${value.replace(/"/g, '\\"')}" always;`)
    .join('\n');
}
