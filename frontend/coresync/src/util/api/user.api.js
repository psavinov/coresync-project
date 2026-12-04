import { request, utf8ToBase64, withCallbacks } from './client';

export function loginAPICall(email, password, successCallback, errorCallback) {
  const authorization = `Basic ${utf8ToBase64(`${email}:${password}`)}`;
  return withCallbacks(request('POST', '/auth/login', { authorization }), successCallback, errorCallback);
}

export function loginWithGoogleAPICall(credentialResponse, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/google', { body: credentialResponse }), successCallback, errorCallback);
}

/**
 * New access token from the httpOnly refresh cookie (the cookie is rotated by the server). I-15.01: sessions started
 * before the /api/v1 switch only have the cookie on the old /auth path, so a 401 is retried once there; the answer
 * sets the cookie on both paths. Remove the fallback when the server stops serving the old paths.
 */
export function refreshTokenAPICall(successCallback, errorCallback) {
  const refresh = request('POST', '/auth/refresh').catch((error) => {
    if (error?.status !== 401) throw error;
    return request('POST', '/auth/refresh', { legacy: true });
  });
  return withCallbacks(refresh, successCallback, errorCallback);
}

/** Ends this browser's session and clears the refresh cookie. */
export function logoutAPICall(successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/logout'), successCallback, errorCallback);
}

/** Ends every session of the user on every device. */
export function logoutAllAPICall(token, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/logout-all', { token }), successCallback, errorCallback);
}

export function profileUpdateAPICall(id, token, profileUpdate, successCallback, errorCallback) {
  return withCallbacks(request('PATCH', `/users/${id}`, { token, body: profileUpdate }), successCallback, errorCallback);
}

/** Deletes the account for good (I-05.09): `confirmation` is {password} or, for Google-only accounts, {confirm_email}. */
export function deleteAccountAPICall(id, token, confirmation, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${id}`, { token, body: confirmation }), successCallback, errorCallback);
}

export function signupAPICall(userData, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/users', { body: userData }), successCallback, errorCallback);
}

/** Confirms an email address with the token from the emailed link (public, plans/11 I-05.05). */
export function verifyEmailAPICall(emailToken, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/verify-email', { body: { token: emailToken } }), successCallback, errorCallback);
}

/** B-018: switches the account to the new address with the token from the emailed link (public). */
export function confirmEmailChangeAPICall(emailToken, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/email-change/confirm', { body: { token: emailToken } }), successCallback, errorCallback);
}

/** B-018: cancels a pending email change with the link sent to the current address (public). */
export function cancelEmailChangeByLinkAPICall(emailToken, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/email-change/cancel', { body: { token: emailToken } }), successCallback, errorCallback);
}

/** B-018: cancels the signed-in user's pending email change (Settings). */
export function cancelPendingEmailAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${id}/pending-email`, { token }), successCallback, errorCallback);
}

/** Sends a new verification link to the logged-in user's address. */
export function resendVerificationAPICall(token, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/verify-email/resend', { token }), successCallback, errorCallback);
}

/** Emails a password-reset link if the address has an account (always "sent", plans/11 I-05.06). */
export function forgotPasswordAPICall(email, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/forgot', { body: { email } }), successCallback, errorCallback);
}

/** Sets a new password with the token from the emailed link. */
export function resetPasswordAPICall(resetToken, password, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/reset', { body: { token: resetToken, password } }), successCallback, errorCallback);
}

/** Changes the password; resolves to a fresh profile + token for this session (plans/11 I-05.07). */
export function changePasswordAPICall(id, token, currentPassword, newPassword, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${id}/password`, {
    token, body: { current_password: currentPassword, new_password: newPassword },
  }), successCallback, errorCallback);
}

/** Active sessions of the user, the current one flagged (plans/11 I-05.08). */
export function getSessionsAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${id}/sessions`, { token }), successCallback, errorCallback);
}

export function revokeSessionAPICall(id, token, sessionId, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${id}/sessions/${sessionId}`, { token }), successCallback, errorCallback);
}

/** Records a consent (plans/11 I-05.14); the server stores its current version of the document. */
export function consentAPICall(id, token, kind, granted, source, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${id}/consents`, {
    token, body: { kind, granted, source },
  }), successCallback, errorCallback);
}

/** Download my data (I-05.10): resolves to `{ blob, filename }` of the ZIP. */
export function exportDataAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${id}/export`, { token, blob: true }), successCallback, errorCallback);
}

/** First-login wizard progress (I-04.17): `{ status: 'in_progress' | 'done' | 'skipped', step, value_ids, goal_ids }`. */
export function saveOnboardingAPICall(id, token, state, successCallback, errorCallback) {
  return withCallbacks(request('PUT', `/users/${id}/onboarding`, { token, body: state }), successCallback, errorCallback);
}

/** Confirm it's you (I-13.06): `{password}` or `{credential}` (Google), plus `{code}` / `{recovery_code}` with MFA.
 * Answers with a session response carrying a token with a fresh `auth_time`. */
export function reauthAPICall(token, body, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/reauth', { token, body }), successCallback, errorCallback);
}

/** Second login step (I-13.04): `{mfa_token, code}` or `{mfa_token, recovery_code}` → session response. */
export function mfaLoginAPICall(mfaToken, proof, successCallback, errorCallback) {
  return withCallbacks(request('POST', '/auth/mfa', { body: { mfa_token: mfaToken, ...proof } }), successCallback, errorCallback);
}

/** Two-step verification status: `{enabled, enrolled_at, recovery_codes_left}`. */
export function getMfaStatusAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${id}/mfa`, { token }), successCallback, errorCallback);
}

/** Start enrolment: `{secret, otpauth_uri}` (needs a recent login). */
export function setupMfaAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${id}/mfa/setup`, { token, body: {} }), successCallback, errorCallback);
}

/** Confirm with the first code: `{recovery_codes}` (shown once). */
export function enableMfaAPICall(id, token, code, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${id}/mfa/enable`, { token, body: { code } }), successCallback, errorCallback);
}

export function regenerateRecoveryCodesAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${id}/mfa/recovery-codes`, { token, body: {} }), successCallback, errorCallback);
}

export function disableMfaAPICall(id, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${id}/mfa`, { token }), successCallback, errorCallback);
}

/** What the user's plan includes (I-07.12): `{features: {key: bool | number | null}, roles, plan, plan_name}`. */
export function getEntitlementsAPICall(token, successCallback, errorCallback) {
  return withCallbacks(request('GET', '/me/entitlements', { token }), successCallback, errorCallback);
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
