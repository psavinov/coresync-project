import { request, withCallbacks } from './client';

export function addActionAPICall(userId, actionData, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions`, { token, body: actionData }), successCallback, errorCallback);
}

export function updateActionAPICall(userId, actionId, token, actionUpdate, successCallback, errorCallback) {
  return withCallbacks(request('PATCH', `/users/${userId}/actions/${actionId}`, { token, body: actionUpdate }), successCallback, errorCallback);
}

export function deleteActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/actions/${actionId}`, { token }), successCallback, errorCallback);
}

export function getActionsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/actions`, { token }), successCallback, errorCallback);
}

/** Soft delete (I-04.06): archived with its children; `restoreActionAPICall` undoes it. */
export function archiveActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions/${actionId}/archive`, { token }), successCallback, errorCallback);
}

export function restoreActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions/${actionId}/restore`, { token }), successCallback, errorCallback);
}
