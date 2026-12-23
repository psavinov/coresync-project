# I-08.09 · `GET /events/stream`: auth, frames, heartbeats, replay

| Field | Value |
|-------|-------|
| **ID** | I-08.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-08.08, I-08.03 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Bearer auth in header (validate token + session `sid`)
- [x] 2. Frames `id/event/data`, heartbeat comment every 20 s, no-buffering headers
- [x] 3. Replay from `Last-Event-ID` (cap 100), else `unread.count` snapshot
- [x] 4. Integration tests (gevent test server)
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `events/blueprint.py` `GET /events/stream`: bearer token + session (`authenticate(with_claims=True)`), headers `text/event-stream`, `Cache-Control: no-cache`, `X-Accel-Buffering: no`; replay after `Last-Event-ID` / `?last_event_id=` (cap 100) or an `unread.count` snapshot; live frames `id/event/data`; `: keep-alive` every `SSE_HEARTBEAT_SECONDS` (20); `session.reauth` at token exp; ends on `session.revoked`; live duplicates of replayed ids are skipped (ULID order).
- Config `EVENTS_IN_API` (serve `/events/*` from the API; on in tests and dev mode) and `SSE_HEARTBEAT_SECONDS`.
- Tests: `backend/test/test_event_stream.py` (Flask test client with `buffered=False`, real router thread). Stream limits are I-08.10; FE client I-08.13.

## Value

Notifications appear in open tabs immediately, and nothing is lost after a network drop.

## Acceptance criteria

- [x] Producer → stream ≤ 1 s (in-process bus; re-check with Redis in I-08.20)
- [x] Reconnect replays missed events without duplicates

