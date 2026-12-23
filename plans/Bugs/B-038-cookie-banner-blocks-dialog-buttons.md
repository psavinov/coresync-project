# B-038 · The cookie banner blocks clicks on dialog buttons (Log in, Sign up); E2E and visual suites fail

| Field | Value |
|-------|-------|
| **ID** | B-038 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · cookie consent (`components/CookieConsent.js`, `CookieConsent.module.css`) / dialogs; E2E + visual suites |
| **Found in** | Simplification CS-19 (`make e2e`, `npm run test:visual` on the e2e stack) |
| **Related tasks** | SF-039, CS-19, I-01.20, I-09.23 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed in b0cb2b2. `make e2e` 15/15, `npm run test:visual` 24/24 (8 skipped as before), `make verify-no-change` green.
- Found in CS-19, not fixed there (no functional change in the simplification plan). Same failures on the code before the plan (c93456e) and at its end (d466a6c): pre-existing since SF-039.

## Description

Until the visitor chooses in the cookie banner, the banner (`<section aria-labelledby="cookie-title" class="_banner_…">`) sits over the footer of open dialogs and takes their clicks: Playwright reports "section … intercepts pointer events" on the "Log in" button of "Log in to CoreSync" and "Sign up" of "Create your account". The E2E tests (last changed) predate the banner (SF-039) and never dismiss it, so 10 of the 14 E2E tests fail at or after login/sign-up (11 fail in total, the 11th is B-039), and the 375 px visual "values, goal editor, report, settings" runs time out on login (6 projects).

The committed visual baselines (`e2e/visual/__screenshots__`, last recorded in I-09.23) are also out of date: the landing page has since changed (e.g. 375 px landing 2537 → 2631 px tall), so all 24 non-skipped visual comparisons fail against them.

## Steps to reproduce

1. `npm run e2e:up`, open http://localhost:3100 in a fresh profile (no consent cookie).
2. Open "Log in" from the header without answering the banner; fill the form.
3. Click "Log in" in the dialog: the click lands on the banner, nothing happens.

## Expected

Dialog actions stay usable while the banner is shown (the banner below the modal backdrop, or the modal's footer above it), or the banner is answered first by design and the E2E/visual helpers accept/reject it in setup.

## Analysis

The login and sign-up dialogs render inside the fixed header, whose stacking context is `z-index: 997`; the banner at 1080 sat above them. Now `z-index: 996`: below the header and the editor layer (1050), level with the shell bars/FAB and later in the DOM, so it still stays on top of those (checked at 375 px in the app). New `e2e/tests/cookie-banner.spec.js` (fails on the old CSS) checks the dialogs' buttons receive clicks while the banner shows. The E2E/visual login helpers now answer the notice ("Reject all", by structure, any locale) as a visitor would; the a11y test's Settings tabs were updated to the I-05.16 names. Visual baselines re-recorded after review: only landing (SF-039 banner, map consent placeholder, legal footer), goal editor (field help, later features) and settings (I-05.16 tabs) changed.

## Acceptance criteria

- [x] A dialog's buttons work while the banner is visible
- [x] `make e2e` and `npm run test:visual` green; baselines re-recorded after review
