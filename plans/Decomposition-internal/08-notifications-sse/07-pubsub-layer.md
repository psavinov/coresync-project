# I-08.07 · Pub/sub layer (Redis + in-process dev fallback)

| Field | Value |
|-------|-------|
| **ID** | I-08.07 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-12.03 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.3, §8.3.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Interface `publish(channel, msg)` / `subscribe(pattern)`
- [x] 2. Redis backend; in-process backend when `REDIS_URL` unset
- [x] 3. Tests with fakeredis
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/pubsub.py`: `get_pubsub(app)` → `RedisPubSub` (when `get_redis` gives a client) or `InProcessPubSub`; `publish(channel, msg) → receivers`, `subscribe(glob) → sub` with `get(timeout) → {channel, data} | None` and `close()`. Messages are JSON (in-process round-trips through JSON too). `set_pubsub(app, bus)` for tests.
- Tests: `backend/test/test_pubsub.py`, parametrized over memory + fakeredis (patterns, ordering, close, JSON copies, cross-thread).

## Value

Notifications reach every API/events process; local `python main.py` still works without Redis.

## Acceptance criteria

- [x] Same tests pass on both backends

