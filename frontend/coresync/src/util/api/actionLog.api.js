import { request, withCallbacks } from './client';

/**
 * Check-ins (I-02.02/I-02.03): mark today's occurrence of an action done or skipped, or undo it.
 * `idempotencyKey`: the key a queued check-in was stored with (I-15.12), so a replay can't duplicate it.
 */
export function checkInAPICall(userId, actionId, date, status, token, successCallback, errorCallback, { idempotencyKey } = {}) {
  return withCallbacks(request('POST', `/users/${userId}/actions/${actionId}/logs`,
    { token, body: { date, status }, idempotent: true, idempotencyKey }), successCallback, errorCallback);
}

export function undoCheckInAPICall(userId, actionId, date, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/actions/${actionId}/logs/${date}`, { token }),
    successCallback, errorCallback);
}

/** Expected / done / skipped occurrences per value and goal over the last `days` (7 or 28) days (I-04.07). */
export function getFollowThroughAPICall(userId, days, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/follow-through?days=${days}`, { token }), successCallback, errorCallback);
}

/** Check-ins between two local days (inclusive, "YYYY-MM-DD"), oldest first. */
export function getActionLogsAPICall(userId, from, to, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/action-logs?from=${from}&to=${to}`, { token }), successCallback, errorCallback);
}

/** Due days in the last `days` (1–14) before today with no check-in, oldest first (weekly review, I-02.22). */
export function getMissedOccurrencesAPICall(userId, days, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/missed-occurrences?days=${days}`, { token }), successCallback, errorCallback);
}
