# B-021 · API responses cacheable; logins and denied access not logged as security events

| Field | Value |
|-------|-------|
| **ID** | B-021 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · security headers, logging |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed: `util/security_headers.py` (setdefault no-store), `util/logging_setup.security_event` + calls in `auth/auth_controller.py` (password, Google) and `decorator/token_required.py`. Test `test/test_asvs_gaps.py`. ASVS V14.3.2, V16.3.1–2.

## Description

API JSON (personal data) had no `Cache-Control`, so browsers/proxies could store it; logins and 403s were only visible as access-log status codes.

## Steps to reproduce

1. `curl -I /ping` → no Cache-Control; a failed login logs only `POST /auth/login 401`.

## Expected

`Cache-Control: no-store` unless a route sets its own; `coresync.security` events for login success/failure/throttle and authz denials.

## Actual

As described.

## Analysis

Fixed: `util/security_headers.py` (setdefault no-store), `util/logging_setup.security_event` + calls in `auth/auth_controller.py` (password, Google) and `decorator/token_required.py`. Test `test/test_asvs_gaps.py`. ASVS V14.3.2, V16.3.1–2.
