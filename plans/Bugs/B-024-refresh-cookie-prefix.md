# B-024 · Refresh cookie name has no `__Secure-` prefix

| Field | Value |
|-------|-------|
| **ID** | B-024 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Backend · sessions (`auth/sessions.py`) |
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
- Fixed. `auth/sessions.py`: the refresh cookie is `__Secure-cs_refresh` whenever `cookie_secure` is on (production); dev mode over plain HTTP keeps `cs_refresh` (browsers refuse `__Secure-` without `Secure`; compose and E2E run in dev mode, so they're unchanged). A pre-B-024 `cs_refresh` cookie is still read until `LEGACY_COOKIE_UNTIL` = (one 168 h session) and is cleared when the prefixed one is set; the prefixed cookie always wins over a planted plain one. `__Host-` declined: it needs `Path=/`, and `Path=/auth` keeps the secret off every other request (ASVS V3.3.3 stays 🟨 with that rationale).
- Regression: `test/test_cookie_prefix.py` (6 cases: login, migration on refresh, cutoff, planted cookie, logout, dev mode). k6 baseline reads either name; threat model and AuthContext comment updated. ASVS ✅ 129 · 🟨 50 · ❌ 2. Remove the legacy fallback.

## Description

`cs_refresh` is Secure and HttpOnly but unprefixed, so a sibling subdomain or plain-HTTP response could plant a cookie of the same name.

## Steps to reproduce

1. Log in, inspect cookies: `cs_refresh`.

## Expected

`__Secure-cs_refresh` (or `__Host-` with `Path=/` if we accept a wider path).

## Actual

As described.

## Analysis

Set the new name, read both names for one session lifetime (168 h), clear the old one on refresh. ASVS V3.3.1, V3.3.3.
