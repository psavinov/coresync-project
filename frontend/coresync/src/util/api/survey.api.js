import { request, withCallbacks } from './client';

/** The micro-survey due in this context (I-14.13): `{survey: 'csat'|'nps'|null, trigger}`. */
export function getSurveyAPICall(userId, context, token, successCallback, errorCallback) {
  return withCallbacks(request('GET', `/users/${userId}/survey?context=${encodeURIComponent(context)}`, { token }),
    successCallback, errorCallback);
}

/** `{survey, trigger, action: 'shown'|'answered'|'dismissed', score?}`; `shown` takes this quarter's slot. */
export function postSurveyAPICall(userId, body, token, successCallback, errorCallback) {
  return withCallbacks(request('POST', `/users/${userId}/survey`, { token, body }), successCallback, errorCallback);
}
