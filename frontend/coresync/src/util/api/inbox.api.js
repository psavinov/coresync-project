import { request, withCallbacks } from './client';

/** Notification inbox (I-08.04): newest first, `{items, next_cursor}`; `cursor` is the previous page's next_cursor. */
export function getInboxAPICall(userId, token, { cursor, limit = 20, unread = false } = {}, successCallback, errorCallback) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor) params.set('cursor', cursor);
  if (unread) params.set('unread', 'true');
  return withCallbacks(request('GET', `/users/${userId}/inbox?${params}`, { token }), successCallback, errorCallback);
}

export function getUnreadCountAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/inbox/unread-count`, { token }), successCallback, errorCallback);
}

export function markReadAPICall(userId, notificationId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/inbox/${notificationId}/read`, { token }), successCallback, errorCallback);
}

export function markAllReadAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/inbox/read-all`, { token }), successCallback, errorCallback);
}

/** Notification preferences (I-08.05): per type × channel, quiet hours, morning summary. */
export function getNotificationPreferencesAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/notification-preferences`, { token }), successCallback, errorCallback);
}
