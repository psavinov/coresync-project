# B-061 · Sign-up form errors appear only in the top alert, not next to the field

| Field | Value |
|-------|-------|
| **ID** | B-061 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · sign-up (`components/Signup.js`) |
| **Found in** | Sign-up dialog (SIGN-006, A11Y-004) |
| **Related tasks** | I-04.21 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Sign-up uses the shared `useFieldErrors` helper: every problem shows under its field (`aria-invalid`, described by the message) and in an `ErrorSummary` linking to it; focus moves to the first invalid field. Server errors still use the top alert. Tests: auth-forms.test.js [B-061] + updated per-field assertions. Testplan SIGN-006 already expects the summary + field message.


## Description

Validation errors (e.g. empty name) show once in an alert at the top; the field itself isn't marked invalid and has no message.

## Steps to reproduce

1. Open Sign up; leave Name empty, fill the rest; Sign up.

## Expected

"Enter your name." next to the field and in the error summary at the top; field `aria-invalid`, focus on the summary or field (SIGN-006).

## Actual

Only `alert: Enter your name.`; Name has no error text / aria-invalid. Only the first problem is reported.

## Analysis

Use the shared form-validation helper the editors use (`validation.fieldProps`, `FieldError`, error summary) for the sign-up and login forms.

## Acceptance criteria

- [x] Each invalid field shows its message and aria-invalid
- [x] The summary lists all problems and links to the fields
