// @ts-check
import { apiCall } from './typed';

const PROFILE = /** @type {const} */ ('/api/v1/users/{user_id}/profile');

/** The public-facing profile (plans/05 §5.2, `profiles`): handle, city, intents, social settings… */
export function getProfileAPICall(userId, token) {
  return apiCall('get', PROFILE, { path: { user_id: userId }, token });
}

/** Partial update; answers the whole profile. */
export function updateProfileFieldsAPICall(userId, token, patch, { keepalive = false } = {}) {
  return apiCall('patch', PROFILE, { path: { user_id: userId }, token, body: patch, ...(keepalive ? { keepalive } : {}) });
}

/** "How others see you" (I-05.17): the anonymous card with an unsaved draft applied. */
export function previewCardAPICall(userId, token, draft = {}) {
  return apiCall('post', '/api/v1/users/{user_id}/profile/preview', { path: { user_id: userId }, token, body: draft });
}

/** What's still missing before social features open (I-06.04): `{eligible, reasons: [{code, params}]}`. */
export function socialEligibilityAPICall(userId, token) {
  return apiCall('get', '/api/v1/users/{user_id}/social/eligibility', { path: { user_id: userId }, token });
}
