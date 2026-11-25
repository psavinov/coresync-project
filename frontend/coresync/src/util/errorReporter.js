/**
 * Reports uncaught frontend errors to the API (plans/11 I-12.12).
 *
 * `installErrorReporter()` listens for `error` and `unhandledrejection` and
 * POSTs `{type, message, stack, route, release, request_id}` to
 * `/api/v1/client-errors`. The server groups errors by fingerprint and
 * de-minifies the stack with the build's source maps, so nothing here needs
 * the maps.
 *
 * - Expected API errors (4xx `ApiError`) are not reported: the server already
 *   knows about them, and 5xx ones are recorded server-side with the same
 *   request id.
 * - At most MAX_REPORTS per page load, identical errors only once.
 * - The route is sent without query string or hash (they can hold tokens).
 * - Uses `keepalive` so a report survives a page unload; never throws.
 */
import { apiUrl } from './api/client';

export const ENDPOINT = '/api/v1/client-errors';
export const MAX_REPORTS = 10;

const RELEASE = import.meta.env.VITE_RELEASE || null;

let sent = 0;
const seen = new Set();

function describe(reason) {
  if (reason instanceof Error) {
    return { type: reason.name || 'Error', message: reason.message || '', stack: reason.stack || '' };
  }
  let message;
  try {
    message = typeof reason === 'string' ? reason : JSON.stringify(reason);
  } catch (e) {
    message = String(reason);
  }
  return { type: 'UnhandledRejection', message: (message || '').slice(0, 2000), stack: '' };
}

function isExpectedApiError(reason) {
  return reason && reason.name === 'ApiError' && reason.status !== undefined
    && (reason.status === 0 || reason.status < 500 || Boolean(reason.requestId));
}

export function reportError(reason) {
  try {
    if (!reason || isExpectedApiError(reason)) return false;
    const info = describe(reason);
    const key = `${info.type}|${info.message}|${(info.stack || '').split('\n')[1] || ''}`;
    if (seen.has(key) || sent >= MAX_REPORTS) return false;
    seen.add(key);
    sent += 1;
    const payload = {
      ...info,
      message: info.message.slice(0, 2000),
      stack: info.stack.slice(0, 20000),
      route: window.location.pathname,
      release: RELEASE,
      request_id: reason.requestId || null,
    };
    fetch(apiUrl(ENDPOINT), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CoreSync-Client': 'web' },
      body: JSON.stringify(payload),
      credentials: 'omit',
      keepalive: true,
    }).catch(() => {});
    return true;
  } catch (e) {
    return false;
  }
}

function onError(event) {
  // Resource load errors (img/script 404) have no `error` object; skip them.
  if (event && event.error) reportError(event.error);
  else if (event && event.message) reportError(new Error(event.message));
}

function onRejection(event) {
  reportError(event ? event.reason : undefined);
}

/** Install the global handlers once. Returns an uninstall function (tests). */
export function installErrorReporter(target = window) {
  target.addEventListener('error', onError);
  target.addEventListener('unhandledrejection', onRejection);
  return () => {
    target.removeEventListener('error', onError);
    target.removeEventListener('unhandledrejection', onRejection);
  };
}

/** Test helper: forget what was already sent. */
export function resetErrorReporter() {
  sent = 0;
  seen.clear();
}
