import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useAuth } from './AuthContext';
import { backoffDelay, openEventStream } from '../util/sse';
import { FLAGS, useFlag } from './useFlag';
import { getUnreadCountAPICall } from '../util/api/inbox.api';

const NotificationsContext = createContext(null);
const REPLACED_PAUSE_MS = 30000;
export const HIDDEN_CLOSE_MS = 10 * 60 * 1000;   // all tabs hidden this long → close the stream (I-08.14)
export const POLL_MS = 60000;                     // fallback polling of unread-count
export const FAILURES_BEFORE_POLLING = 3;

const tabId = () => Math.random().toString(36).slice(2);

/**
 * Live notifications (I-08.13/14). One SSE connection per browser: tabs elect a leader with the Web Locks API
 * (`navigator.locks`); the leader holds the stream and rebroadcasts every event on a BroadcastChannel, so ten tabs
 * use one connection. When the leader tab closes, its lock is released and another tab takes over (with
 * `Last-Event-ID`, so nothing is lost). After 10 minutes with every tab hidden the stream is closed; it reconnects
 * with replay when a tab becomes visible. After 3 failed connections, or without streaming fetch, `unread-count`
 * is polled every 60 s until SSE works again. Browsers without Web Locks / BroadcastChannel connect per tab.
 *
 * With the `sse` flag off (I-14.09 kill switch) there is no stream at all: every tab polls the unread count.
 *
 * The stream reconnects with backoff, refreshes the token on `session.reauth` or a 401 and logs out on
 * `session.revoked`. Components read `unread` and `subscribe(fn)` to every event.
 */
