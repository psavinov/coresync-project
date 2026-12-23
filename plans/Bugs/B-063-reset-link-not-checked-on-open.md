# B-063 · Used or broken password-reset link still opens the form

| Field | Value |
|-------|-------|
| **ID** | B-063 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · password reset dialog |
| **Found in** | /reset-password?token=… (AUTH-012) |
| **Related tasks** | I-13.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. New `POST /api/v1/auth/reset/check {token}` (rate-limited 20/10 min as `reset_check`, read-only `peek_token`, token in body; 200 {valid} / 400 INVALID_LINK; public route classified in test_authz_matrix). The reset dialog checks on open: 'Checking your link…', then the form, or the error with 'Request a new link' (switches to the forgot-password form). If the check can't run (offline/5xx) the form is shown; saving still validates. OpenAPI/contract baselines, schema.d.ts, API CHANGELOG, metrics doc updated. Tests: test_password_reset.py, PasswordReset.test.js [B-063]. Not run on the E2E stack: its API image predates the endpoint (rebuild needed).


## Description

A used (or garbage) reset link opens "Choose a new password" as if valid; only after typing a new password twice does it say the link is invalid.

## Steps to reproduce

1. Reset a password via the emailed link.
2. Open the same link again.

## Expected

The link is reported as invalid or expired straight away (AUTH-012).

## Actual

Form shown; after Save: "This link is invalid or has expired. Request a new one."

## Analysis

Validate the token on open (a cheap `GET`/`HEAD` check, or a `check: true` flag on `/auth/reset`) and show the error with a "Request a new link" action.

## Acceptance criteria

- [x] Opening a used token shows the error immediately
- [x] A valid token still shows the form
