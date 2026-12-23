# SF-031 · Password change/reset, email change, session revocation, account deletion and rate-limit hits emit no security-log event

| Field | Value |
|-------|-------|
| **ID** | SF-031 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: security_event calls + tests |
| **Area** | Backend · logging |
| **Found in** | SR-20 (code review) |
| **Reference** | ASVS V16.3.1, V16.3.2, V16.3.3; B-021 |
| **Related tasks** | SR-20, B-021, SF-007 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 1f4ab6c: `security_event` added for `password_changed`, `password_reset_requested/completed`, `email_change_requested/confirmed/reverted`, `session_revoked`, `sessions_revoked_all` (inside `revoke_all_sessions`), `account_deleted` and `rate_limited` (limiter scope only; `too_many_requests` now takes a scope). `test_security_log_events.py` checks each event and that no email/IP/user id appears in clear. `account_deleted` is logged in the API handler only (retention/restore deletions are system jobs).
- Decision (owner, REPORT.md §3): Fix.
- Add `security_event(...)` calls (no PII: user hash, session id hash) in the listed handlers + a test per event.

## Description

`coresync.security` events exist for login success/failure/throttle, MFA, passkeys, re-auth, authz/admin denials and staff role grants. The handlers in `auth/account.py` (password change, session list/revoke), `auth/password_reset.py`, `auth/email_change.py` and `util/account_deletion.py` only send the user notifications; `util/rate_limit.too_many_requests` logs nothing (the access log shows status 429 with the route only).

## Impact

An account takeover pattern (reset → email change → sessions revoked → delete) leaves no trail in the security log stream an alert could watch; investigation would rely on per-user notification records. Low.

## Steps to reproduce / evidence

`grep -rn 'security_log\.\|security_event(' backend/src` → only auth_controller, mfa, passkeys, reauth, recent_auth, token_required, rbac/*; none in the files above.

## Expected

One structured security event per security-relevant state change and per limiter breach (key name, hashed subject), as the B-021 checklist lists.

## Analysis

Reuse `util.logging_setup.security_event`; events: `password_changed`, `password_reset_requested/completed`, `email_change_requested/confirmed/reverted`, `session_revoked`, `sessions_revoked_all`, `account_deleted`, `rate_limited` (limiter key prefix only). Feeds SF-033 alerts.

## Acceptance criteria

- [x] Each listed action writes one `coresync.security` event without email/IP in clear (tests)
