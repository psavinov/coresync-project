# I-15.02 · OpenAPI 3.1 spec from Pydantic models

| Field | Value |
|-------|-------|
| **ID** | I-15.02 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. flask-smorest or spectree; publish `/api/v1/openapi.json` (own generator instead, see notes)
- [x] 2. Redoc page in dev/staging only
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. No flask-smorest/spectree: handlers validate inside the function (`Value(**create_body())`, `json_body().get(...)`), so decorating 183 operations would duplicate that. Instead `backend/src/api_docs/openapi.py` builds the spec from the URL map + each handler's source (AST, following same-module helpers 2 levels): docstring summaries, bearer/basic/cookie security, Pydantic request models → `components/schemas` (40), raw body keys, success statuses, error statuses with their `code` enums (`x-error-codes`), pagination envelope. `@api_doc(...)` overrides (login = Basic, refresh/logout = cookie, CSP reports). No new dependency.
- `/api/v1/openapi.json` public (no admin/dev routes); `?staff=1` + Redoc `/api/v1/docs` only with `API_DOCS` (default = dev mode). Redoc 2.5.1 from cdn.redoc.ly with SRI, own CSP. Checked in Chromium: 183 operations, no console errors.
- Gap: response bodies are generic `object | array` (plus `Page` for lists and `Error` for every 4xx/5xx) because handlers return `json.dumps(dict)`, not models. Add `api_doc(response=Model)` where it matters; I-15.07 (typed client) will want them.
- Tests: `backend/test/test_openapi.py` (10). Docs: `docs/api/openapi.md`, `docs/local-development.md`, `.env.example` (`API_DOCS`).

## Value

The API is documented automatically and stays in sync with the code.

## Acceptance criteria

- [x] Every endpoint documented with request/response schemas and error codes (response bodies generic unless `api_doc(response=…)`; see notes)

