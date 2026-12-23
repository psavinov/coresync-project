# I-08.06 · Rename due-actions endpoint to `/actions/due-today`

| Field | Value |
|-------|-------|
| **ID** | I-08.06 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. New path; old `GET /users/{id}/notifications` as deprecated alias for one release
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `GET /users/<id>/actions/due-today` (notification_controller `get_due_today`, shared `due_today()`); `GET /users/<id>/notifications` is a deprecated alias with `Deprecation: true` and `Link: <…/actions/due-today>; rel="successor-version"`. FE `getNotificationsAPICall` now calls the new path (tests updated). Remove the alias next release, before the inbox (I-08.04) takes `/notifications`.
- Test: `test_due_today_and_the_deprecated_alias_return_the_same_data` in `backend/test/test_reminder_skips_rename.py`.

## Value

Clear naming: today's due actions are not the notification inbox.

## Acceptance criteria

- [x] Both paths return the same data during the alias period

