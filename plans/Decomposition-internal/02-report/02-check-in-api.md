# I-02.02 · Check-in API: mark an action occurrence done or skipped

| Field | Value |
|-------|-------|
| **ID** | I-02.02 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.01 |
| **Source** | [`02-report.md`](../../02-report.md) §2.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /users/{id}/actions/{aid}/logs {date, status, note?}` (validates the date is an expected occurrence)
- [x] 2. `DELETE …/logs/{date}` (undo) and `GET /users/{id}/action-logs?from=&to=`
- [x] 3. Ownership checks, rate limit, tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `controller/action_log_controller.py`: `POST /users/<id>/actions/<aid>/logs {date, status, note?}` (201 new / 200 updated; rate limit 120/min), `DELETE …/logs/<date>`, `GET /users/<id>/action-logs?from=&to=&action_id=`. Validation: `INVALID_DATE`, `FUTURE_OCCURRENCE` (after the user's local today), `NOT_AN_OCCURRENCE` (`is_action_due`), bad status → `VALIDATION_ERROR`. Archived or other users' actions → 404 (another user's path → 403 by `token_required`).
- `track("check_in_recorded", {action_id, status})` on every check-in; removed from the pending list in `test_server_events.py`. EN error texts + `docs/api/error-codes.md` updated.
- Tests: `backend/test/test_action_logs.py`. Next: I-02.03 bell Done/Skip buttons use this API.

## Value

Users can record that they actually did (or skipped) a planned action, so their progress is no longer invisible.

## Acceptance criteria

- [x] Logging a non-occurrence date returns 400 with a code
- [x] Undo removes the log
- [x] Other users' actions → 404

