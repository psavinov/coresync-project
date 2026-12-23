// @ts-check
import { withCallbacks, listItems } from './client';
import { apiCall } from './typed';

/** @typedef {import('./typed').Schemas} Schemas */
/** @typedef {(data: any) => void} Done */
/** @typedef {(error: any) => void} Fail */

// Paths are written out (not built) so the type checker can match them against the spec.
const ITEM = /** @type {const} */ ('/api/v1/users/{user_id}/actions/{action_id}');
const LIST = /** @type {const} */ ('/api/v1/users/{user_id}/actions');

/**
 * @param {string} userId @param {Schemas['ActionCreate']} actionData @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function addActionAPICall(userId, actionData, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', LIST, { path: { user_id: userId }, body: actionData, token, idempotent: true }),
    successCallback, errorCallback);
}

/**
 * `ifMatch`: the loaded item's `versionTag` (I-15.06); omit for last-write-wins.
 * @param {string} userId @param {string} actionId @param {string} token @param {Schemas['ActionUpdate']} actionUpdate
 * @param {Done} [successCallback] @param {Fail} [errorCallback] @param {{ ifMatch?: string }} [options]
 */
export function updateActionAPICall(userId, actionId, token, actionUpdate, successCallback, errorCallback, { ifMatch } = {}) {
  return withCallbacks(apiCall('patch', ITEM, { path: { user_id: userId, action_id: actionId }, body: actionUpdate, token, ifMatch }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} actionId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function deleteActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', ITEM, { path: { user_id: userId, action_id: actionId }, token }), successCallback, errorCallback);
}

/**
 * I-04.28: go on with a repeating action whose end date has passed: due again from today, no end date.
 * @param {string} userId @param {string} actionId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function renewActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/{action_id}/renew', { path: { user_id: userId, action_id: actionId }, token }),
    successCallback, errorCallback);
}

/**
 * I-04.30: pause one action from today, up to `until` ("YYYY-MM-DD", the first active day again) or until resumed.
 * @param {string} userId @param {string} actionId @param {string | null} until @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function pauseActionAPICall(userId, actionId, until, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/{action_id}/pause', { path: { user_id: userId, action_id: actionId }, body: { until }, token }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} actionId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function resumeActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/{action_id}/resume', { path: { user_id: userId, action_id: actionId }, token }),
    successCallback, errorCallback);
}

/**
 * "Pause everything": answers `{paused: {from, until?}}`.
 * @param {string} userId @param {string | null} until @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function pauseEverythingAPICall(userId, until, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/pause', { path: { user_id: userId }, body: { until }, token }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function resumeEverythingAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/resume', { path: { user_id: userId }, token }), successCallback, errorCallback);
}

/**
 * Every action (the canvas needs them all): `?all=true` of the paginated list (I-15.04), unwrapped to an array.
 * @param {string} userId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getActionsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', LIST, { path: { user_id: userId }, query: { all: 'true' }, token }).then(listItems),
    successCallback, errorCallback);
}

/**
 * Soft delete (I-04.06): archived with its children; `restoreActionAPICall` undoes it.
 * @param {string} userId @param {string} actionId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function archiveActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/{action_id}/archive', { path: { user_id: userId, action_id: actionId }, token }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} actionId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function restoreActionAPICall(userId, actionId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/{action_id}/restore', { path: { user_id: userId, action_id: actionId }, token }),
    successCallback, errorCallback);
}

/**
 * Several actions in one request (I-03.13 bulk add): all are created or none. Resolves to the created actions.
 * @param {string} userId @param {Schemas['ActionCreate'][]} actions @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function addActionsBatchAPICall(userId, actions, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/batch', { path: { user_id: userId }, body: { actions }, token, idempotent: true }),
    successCallback, errorCallback);
}
