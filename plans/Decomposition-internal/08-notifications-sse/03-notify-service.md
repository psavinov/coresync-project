# I-08.03 · `notify()` service

| Field | Value |
|-------|-------|
| **ID** | I-08.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-08.02, I-08.07 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `notifications/service.py notify(user_id, type, data, i18n, dedupe_key)` → insert + publish
- [x] 2. Control events `notification.read`, `session.revoked`
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/service.py`: `notify(user_id, type, code, params, data, priority, dedupe_key)` → stored doc (None on a duplicate key) and a `{"event": "notification.created", "id", "data": public(doc)}` message on `user:<id>` via `util/pubsub`; `publish_control(user_id, event, data)` for `notification.read`, `notification.read_all`, `session.revoked`, `session.reauth`. Publishing is best-effort (logged, never raised).
- `session.revoked` is published by `revoke_all_sessions` (logout-all, password change, account deletion) and by `DELETE /users/<id>/sessions/<sid>` (with `session_id`).
- Tests: `backend/test/test_notify_service.py` (incl. an import check that the service only depends on repository + pub/sub).

## Value

Producers call one function; storage and real-time fan-out happen automatically.

## Acceptance criteria

- [x] Producers never import SSE code

