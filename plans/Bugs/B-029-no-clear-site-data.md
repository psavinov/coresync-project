# B-029 · Logout doesn't send `Clear-Site-Data`

| Field | Value |
|-------|-------|
| **ID** | B-029 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Backend · auth (`/auth/logout`) |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in the I-13.15 ASVS L2 self-assessment (`docs/security/asvs-l2.md`).
- Fixed. `/auth/logout` and `/auth/logout-all` now answer with `Clear-Site-Data: "cache", "storage"` (`auth_controller.LOGOUT_HEADERS`); refused logouts (403 no CSRF header, 401 no token) send nothing. `"cookies"` is left out on purpose: `clear_cookie()` already drops the refresh cookie by name, and a host-wide wipe would also hit unrelated cookies. Safe because the API has its own origin (prod `api.coresync.me`, dev :8000 / proxy :8443; Vite has no same-origin proxy), so the SPA's theme/locale storage is untouched; the SPA keeps `clearOfflineData` for its origin. If the API is ever served from the SPA origin, revisit `"storage"` (it would also unregister the PWA service worker).
- Regression: 3 tests at the end of `test/test_cookie_sessions.py` (2 fail without the fix). ASVS V14.3.1 → ✅ (✅ 134 · 🟨 45 · ❌ 2).

## Description

Logout clears in-app storage via JS (`clearOfflineData`), but the browser isn't told to clear the API origin's cache/storage.

## Steps to reproduce

1. POST /auth/logout → no `Clear-Site-Data` header.

## Expected

`Clear-Site-Data: "cache", "storage"` on logout responses (the SPA keeps its own JS cleanup for its origin).

## Actual

As described.

## Analysis

Add the header in `logout`/`logout_all`. ASVS V14.3.1.
