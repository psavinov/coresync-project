# SF-040 · An over-long email made the account lookup's Mongo regex fail: /auth/forgot answered 500

| Field | Value |
|-------|-------|
| **ID** | SF-040 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Backend · auth / request handling |
| **Found in** | SR-24 (manual fuzzing on the local stack) |
| **Reference** | ASVS V2.2.1, V16.5.1; CWE-20, CWE-755; WSTG-INPV |
| **Related tasks** | SR-24, SR-07, I-13.16 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in 9160d34 (`[SF-040]`); verified against the stack's real Mongo.

## Description

`util/users.find_user_by_email` falls back to an anchored case-insensitive `$regex` built from the input. MongoDB refuses patterns over its length limit, so a ~40 KB “email” raised `OperationFailure` → 500. Reachable without auth on `/auth/forgot` (and on sign-up / email change, which use the same lookup).

## Impact

Unauthenticated 500s and error-tracking noise; no data exposure (generic error body). Rate limits (forgot 5 per 10 min per IP) keep the volume low. Login isn't affected (HTTP Basic: gunicorn answers 431 on huge headers first). Low.

## Steps to reproduce / evidence

Fuzz probe (`scans/sr24/probe.py`): `POST /auth/forgot {"email": "a"*100000}` → 500. In the api container: `find_user_by_email('a'*40000)` → `OperationFailure: Regular expression is invalid: pattern string is longer than the limit`. After the fix, same container and DB: `None` for 40 000 and 100 000 characters; a mixed-case known address is still found.

## Expected

Input that can't be an address (RFC 5321: max 254 characters) is never looked up: `/auth/forgot` answers its usual 200.

## Analysis

`MAX_EMAIL_LENGTH = 254` in `util/users.py`; longer input returns `None` before any query. No valid address is affected. Tests: unit test with a fake collection that rejects long regexes, a 254-char address still matches; `/auth/forgot` parametrised case with 100 000 characters → 200.

## Acceptance criteria

- [x] No 500 for over-long emails (unit + live check)
- [x] 254-character addresses still resolve
