import { request } from './client';

/**
 * Community (plans/06 §6.4). Cards carry only an opaque `card_id` (per viewer, I-06.02): never a user id.
 *   getMatchesAPICall → { items: [card], labels: { values: {key: title} }, next_cursor }   (I-06.09)
 *   sendInviteAPICall → { id, status, expires_at }                                        (I-06.11)
 */
export function getMatchesAPICall(token, cursor) {
  const query = cursor ? `?${new URLSearchParams({ cursor })}` : '';
  return request('GET', `/social/matches${query}`, { token });
}

export function dismissMatchAPICall(token, cardId) {
  return request('POST', `/social/matches/${encodeURIComponent(cardId)}/dismiss`, { token });
}

export function sendInviteAPICall(token, { cardId, presetId, message }) {
  const body = { candidate_ref: cardId };
  if (presetId) body.preset_id = presetId;
  if (message && message.trim()) body.message = message.trim();
  return request('POST', '/social/invites', { token, body });
}

/** `{items}`: received = pending invites with the sender's anonymous card (`from`); sent = `{status, to}` (I-06.12). */
export function getInvitesAPICall(token, box) {
  return request('GET', `/social/invites?box=${box === 'sent' ? 'sent' : 'received'}`, { token });
}

/** action: accept | decline | withdraw. Accept answers `{contact_id, conversation_id, person}`. */
export function respondInviteAPICall(token, inviteId, action) {
  return request('POST', `/social/invites/${encodeURIComponent(inviteId)}/${action}`, { token });
}

export function blockPersonAPICall(token, userRef) {
  return request('POST', '/social/blocks', { token, body: { user_ref: userRef } });
}
