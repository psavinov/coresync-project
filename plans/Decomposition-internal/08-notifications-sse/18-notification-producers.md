# I-08.18 · Producers: report ready, role changes, security notices

| Field | Value |
|-------|-------|
| **ID** | I-08.18 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.03 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.8 phase 5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `report.ready` from snapshot jobs
- [x] 2. `system.notice` on role assignment change
- [x] 3. `security.alert` on new login / password change
- [x] 4. (Social producers are added in the social tasks)
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/producers.py` (each wraps `notify()`, never raises): `report_ready` (from `report.store.create_snapshot` for non-manual triggers, dedupe `report:<id>`), `role_changed` (`system.notice ROLE_CHANGED {old,new}`; no role code exists yet — plan 7 must call it), `new_login` (with the new-device email in `security_alerts.on_login`), `password_changed` (in `set_password`, so change and reset).
- Router: security alerts are `skip:transactional` for email (the auth flow emails them directly; no double mail); push still applies.
- Step 4: social producers come with plan 6.
- Tests: `backend/test/test_producers.py`.

## Value

Users are told when their weekly report is ready, their plan changes or a security event happens.

## Acceptance criteria

- [x] Each producer covered by an integration test

