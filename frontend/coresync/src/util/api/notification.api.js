import { request, withCallbacks } from './client';

export function getNotificationsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/actions/due-today`, { token }), successCallback, errorCallback);
}

/** mode 1 = don't show today, mode 2 = don't show again (until the action ends). */
export function setNotificationModeAPICall(userId, actionId, mode, token, successCallback, errorCallback) {
  return withCallbacks(
    request('PATCH', `/users/${userId}/actions/${actionId}/notifications`, { token, body: { mode } }),
    successCallback, errorCallback,
  );
}
