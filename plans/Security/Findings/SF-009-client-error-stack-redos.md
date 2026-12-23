# SF-009 · Public client-error endpoint: stack-frame regex backtracks cubically (ReDoS)

| Field | Value |
|-------|-------|
| **ID** | SF-009 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | —: closed |
| **Area** | Backend · error tracking |
| **Found in** | SR-07 (manual + PoC) |
| **Reference** | ASVS V1.3 / V2 (ReDoS), CWE-1333, OWASP API4 |
| **Related tasks** | SR-07, I-12 (error tracking) |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- fixed; regression test `test_error_tracking.py::test_parse_js_stack_is_linear_on_crafted_whitespace`.

## Description

`util/error_tracking.py` `_JS_FRAME` (`^\s*(?:at\s+(?:(?P<fn>.+?)\s+\()?|…)?(?P<url>\S+?):…`) backtracks cubically
over long whitespace runs. It runs on every line of `stack` from `POST /api/v1/client-errors`: public, no token,
`stack` up to 20,000 chars, 30 requests/min per IP.

## Impact

Unauthenticated availability. Python's `re` holds the GIL, so one request freezes a whole gunicorn worker (2 gthread
workers by default) until the arbiter kills it at the 30 s timeout. A couple of requests a minute keeps the API down.
No data exposure. Likelihood medium (public, trivial payload) × impact medium → Medium.

## Steps to reproduce / evidence

Local test client only (`POST /api/v1/client-errors`, `{"stack": "at " + " " * n + "x"}`):

| n | time |
|---|---|
| 1,000 | 0.54 s |
| 2,000 | 4.25 s |
| 3,000 | 14.4 s |

(20,000 would take hours.)

## Expected

Parsing time linear in the stack size.

## Analysis

The nested `\s*` / `at\s+` / `.+?\s+\(` quantifiers can split one whitespace run in O(n²) ways for each start of
`\S+?`. Fix: collapse each whitespace run to one space before matching (`_WHITESPACE_RUN`). The url, line and column
groups match `\S`/`\d` only, and the function name is stripped anyway, so parsed frames stay the same. After the fix:
16,000-char adversarial lines in ≈4 ms, 3,000 random fuzz lines in <1 ms each. Other user-reachable regexes were timed
too (content filter, AI context redaction, inbound-mail quote header, log redaction): at most ~60 ms on 2,000-char
input, and their inputs are capped well below that.

## Acceptance criteria

- [x] Crafted 20,000-char stack parses in under a second (regression test)
- [x] Existing stack-parsing and client-error tests unchanged and green
