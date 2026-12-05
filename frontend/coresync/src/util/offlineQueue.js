import { useCallback, useEffect, useState } from 'react';
import { ApiError, newIdempotencyKey } from './api/client';
import { checkInAPICall } from './api/actionLog.api';
import useOnline from './useOnline';

/**
 * Offline check-in queue (I-15.12, plans/15 §15.2): check-ins made without a connection are kept on the device
 * (IndexedDB; memory where it isn't available) and sent when the connection returns.
 *
 * * One entry per occurrence (`user:action:date`): checking the same action again replaces the queued status.
 * * Each entry keeps the `Idempotency-Key` it was queued with (I-15.05), so a replay after a request that did reach
 *   the server (connection lost before the answer) returns the stored answer instead of a duplicate check-in.
 * * Flushing sends entries oldest first and stops at the first network error. 2xx and final 4xx answers remove the
 *   entry (a 4xx such as "action deleted" can't succeed later); 401, 408 and 429 keep it for the next try.
 * * Logout clears the queue (shared devices keep nothing).
 */
const DB_NAME = 'coresync-offline';
const STORE = 'check-ins';
const CHANGED = 'coresync:check-in-queue';
const RETRY_LATER = new Set([401, 408, 429]);

const memory = new Map();
let dbPromise = null;
let counter = 0;
/** Queue order: time first, then a counter for entries queued within the same millisecond. */
const nextOrder = () => Date.now() * 1000 + (counter++ % 1000);

function openDb() {
  if (typeof indexedDB === 'undefined') return Promise.resolve(null);
  if (!dbPromise) {
    dbPromise = new Promise((resolve) => {
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: 'id' });
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);            // private mode etc.: fall back to memory
    });
  }
  return dbPromise;
}

function tx(db, mode, run) {
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(STORE, mode);
    const result = run(transaction.objectStore(STORE));
    transaction.oncomplete = () => resolve(result?.result);
    transaction.onerror = () => reject(transaction.error);
  });
}

async function all() {
  const db = await openDb();
  const items = db ? await tx(db, 'readonly', (store) => store.getAll()) : [...memory.values()];
  return (items || []).sort((a, b) => a.order - b.order);
}

async function put(entry) {
  const db = await openDb();
  if (db) await tx(db, 'readwrite', (store) => store.put(entry)); else memory.set(entry.id, entry);
}

async function remove(id) {
  const db = await openDb();
  if (db) await tx(db, 'readwrite', (store) => store.delete(id)); else memory.delete(id);
}

const announce = () => { if (typeof window !== 'undefined') window.dispatchEvent(new Event(CHANGED)); };
const entryId = (userId, actionId, date) => `${userId}:${actionId}:${date}`;

/** Queued check-ins of a user, oldest first. */
export async function pendingCheckIns(userId) {
  return (await all()).filter((entry) => entry.userId === userId);
}

export async function queueCheckIn(userId, actionId, date, status) {
  const id = entryId(userId, actionId, date);
  const previous = (await all()).find((entry) => entry.id === id);
  // A new status is a different request body: it needs its own key (the server answers 422 to a reused one).
  const idempotencyKey = previous?.status === status ? previous.idempotencyKey : newIdempotencyKey();
  await put({ id, userId, actionId, date, status, idempotencyKey, order: previous?.order ?? nextOrder() });
  announce();
}

/** Drop a queued check-in (Undo before it was sent). True when there was one. */
export async function unqueueCheckIn(userId, actionId, date) {
  const id = entryId(userId, actionId, date);
  const found = (await all()).some((entry) => entry.id === id);
  if (found) { await remove(id); announce(); }
  return found;
}

export async function clearCheckInQueue() {
  const db = await openDb();
  if (db) await tx(db, 'readwrite', (store) => store.clear()); else memory.clear();
  announce();
}

const send = (entry, token) => new Promise((resolve, reject) => {
  checkInAPICall(entry.userId, entry.actionId, entry.date, entry.status, token, resolve, reject,
    { idempotencyKey: entry.idempotencyKey });
});

let flushing = null;

/** Send the user's queued check-ins. Resolves to `{ sent, dropped, left }`. One flush at a time. */
export function flushCheckIns(userId, token) {
  if (flushing) return flushing;
  flushing = (async () => {
    const result = { sent: 0, dropped: 0, left: 0 };
    const entries = await pendingCheckIns(userId);
    for (let i = 0; i < entries.length; i += 1) {
      try {
        // eslint-disable-next-line no-await-in-loop
        await send(entries[i], token);
        // eslint-disable-next-line no-await-in-loop
        await remove(entries[i].id);
        result.sent += 1;
      } catch (error) {
        const status = error instanceof ApiError || typeof error?.status === 'number' ? error.status : 0;
        if (status >= 400 && status < 500 && !RETRY_LATER.has(status)) {
          // eslint-disable-next-line no-await-in-loop
          await remove(entries[i].id);
          result.dropped += 1;
        } else {
          result.left = entries.length - i;
          break;
        }
      }
    }
    if (result.sent || result.dropped) announce();
    return result;
  })().finally(() => { flushing = null; });
  return flushing;
}

/**
 * `{ pending, queue, unqueue }` for a signed-in user: `pending` is the list of queued check-ins (kept current),
 * and the queue is flushed when the connection returns (and on mount). `onFlushed(result)` runs after a flush that
 * sent or dropped something.
 */
export function useCheckInQueue(userId, token, onFlushed) {
  const online = useOnline();
  const [pending, setPending] = useState([]);

  const refresh = useCallback(() => {
    if (!userId) return;
    pendingCheckIns(userId).then(setPending, () => setPending([]));
  }, [userId]);

  useEffect(() => {
    refresh();
    window.addEventListener(CHANGED, refresh);
    return () => window.removeEventListener(CHANGED, refresh);
  }, [refresh]);

  useEffect(() => {
    if (!online || !userId || !token) return;
    flushCheckIns(userId, token).then((result) => {
      if ((result.sent || result.dropped) && onFlushed) onFlushed(result);
    }, () => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [online, userId, token]);

  const queue = useCallback((actionId, date, status) => queueCheckIn(userId, actionId, date, status), [userId]);
  const unqueue = useCallback((actionId, date) => unqueueCheckIn(userId, actionId, date), [userId]);
  return { pending, queue, unqueue };
}
