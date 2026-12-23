// @ts-check
import { withCallbacks, listItems } from './client';
import { apiCall } from './typed';

/** @typedef {import('./typed').Schemas} Schemas */
/** @typedef {(data: any) => void} Done */
/** @typedef {(error: any) => void} Fail */

// Paths are written out (not built) so the type checker can match them against the spec.
const ITEM = /** @type {const} */ ('/api/v1/users/{user_id}/goals/{goal_id}');
const LIST = /** @type {const} */ ('/api/v1/users/{user_id}/goals');

/**
 * @param {string} userId @param {Schemas['GoalCreate']} goalData @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function addGoalAPICall(userId, goalData, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', LIST, { path: { user_id: userId }, body: goalData, token, idempotent: true }),
    successCallback, errorCallback);
}

/**
 * `ifMatch`: the loaded item's `versionTag` (I-15.06); omit for last-write-wins.
 * @param {string} userId @param {string} goalId @param {string} token @param {Schemas['GoalUpdate'] & { update_children?: boolean }} goalUpdate
 * @param {Done} [successCallback] @param {Fail} [errorCallback] @param {{ ifMatch?: string }} [options]
 */
export function updateGoalAPICall(userId, goalId, token, goalUpdate, successCallback, errorCallback, { ifMatch } = {}) {
  return withCallbacks(apiCall('patch', ITEM, { path: { user_id: userId, goal_id: goalId }, body: goalUpdate, token, ifMatch }),
    successCallback, errorCallback);
}

/**
 * `{ goals: { [goalId]: { total, reached } } }` for goals counted in numbers (I-04.33).
 * @param {string} userId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getGoalProgressAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/goal-progress', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} goalId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function deleteGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', ITEM, { path: { user_id: userId, goal_id: goalId }, token }), successCallback, errorCallback);
}

/**
 * Every goal (the canvas needs them all): `?all=true` of the paginated list (I-15.04), unwrapped to an array.
 * @param {string} userId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getGoalsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', LIST, { path: { user_id: userId }, query: { all: 'true' }, token }).then(listItems),
    successCallback, errorCallback);
}

/**
 * Soft delete (I-04.06): archived with its children; `restoreGoalAPICall` undoes it.
 * @param {string} userId @param {string} goalId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function archiveGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/goals/{goal_id}/archive', { path: { user_id: userId, goal_id: goalId }, token }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} goalId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function restoreGoalAPICall(userId, goalId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/goals/{goal_id}/restore', { path: { user_id: userId, goal_id: goalId }, token }),
    successCallback, errorCallback);
}

/**
 * B-115: the user's own order of one group of sibling goals (same value, same parent goal; `parentId` null for the
 * top level): every active sibling id, first to last. 409 STALE_ORDER if the group changed.
 * @param {string} userId @param {{ valueId: string, parentId?: string | null, ids: string[] }} order @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function reorderGoalsAPICall(userId, { valueId, parentId = null, ids }, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('put', '/api/v1/users/{user_id}/goals/order',
    { path: { user_id: userId }, body: { value_id: valueId, parent_goal_id: parentId, ids }, token }), successCallback, errorCallback);
}
