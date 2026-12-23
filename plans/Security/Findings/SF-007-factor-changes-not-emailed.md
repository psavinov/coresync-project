# SF-007 · MFA and passkey changes are not emailed: only an in-app notice

| Field | Value |
|-------|-------|
| **ID** | SF-007 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | —: closed |
| **Area** | Backend · auth / notifications |
| **Found in** | SR-04 (manual + PoC) |
| **Reference** | ASVS V6.3.7 (notify after updates to authentication details), CWE-778 |
| **Related tasks** | SR-04, SR-14, B-018, I-13.04, I-13.20, I-08.18 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in 835b70b (`[SF-007]`). New `security_factor_changed` template (en/ru/es, MJML + text, compiled, snapshots); `auth/security_alerts.factor_changed` sends it (category `security`, no opt-out) from `_notify` in `auth/mfa.py` and `auth/passkeys.py`, next to the in-app alert; never raises. Tests: every event emails the account address, Russian account gets the Russian mail, a failing send doesn't break the change; they fail without the fix. Backend 2075 passed.
- Decision (owner, REPORT.md §3): Fix before launch.
- Fix means new user-facing emails (templates in en/ru/es) → a functionality change; not done in this pass, owner decision.

## Description

Password change, email change and new-device login send a transactional email (`set_password`,
`email_change`, `security_alerts.on_login`). MFA enabled/disabled, recovery codes regenerated, a recovery code used,
passkey added/removed only call `notifications.producers.*` (in-app `security.alert`). The router never emails
`security.alert` ("the auth flow already sent its transactional email", `notifications/router.py:50`), push isn't built,
and there are no email templates for these events (`backend/email-templates/src`). The `auth/mfa.py` docstring's
"each send a security notification" is true only for the in-app inbox.

## Impact

Someone with a session and the password (phished, or a shared device within 15 minutes of login) can turn MFA off or
add their own passkey for lasting passwordless access; the owner learns about it only if they open the app's inbox.
Likelihood low–medium, impact high (persistent takeover) → Medium.

## Steps to reproduce / evidence

PoC (test client, memory email backend): enrol TOTP, `DELETE /users/u1/mfa` with a fresh token → outbox
empty. Same harness shows the password-change email (`test_account_security.py:42`), so the outbox works.

## Expected

Every change to an authentication factor emails the account address (transactional, not opt-out-able), like a password change.

## Analysis

Add a `security_factor_changed` template (params: event, time, device, link to Settings › Security) and send it next
to each `_notify(...)` in `auth/mfa.py` and `auth/passkeys.py` with `category="security"`. Tests: outbox assertions per event.

## Acceptance criteria

- [x] MFA on/off, recovery codes regenerated/used, passkey added/removed each email the account address
- [x] Regression tests assert the email for every event
