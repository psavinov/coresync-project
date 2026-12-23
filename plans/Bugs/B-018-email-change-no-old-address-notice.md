# B-018 · Changing the email switches at once and never tells the old address

| Field | Value |
|-------|-------|
| **ID** | B-018 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Backend · account (`PATCH /users/:id`) |
| **Found in** | I-13.14 threat model (A13) |
| **Related tasks** | I-13.06, I-07.08, I-11.05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found by reading `controller/user_controller.update_user`. Re-auth for the change is planned in I-13.06; this bug covers the notification and the pending-change flow, which no task has.
- Fixed. `auth/email_change.py`: `PATCH /users/:id` with a new address stores `pending_email` (+ `pending_email_requested_at`), emails a `change_email` link to the new address (`confirm_email_change`, `/confirm-email?token=`) and tells the current address at once (`email_change_requested`, new template EN/RU/ES drafts) with a one-click cancel link (new token purpose `cancel_email_change`, `/cancel-email-change?token=`) and a reset-password link. The account keeps its address (login, resets, mail) until `POST /auth/email-change/confirm`, which switches it (verified, bounce state cleared), voids old verify/reset/cancel links, emails the old address `email_changed` (support contact) and adds an `EMAIL_CHANGED` security alert to the inbox. Cancel: `POST /auth/email-change/cancel` (link) or `DELETE /users/:id/pending-email` (Settings). A password change/reset clears a pending change. A new request replaces the previous one.
- FE: user JSON has `pending_email`; Settings shows "Waiting for you to confirm …" + Cancel change; the email banner points to the new address; the landing handles `/confirm-email` and `/cancel-email-change`. RU/ES strings are drafts for the owner's review.
- Tests: `backend/test/test_email_change.py` (12), updated bounce/verification/hardening tests; FE `emailChange.test.js`, `EmailVerification.test.js`, `emailBanner.test.js`.
- Still open elsewhere: re-auth (current password) for the request → I-13.06.

## Description

`PATCH /users/:id` with a new `email` replaces the address immediately (marked unverified) and sends a verification link to the **new** address only. Combined with a stolen access token or an unlocked device, an attacker changes the email and then resets the password via the new address: the real owner loses the account and is never told. The `change_email` email-token purpose exists in `auth/email_tokens.py` but isn't used.

## Steps to reproduce

1. Log in as A. 2. `PATCH /users/<A>` `{"email": "attacker@example.com"}`. 3. `POST /auth/forgot` for the new address → reset link goes to the attacker. Mailpit shows nothing sent to A's old address.

## Expected

The old address gets a "your email is being changed" notice (with a way to cancel / secure the account), and the account keeps the old address until the new one is confirmed with a `change_email` token.

## Actual

Immediate switch; no notice to the old address.

## Analysis

Store `pending_email` + send a `change_email` token to the new address; switch only when consumed; email the old address on request and on completion (security alert template like `password_changed`). Keep login working with the old address meanwhile. Pair with I-13.06 (current password required).

## Acceptance criteria

- [x] Email change needs a confirmed `change_email` token; the old address is notified when the change is requested and when it completes
