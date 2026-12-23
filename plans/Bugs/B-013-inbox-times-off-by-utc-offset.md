# B-013 · Inbox: a notification from just now shows as "1 hour ago" (times read as local, not UTC)

| Field | Value |
|-------|-------|
| **ID** | B-013 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · notifications inbox API / SSE payloads |
| **Found in** | bell inbox (`InboxPopover`), `GET /users/<id>/inbox`, SSE `notification.created` |
| **Related tasks** | I-08.04, I-08.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found by the I-12.15 E2E suite (Europe/Madrid browser). Not fixed yet.
- Fixed in the working tree, committed: `util/time_util.iso_utc()` (naive/aware → ISO with `Z`), used in `notifications/service.public()` (`created_at`, `read_at`), `auth/account._session_json()`, `auth/consents._public()`, `report/compare.explain()` (`since`). Tests: `test_inbox_api.py::test_timestamps_are_utc_with_designator`, `test_notify_service.py` updated (import allowlist + `Z`); backend 997 passed, ruff clean. E2E assertion added in `e2e/tests/notifications.spec.js` ("now"/"seconds"). Committed 048ecac. Verified: frontend 889 tests (lines 98.0 %, branches 90.5 %), lint, build budgets; backend 997 passed; E2E 5/5 on a rebuilt stack (21 s). Not changed: report snapshot `created_at` via `util/json_util.custom_json_util` stays naive (dates only in the UI).

## Description

A "New login" alert created seconds ago shows "1 hour ago" in the bell (Madrid, UTC+1). Grouping into Today / Earlier can also be wrong around midnight.

## Steps to reproduce

1. Browser in a timezone other than UTC. Log in from a new device (or any producer).
2. Open the bell.

## Expected

"just now".

## Actual

"1 hour ago" (the UTC offset). API: `"created_at": "<date>"`, no `Z`/offset.

## Analysis

`notifications/service.py` `public()` returns `datetime.isoformat()` of naive UTC datetimes; `new Date("…T16:52:51.581000")` in `InboxPopover.relativeTime()` treats it as local time. Fix in `public()`: emit UTC with `Z` (`created_at`, `read_at`); check other endpoints that return instants (sessions list, deletion ledger, report snapshots) for the same pattern. Update `test_notify_service.py` / `test_inbox_api.py`.

## Acceptance criteria

- [x] Inbox timestamps carry a UTC designator; "just now" for a fresh notification in any browser timezone
