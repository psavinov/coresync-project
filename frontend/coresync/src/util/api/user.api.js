// @ts-check
import { request, utf8ToBase64, withCallbacks } from './client';
import { apiCall } from './typed';

// request() stays where the typed call doesn't fit: Basic auth (login), the old-path refresh fallback, file downloads
// (`blob`: resolves to `{ blob, filename }`, not the typed body) and the admin metrics, which aren't in the spec.

/** `remember` (I-05.22): `false` = browser-session login (logged out when the browser closes); omitted = remembered. */
export function loginAPICall(email, password, successCallback, errorCallback, options = {}) {
  const { remember } = options;
  const authorization = `Basic ${utf8ToBase64(`${email}:${password}`)}`;
  const body = typeof remember === 'boolean' ? { remember } : undefined;
  return withCallbacks(request('POST', '/auth/login', { authorization, body }), successCallback, errorCallback);
}

export function loginWithGoogleAPICall(credentialResponse, successCallback, errorCallback, options = {}) {
  const { remember } = options;
  const body = typeof remember === 'boolean' ? { ...credentialResponse, remember } : credentialResponse;
  return withCallbacks(apiCall('post', '/api/v1/auth/google', { body }), successCallback, errorCallback);
}

/**
 * New access token from the httpOnly refresh cookie (the cookie is rotated by the server). I-15.01: sessions started
 * before the /api/v1 switch only have the cookie on the old /auth path, so a 401 is retried once there; the answer
 * sets the cookie on both paths. Remove the fallback when the server stops serving the old paths.
 */
export function refreshTokenAPICall(successCallback, errorCallback) {
  const refresh = apiCall('post', '/api/v1/auth/refresh').catch((error) => {
    if (error?.status !== 401) throw error;
    return request('POST', '/auth/refresh', { legacy: true });
  });
  return withCallbacks(refresh, successCallback, errorCallback);
}

/** Ends this browser's session and clears the refresh cookie. */
export function logoutAPICall(successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/logout'), successCallback, errorCallback);
}

/** Ends every session of the user on every device. */
export function logoutAllAPICall(token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/logout-all', { token }), successCallback, errorCallback);
}

export function profileUpdateAPICall(id, token, profileUpdate, successCallback, errorCallback) {
  return withCallbacks(apiCall('patch', '/api/v1/users/{user_id}', { path: { user_id: id }, token, body: profileUpdate }), successCallback, errorCallback);
}

/** Deletes the account for good (I-05.09): `confirmation` is {password} or, for Google-only accounts, {confirm_email}. */
export function deleteAccountAPICall(id, token, confirmation, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', '/api/v1/users/{user_id}', { path: { user_id: id }, token, body: confirmation }), successCallback, errorCallback);
}

/** BR-19: what the sign-up form must ask for (`invite_required` during the private beta). Public. */
export function getSignupOptionsAPICall() {
  return apiCall('get', '/api/v1/signup/options');
}

export function signupAPICall(userData, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users', { body: userData }), successCallback, errorCallback);
}

/** Confirms an email address with the token from the emailed link (public, plans/11 I-05.05). */
export function verifyEmailAPICall(emailToken, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/verify-email', { body: { token: emailToken } }), successCallback, errorCallback);
}

/** B-018: switches the account to the new address with the token from the emailed link (public). */
export function confirmEmailChangeAPICall(emailToken, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/email-change/confirm', { body: { token: emailToken } }), successCallback, errorCallback);
}

/** B-018: cancels a pending email change with the link sent to the current address (public). */
export function cancelEmailChangeByLinkAPICall(emailToken, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/email-change/cancel', { body: { token: emailToken } }), successCallback, errorCallback);
}

/** B-018: cancels the signed-in user's pending email change (Settings). */
export function cancelPendingEmailAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', '/api/v1/users/{user_id}/pending-email', { path: { user_id: id }, token }), successCallback, errorCallback);
}

/** Sends a new verification link to the logged-in user's address. */
export function resendVerificationAPICall(token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/verify-email/resend', { token }), successCallback, errorCallback);
}

/** Emails a password-reset link if the address has an account (always "sent", plans/11 I-05.06). */
export function forgotPasswordAPICall(email, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/forgot', { body: { email } }), successCallback, errorCallback);
}

/** Sets a new password with the token from the emailed link. */
/** B-063: whether a reset link is still usable, before the form is shown (read-only; token in the body). */
export function checkResetLinkAPICall(resetToken, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/reset/check', { body: { token: resetToken } }), successCallback, errorCallback);
}

