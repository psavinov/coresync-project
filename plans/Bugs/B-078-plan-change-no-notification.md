# B-078 · Plan change sends no "Your plan changed to <plan>" notice: `producers.role_changed` is never called

| Field | Value |
|-------|-------|
| **ID** | B-078 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · `rbac/admin_controller.py` (grant/revoke), `notifications/producers.py` |
| **Found in** | Admin role grant (PLN-016, ADM-010, NOT-009) |
| **Related tasks** | I-08.x notifications, RBAC |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. `rbac/admin_controller.py`: effective plan (`plan_of` on fresh entitlements) read before and after a grant/revoke; when it differs, `producers.role_changed(user, old name, new name)`. Re-grants and staff roles send nothing. Not covered: the CLI scripts (grant_role/revoke_role) and lazy expiry; billing doesn't exist yet: call the same helper from it. Plan names are the role display names (English), as the inbox text uses them verbatim. Test: test_rbac_admin_users.py::test_plan_change_notifies_the_user_once_per_change; full backend suite green.


## Description

When an admin gives a Free user Advanced (`POST /api/v1/admin/users/<id>/roles`), the new limits apply at once (Compare reports unlocks without logging out), but no notification is created. `producers.role_changed()` (code `ROLE_CHANGED`, text "Your plan changed to {new}") is defined and documented as "called by plan 7 billing / admin", yet nothing calls it.

## Steps to reproduce

1. Admin: `POST /api/v1/admin/users/<Free id>/roles` with `{"role": "advanced", "note": "…"}`.
2. As that user, open the bell; or `GET /users/<id>/inbox`.

## Expected

Inbox shows "Your plan changed to Advanced" (PLN-016, ADM-010, NOT-009); reverting notifies again.

## Actual

Features change at once (good); the inbox has no ROLE_CHANGED item.

## Analysis

Call `producers.role_changed(user_id, old, new)` after a successful grant and revoke in `rbac/admin_controller.py` (and wherever billing changes roles), passing the effective plan before and after.

## Acceptance criteria

- [x] Grant and revoke each produce one ROLE_CHANGED notification with the plan name
- [x] Test covers the admin grant path
