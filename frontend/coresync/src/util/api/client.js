/**
 * Single HTTP client for the CoreSync API (FE-07).
 *
 * - checks `response.ok`, parses JSON defensively, and rejects with ApiError
 *   carrying the server's `message`, `error` and HTTP `status`;
 * - only sends Content-Type when there is a body (no needless CORS preflight)
 *   and never sets the forbidden User-Agent header;
 * - sends the user's IANA timezone in `X-Timezone` (backend BE-18);
 * - reports 401s on authenticated calls to a handler (AuthContext logs out);
 * - sends cookies (`credentials: 'include'`) so the httpOnly refresh cookie
 *   reaches /auth/*, plus the `X-CoreSync-Client` header the API requires on
 *   cookie-authenticated endpoints as CSRF protection (plans/03);
 * - keeps the server's request id (`request_id` / `X-Request-ID`) on errors and
 *   appends it as "Error ID" to server-error messages, so users can quote it
 *   to support (plans/11 I-12.11).
 */
import { TIMEZONE } from '../dates';
import i18n, { activeLanguage } from '../../i18n';
import { fieldErrors, toUserMessage } from './errorMessages';

export class ApiError extends Error {
  /**
   * @param {string} message
   * @param {{ status?: number, error?: any, body?: any, requestId?: string | null, code?: string | null,
   *   fields?: Record<string, string> }} [options]
   */
  constructor(message, { status = 0, error = null, body = null, requestId = null, code = null, fields = {} } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.error = error;
    this.body = body;
    this.requestId = requestId;
    this.code = code;       // stable server code (I-01.10)
    this.fields = fields;   // { field: translated message } for VALIDATION_ERROR (I-01.11)
  }
}

/** Shown when the API can't be reached at all (translated: `errors:network`). */
export const networkErrorMessage = () => i18n.t('errors:network');
/**  EN text of networkErrorMessage(), kept for existing callers. */
export const NETWORK_ERROR_MESSAGE = networkErrorMessage();

// 401s that ask the user to confirm it's them (I-13.04/06), not a dead session: they don't log out.
const KEEP_SESSION_CODES = new Set(['REAUTH_REQUIRED', 'REAUTH_FAILED', 'MFA_REQUIRED', 'MFA_INVALID']);
let unauthorizedHandler = null;

/** Register a callback invoked when an authenticated request gets a 401. Returns an unregister fn. */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
  return () => {
    if (unauthorizedHandler === handler) {
      unauthorizedHandler = null;
    }
  };
}

// I-07.12: a 403 FEATURE_NOT_AVAILABLE / LIMIT_REACHED means the UI's copy of the entitlements may be stale.
const ENTITLEMENT_CODES = new Set(['FEATURE_NOT_AVAILABLE', 'LIMIT_REACHED']);
let entitlementDeniedHandler = null;

/** Register a callback invoked when an authenticated request is refused by plan. Returns an unregister fn. */
export function setEntitlementDeniedHandler(handler) {
  entitlementDeniedHandler = handler;
  return () => {
    if (entitlementDeniedHandler === handler) {
      entitlementDeniedHandler = null;
    }
  };
}

// I-14.12: the request id of the last failed API call, attached to bug reports from the feedback widget.
let lastFailedRequestId = null;
export const getLastFailedRequestId = () => lastFailedRequestId;

/**
 * I-15.01: the API lives under /api/v1. Callers keep writing paths without the prefix (`/users/…`); paths that are
 * versioned already (`/api/…`) and the health checks are left as they are. `{ legacy: true }` sends the old path
 * (only the one-time refresh fallback below uses it, while the server still serves the old paths).
 */
const API_PREFIX = '/api/v1';

export function versionedPath(path) {
  return /^\/(api|health)(\/|$)/.test(path) ? path : `${API_PREFIX}${path}`;
}

export function apiUrl(path, { legacy = false } = {}) {
  // Unset -> same origin (e.g. API behind the same reverse proxy).
  return `${import.meta.env.REACT_APP_CORESYNC_SERVER || ''}${legacy ? path : versionedPath(path)}`;
}

async function parseBody(response) {
  try {
    return await response.json();
  } catch (e) {
    return null;
  }
}

/** I-15.06: the ETag of a value/goal/action as loaded (`"<version>"`; items stored before versions count as 0). */
export const versionTag = (item) => `"${Number(item?.version) || 0}"`;

