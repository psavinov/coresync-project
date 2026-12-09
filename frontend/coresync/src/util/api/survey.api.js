// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';

const SURVEY = /** @type {const} */ ('/api/v1/users/{user_id}/survey');

/** The micro-survey due in this context (I-14.13): `{survey: 'csat'|'nps'|null, trigger}`. */
export function getSurveyAPICall(userId, context, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('get', SURVEY, { path: { user_id: userId }, query: { context }, token }),
    successCallback, errorCallback);
}

/** `{survey, trigger, action: 'shown'|'answered'|'dismissed', score?}`; `shown` takes this quarter's slot. */
export function postSurveyAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(apiCall('post', SURVEY, { path: { user_id: userId }, token, body }), successCallback, errorCallback);
}
