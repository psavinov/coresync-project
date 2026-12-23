# B-017 · An unverified account with an `ADMIN_EMAILS` address gets staff access

| Field | Value |
|-------|-------|
| **ID** | B-017 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Backend · admin auth (`decorator/staff_required.py`) |
| **Found in** | I-13.14 threat model (STRIDE, elevation of privilege) |
| **Related tasks** | I-13.14, I-12.12, I-07.09, I-07.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found while writing `docs/security/threat-model.md`; reproduced with `test_admin_email_must_be_verified` (403 expected, got 200). Fixed: `staff_required` also requires `email_verified`. The `staff` fixture in `test_error_tracking.py` now inserts a verified admin. Backend 1010 passed.
- Carry into RBAC (I-07.09 / I-07.11): grant roles to **user ids** (CLI `grant_role`), never by email match.

## Description

`staff_required` (interim admin gate until RBAC) compared the token user's email with `ADMIN_EMAILS` but didn't
check that the email was verified. Sign-up doesn't need a verified address, so anyone who registered first with a
listed admin address that had no account yet became staff (error-tracking admin endpoints today; every admin
endpoint added before RBAC tomorrow).

## Steps to reproduce

1. Set `ADMIN_EMAILS=admin@example.com` while no account uses that address.
2. Sign up as `admin@example.com` (no need to click the verification link).
3. `GET /api/v1/admin/errors` with the returned token.

## Expected

403 until the address is verified.

## Actual

200: full access to the admin error listing (stack traces, request ids).

## Analysis

One-line fix in the decorator. Real owners of an admin address verify it once; an attacker can't. Longer term,
RBAC roles bound to user ids remove the email coupling.

## Acceptance criteria

- [x] An unverified account whose email is in `ADMIN_EMAILS` gets 403 on admin endpoints; after verification, 200