/** I-15.05: a fresh `Idempotency-Key` (the server ignores it on endpoints that don't take one). */
export function newIdempotencyKey() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}${Math.random().toString(36).slice(2)}`;
}
const NETWORK_RETRY_DELAY_MS = 600;
const wait = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

/**
 * I-15.05: `idempotent: true` (creates the server marks `@idempotent`) sends an `Idempotency-Key` (or reuses
 * `idempotencyKey`, e.g. from an offline queue) and retries once with the same key when the network fails: if the
 * first attempt did reach the server, the retry gets the stored response instead of making a duplicate. Never set it
 * on other calls: replaying e.g. a refresh would trip refresh-token reuse detection.
 *
 * `ifMatch` (I-15.06): the item's ETag (`versionTag(item)`) for an update; another device's newer edit answers 412.
 *
 * `etag` (I-06.17/22): a conditional GET for polling. Sends `If-None-Match` and resolves to
 * `{ notModified: true, etag }` on 304, else `{ notModified: false, etag, data }`.
 *
 * @param {string} method @param {string} path
 * @param {{ token?: string, body?: any, authorization?: string, blob?: boolean, etag?: string | null, legacy?: boolean,
 *   idempotent?: boolean, idempotencyKey?: string, ifMatch?: string, keepalive?: boolean }} [options]
 * @returns {Promise<any>}
 */
export async function request(method, path, {
  token, body, authorization, blob = false, etag, legacy = false, idempotent = false, idempotencyKey, ifMatch, keepalive = false,
} = {}) {
  const conditional = etag !== undefined;
  const headers = { Accept: 'application/json', 'X-CoreSync-Client': 'web' };
  // I-01.06: the server can answer in the active language (emails, catalogue, messages).
  headers['Accept-Language'] = activeLanguage();
  if (TIMEZONE) headers['X-Timezone'] = TIMEZONE;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (authorization) headers.Authorization = authorization;
  else if (token) headers.Authorization = `Bearer ${token}`;
  if (conditional && etag) headers['If-None-Match'] = etag;
  if (ifMatch) headers['If-Match'] = ifMatch;   // I-15.06: 412 PRECONDITION_FAILED if the item changed meanwhile
  const retryable = (idempotent || Boolean(idempotencyKey)) && String(method).toUpperCase() === 'POST';
  if (retryable) headers['Idempotency-Key'] = idempotencyKey || newIdempotencyKey();

  let response;
  for (let attempt = 1; ; attempt += 1) {
    try {
      // eslint-disable-next-line no-await-in-loop -- at most one retry, and only after a network failure
      response = await fetch(apiUrl(path, { legacy }), {
        method,
        headers,
        credentials: 'include',
        body: body === undefined ? undefined : JSON.stringify(body),
        ...(conditional ? { cache: 'no-store' } : {}),
        ...(keepalive ? { keepalive: true } : {}),   // B-082: finishes even while the page unloads
      });
      break;
    } catch (cause) {
      if (!retryable || attempt >= 2) throw new ApiError(networkErrorMessage(), { status: 0 });
      // eslint-disable-next-line no-await-in-loop
      await wait(NETWORK_RETRY_DELAY_MS);
    }
  }

  // A file download (I-05.10): `{ blob, filename }` from Content-Disposition; errors are still JSON.
  if (blob && response.ok) {
    const match = /filename="?([^";]+)"?/.exec(response.headers?.get?.('Content-Disposition') || '');
    return { blob: await response.blob(), filename: match ? match[1] : 'download' };
  }
  const responseTag = conditional ? (response.headers?.get?.('ETag') || etag || null) : null;
  if (conditional && response.status === 304) return { notModified: true, etag: responseTag };
  const data = await parseBody(response);
  if (!response.ok || (data && typeof data === 'object' && !Array.isArray(data) && data.error)) {
    const status = response.status || 0;
    if (status === 401 && token && unauthorizedHandler && !KEEP_SESSION_CODES.has(data?.code)) {
      unauthorizedHandler();
    }
    if (status === 403 && token && entitlementDeniedHandler && ENTITLEMENT_CODES.has(data?.code)) {
      entitlementDeniedHandler(data.code);
    }
    const requestId = data?.request_id || response.headers?.get?.('X-Request-ID') || null;
    if (requestId) lastFailedRequestId = requestId;
    // I-01.11: translated by `code`, falling back to the server message.
    let message = toUserMessage(data, i18n.t('errors:http', { status }));
    if (status >= 500 && requestId) message = `${message} (Error ID: ${requestId})`;
    throw new ApiError(message, {
      status, error: data?.error || null, body: data, requestId, code: data?.code || null, fields: fieldErrors(data),
    });
  }
  return conditional ? { notModified: false, etag: responseTag, data } : data;
}

/** Bridge to the callback style used across the app. */
/** A paginated list's items (I-15.04: `{items, next_cursor}`); a bare array passes through. */
export function listItems(data) {
  return Array.isArray(data) || !Array.isArray(data?.items) ? data : data.items;
}

export function withCallbacks(promise, successCallback, errorCallback) {
  promise.then(
    (data) => successCallback && successCallback(data),
    (error) => errorCallback && errorCallback(error),
  );
  return promise;
}

/** Base64 of a UTF-8 string (btoa alone throws on non-Latin-1 characters). */
export function utf8ToBase64(text) {
  const binary = encodeURIComponent(text).replace(/%([0-9A-F]{2})/g, (_, hex) => String.fromCharCode(parseInt(hex, 16)));
  return btoa(binary);
}
