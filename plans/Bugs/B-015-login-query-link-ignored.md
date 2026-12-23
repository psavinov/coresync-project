# B-015 · Email link "/?login=1" doesn't open the login dialog

| Field | Value |
|-------|-------|
| **ID** | B-015 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · landing / auth |
| **Found in** | `/?login=1` (link in the `account_inactive` email, `dev_email_controller.SAMPLE_PARAMS`) |
| **Related tasks** | I-13.12, I-04.01 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Noticed (I-12.15): nothing in `src/` reads a `login` query parameter. Check which backend templates build `?login=1` links (`account_inactive`; grep `login=1` in `backend/src`).
- Fixed in the working tree, committed: new `src/routes/LoginLink.js` (rendered in `App.js` `AppShell`): after session restore, `/?login=1` → `/app` when signed in, else `/` with `state.login` (the login dialog opens, as with the route guard); the parameter is dropped. Only producer: `util/retention.py` (`account_inactive` email). Tests: `routing.test.js` [B-015] ×2; routing tests 11 passed. Committed cc61479. Verified: frontend 889 tests (lines 98.0 %, branches 90.5 %), lint, build budgets; backend 997 passed; E2E 5/5 on a rebuilt stack (21 s).

## Description

The "your account will be deleted for inactivity" email asks people to log in and links to `/?login=1`, but the landing page opens without the login dialog.

## Steps to reproduce

1. Open http://localhost:3000/?login=1 while logged out.

## Expected

The login dialog opens (and the parameter is removed from the URL).

## Actual

Plain landing page.

## Analysis

Handle `?login=1` in the landing route (`App.js` / `Main.js`): open the login dialog, then `navigate('/', { replace: true })`; if already signed in, go to `/app`. Unit test + extend `e2e/tests` login helper to use it.

## Acceptance criteria

- [x] `/?login=1` opens the login dialog when logged out, `/app` when logged in
