import { request, withCallbacks } from './client';

export function generateReportAPICall(userId, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/report`, { token }), successCallback, errorCallback);
}
