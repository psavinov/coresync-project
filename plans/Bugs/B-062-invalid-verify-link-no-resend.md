# B-062 · Invalid or used email-confirmation link has no "Resend link" button

| Field | Value |
|-------|-------|
| **ID** | B-062 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · email verification (landing status message) |
| **Found in** | /verify-email?token=… (SIGN-004) |
| **Related tasks** | I-13.12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. VerifyEmailLanding: on a failed /verify-email it shows 'already confirmed' for a confirmed signed-in user, the invalid message + Resend link (shared `ResendLink`, also used by the banner) for an unconfirmed one, and 'Log in to get a new one.' when signed out (resend needs a session; no public resend-by-email, which would be an abuse/enumeration vector). Tests: EmailVerification.test.js [B-062]; testplan SIGN-001..004b updated and passing on the E2E stack.


## Description

Opening a used or broken confirmation link shows "This link is invalid or has expired. Request a new one." on the home page, but no way to request one there — even when logged in.

## Steps to reproduce

1. Confirm a new account's email, then open the same link again (or change one character).

## Expected

"This link is invalid or has expired." with a "Resend link" button (SIGN-004).

## Actual

Status text only; no button. Logged-in users have to find the confirm-email banner (gone once confirmed) — for an already confirmed account the message is also misleading.

## Analysis

Show Resend when logged in and unverified; when already verified say so instead of "invalid".

## Acceptance criteria

- [x] Logged-in unverified: Resend link button works
- [x] Already verified: message says the address is confirmed
