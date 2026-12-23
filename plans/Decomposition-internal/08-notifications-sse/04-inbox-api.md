# I-08.04 · Inbox REST API

| Field | Value |
|-------|-------|
| **ID** | I-08.04 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-08.02 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/inbox?before=&limit=&unread=`, `GET …/unread-count`, `POST …/{nid}/read`, `POST …/read-all`
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/controller.py` (blueprint `inbox_bp`): `GET /users/<id>/inbox?before=<ulid>&limit=&unread=true` → `{items: [public], next_before}`, `GET …/inbox/unread-count` → `{unread}`, `POST …/inbox/<nid>/read` (404 for others' ids; publishes `notification.read {id, unread}`), `POST …/inbox/read-all` (publishes `notification.read_all`). Inbox docs are in the account-deletion cascade (`notifications` by user_id).
- Tests: `backend/test/test_inbox_api.py`. The bell UI is I-08.15.

## Value

Users can browse past notifications and mark them read.

## Acceptance criteria

- [x] Mark read publishes `notification.read`

