import { request, withCallbacks } from './client';

export function generateReportAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/report?v=1`, { token }), successCallback, errorCallback);
}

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

/** Saved report snapshots, newest first (I-02.17): `[{id, created_at, trigger, alignment, follow_through, …}]`. */
export function listReportSnapshotsAPICall(userId, limit, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/reports?limit=${limit}`, { token }), successCallback, errorCallback);
}
