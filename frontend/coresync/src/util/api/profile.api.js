import { request } from './client';

/** The public-facing profile (plans/05 §5.2, `profiles`): handle, city, intents, social settings… */
export function getProfileAPICall(userId, token) {
  return request('GET', `/users/${userId}/profile`, { token });
}

/** Partial update; answers the whole profile. */
export function updateProfileFieldsAPICall(userId, token, patch) {
  return request('PATCH', `/users/${userId}/profile`, { token, body: patch });
}

/** "How others see you" (I-05.17): the anonymous card with an unsaved draft applied. */
export function previewCardAPICall(userId, token, draft = {}) {
  return request('POST', `/users/${userId}/profile/preview`, { token, body: draft });
}

/** What's still missing before social features open (I-06.04): `{eligible, reasons: [{code, params}]}`. */
export function socialEligibilityAPICall(userId, token) {
  return request('GET', `/users/${userId}/social/eligibility`, { token });
}
