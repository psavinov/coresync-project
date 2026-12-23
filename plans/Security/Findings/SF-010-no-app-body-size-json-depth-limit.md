# SF-010 · No app-level body size or JSON depth limit: deeply nested JSON → 500 and error-tracking noise

| Field | Value |
|-------|-------|
| **ID** | SF-010 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Backend · request handling |
| **Found in** | SR-07 (manual + PoC) |
| **Reference** | ASVS V4.1 / V13 (input limits), CWE-674, CWE-770 |
| **Related tasks** | SR-07, SR-08, I-12.12 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in `app_factory.py`; tests `backend/test/test_request_limits.py`.

## Description

Flask had no `MAX_CONTENT_LENGTH` (only nginx's `client_max_body_size 2m`; the API port is also published by
`docker-compose.yml`), and a JSON body nested deeper than the interpreter recursion limit raised `RecursionError`,
which `get_json(silent=True)` doesn't catch (it only catches `ValueError`).

## Impact

Any JSON route, including public ones (`/api/v1/client-errors`, analytics events), answered 500 to a ~200 KB body of
nested brackets, and every such request created an error-tracking event (and a new-group alert). Log/alert noise and
wasted CPU; no data exposure, response body stayed generic. Low.

## Steps to reproduce / evidence

`POST /api/v1/client-errors` with `{"a":[[[…]]]}` (100,000 levels) → `500 SERVER_ERROR` before the fix, `400` after.

## Expected

Malformed or oversized input → 4xx, no error event.

## Analysis

Fix (`backend/src/app_factory.py`): `BoundedJSONProvider.loads` turns `RecursionError` into `ValueError`, so the
existing silent parsing yields `None` and `json_body()` answers 400; `MAX_CONTENT_LENGTH = 12 MiB` (above the 10 MiB
storage upload limit, so no legitimate request changes) gives 413 for bigger bodies, as JSON via the HTTP error handler.

## Acceptance criteria

- [x] Deep JSON → 400, no `error_events` entry; normal nesting still parses; > cap → 413 (tests)
