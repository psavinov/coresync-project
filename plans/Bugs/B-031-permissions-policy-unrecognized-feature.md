# B-031 · Console warning on every page: Permissions-Policy names an unrecognised feature (`browsing-topics`)

| Field | Value |
|-------|-------|
| **ID** | B-031 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Frontend · security headers (`src/security/headers.js`); Backend · `util/security_headers.py` |
| **Found in** | every SPA page (browser console); API responses opened in a browser |
| **Related tasks** | I-13.01, I-13.02 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced in headless Chromium against `vite preview` (same headers as nginx): `Error with Permissions-Policy header: Unrecognized feature: 'browsing-topics'.` on each document load.
- Cause: Chrome retired the Privacy Sandbox Topics API, so `browsing-topics` is no longer a known feature. The API's `interest-cohort` (FLoC, retired earlier) has the same problem.
- Fix: both dropped; the opt-outs are moot once the feature is gone. Re-checked in Chromium: no warning.
- Regression: `src/__tests__/security/headers.test.js` and `backend/test/test_security_headers.py` assert neither retired feature is listed.

## Description

Every page logs a Permissions-Policy warning in the browser console.

## Steps to reproduce

1. Open any page of the app (built image or `vite preview`) with DevTools open.

## Expected

No header warnings.

## Actual

`Error with Permissions-Policy header: Unrecognized feature: 'browsing-topics'.`

## Analysis

`securityHeaders()` sends `…, usb=(), browsing-topics=()`; the API sends `…, usb=(), interest-cohort=()`. Both features have been removed from Chrome, so it reports them as unrecognised. Remove them.

## Acceptance criteria

- [x] No Permissions-Policy warning on SPA pages or API responses.
- [x] The remaining opt-outs (geolocation, camera, microphone, payment, usb) are unchanged.
- [x] Unit tests (frontend + backend).