export function resetPasswordAPICall(resetToken, password, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/reset', { body: { token: resetToken, password } }), successCallback, errorCallback);
}

/** Changes the password; resolves to a fresh profile + token for this session (plans/11 I-05.07). */
export function changePasswordAPICall(id, token, currentPassword, newPassword, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/password', {
    path: { user_id: id }, token, body: { current_password: currentPassword, new_password: newPassword },
  }), successCallback, errorCallback);
}

/** Active sessions of the user, the current one flagged (plans/11 I-05.08). */
export function getSessionsAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/sessions', { path: { user_id: id }, token }), successCallback, errorCallback);
}

export function revokeSessionAPICall(id, token, sessionId, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', '/api/v1/users/{user_id}/sessions/{session_id}', { path: { user_id: id, session_id: sessionId }, token }), successCallback, errorCallback);
}

/** Records a consent (plans/11 I-05.14); the server stores its current version of the document. */
export function consentAPICall(id, token, kind, granted, source, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/consents', {
    path: { user_id: id }, token, body: { kind, granted, source },
  }), successCallback, errorCallback);
}

/** Download my data (I-05.10): resolves to `{ blob, filename }` of the ZIP. */
export function exportDataAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${id}/export`, { token, blob: true }), successCallback, errorCallback);
}

/** First-login wizard progress (I-04.17): `{ status: 'in_progress' | 'done' | 'skipped', step, value_ids, goal_ids }`. */
export function saveOnboardingAPICall(id, token, state, successCallback, errorCallback) {
  return withCallbacks(apiCall('put', '/api/v1/users/{user_id}/onboarding', { path: { user_id: id }, token, body: state }), successCallback, errorCallback);
}

/** Contextual tips (DS-20): exactly one of `{dismiss: id}`, `{off: bool}`, `{reset: true}`; resolves to `{ui_hints}`. */
export function saveUiHintsAPICall(id, token, body, successCallback, errorCallback) {
  return withCallbacks(apiCall('put', '/api/v1/users/{user_id}/ui-hints', { path: { user_id: id }, token, body }), successCallback, errorCallback);
}

/** Confirm it's you (I-13.06): `{password}` or `{credential}` (Google), plus `{code}` / `{recovery_code}` with MFA.
 * Answers with a session response carrying a token with a fresh `auth_time`. */
export function reauthAPICall(token, body, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/reauth', { token, body }), successCallback, errorCallback);
}

/** Second login step (I-13.04): `{mfa_token, code}` or `{mfa_token, recovery_code}` → session response. */
export function mfaLoginAPICall(mfaToken, proof, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/auth/mfa', { body: { mfa_token: mfaToken, ...proof } }), successCallback, errorCallback);
}

/** Two-step verification status: `{enabled, enrolled_at, recovery_codes_left}`. */
export function getMfaStatusAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/mfa', { path: { user_id: id }, token }), successCallback, errorCallback);
}

/** Start enrolment: `{secret, otpauth_uri}` (needs a recent login). */
export function setupMfaAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/mfa/setup', { path: { user_id: id }, token, body: {} }), successCallback, errorCallback);
}

/** Confirm with the first code: `{recovery_codes}` (shown once). */
export function enableMfaAPICall(id, token, code, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/mfa/enable', { path: { user_id: id }, token, body: { code } }), successCallback, errorCallback);
}

export function regenerateRecoveryCodesAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/mfa/recovery-codes', { path: { user_id: id }, token, body: {} }), successCallback, errorCallback);
}

export function disableMfaAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', '/api/v1/users/{user_id}/mfa', { path: { user_id: id }, token }), successCallback, errorCallback);
}

/** What the user's plan includes (I-07.12): `{features: {key: bool | number | null}, roles, plan, plan_name}`. */
export function getEntitlementsAPICall(token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/me/entitlements', { token }), successCallback, errorCallback);
}

/** Admin KPI rows (I-14.07): `{columns, items, from, to}` for the last `days` days. */
export function adminMetricsAPICall(days, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/api/v1/admin/metrics?days=${days}`, { token }), successCallback, errorCallback);
}

/** The same rows as CSV: resolves to `{ blob, filename }`. */
export function adminMetricsCsvAPICall(days, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/api/v1/admin/metrics.csv?days=${days}`, { token, blob: true }),
    successCallback, errorCallback);
}
