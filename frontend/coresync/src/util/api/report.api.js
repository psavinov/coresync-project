import { request, withCallbacks } from './client';

export function generateReportAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/report?v=1`, { token }), successCallback, errorCallback);
}
