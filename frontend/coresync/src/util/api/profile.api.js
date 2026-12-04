import { request } from './client';

/** The public-facing profile (plans/05 §5.2, `profiles`): handle, city, intents, social settings… */
export function getProfileAPICall(userId, token) {
  return request('GET', `/users/${userId}/profile`, { token });
}

/** Partial update; answers the whole profile. */
export function updateProfileFieldsAPICall(userId, token, patch) {
  return request('PATCH', `/users/${userId}/profile`, { token, body: patch });
}
