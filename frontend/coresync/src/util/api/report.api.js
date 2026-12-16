// @ts-check
import { withCallbacks, listItems } from './client';
import { apiCall } from './typed';

const DISMISS = /** @type {const} */ ('/api/v1/users/{user_id}/insights/{code}/{entity_id}/dismiss');
const SNAPSHOTS = /** @type {const} */ ('/api/v1/users/{user_id}/reports');

/** Report engine v2 (I-02.08): `{algorithm_version, metrics, insights: {problems, top, wins}, inputs_summary}`. */
export function getReportV2APICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/report', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/** Hide an insight entity (or `_`, the whole insight) for 30 days (I-02.16); `restoreInsightAPICall` undoes it. */
export function dismissInsightAPICall(userId, code, entityId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('put', DISMISS, { path: { user_id: userId, code, entity_id: entityId }, token, body: {} }),
    successCallback, errorCallback);
}

export function restoreInsightAPICall(userId, code, entityId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', DISMISS, { path: { user_id: userId, code, entity_id: entityId }, token }),
    successCallback, errorCallback);
}

/** Saved report snapshots, newest first (I-02.17): `[{id, created_at, trigger, alignment, follow_through, …}]`
 * (the first page of the paginated list, I-15.04). */
export function listReportSnapshotsAPICall(userId, limit, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', SNAPSHOTS, { path: { user_id: userId }, query: { limit }, token }).then(listItems),
    successCallback, errorCallback);
}

/** One saved report for its page (RP-01): metrics, insights, the names it stored and its previous / next. */
export function getReportSnapshotAPICall(userId, reportId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/reports/{report_id}', { path: { user_id: userId, report_id: reportId }, token }),
    successCallback, errorCallback);
}

/** Diff of two snapshots, older first whatever the order (I-02.19). */
export function compareReportsAPICall(userId, a, b, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/reports/compare', { path: { user_id: userId }, query: { a, b }, token }),
    successCallback, errorCallback);
}

/** Why the score changed (I-02.24): between the latest two snapshots, or `a` and `b` when given. */
export function explainScoreAPICall(userId, a, b, token, successCallback, errorCallback) {
  const query = a && b ? { a, b } : undefined;
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/reports/why', { path: { user_id: userId }, query, token }),
    successCallback, errorCallback);
}

/** Save a snapshot now; `{trigger: 'review', focus_goal_ids}` when the weekly review is finished (I-02.22). */
export function createReportSnapshotAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', SNAPSHOTS, { path: { user_id: userId }, token, body, idempotent: true }),
    successCallback, errorCallback);
}

/** What-if (RP-04): the score if `changes` were made; nothing is saved. `{alignment, by_value, current}`. */
export function simulateReportAPICall(userId, changes, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/report/simulate', { path: { user_id: userId }, token, body: { changes } }),
    successCallback, errorCallback);
}

/** Weekly recap of one saved report (RP-05): `{id, created_at, trigger, cards: [{code, params}]}`. */
export function getReportRecapAPICall(userId, reportId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/reports/{report_id}/recap', { path: { user_id: userId, report_id: reportId }, token }),
    successCallback, errorCallback);
}

/** This week's focus goals, from the latest weekly review (RP-05): `{since, goals: [{_id, title, value_id, achieved}]}`. */
export function getFocusGoalsAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/focus', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}
