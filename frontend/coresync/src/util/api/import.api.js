// @ts-check
import { apiUrl, withCallbacks } from './client';
import { apiCall } from './typed';

/** @typedef {import('./typed').Schemas} Schemas */
/** @typedef {(data: any) => void} Done */
/** @typedef {(error: any) => void} Fail */

/** I-15.14: starter files served by the API (no account needed). */
export const IMPORT_TEMPLATES = ['coresync.csv', 'coresync.json', 'habits.csv'];
export const importTemplateUrl = (/** @type {string} */ name) => apiUrl(`/import/templates/${name}`);

/**
 * What importing `content` would do, row by row. Nothing is saved.
 * @param {string} userId @param {Schemas['ImportRequest']} body @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function previewImportAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/import/preview', { path: { user_id: userId }, body, token }),
    successCallback, errorCallback);
}

/**
 * Import the valid rows (checked again on the server); invalid rows are skipped and listed.
 * @param {string} userId @param {Schemas['ImportRequest']} body @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function runImportAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/import', { path: { user_id: userId }, body, token, idempotent: true }),
    successCallback, errorCallback);
}