export function NotificationsProvider({ children }) {
  const { profile, refresh, logout } = useAuth();
  const live = useFlag(FLAGS.SSE, true) !== false;
  const userId = profile?._id;
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const refreshRef = useRef(refresh);
  refreshRef.current = refresh;
  const logoutRef = useRef(logout);
  logoutRef.current = logout;
  const [unread, setUnread] = useState(null);
  const [status, setStatus] = useState('idle');   // idle | follower | open | retrying | paused | polling | unsupported
  const [leader, setLeader] = useState(false);
  const listeners = useRef(new Set());
  const unreadRef = useRef(null);
  unreadRef.current = unread;

  const apply = useCallback((event) => {
    const data = event.data || {};
    if (event.event === 'unread.count') setUnread(data.unread ?? 0);
    else if (event.event === 'notification.created') setUnread((n) => (n ?? 0) + (data.read_at ? 0 : 1));
    else if (['notification.read', 'notification.read_all', 'notification.cleared'].includes(event.event) && data.unread !== undefined) {
      setUnread(data.unread);
    }
    listeners.current.forEach((fn) => { try { fn(event); } catch { /* a listener must not break the stream */ } });
    return event.event;
  }, []);

  useEffect(() => {
    if (!userId) return undefined;
    const me = tabId();
    const channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel(`coresync-sse:${userId}`) : null;
    const locks = typeof navigator !== 'undefined' && navigator.locks?.request ? navigator.locks : null;
    const visibleTabs = new Map();          // leader: tab id → visible
    const isVisible = () => typeof document === 'undefined' || document.visibilityState !== 'hidden';
    let cancelled = false;
    let leading = false;
    let releaseLock = null;
    let controller = null;
    let retryTimer = null;
    let hiddenTimer = null;
    let pollTimer = null;
    let failures = 0;
    let attempt = 0;
    let paused = false;
    let lastEventId = null;

    const post = (message) => { try { channel?.postMessage(message); } catch { /* channel closed */ } };

    // --- fallback polling ------------------------------------------------------------------------------------
    const poll = () => getUnreadCountAPICall(userId, tokenRef.current, (data) => setUnread(data?.unread ?? 0), () => {});
    const startPolling = () => {
      if (pollTimer || cancelled) return;
      setStatus('polling');
      poll();
      pollTimer = setInterval(poll, POLL_MS);
    };
    const stopPolling = () => { clearInterval(pollTimer); pollTimer = null; };

    // --- the stream (leader only) ----------------------------------------------------------------------------
    const schedule = (delay) => { clearTimeout(retryTimer); if (!cancelled) retryTimer = setTimeout(connect, delay); };

    async function connect() {
      if (cancelled || !leading || paused || !tokenRef.current) return;
      controller = new AbortController();
      let ending = null;
      let opened = false;
      try {
        await openEventStream({
          token: tokenRef.current, lastEventId, signal: controller.signal,
          onEvent: (event) => {
            if (!opened) { opened = true; failures = 0; attempt = 0; stopPolling(); setStatus('open'); }
            if (event.id) lastEventId = event.id;
            post({ type: 'event', event });
            const name = apply(event);
            if (name === 'session.reauth' || name === 'session.revoked' || name === 'stream.closed') ending = event;
          },
        });
      } catch (error) {
        if (cancelled || error?.name === 'AbortError') return;
        if (error?.unsupported) { startPolling(); setStatus('unsupported'); return; }
        if (error?.status === 401) ending = { event: 'session.reauth' };
        else failures += 1;
      }
      if (cancelled || paused) return;
      if (ending?.event === 'session.revoked') { logoutRef.current(); return; }
      if (ending?.event === 'session.reauth') {
        const ok = await refreshRef.current();
        if (!cancelled && ok) schedule(0);
        return;
      }
      if (failures >= FAILURES_BEFORE_POLLING) startPolling();
      else setStatus('retrying');
      schedule(ending?.event === 'stream.closed' ? REPLACED_PAUSE_MS : backoffDelay(attempt++));
    }

    // --- visibility (leader decides for all tabs) --------------------------------------------------------------
    const anyVisible = () => [...visibleTabs.values()].some(Boolean);
    const reviewVisibility = () => {
      if (!leading) return;
      if (anyVisible()) {
        clearTimeout(hiddenTimer);
        hiddenTimer = null;
        if (paused) { paused = false; schedule(0); }
      } else if (!hiddenTimer && !paused) {
        hiddenTimer = setTimeout(() => {
          hiddenTimer = null;
          paused = true;
          controller?.abort();
          clearTimeout(retryTimer);
          setStatus('paused');
        }, HIDDEN_CLOSE_MS);
      }
    };
    const onVisibility = () => {
      visibleTabs.set(me, isVisible());
      post({ type: 'visibility', tab: me, visible: isVisible() });
      reviewVisibility();
    };

    // --- leadership --------------------------------------------------------------------------------------------
    const lead = () => {
      leading = true;
      setLeader(true);
      visibleTabs.clear();
      visibleTabs.set(me, isVisible());
      post({ type: 'who' });                     // followers answer with their visibility
      reviewVisibility();
      connect();
    };

    if (channel) {
      channel.onmessage = ({ data }) => {
        if (!data || cancelled) return;
        if (data.type === 'event' && !leading) { if (data.event.id) lastEventId = data.event.id; apply(data.event); }
        else if (data.type === 'who' && !leading) post({ type: 'visibility', tab: me, visible: isVisible() });
        else if (data.type === 'visibility' && leading) {
          if (!visibleTabs.has(data.tab) && unreadRef.current !== null) {   // a new tab: give it the current count
            post({ type: 'event', event: { event: 'unread.count', data: { unread: unreadRef.current } } });
          }
          visibleTabs.set(data.tab, data.visible);
          reviewVisibility();
        }
        else if (data.type === 'bye' && leading) { visibleTabs.delete(data.tab); reviewVisibility(); }
      };
    }
    if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibility);
    post({ type: 'visibility', tab: me, visible: isVisible() });     // announce this tab to a running leader

    if (!live) {
      startPolling();                            // kill switch: the pre-SSE behaviour
    } else if (locks && channel) {
      setStatus('follower');
      locks.request(`coresync-sse:${userId}`, () => new Promise((resolve) => {
        if (cancelled) { resolve(); return; }
        releaseLock = resolve;
        lead();
      })).catch(() => {});
    } else {
      lead();                                    // no coordination available: one stream per tab
    }

    return () => {
      cancelled = true;
      leading = false;
      post({ type: 'bye', tab: me });
      clearTimeout(retryTimer);
      clearTimeout(hiddenTimer);
      stopPolling();
      controller?.abort();
      releaseLock?.();
      channel?.close();
      if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibility);
      setLeader(false);
      setStatus('idle');
    };
  }, [userId, apply, live]);

  const subscribe = useCallback((fn) => {
    listeners.current.add(fn);
    return () => listeners.current.delete(fn);
  }, []);

  const value = useMemo(() => ({ unread, setUnread, status, leader, subscribe }), [unread, status, leader, subscribe]);
  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>;
}

const OFFLINE = { unread: null, setUnread: () => {}, status: 'idle', leader: false, subscribe: () => () => {} };
export const useNotifications = () => useContext(NotificationsContext) || OFFLINE;
