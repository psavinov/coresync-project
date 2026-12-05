import { request, withCallbacks, listItems } from './client';

export function addGoalAPICall(userId, goalData, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/goals`, { token, body: goalData, idempotent: true }), successCallback, errorCallback);
}

/** `ifMatch`: the loaded item's `versionTag` (I-15.06); omit for last-write-wins. */
export function updateGoalAPICall(userId, goalId, token, goalUpdate, successCallback, errorCallback, { ifMatch } = {}) {
  return withCallbacks(request('PATCH', `/users/${userId}/goals/${goalId}`, { token, body: goalUpdate, ifMatch }), successCallback, errorCallback);
}

export function deleteGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/goals/${goalId}`, { token }), successCallback, errorCallback);
}

/** Every goal (the canvas needs them all): `?all=true` of the paginated list (I-15.04), unwrapped to an array. */
export function getGoalsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/goals?all=true`, { token }).then(listItems), successCallback, errorCallback);
}

/** Soft delete (I-04.06): archived with its children; `restoreGoalAPICall` undoes it. */
export function archiveGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/goals/${goalId}/archive`, { token }), successCallback, errorCallback);
}

export function restoreGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/goals/${goalId}/restore`, { token }), successCallback, errorCallback);
}
