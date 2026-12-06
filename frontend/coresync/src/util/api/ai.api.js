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
