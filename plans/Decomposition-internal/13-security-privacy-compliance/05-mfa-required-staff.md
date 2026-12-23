# I-13.05 · MFA required for admin and moderator roles

| Field | Value |
|-------|-------|
| **ID** | I-13.05 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-13.04, I-07.09 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 MFA |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Admin/moderation endpoints require an MFA-backed session
- [x] 2. Prompt staff to enrol
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** sessions get `mfa_at` when the login's second step passes (`auth/mfa.py` → `session_response(..., mfa=True)`) or a re-auth checks a code (`auth/reauth.py`); access tokens of such sessions carry `mfa: true` (`auth/tokens.issue_token`), kept across refreshes. `rbac/admin.admin_required` (all admin + moderation endpoints) after the permission check: no MFA on the account → 401 `MFA_REQUIRED` `reason: enrol`; token without `mfa` → `reason: login`; security event `admin_denied`. `/me/entitlements` adds `staff_mfa_required`; SPA `components/StaffMfaBanner.js` (in App's NoticeArea, en/ru/es `auth:staff_mfa.*`) links to /settings/security. `conftest.make_admin` now makes an MFA user + `mfa=True` token. Tests: `backend/test/test_staff_mfa.py` (enrol/login reasons, moderator probe, end-to-end login+code+refresh, re-auth upgrade, banner flag), `__tests__/components/staffMfaBanner.test.js`. Docs: rbac.md; ASVS V6.3.3 → ✅ (regenerated), threat model A15 closed.

## Value

A stolen staff password alone can't reach admin APIs.

## Acceptance criteria

- [x] Staff without MFA get 401 `MFA_REQUIRED`

