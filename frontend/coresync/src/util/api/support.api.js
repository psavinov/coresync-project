import { request } from './client';

/** In-app feedback widget (I-14.12): `{type, body, subject?, context, screenshot?}` → `{_id, ref, status}`. */
export function sendFeedbackAPICall(body, token) {
  return request('POST', '/api/v1/support/tickets', { token, body, idempotent: true });
}
