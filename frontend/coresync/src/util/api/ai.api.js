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

/**
 * Better times for up to 2 actions (I-16.13; plan feature `ai.coaching`, flag `ai_coaching`): resolves to
 * `{kind, output: {items: [{action_id, kind: 'time'|'weekday', text, to_time, to_weekday}]}, actions: {id: {version,
 * start_date, end_date, goal_id, …}}}`. Doesn't use the daily AI quota.
 * @param {string} userId @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getRescheduleAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/ai/reschedule', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/**
 * "Not now" on a coaching draft for one action (28 days); `restore` undoes it.
 * @param {string} userId @param {string} useCase @param {string} actionId @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback] @param {{ restore?: boolean }} [options]
 */
export function dismissAiDraftAPICall(userId, useCase, actionId, token, successCallback, errorCallback, { restore } = {}) {
  return withCallbacks(apiCall(restore ? 'delete' : 'put', '/api/v1/users/{user_id}/ai/drafts/{use_case}/{action_id}/dismiss', {
    path: { user_id: userId, use_case: useCase, action_id: actionId }, token,
  }), successCallback, errorCallback);
}

/**
 * Up to 2 actions likely to be missed this week (I-16.14; plan feature `ai.coaching`): resolves to `{kind, output:
 * {items: [{action_id, chance_pct, text, remedy: 'time'|'pause'|'smaller', to_time}]}, actions: {id: {…}}}`.
 * @param {string} userId @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getSlipRiskAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/ai/slip-risk', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/**
 * At most one question about what keeps getting in the way of an action (I-16.15; plan feature `ai.coaching`):
 * `{kind, output: {items: [{action_id, theme, text, remedy: 'time'|'goal'|'reminder'|'value', to_time, value_id}]},
 * actions: {id: {…}}}`.
 * @param {string} userId @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getReflectionAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', '/api/v1/users/{user_id}/ai/reflection', { path: { user_id: userId }, token }),
    successCallback, errorCallback);
}

/**
 * An action draft from one sentence (I-16.16; every plan, no AI opt-in): `{kind: 'draft', output: {summary,
 * repeat_rule, weekdays, times_per_week, time, start, goal_id, goal_choices, type, confidence}}` or
 * `{kind: 'resources'}`. Nothing is saved.
 * @param {string} userId @param {string} text @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function quickAddAPICall(userId, text, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/ai/quick-add', { path: { user_id: userId }, token,
    body: { text } }), successCallback, errorCallback);
}
