# I-08.13 · Frontend SSE connection manager

| Field | Value |
|-------|-------|
| **ID** | I-08.13 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.09 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `NotificationsProvider` with `@microsoft/fetch-event-source` (Authorization + Last-Event-ID)
- [x] 2. Backoff 1 s → 30 s with jitter; `session.reauth` → refresh + reconnect; `session.revoked` → logout
- [x] 3. Vitest with a mocked stream
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. No new dependency: `src/util/sse.js` (fetch + ReadableStream `openEventStream` with `Authorization` and `Last-Event-ID` headers, incremental `SSEParser`, `backoffDelay` 1 s → 30 s ±50 %) instead of `/fetch-event-source` (same behaviour, ~60 lines). `src/context/NotificationsContext.js` `NotificationsProvider` (inside AuthProvider in App.js): live `unread`, `subscribe(fn)`, `status` (idle / open / retrying / unsupported); `session.reauth` or 401 → `refresh()` (now exposed by AuthContext) and reconnect; `session.revoked` → `logout()`; `stream.closed` (replaced) → 30 s pause.
- Browsers without streaming fetch (and the test env) end in `unsupported`; I-08.14 adds polling there.
- Tests: `__tests__/context/notifications.test.js`.

## Value

The browser holds a resilient stream: reconnects with backoff, refreshes tokens, logs out on revocation.

## Acceptance criteria

- [x] Token never appears in URLs

