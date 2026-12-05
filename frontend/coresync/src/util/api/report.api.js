import { request, withCallbacks, listItems } from './client';

/** Report engine v2 (I-02.08): `{algorithm_version, metrics, insights: {problems, top, wins}, inputs_summary}`. */
export function getReportV2APICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/report`, { token }), successCallback, errorCallback);
}

/** Hide an insight entity (or `_`, the whole insight) for 30 days (I-02.16); `restoreInsightAPICall` undoes it. */
export function dismissInsightAPICall(userId, code, entityId, token, successCallback, errorCallback) {
  return withCallbacks(request('PUT', `/users/${userId}/insights/${code}/${entityId}/dismiss`, { token, body: {} }),
    successCallback, errorCallback);
}

export function restoreInsightAPICall(userId, code, entityId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/insights/${code}/${entityId}/dismiss`, { token }),
    successCallback, errorCallback);
}

/** Saved report snapshots, newest first (I-02.17): `[{id, created_at, trigger, alignment, follow_through, …}]`
 * (the first page of the paginated list, I-15.04). */
export function listReportSnapshotsAPICall(userId, limit, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/reports?limit=${limit}`, { token }).then(listItems), successCallback, errorCallback);
}

/** Diff of two snapshots, older first whatever the order (I-02.19). */
export function compareReportsAPICall(userId, a, b, token, successCallback, errorCallback) {
  const query = new URLSearchParams({ a, b }).toString();
  return withCallbacks(request('GET', `/users/${userId}/reports/compare?${query}`, { token }), successCallback, errorCallback);
}

/** Why the score changed (I-02.24): between the latest two snapshots, or `a` and `b` when given. */
export function explainScoreAPICall(userId, a, b, token, successCallback, errorCallback) {
  const query = a && b ? `?${new URLSearchParams({ a, b }).toString()}` : '';
  return withCallbacks(request('GET', `/users/${userId}/reports/why${query}`, { token }), successCallback, errorCallback);
}

/** Save a snapshot now; `{trigger: 'review', focus_goal_ids}` when the weekly review is finished (I-02.22). */
export function createReportSnapshotAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/reports`, { token, body, idempotent: true }), successCallback, errorCallback);
}
