# SF-004 · Dormant Facebook login lacks the protections Google login has

| Field | Value |
|-------|-------|
| **ID** | SF-004 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: remove or harden the dormant endpoint in code |
| **Area** | Backend · auth |
| **Found in** | SR-04 (manual) |
| **Reference** | ASVS V6.8 (federated identity), CWE-287; account pre-hijacking (BE-15) |
| **Related tasks** | SR-01, SR-04, SR-22, BE-15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit ad06d17: **removed** `/auth/fb`, `_verify_facebook_token`, `FACEBOOK_*` config keys, error copy (en/ru/es), analytics `facebook` method value and its tests; added a test that the route is gone; API contract, OpenAPI baseline and `schema.d.ts` re-recorded. Chose removal (the finding's preferred option) rather than mirroring Google: the SPA never used it. Re-add with the Google rules (revoke unverified password, mark email verified, security events) if Facebook login is ever wanted.
- Decision (owner, REPORT.md §3): Fix or remove Facebook login before enabling it.
- Removing or changing the endpoint is a functionality change → owner decision.

## Description

`POST /auth/fb` (`auth/auth_controller.fb`) is live code, answers 503 unless `FACEBOOK_APP_ID/SECRET` are set, and is
not used by the SPA (only present in the generated API schema). Compared with `/auth/google` it: (1) doesn't revoke a
password set by an unverified sign-up when the provider proves the email (pre-hijacking defence BE-15/A5);
(2) doesn't mark the email verified; (3) emits no `login_succeeded`/`login_failed` security events; (4) isn't in the
threat model, data map or RoPA as a third party; (5) isn't offered by `/auth/token` or `/auth/reauth`.

## Impact

Only if someone configures Facebook credentials: an attacker who pre-registered the victim's email with a password keeps
that password working after the victim signs in with Facebook; login monitoring misses Facebook logins. Low (dormant).

## Steps to reproduce / evidence

Code reading: `auth_controller.py` `google()` vs `fb()`; `grep -r "auth/fb" frontend/coresync/src` → only `schema.d.ts`.

## Expected

Every enabled identity provider applies the same takeover and audit rules, or the dormant one is removed.

## Analysis

Preferred: remove `/auth/fb` and the Facebook config keys (unused feature). Otherwise mirror Google: revoke unverified
password + bump `token_version`, set `email_verified`, add security events, document Meta as a recipient.

## Acceptance criteria

- [x] Endpoint removed, or parity with Google plus tests
