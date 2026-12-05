// @ts-check
import { request, withCallbacks, listItems } from './client';
import { apiCall } from './typed';

/** @typedef {import('./typed').Schemas} Schemas */
/** @typedef {(data: any) => void} Done */
/** @typedef {(error: any) => void} Fail */

// Paths are written out (not built) so the type checker can match them against the spec.
const ITEM = /** @type {const} */ ('/api/v1/users/{user_id}/values/{value_id}');
const LIST = /** @type {const} */ ('/api/v1/users/{user_id}/values');

/**
 * @param {string} userId @param {Schemas['ValueCreate']} valueData @param {string} token
 * @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function addValueAPICall(userId, valueData, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', LIST, { path: { user_id: userId }, body: valueData, token, idempotent: true }),
    successCallback, errorCallback);
}

/**
 * `ifMatch`: the loaded item's `versionTag` (I-15.06); omit for last-write-wins.
 * @param {string} userId @param {string} valueId @param {string} token @param {Schemas['ValueUpdate']} valueUpdate
 * @param {Done} [successCallback] @param {Fail} [errorCallback] @param {{ ifMatch?: string }} [options]
 */
export function updateValueAPICall(userId, valueId, token, valueUpdate, successCallback, errorCallback, { ifMatch } = {}) {
  return withCallbacks(apiCall('patch', ITEM, { path: { user_id: userId, value_id: valueId }, body: valueUpdate, token, ifMatch }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} valueId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function deleteValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('delete', ITEM, { path: { user_id: userId, value_id: valueId }, token }), successCallback, errorCallback);
}

/**
 * Every value (the canvas needs them all): `?all=true` of the paginated list (I-15.04), unwrapped to an array.
 * @param {string} userId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function getValuesAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', LIST, { path: { user_id: userId }, query: { all: 'true' }, token }).then(listItems),
    successCallback, errorCallback);
}

/**
 * Soft delete (I-04.06): archived with its children; `restoreValueAPICall` undoes it.
 * @param {string} userId @param {string} valueId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback]
 */
export function archiveValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/values/{value_id}/archive', { path: { user_id: userId, value_id: valueId }, token }),
    successCallback, errorCallback);
}

/** @param {string} userId @param {string} valueId @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function restoreValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', '/api/v1/users/{user_id}/values/{value_id}/restore', { path: { user_id: userId, value_id: valueId }, token }),
    successCallback, errorCallback);
}

/** Localized value catalogue (I-03.11, `GET /suggestions/values`): `[{ key, template_key, category, title, description, … }]`. */
export function getValueCatalogueAPICall(lang, query, successCallback, errorCallback) {
  const params = new URLSearchParams({ lang });
  if (query) params.set('q', query);
  return withCallbacks(
    request('GET', `/suggestions/values?${params}`).then((data) => (data?.items || []).map((item) => ({ ...item, template_key: item.key }))),
    successCallback, errorCallback,
  );
}

/** The user's own value order (I-04.10): every active value id, first to last. 409 STALE_ORDER if the set changed. */
/** @param {string} userId @param {string[]} ids @param {string} token @param {Done} [successCallback] @param {Fail} [errorCallback] */
export function reorderValuesAPICall(userId, ids, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('put', '/api/v1/users/{user_id}/values/order', { path: { user_id: userId }, body: { ids }, token }),
    successCallback, errorCallback);
}
