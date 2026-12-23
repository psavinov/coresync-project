# SF-008 · Email change answers EMAIL_TAKEN before re-auth and without a rate limit: bulk account enumeration

| Field | Value |
|-------|-------|
| **ID** | SF-008 |
| **Type** | Security finding · Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | Yes: route ordering + per-user limit, tested in the suite |
| **Area** | Backend · auth / Privacy · detectability |
| **Found in** | SR-04 (manual + PoC) |
| **Reference** | ASVS V6.3.8 (no account enumeration), CWE-204; threat model A17 / P5 |
| **Related tasks** | SR-04, SR-08, B-018, I-13.06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 5a88f6f: `recent_auth_error()` runs before any lookup, then 3 email-change attempts per account per hour (`rate_limit.hit(("email_change", user_id))`, every attempt counts). Tests in `test_email_change.py` (stale login: taken = free = 401; cap → 429, no lookup, no mail). Threat model N16/P5 and ASVS V2.4.1 updated.
- Decision (owner, REPORT.md §3): Fix before launch.
- Any fix changes the API's error behaviour or adds a limit on a profile route → owner decision; not changed in this pass.

## Description

`PATCH /users/<id>` with a new `email` (`controller/user_controller.py:133–141`) checks "address used by another
account" **before** `recent_auth_error()`, and the route has no rate limit. Any signed-in user, even with a stale
login, learns whether an arbitrary address has a CoreSync account at API speed. Sign-up's `EMAIL_TAKEN` was accepted
(A17) only because it sits behind ALTCHA and 5 requests/min per IP; this path has neither.

## Impact

Bulk membership checks of email lists against a values/self-improvement app (membership itself can be sensitive),
input for targeted phishing. One free account is enough. No data beyond membership. Medium (breaks the A17 premise).

## Steps to reproduce / evidence

PoC (test client), token with `auth_time` 1 h old:
`PATCH /users/u1 {"email": <other user's address>}` → 400 `EMAIL_TAKEN`; `{"email": "nobody-here@example.org"}` → 401 `REAUTH_REQUIRED`.

## Expected

The answer for a taken address is indistinguishable from a free one (or at least gated by re-auth and a tight per-account rate limit).

## Analysis

Options, smallest first: (1) run `recent_auth_error()` first and add a per-user rate limit (e.g. 5 / 10 min) to the
email-change branch; (2) uniform answer: always "we sent a confirmation link", and email the existing owner of the
taken address instead of revealing it (the confirm step already re-checks `EMAIL_TAKEN`). Check the same pattern on
any other route that looks up users by email (support tickets, invites by email if added).

## Acceptance criteria

- [x] Taken and free addresses give the same response, or the oracle needs re-auth and is rate-limited
- [x] Regression test
