# B-060 · Sign-up submitted within 3 s fails with "We couldn't verify you're human"

| Field | Value |
|-------|-------|
| **ID** | B-060 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · sign-up (`components/Signup.js`); Backend · bot protection (`util/bot_protection.py`) |
| **Found in** | Sign-up dialog (SIGN-016) |
| **Related tasks** | I-13.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). A submit before the bot check is ready no longer errors: the form shows “One moment, we're checking you're not a bot.” and sends itself once ready. Ready = solution received + 3.25 s when the challenge carries `issued` (`botCheckReadyAt` in BotCheck.js; issued is always before the solve, so no clock-skew issue). Tests: auth-forms.test.js [FE-10/I-13.08], [B-060]. E2E: SIGN-016 (immediate submit lands on /app).

## Description

If the form is filled quickly (password manager / autofill) and submitted less than 3 s after the dialog opened, the user gets an error and has to click again.

## Steps to reproduce

1. Open Sign up; fill all fields at once (autofill) and click Sign up immediately.

## Expected

"One moment, we're checking you're not a bot." and the form is sent once the check is done; no error (SIGN-016).

## Actual

Alert "We couldn't verify you're human. Please try again." (CAPTCHA_FAILED). The ALTCHA payload is already solved (<1 s); the server rejects it because `MIN_FILL_SECONDS = 3` hasn't passed. Clicking again after 3 s works.

## Analysis

`Signup.js:97` only waits when `botCheckPayload` is empty. Also wait (show the pending message) until 3 s after the challenge was issued, then submit automatically.

## Acceptance criteria

- [x] Submitting at 0.5 s shows the pending message and succeeds without a second click
- [x] E2E: immediate submit lands on /app
