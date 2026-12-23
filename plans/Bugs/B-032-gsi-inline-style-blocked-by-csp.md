# B-032 · Sign-in screens: CSP blocks Google's inline button `<style>` (console error + CSP report on every view)

| Field | Value |
|-------|-------|
| **ID** | B-032 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Frontend · Google sign-in (`components/common/WithGoogle.js`) / CSP |
| **Found in** | login and sign-up dialogs, re-auth dialog, action editor (wherever `WithGoogle` mounts) |
| **Related tasks** | I-13.02, I-13.03, I-04.26 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced in a clean headless Chromium (no extensions) on `/?login=1` under the enforced CSP: `Applying inline style violates … 'style-src 'self' https://accounts.google.com/gsi/style'` with source `https://accounts.google.com/gsi/client`, `style-src-elem`.
- Cause: the GSI client injects `<style id="googleidentityservice_button_styles">` (~8 kB of button CSS) unless an element with that id exists. Our CSP has no `'unsafe-inline'`, so it's blocked, and each view also sends a CSP report to the API (I-13.03), adding noise there.
- Impact check: screenshots with the CSP enforced vs report-only are identical: the button is rendered inside Google's own iframe, which has its own styles; `gsi/style` is still loaded.
- Fix: `WithGoogle` reserves the id with an empty `<meta id="googleidentityservice_button_styles">` in `<head>` before the provider injects the script, so GSI skips the injection. Rejected: a hash (breaks silently whenever Google changes the CSS); a per-request nonce (nginx `sub_filter` + `vite preview` middleware for styles that change nothing visible).
- Verified with a real client id: no console errors or warnings on the login dialog, Google button renders as before.
- Regression: `src/__tests__/components/withGoogle.test.js` (slot reserved as a non-style element in `<head>`, idempotent, absent without a client id). The E2E CSP spec can't cover it: the E2E build has no Google client id, so GSI never loads there.
- Pasted report: the `customElements.js:1` errors (hashes `QIjW…`, `jHfe…`, one on a style attribute) don't come from our bundle or GSI (no such file; GSI's hash is different and it's reported as `gsi/client`). Most likely a browser extension's content script; check the source link in DevTools or retry in a window without extensions. Reopen if it persists there.

## Description

Opening a screen with "Sign in with Google" logs a CSP error in the console and sends a CSP violation report.

## Steps to reproduce

1. Build with `REACT_APP_GOOGLE_CLIENT_ID` set and serve with the enforced CSP (`vite preview` or the nginx image).
2. Open `/?login=1`.

## Expected

No CSP violations (the CSP is strict on purpose: no `'unsafe-inline'`).

## Actual

`Applying inline style violates the following Content Security Policy directive 'style-src 'self' https://accounts.google.com/gsi/style'. … The action has been blocked.`

## Analysis

GSI client: `if (head && css && !document.getElementById('googleidentityservice_button_styles')) { …createElement('style')… }`. Pre-creating an inert element with that id prevents the injection; the blocked CSS isn't needed for the iframe button.

## Acceptance criteria

- [x] No CSP violation on sign-in screens with a real client id.
- [x] Google button looks and works the same.
- [x] CSP unchanged (no `'unsafe-inline'`, no hash for Google's CSS).
- [x] Unit regression test.
