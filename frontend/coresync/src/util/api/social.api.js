// @ts-check
import { request } from './client';
import { apiCall } from './typed';

/**
 * Community (plans/06 §6.4). Cards carry only an opaque `card_id` (per viewer, I-06.02): never a user id.
 *   getMatchesAPICall → { items: [card], labels: { values: {key: title} }, next_cursor }   (I-06.09)
 *   sendInviteAPICall → { id, status, expires_at }                                        (I-06.11)
 */
const MESSAGES = /** @type {const} */ ('/api/v1/social/conversations/{conversation_id}/messages');

export function getMatchesAPICall(token, cursor) {
  return apiCall('get', '/api/v1/social/matches', { query: { cursor: cursor || undefined }, token });
}

export function dismissMatchAPICall(token, cardId) {
  return apiCall('post', '/api/v1/social/matches/{card_id}/dismiss', { path: { card_id: cardId }, token });
}

export function sendInviteAPICall(token, { cardId, presetId, message }) {
  /** @type {{ candidate_ref: string, preset_id?: string, message?: string }} */
  const body = { candidate_ref: cardId };
  if (presetId) body.preset_id = presetId;
  if (message && message.trim()) body.message = message.trim();
  return apiCall('post', '/api/v1/social/invites', { token, body, idempotent: true });
}

/** `{items}`: received = pending invites with the sender's anonymous card (`from`); sent = `{status, to}` (I-06.12). */
export function getInvitesAPICall(token, box) {
  return apiCall('get', '/api/v1/social/invites', { query: { box: box === 'sent' ? 'sent' : 'received' }, token });
}

/** action: accept | decline | withdraw. Accept answers `{contact_id, conversation_id, person}`. The action is a path
 * segment, so this stays on the untyped request(). */
export function respondInviteAPICall(token, inviteId, action) {
  return request('POST', `/social/invites/${encodeURIComponent(inviteId)}/${action}`, { token });
}

export function blockPersonAPICall(token, userRef) {
  return apiCall('post', '/api/v1/social/blocks', { token, body: { user_ref: userRef } });
}

/**
 * Contacts and chat (I-06.14, I-06.16, I-06.22). Polling calls take the last `etag` and resolve to
 * `{ notModified, etag, data }` (see client.request).
 *   getContactsAPICall      → { items: [{ id, person, user_ref, conversation_id, last_message_at, last_message_preview }] }
 *   getConversationsAPICall → { items: [{ id, contact_id, person, last_message_at, last_message_preview, unread }], unread_total }
 *   getMessagesAPICall      → { items: [{ id, mine, body, created_at, read? }], next_before }   (newest first)
 *   pollMessagesAPICall     → new messages after `afterId`, oldest first
 *   getSocialBadgeAPICall   → { invites, messages, total }   (I-06.17)
 * The polling calls stay on the untyped request(): with `etag` they resolve to `{ notModified, etag, data }`, not the
 * typed body.
 */
export function getContactsAPICall(token) {
  return apiCall('get', '/api/v1/social/contacts', { token });
}

export function removeContactAPICall(token, contactId) {
  return apiCall('delete', '/api/v1/social/contacts/{contact_id}', { path: { contact_id: contactId }, token });
}

export function getConversationsAPICall(token, etag = null) {
  return request('GET', '/social/conversations', { token, etag });
}

export function getMessagesAPICall(token, conversationId, before) {
  return apiCall('get', MESSAGES, { path: { conversation_id: conversationId }, query: { before: before || undefined }, token });
}

export function pollMessagesAPICall(token, conversationId, afterId, etag = null) {
  const query = new URLSearchParams({ after: afterId });
  return request('GET', `/social/conversations/${encodeURIComponent(conversationId)}/messages?${query}`, { token, etag });
}

export function sendMessageAPICall(token, conversationId, body, confirm = false) {
  const payload = confirm ? { body, confirm: true } : { body };
  return apiCall('post', MESSAGES, { path: { conversation_id: conversationId }, token, body: payload });
}

export function markConversationReadAPICall(token, conversationId) {
  return apiCall('post', '/api/v1/social/conversations/{conversation_id}/read', { path: { conversation_id: conversationId }, token });
}

/** context: card | invite | message | contact; reason: one of REPORT_REASONS (social/models.py). */
export function reportPersonAPICall(token, { targetRef, context, reason, note, refId }) {
  /** @type {any} */
  const body = { target_ref: targetRef, context, reason };
  if (note && note.trim()) body.note = note.trim();
  if (refId) body.ref_id = refId;
  return apiCall('post', '/api/v1/social/reports', { token, body, idempotent: true });
}

export function getSocialBadgeAPICall(token, etag = null) {
  return request('GET', '/social/badge', { token, etag });
}
