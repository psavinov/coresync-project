# B-039 · The cookie banner's "cookies" link is told apart from the text by colour only (axe link-in-text-block)

| Field | Value |
|-------|-------|
| **ID** | B-039 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · cookie consent (`components/CookieConsent.js`, `CookieConsent.module.css`) / a11y |
| **Found in** | Simplification CS-19 (`make e2e`, `a11y.spec.js` "anonymous pages and dialogs") |
| **Related tasks** | SF-039, CS-19, I-04.21 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed in 9c94b13; `cookie-banner.spec.js` asserts the underline, `a11y.spec.js` anonymous pages green.
- Found in CS-19, not fixed there. Identical axe output before (c93456e) and after the simplification plan.

## Description

axe reports `serious link-in-text-block: Links must be distinguishable without relying on color → .small > a[href$="cookies"]` on every anonymous page while the banner shows (landing, login/signup/forgot/reset/verify dialogs, /accessibility, 404): 8 violations, failing the a11y E2E test.

## Steps to reproduce

1. `make e2e` → `a11y.spec.js` "anonymous pages and dialogs" fails with the violation above.

## Expected

The link is underlined (or otherwise distinguishable without colour), as elsewhere in body text.

## Analysis

`.banner a { text-decoration: underline; }` in `CookieConsent.module.css`.

## Acceptance criteria

- [x] No `link-in-text-block` violation on anonymous pages
- [x] a11y E2E test green
