# I-12.11 · Structured JSON logs, request ids and redaction

| Field | Value |
|-------|-------|
| **ID** | I-12.11 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. JSON formatter (structlog or stdlib) with request id, user hash, route, latency
- [x] 2. `X-Request-ID` generated/propagated, returned in responses
- [x] 3. Redaction filter; FE shows "Error ID" in error toasts
- [x] 4. Tests for redaction
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/util/logging_setup.py` (JSON/text formatter via LOG_FORMAT, RedactionFilter for emails/bearer/JWT/password=..., RequestContextFilter, X-Request-ID reuse/generation, request_id added to JSON error bodies, one access line per request with route template, status, latency and HMAC user hash). Wired in `app_factory.py`; CORS exposes X-Request-ID.
- FE: `ApiError.requestId`; 5xx messages end with "(Error ID: …)" (`frontend/coresync/src/util/api/client.js`). Tests: `backend/test/test_logging.py`, FE api.test.js. Access log uses the route template (paths contain user ids).

## Value

Every log line can be traced to a request, and no emails, tokens or passwords ever end up in logs.

## Acceptance criteria

- [x] Grep of test logs finds no emails or tokens

