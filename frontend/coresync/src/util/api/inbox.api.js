// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';

/**
 * Notification inbox (I-08.04): newest first, `{items, next_cursor}`; `cursor` is the previous page's next_cursor.
 * @param {string} userId @param {string} token @param {{ cursor?: string, limit?: number, unread?: boolean }} [options]
 * @param {(data: any) => void} [successCallback] @param {(error: any) => void} [errorCallback]
 */
export function getInboxAPICall(userId, token, { cursor, limit = 20, unread = false } = {}, successCallback, errorCallback) {
  const query = { limit: String(limit), cursor: cursor || undefined, unread: unread ? 'true' : undefined };
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/inbox', { path: { user_id: userId }, query, token }),
    successCallback, errorCallback);
}

export function getUnreadCountAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/inbox/unread-count', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

export function markReadAPICall(userId, notificationId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/inbox/{notification_id}/read',
    { path: { user_id: userId, notification_id: notificationId }, token }), successCallback, errorCallback);
}

export function markAllReadAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/inbox/read-all', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** B-110: dismiss one notification (it counts as read): `{batch, unread}`; `batch` undoes it. */
export function clearNotificationAPICall(userId, notificationId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/inbox/{notification_id}/clear',
    { path: { user_id: userId, notification_id: notificationId }, token }), successCallback, errorCallback);
}

/** B-110: clear every read notification: `{cleared, batch, unread}`. */
export function clearReadAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/inbox/clear-read', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** B-110: clear all of them (unread ones count as read): `{cleared, batch, unread}`. */
export function clearAllAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/inbox/clear-all', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** B-110: undo a clear: `{restored, unread}`. */
export function restoreNotificationsAPICall(userId, batch, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/inbox/restore',
    { path: { user_id: userId }, body: { batch }, token }), successCallback, errorCallback);
}

/** Notification preferences (I-08.05): per type × channel, quiet hours, morning summary. */
export function getNotificationPreferencesAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/notification-preferences', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** Change some of them (B-068): `{types: {<type>: {in_app?, email?}}, quiet_hours?, morning_summary?}`. */
export function updateNotificationPreferencesAPICall(userId, token, patch, successCallback, errorCallback) {
  return withCallbacks(apiCall('patch', '/api/v1/users/{user_id}/notification-preferences',
    { path: { user_id: userId }, body: patch, token }), successCallback, errorCallback);
}
