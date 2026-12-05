import { request, withCallbacks, listItems } from './client';

export function addValueAPICall(userId, valueData, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/values`, { token, body: valueData, idempotent: true }), successCallback, errorCallback);
}

/** `ifMatch`: the loaded item's `versionTag` (I-15.06); omit for last-write-wins. */
export function updateValueAPICall(userId, valueId, token, valueUpdate, successCallback, errorCallback, { ifMatch } = {}) {
  return withCallbacks(request('PATCH', `/users/${userId}/values/${valueId}`, { token, body: valueUpdate, ifMatch }), successCallback, errorCallback);
}

export function deleteValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/values/${valueId}`, { token }), successCallback, errorCallback);
}

/** Every value (the canvas needs them all): `?all=true` of the paginated list (I-15.04), unwrapped to an array. */
export function getValuesAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/values?all=true`, { token }).then(listItems), successCallback, errorCallback);
}

/** Soft delete (I-04.06): archived with its children; `restoreValueAPICall` undoes it. */
export function archiveValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/values/${valueId}/archive`, { token }), successCallback, errorCallback);
}

export function restoreValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/values/${valueId}/restore`, { token }), successCallback, errorCallback);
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
export function reorderValuesAPICall(userId, ids, token, successCallback, errorCallback) {
  return withCallbacks(request('PUT', `/users/${userId}/values/order`, { token, body: { ids } }), successCallback, errorCallback);
}
