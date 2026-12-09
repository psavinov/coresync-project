// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';

/**
 * Check-ins (I-02.02/I-02.03): mark today's occurrence of an action done or skipped, or undo it.
 * `idempotencyKey`: the key a queued check-in was stored with (I-15.12), so a replay can't duplicate it.
 * @param {string} userId @param {string} actionId @param {string} date @param {string} status @param {string} token
 * @param {(data: any) => void} [successCallback] @param {(error: any) => void} [errorCallback]
 * @param {{ idempotencyKey?: string }} [options]
 */
export function checkInAPICall(userId, actionId, date, status, token, successCallback, errorCallback, { idempotencyKey } = {}) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/actions/{action_id}/logs', {
    path: { user_id: userId, action_id: actionId }, token, body: { date, status }, idempotent: true, idempotencyKey,
  }), successCallback, errorCallback);
}

export function undoCheckInAPICall(userId, actionId, date, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', '/api/v1/users/{user_id}/actions/{action_id}/logs/{date}',
    { path: { user_id: userId, action_id: actionId, date }, token }), successCallback, errorCallback);
}

/** Expected / done / skipped occurrences per value and goal over the last `days` (7 or 28) days (I-04.07). */
export function getFollowThroughAPICall(userId, days, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/follow-through', { path: { user_id: userId }, query: { days }, token }),
    successCallback, errorCallback);
}

/** Check-ins between two local days (inclusive, "YYYY-MM-DD"), oldest first. */
export function getActionLogsAPICall(userId, from, to, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/action-logs', { path: { user_id: userId }, query: { from, to }, token }),
    successCallback, errorCallback);
}

/** Due days in the last `days` (1–14) before today with no check-in, oldest first (weekly review, I-02.22). */
export function getMissedOccurrencesAPICall(userId, days, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/missed-occurrences', { path: { user_id: userId }, query: { days }, token }),
    successCallback, errorCallback);
}
