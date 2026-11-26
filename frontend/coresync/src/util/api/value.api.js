import { request, withCallbacks } from './client';

export function addValueAPICall(userId, valueData, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/values`, { token, body: valueData }), successCallback, errorCallback);
}

export function updateValueAPICall(userId, valueId, token, valueUpdate, successCallback, errorCallback) {
  return withCallbacks(request('PATCH', `/users/${userId}/values/${valueId}`, { token, body: valueUpdate }), successCallback, errorCallback);
}

export function deleteValueAPICall(userId, valueId, token, successCallback, errorCallback) {
  return withCallbacks(request('DELETE', `/users/${userId}/values/${valueId}`, { token }), successCallback, errorCallback);
}

export function getDefaultValuesAPICall(successCallback, errorCallback) {
  return withCallbacks(request('GET', '/default_values'), successCallback, errorCallback);
}

export function getValuesAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/values`, { token }), successCallback, errorCallback);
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
