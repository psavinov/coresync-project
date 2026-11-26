import { request, withCallbacks } from './client';

export function generateReportAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/report?v=1`, { token }), successCallback, errorCallback);
}

/** Report engine v2 (I-02.08): `{algorithm_version, metrics, insights: {problems, top, wins}, inputs_summary}`. */
export function getReportV2APICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/report`, { token }), successCallback, errorCallback);
}
