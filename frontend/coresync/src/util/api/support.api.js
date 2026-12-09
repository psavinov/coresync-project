// @ts-check
import { apiCall } from './typed';

/** In-app feedback widget (I-14.12): `{type, body, subject?, context, screenshot?}` → `{_id, ref, status}`. */
export function sendFeedbackAPICall(body, token) {
  return apiCall('post', '/api/v1/support/tickets', { token, body, idempotent: true });
}
