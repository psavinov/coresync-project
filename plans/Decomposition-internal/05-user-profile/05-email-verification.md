# I-05.05 · Email verification

| Field | Value |
|-------|-------|
| **ID** | I-05.05 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-11.03, I-11.04 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 Account essentials, 00 §5.2 #4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Send verification on sign-up and email change; `POST /auth/verify-email {token}`
- [x] 2. Resend endpoint (rate-limited); banner in app until verified
- [x] 3. Tested end to end with Mailpit
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: BE `backend/src/auth/verification.py` (`send_verification_email`, public `POST /auth/verify-email {token}` that only verifies the address the link was sent to, `POST /auth/verify-email/resend` auth + 3/10 min); sent on sign-up and on email change (PATCH). `email_delivery/outbox.py`: `send_email_later` → `send_templated_email` job when Redis is configured, inline otherwise; failures logged, never break the request. New config APP_BASE_URL for links.
- FE: `components/EmailVerification.js` (`VerifyEmailLanding` for /verify-email?token=…, `EmailVerificationBanner` with Resend, `NoticeArea` below the fixed header), API calls in user.api.js. Tests: `backend/test/test_email_verification.py` (+ `outbox` fixture, EMAIL_BACKEND=memory in tests), FE EmailVerification.test.js.
- Verified e2e in compose: ALTCHA solved by script → sign-up → worker job → Mailpit (RU subject) → link verifies; replayed ALTCHA rejected. Email change still applies immediately (then re-verify); a confirm-before-change flow can use the `confirm_email_change` template later.

## Value

Confirms people own their email address, a prerequisite for public sign-up, password reset and social features.

## Acceptance criteria

- [x] `email_verified` flips only with a valid, unused token

