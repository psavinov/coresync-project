# OpenAPI spec (I-15.02)

`GET /api/v1/openapi.json` returns an OpenAPI 3.1 document generated from the code at start-up
(`backend/src/api_docs/openapi.py`). Nothing is written by hand, so it can't drift from the routes.

| What | Where it comes from |
|------|---------------------|
| Paths, methods, path parameters | the Flask URL map (every `/api/v1` rule) |
| Summary / description | the handler's docstring (first paragraph / the rest) |
| Security | `@token_required`, `@admin_required`, `@requires_recent_auth` → bearer token; `api_doc(security=…)` for Basic (login) and the refresh cookie |
| Request body | Pydantic models the handler (or a same-module helper it calls) builds: `Model(**body)`, `Model.model_validate(…)` → `components/schemas`; keys read straight from the body (`json_body().get("ids")`) → an inline schema listing them |
| Success responses | `return …, 201`-style statuses; list endpoints using `util.pagination` get `limit`/`cursor` and the `Page` envelope |
| Error responses | `error(<status>, …, code="CODE")` calls, `not_found`, the shared decorators (401/403/429), the global handlers (400 `VALIDATION_ERROR`, 500 `SERVER_ERROR`). Each status lists its codes as an `enum` on the `Error` schema and in `x-error-codes` |

## Public and staff specs

* `/api/v1/openapi.json`: public; leaves out `/api/v1/admin/*` and dev routes.
* `/api/v1/openapi.json?staff=1` and the Redoc page `/api/v1/docs`: only with `API_DOCS=true` (default in dev mode;
  set it on staging, never in production). The page loads a pinned Redoc bundle from `cdn.redoc.ly` with SRI under a
  CSP that allows only that script.

## When inference isn't enough

Add `@api_doc(...)` (from `api_docs`) directly above the handler function, below the other decorators:

```python
@bp.route("/auth/login", methods=["POST"])
@rate_limit(10, 60, "login")
@returns_json
@api_doc(security=[{"basicAuth": []}], description="…")
def login():
```

Keys: `summary`, `description`, `request` (a Pydantic model or a JSON schema dict), `response` (model, or
`{status: model}`), `success` (status), `errors` (`{status: {"CODE", …}}`), `tags`, `security`.

Response bodies are generic (`object | array`) unless a `response` model is given; add them as endpoints get
response models (the typed client, I-15.07, benefits most).

Tests: `backend/test/test_openapi.py` fails if a route is missing, a `$ref` doesn't resolve, an operation has no
error responses, or the inferred bodies/codes for the reference endpoints change.

## Breaking-change check (I-15.03)

`backend/api-contract/openapi.snapshot.json` is the last released contract (public routes, sorted keys, no `servers`).
`make api-diff` (Docker) dumps the current spec (`python -m scripts.dump_openapi`, from `backend/src`) and runs
[oasdiff](https://github.com/oasdiff/oasdiff) `breaking` against the snapshot. ERR-level changes (removed endpoint
or response field, new required request field, narrower type) fail unless `backend/api-contract/CHANGELOG.md` acknowledges
each under **Unreleased** (`- BREAKING: <id> <METHOD> <path> — …`). After a release: `make api-snapshot`.

Responses are typed where a handler returns `Model(...).to_json()` / `name.to_json()` (`<Model>Response`
schemas: serialization mode, `JSON_EXCLUDE` fields such as `password` left out); request models are the ones built
from the request body. Handlers that return hand-built JSON still show a generic body: give them
`@api_doc(response=…)` when they matter to clients.

## Typed client for the SPA (I-15.07)

`make api-types` dumps the current spec and runs openapi-typescript into `frontend/coresync/src/util/api/schema.d.ts`
(committed). `make frontend` fails when that file is stale (`api-types-check`) and runs `npm run typecheck` (tsc on
JS files that start with `// @ts-check`; `tsconfig.json`).

Call the API with `apiCall(method, '/api/v1/…/{param}', { path, query, body, token, idempotent, ifMatch })` from
`src/util/api/typed.js`: the path, its parameters, the body and the response are checked against the spec; transport
stays in `request()`. Write paths out literally (no template strings) so they match. Migrated so far: values, goals,
actions (`*.api.js`). Migrate the other modules the same way when touching them: add `// @ts-check`, switch
`request` → `apiCall`, type parameters with `Schemas['…']`. If a body or response shows as `unknown`/generic,
improve the spec (`@api_doc(request=…, response={200: …})`) rather than casting. `src/util/api/__typecheck__/misuse.js`
holds `@ts-expect-error` cases that must keep failing (wrong path, method, parameter, field name and type).
