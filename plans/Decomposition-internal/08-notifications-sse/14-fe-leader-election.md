# I-08.14 · One stream per browser: leader election, visibility, fallback

| Field | Value |
|-------|-------|
| **ID** | I-08.14 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.13 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Leader via Web Locks (`navigator.locks`) with BroadcastChannel rebroadcast
- [x] 2. Close after 10 min all-hidden; reconnect with replay on visible
- [x] 3. Fallback polling of `unread-count` every 60 s after 3 failures
- [x] 4. Tests with mocked BroadcastChannel
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `NotificationsContext.js`: leader via `navigator.locks.request("coresync-sse:<user>")` (held until the tab unmounts), BroadcastChannel `coresync-sse:<user>` rebroadcasts every event; tabs announce themselves (`visibility`), the leader answers new tabs with the current `unread.count` and tracks visibility; all hidden for `HIDDEN_CLOSE_MS` (10 min) → stream aborted (`paused`), any visible → reconnect with `Last-Event-ID`; after `FAILURES_BEFORE_POLLING` (3) failures or without streaming fetch → poll `unread-count` every 60 s until SSE opens again. Without Web Locks / BroadcastChannel each tab connects itself. `leader` and `status` are exposed.
- New `util/api/inbox.api.js` (inbox, unread-count, mark read, read-all).
- Tests: `__tests__/context/notificationsLeader.test.js` (mock locks + channel: handover with Last-Event-ID, hidden pause, polling).

## Value

Ten open tabs still use one connection; hidden tabs save resources; old browsers fall back to polling.

## Acceptance criteria

- [x] Leader handover works when the leader tab closes

