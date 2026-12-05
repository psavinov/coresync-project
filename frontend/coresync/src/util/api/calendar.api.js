import { request } from './client';

/** Private ICS subscription URL (I-15.08): `{ enabled, url, created_at, last_fetched_at }`. */
export function getCalendarFeedAPICall(userId, token) {
  return request('GET', `/users/${userId}/calendar-feed`, { token });
}

/** Creates the URL or replaces it (the previous URL stops working). */
export function createCalendarFeedAPICall(userId, token) {
  return request('POST', `/users/${userId}/calendar-feed`, { token });
}

export function revokeCalendarFeedAPICall(userId, token) {
  return request('DELETE', `/users/${userId}/calendar-feed`, { token });
}

/** `webcal://` opens the subscribe dialog of Apple Calendar / Outlook directly. */
export const webcalUrl = (url) => url.replace(/^https?:/, 'webcal:');
