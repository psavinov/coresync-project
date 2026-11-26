import { request, withCallbacks } from './client';

export function addGoalAPICall(userId, goalData, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/goals`, { token, body: goalData }), successCallback, errorCallback);
}

export function updateGoalAPICall(userId, goalId, token, goalUpdate, successCallback, errorCallback) {
  return withCallbacks(request('PATCH', `/users/${userId}/goals/${goalId}`, { token, body: goalUpdate }), successCallback, errorCallback);
}

export function deleteGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/goals/${goalId}`, { token }), successCallback, errorCallback);
}

export function getGoalsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/goals`, { token }), successCallback, errorCallback);
}

/** Soft delete (I-04.06): archived with its children; `restoreGoalAPICall` undoes it. */
export function archiveGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/goals/${goalId}/archive`, { token }), successCallback, errorCallback);
}

export function restoreGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/goals/${goalId}/restore`, { token }), successCallback, errorCallback);
}
