import { useEffect, useSyncExternalStore } from 'react';
import { useAuth } from './AuthContext';
import { useNotifications } from './NotificationsContext';
import { FLAGS, useFlag } from './useFlag';
import { getSocialBadgeAPICall } from '../util/api/social.api';

/**
 * Community badge (I-06.17, plans/06 §6.5): pending received invites + unread messages, from `GET /social/badge`.
 *
 * One shared poller for the whole page however many components show the count (header link, tab bar, Community
 * sub-nav): every 60 s with `If-None-Match`, so an unchanged count costs a 304. It pauses while the tab is hidden and
 * polls at once when the tab comes back, when an `invite.received` / `message.received` notification arrives over
 * SSE or a `chat.message` ping (I-06.26), and when a screen calls `refreshSocialBadge()` after reading a chat or answering an invite.
 */
export const BADGE_POLL_MS = 60000;
const EMPTY = { invites: 0, messages: 0, total: 0 };
const LIVE_TYPES = new Set(['invite.received', 'invite.accepted', 'message.received']);

let state = EMPTY;
let etag = null;
let token = null;
let owner = null;          // user id the current count belongs to
let timer = null;
let subscribers = 0;
const listeners = new Set();

function emit(next) {
  state = next;
  listeners.forEach((listener) => listener());
}

async function poll() {
  if (!token || (typeof document !== 'undefined' && document.hidden)) return;
  const forUser = owner;
  try {
    const out = await getSocialBadgeAPICall(token, etag);
    if (forUser !== owner) return;        // signed out / switched user meanwhile
    etag = out.etag;
    if (!out.notModified && out.data) emit({ ...EMPTY, ...out.data });
  } catch {
    // Keep the last count; the next tick tries again.
  }
}

function onVisible() {
  if (!document.hidden) poll();
}

function start() {
  subscribers += 1;
  if (subscribers > 1) return;
  timer = setInterval(poll, BADGE_POLL_MS);
  document.addEventListener('visibilitychange', onVisible);
  poll();
}

function stop() {
  subscribers -= 1;
  if (subscribers > 0) return;
  clearInterval(timer);
  timer = null;
  document.removeEventListener('visibilitychange', onVisible);
}

/** Ask for a fresh count now (after marking a chat read, accepting or declining an invite). */
export function refreshSocialBadge() {
  return poll();
}

/** Test helper: forget the shared state. */
export function resetSocialBadge() {
  clearInterval(timer);
  timer = null;
  subscribers = 0;
  state = EMPTY;
  etag = null;
  token = null;
  owner = null;
  listeners.clear();
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** `{invites, messages, total}`; all zero while signed out or while the `social` flag is off. */
export function useSocialBadge() {
  const { profile } = useAuth() || {};
  const social = useFlag(FLAGS.SOCIAL, false) === true;
  const live = useNotifications();
  const userId = profile?._id || null;
  const enabled = social && Boolean(userId);
  if (enabled) token = profile.token;      // tokens rotate: always poll with the latest

  useEffect(() => {
    if (!enabled) return undefined;
    if (owner !== userId) {
      owner = userId;
      etag = null;
      emit(EMPTY);
    }
    start();
    return stop;
  }, [enabled, userId]);

  useEffect(() => {
    if (!enabled || !live?.subscribe) return undefined;
    return live.subscribe((event) => {
      if ((event.event === 'notification.created' && LIVE_TYPES.has(event.data?.type)) || event.event === 'chat.message') poll();
    });
  }, [enabled, live]);

  const current = useSyncExternalStore(subscribe, () => state, () => EMPTY);
  return enabled ? current : EMPTY;
}
