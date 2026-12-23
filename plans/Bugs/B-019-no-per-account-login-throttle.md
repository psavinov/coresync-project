# B-019 · Login is throttled per IP only: no per-account limit against distributed guessing

| Field | Value |
|-------|-------|
| **ID** | B-019 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · auth (`/auth/login`, `util/rate_limit.py`) |
| **Found in** | I-13.14 threat model (A1) |
| **Related tasks** | I-12.05, I-13.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found by reading `auth_controller.login` + `util/rate_limit.py` (keys are `(scope, remote_addr)`).
- Fixed: `util/rate_limit.FailureThrottle` (`blocked()` peeks without recording, `hit()` on failure, `reset()` on success; in-memory and Redis limiters). `/auth/login` uses `LOGIN_ACCOUNT_THROTTLE` = 20 failures / 15 min per sha256(normalised email), same 429 `RATE_LIMITED` + `Retry-After` as the per-IP limit. Unknown emails are counted too (no enumeration). Hard block, not an ALTCHA step-up: the owner waits ≤ 15 min; a password reset still works. Tests: `test_hardening.py` (B-019 section, in-memory + fakeredis). Threat model A1 updated.

## Description

`/auth/login` allows 10 attempts per minute **per IP**. An attacker with many IPs (botnet, proxies) can try passwords against one account without limit. Strong-password checks (I-13.07) and new-device emails reduce the impact, but there's no per-account brake.

## Steps to reproduce

Send 11+ failed logins for the same email from different source addresses within a minute (in tests: vary `REMOTE_ADDR`). All are evaluated.

## Expected

After N failures for one account in a window (e.g. 20 / 15 min), further attempts for that account get 429 (or an ALTCHA challenge) regardless of IP, without locking the owner out permanently.

## Actual

Only the per-IP limit applies.

## Analysis

Add a second limiter key `("login_account", sha256(normalized email))` on failures only; return the same 429 as the IP limit; reset on success. Consider requiring an ALTCHA solution after a few failures instead of a hard block (owner can still log in).

## Acceptance criteria

- [x] Failed logins for one account are limited across IPs; a correct password after the window works; unit test with varying REMOTE_ADDR
