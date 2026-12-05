import { request, withCallbacks, listItems } from './client';

export function addActionAPICall(userId, actionData, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions`, { token, body: actionData, idempotent: true }), successCallback, errorCallback);
}

/** `ifMatch`: the loaded item's `versionTag` (I-15.06); omit for last-write-wins. */
export function updateActionAPICall(userId, actionId, token, actionUpdate, successCallback, errorCallback, { ifMatch } = {}) {
  return withCallbacks(request('PATCH', `/users/${userId}/actions/${actionId}`, { token, body: actionUpdate, ifMatch }), successCallback, errorCallback);
}

export function deleteActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/actions/${actionId}`, { token }), successCallback, errorCallback);
}

/** Every action (the canvas needs them all): `?all=true` of the paginated list (I-15.04), unwrapped to an array. */
export function getActionsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/actions?all=true`, { token }).then(listItems), successCallback, errorCallback);
}

/** Soft delete (I-04.06): archived with its children; `restoreActionAPICall` undoes it. */
export function archiveActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions/${actionId}/archive`, { token }), successCallback, errorCallback);
}

export function restoreActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions/${actionId}/restore`, { token }), successCallback, errorCallback);
}

/** Several actions in one request (I-03.13 bulk add): all are created or none. Resolves to the created actions. */
export function addActionsBatchAPICall(userId, actions, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/actions/batch`, { token, body: { actions }, idempotent: true }), successCallback, errorCallback);
}
