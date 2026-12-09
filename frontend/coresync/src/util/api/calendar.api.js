// @ts-check
import { apiCall } from './typed';

const FEED = /** @type {const} */ ('/api/v1/users/{user_id}/calendar-feed');

/** Private ICS subscription URL (I-15.08): `{ enabled, url, created_at, last_fetched_at }`. */
export function getCalendarFeedAPICall(userId, token) {
  return apiCall('get', FEED, { path: { user_id: userId }, token });
}

/** Creates the URL or replaces it (the previous URL stops working). */
export function createCalendarFeedAPICall(userId, token) {
  return apiCall('post', FEED, { path: { user_id: userId }, token });
}

export function revokeCalendarFeedAPICall(userId, token) {
  return apiCall('delete', FEED, { path: { user_id: userId }, token });
}

/** `webcal://` opens the subscribe dialog of Apple Calendar / Outlook directly. */
export const webcalUrl = (url) => url.replace(/^https?:/, 'webcal:');
