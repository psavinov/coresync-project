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
  return request('POST', '/social/invites', { token, body, idempotent: true });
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

/**
 * Contacts and chat (I-06.14, I-06.16, I-06.22). Polling calls take the last `etag` and resolve to
 * `{ notModified, etag, data }` (see client.request).
 *   getContactsAPICall      → { items: [{ id, person, user_ref, conversation_id, last_message_at, last_message_preview }] }
 *   getConversationsAPICall → { items: [{ id, contact_id, person, last_message_at, last_message_preview, unread }], unread_total }
 *   getMessagesAPICall      → { items: [{ id, mine, body, created_at, read? }], next_before }   (newest first)
 *   pollMessagesAPICall     → new messages after `afterId`, oldest first
 *   getSocialBadgeAPICall   → { invites, messages, total }   (I-06.17)
 */
export function getContactsAPICall(token) {
  return request('GET', '/social/contacts', { token });
}

export function removeContactAPICall(token, contactId) {
  return request('DELETE', `/social/contacts/${encodeURIComponent(contactId)}`, { token });
}

export function getConversationsAPICall(token, etag = null) {
  return request('GET', '/social/conversations', { token, etag });
}

export function getMessagesAPICall(token, conversationId, before) {
  const query = before ? `?${new URLSearchParams({ before })}` : '';
  return request('GET', `/social/conversations/${encodeURIComponent(conversationId)}/messages${query}`, { token });
}

export function pollMessagesAPICall(token, conversationId, afterId, etag = null) {
  const query = new URLSearchParams({ after: afterId });
  return request('GET', `/social/conversations/${encodeURIComponent(conversationId)}/messages?${query}`, { token, etag });
}

export function sendMessageAPICall(token, conversationId, body, confirm = false) {
  const payload = confirm ? { body, confirm: true } : { body };
  return request('POST', `/social/conversations/${encodeURIComponent(conversationId)}/messages`, { token, body: payload });
}

export function markConversationReadAPICall(token, conversationId) {
  return request('POST', `/social/conversations/${encodeURIComponent(conversationId)}/read`, { token });
}

/** context: card | invite | message | contact; reason: one of REPORT_REASONS (social/models.py). */
export function reportPersonAPICall(token, { targetRef, context, reason, note, refId }) {
  const body = { target_ref: targetRef, context, reason };
  if (note && note.trim()) body.note = note.trim();
  if (refId) body.ref_id = refId;
  return request('POST', '/social/reports', { token, body, idempotent: true });
}

export function getSocialBadgeAPICall(token, etag = null) {
  return request('GET', '/social/badge', { token, etag });
}
