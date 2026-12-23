# SF-005 · Staff can't terminate a user's sessions

| Field | Value |
|-------|-------|
| **ID** | SF-005 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: new audited admin route, tested in the suite |
| **Area** | Backend · admin |
| **Found in** | SR-05 (manual) |
| **Reference** | ASVS V7.4.5 (admin can terminate sessions), incident response |
| **Related tasks** | SR-05, SR-20, I-07.09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 6ab980f: `DELETE /api/v1/admin/users/<id>/sessions` (admin_required: admin.access + MFA + recent login + audit) bumps `token_version`, `revoke_all_sessions` (devices, streams), cancels a pending email change; `user.sessions_end` audit entry with optional note, `staff_sessions_ended` security event; refuses own account (409). Tests in `test_rbac_admin_users.py` (matrix + behaviour). ASVS V7.4.5 → ✅. Not applied automatically on social ban (ban stays social-only by design).
- Decision (owner, REPORT.md §3): Fix: I-07.10.
- New admin capability = new functionality → not built in this pass.

## Description

No `/api/v1/admin/*` route ends a user's sessions or bumps `token_version`. Moderation `suspend`/`ban` only set
`social_suspended_until` (social features); the suspended user's sessions keep working. A reported account takeover
can only be handled by the user (or by an operator editing Mongo by hand).

## Impact

Slower incident response to a confirmed takeover; a banned abuser keeps non-social access. Low.

## Steps to reproduce / evidence

Route inventory (`inventory/routes.md`): no admin session route; `social/moderation_controller.py` writes only social fields.

## Expected

An audited staff action "sign out everywhere" (`token_version += 1`, `revoke_all_sessions`), MFA + recent-login gated like other admin routes; optionally applied on ban.

## Acceptance criteria

- [x] Staff endpoint or runbook-backed CLI, audited, with a test
