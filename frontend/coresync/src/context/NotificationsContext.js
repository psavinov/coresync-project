import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useAuth } from './AuthContext';
import { backoffDelay, openEventStream } from '../util/sse';

const NotificationsContext = createContext(null);
const REPLACED_PAUSE_MS = 30000;

/**
 * Live notifications (I-08.13): one SSE connection while logged in. Reconnects with backoff and `Last-Event-ID`
 * (nothing is lost), refreshes the token on `session.reauth` or a 401, logs out on `session.revoked`. Components
 * read `unread` and `subscribe(fn)` to every event. One stream per browser (leader election) is I-08.14.
 */
export function NotificationsProvider({ children }) {
  const { profile, refresh, logout } = useAuth();
  const token = profile?.token;
  const userId = profile?._id;
  const tokenRef = useRef(token);
  tokenRef.current = token;
  const [unread, setUnread] = useState(null);
  const [status, setStatus] = useState('idle');          // idle | open | retrying | unsupported
  const listeners = useRef(new Set());
  const lastEventId = useRef(null);

  const handle = useCallback((event) => {
    if (event.id) lastEventId.current = event.id;
    const data = event.data || {};
    if (event.event === 'unread.count') setUnread(data.unread ?? 0);
    else if (event.event === 'notification.created') setUnread((n) => (n ?? 0) + (data.read_at ? 0 : 1));
    else if ((event.event === 'notification.read' || event.event === 'notification.read_all') && data.unread !== undefined) {
      setUnread(data.unread);
    }
    listeners.current.forEach((fn) => { try { fn(event); } catch { /* a listener must not break the stream */ } });
    return event.event;
  }, []);

  useEffect(() => {
    if (!userId) return undefined;
    let cancelled = false;
    let timer = null;
    let controller = null;
    let attempt = 0;

    const schedule = (delay) => { if (!cancelled) timer = setTimeout(connect, delay); };

    async function connect() {
      if (cancelled || !tokenRef.current) return;
      controller = new AbortController();
      let ending = null;
      try {
        setStatus('open');
        await openEventStream({
          token: tokenRef.current, lastEventId: lastEventId.current, signal: controller.signal,
          onEvent: (event) => {
            attempt = 0;
            const name = handle(event);
            if (name === 'session.reauth' || name === 'session.revoked' || name === 'stream.closed') ending = event;
          },
        });
      } catch (error) {
        if (cancelled || error?.name === 'AbortError') return;
        if (error?.unsupported) { setStatus('unsupported'); return; }
        if (error?.status === 401) ending = { event: 'session.reauth' };
      }
      if (cancelled) return;
      if (ending?.event === 'session.revoked') { logout(); return; }
      if (ending?.event === 'session.reauth') {
        const ok = await refresh();
        if (!cancelled && ok) schedule(0);
        return;
      }
      setStatus('retrying');
      schedule(ending?.event === 'stream.closed' ? REPLACED_PAUSE_MS : backoffDelay(attempt++));
    }

    connect();
    return () => { cancelled = true; clearTimeout(timer); controller?.abort(); setStatus('idle'); };
  }, [userId, handle, refresh, logout]);

  const subscribe = useCallback((fn) => {
    listeners.current.add(fn);
    return () => listeners.current.delete(fn);
  }, []);

  const value = useMemo(() => ({ unread, setUnread, status, subscribe }), [unread, status, subscribe]);
  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>;
}

const OFFLINE = { unread: null, setUnread: () => {}, status: 'idle', subscribe: () => () => {} };
export const useNotifications = () => useContext(NotificationsContext) || OFFLINE;
