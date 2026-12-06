// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';

/** @typedef {(data: any) => void} Done */
/** @typedef {(error: any) => void} Fail */

/**
 * Why a value has its report status, as an AI draft (I-16.08). Resolves to `{kind: 'draft'|'resources', output}`;
 * errors: AI_OPT_IN_REQUIRED, LIMIT_REACHED, AI_DISABLED, AI_UNAVAILABLE.
 * @param {string} userId @param {string} valueId @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function explainReportValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/ai/report-explanation', {
    path: { user_id: userId }, body: { value_id: valueId }, token,
  }), successCallback, errorCallback);
}

/**
 * The latest weekly AI recap (I-16.09): resolves to `{summary: {report_id, week, created_at, kind, output} | null}`.
 * @param {string} userId @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getWeeklyAiSummaryAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/ai/weekly-summary', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/**
 * A measurable draft for a goal title (I-16.06): `{kind: 'draft', output: {title, levels, actions, note}}`,
 * `{kind: 'resources', …}`, or `{kind: 'fallback', items: [catalogue goal ideas]}` when no AI answer came in 10 s.
 * Nothing is saved. Errors: AI_OPT_IN_REQUIRED, LIMIT_REACHED, AI_DISABLED.
 * @param {string} userId @param {{title: string, value_id: string}} body @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function sharpenGoalAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/ai/goal-sharpening', {
    path: { user_id: userId }, body, token,
  }), successCallback, errorCallback);
}
