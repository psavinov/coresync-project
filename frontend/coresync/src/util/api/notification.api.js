// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';

export function getNotificationsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/actions/due-today', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** mode 1 = don't show today, mode 2 = don't show again (until the action ends). */
export function setNotificationModeAPICall(userId, actionId, mode, token, successCallback, errorCallback) {
  return withCallbacks(
    apiCall('patch', '/api/v1/users/{user_id}/actions/{action_id}/notifications',
      { path: { user_id: userId, action_id: actionId }, token, body: { mode } }),
    successCallback, errorCallback,
  );
}
