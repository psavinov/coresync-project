import 'fake-indexeddb/auto';
import {
  clearCheckInQueue, flushCheckIns, pendingCheckIns, queueCheckIn, unqueueCheckIn,
} from '../../util/offlineQueue';
import { jsonResponse } from '../../test-utils';

/**
 * A fake API that behaves like the real one for check-ins: one log per (action, date), and the same
 * Idempotency-Key answers with the stored response (I-15.05) instead of doing anything again.
 */
function fakeServer() {
  const logs = new Map();
  const replies = new Map();
  let dropResponses = 0;
  fetch.mockImplementation((url, init) => {
    const key = init.headers['Idempotency-Key'];
    const [, actionId] = url.match(/actions\/([^/]+)\/logs$/);
    const { date, status } = JSON.parse(init.body);
    if (!replies.has(key)) {
      const id = `${actionId}:${date}`;
      logs.set(id, [...(logs.get(id) || []), status]);     // a duplicate would show up as a second entry
      replies.set(key, { action_id: actionId, occurrence_date: date, status });
    }
    if (dropResponses > 0) {                               // the request arrived, the answer never made it back
      dropResponses -= 1;
      return Promise.reject(new TypeError('Failed to fetch'));
    }
    return jsonResponse(replies.get(key));
  });
  return { logs, dropResponses: (n) => { dropResponses = n; } };
}

beforeEach(async () => {
  fetch.mockReset();
  await clearCheckInQueue();
});

describe('offline check-in queue (I-15.12)', () => {
  test('queued in IndexedDB, one entry per occurrence, oldest first', async () => {
    await queueCheckIn('u1', 'a1', '2026-12-05', 'done');
    await queueCheckIn('u1', 'a2', '2026-12-05', 'skipped');
    await queueCheckIn('u1', 'a1', '2026-12-05', 'skipped');          // changed its mind: replaces, keeps its place
    await queueCheckIn('u2', 'a9', '2026-12-05', 'done');
    const mine = await pendingCheckIns('u1');
    expect(mine.map((e) => [e.actionId, e.status])).toEqual([['a1', 'skipped'], ['a2', 'skipped']]);
    expect(await unqueueCheckIn('u1', 'a2', '2026-12-05')).toBe(true);
    expect(await unqueueCheckIn('u1', 'a2', '2026-12-05')).toBe(false);
    expect(await pendingCheckIns('u1')).toHaveLength(1);
  });

  test('no duplicates after reconnect, even when the first answer was lost', async () => {
    const server = fakeServer();
    await queueCheckIn('u1', 'a1', '2026-12-05', 'done');
    await queueCheckIn('u1', 'a2', '2026-12-05', 'done');

    // Reconnect #1: a1 arrives but the connection drops again before any answer (also the client's own retry).
    server.dropResponses(2);
    expect(await flushCheckIns('u1', 'tok')).toEqual({ sent: 0, dropped: 0, left: 2 });
    expect(await pendingCheckIns('u1')).toHaveLength(2);

    expect(await flushCheckIns('u1', 'tok')).toEqual({ sent: 2, dropped: 0, left: 0 });   // reconnect #2
    expect(server.logs.get('a1:2026-12-05')).toEqual(['done']);                          // once, not twice
    expect(server.logs.get('a2:2026-12-05')).toEqual(['done']);
    const keys = fetch.mock.calls.filter(([url]) => url.includes('/actions/a1/')).map(([, init]) => init.headers['Idempotency-Key']);
    expect(keys).toHaveLength(3);                                                         // client retry + reconnect
    expect(new Set(keys).size).toBe(1);                                                   // the retry reused the key
    expect(await pendingCheckIns('u1')).toEqual([]);
  });

  test('two reconnect events at once send each check-in once', async () => {
    const server = fakeServer();
    await queueCheckIn('u1', 'a1', '2026-12-05', 'done');
    const [first, second] = await Promise.all([flushCheckIns('u1', 'tok'), flushCheckIns('u1', 'tok')]);
    expect(first).toBe(second);
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(server.logs.get('a1:2026-12-05')).toEqual(['done']);
  });

  test('a changed status gets a new key (the server refuses a reused key with another body)', async () => {
    await queueCheckIn('u1', 'a1', '2026-12-05', 'done');
    const [before] = await pendingCheckIns('u1');
    await queueCheckIn('u1', 'a1', '2026-12-05', 'done');
    expect((await pendingCheckIns('u1'))[0].idempotencyKey).toBe(before.idempotencyKey);
    await queueCheckIn('u1', 'a1', '2026-12-05', 'skipped');
    expect((await pendingCheckIns('u1'))[0].idempotencyKey).not.toBe(before.idempotencyKey);
  });

  test('final 4xx answers drop the entry; 401 and 5xx keep it for later', async () => {
    await queueCheckIn('u1', 'gone', '2026-12-05', 'done');
    await queueCheckIn('u1', 'a1', '2026-12-05', 'done');
    fetch.mockReturnValueOnce(jsonResponse({ code: 'NOT_FOUND', message: 'x' }, { ok: false, status: 404 }))
      .mockReturnValueOnce(jsonResponse({ code: 'UNAUTHORIZED', message: 'x' }, { ok: false, status: 401 }));
    expect(await flushCheckIns('u1', 'tok')).toEqual({ sent: 0, dropped: 1, left: 1 });
    fetch.mockReturnValueOnce(jsonResponse({ code: 'SERVER_ERROR', message: 'x' }, { ok: false, status: 503 }));
    expect(await flushCheckIns('u1', 'tok')).toEqual({ sent: 0, dropped: 0, left: 1 });
    expect((await pendingCheckIns('u1')).map((e) => e.actionId)).toEqual(['a1']);
  });
});
