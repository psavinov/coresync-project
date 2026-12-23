# I-15.01 · Serve the API under `/api/v1` with legacy aliases

| Field | Value |
|-------|-------|
| **ID** | I-15.01 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | — |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.1 Versioning |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Register blueprints under `/api/v1`; old paths alias for one release (Deprecation header), then redirect
- [x] 2. FE API client switched to `/api/v1`
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/util/api_version.py` adds `/api/v1<rule>` for every unversioned route after registration (same endpoints); old paths answer with Deprecation/Sunset/Link (`LEGACY_API_PATHS=alias`), later `redirect` (308) or `off`. Refresh cookie set on `/api/v1/auth` and `/auth`; the SPA retries a 401 refresh once at the old path. SPA `apiUrl()` adds the prefix (`versionedPath`); SSE, service worker, proxy (`/api/v1/events/`), E2E helper and smoke script follow. Tests: the backend suite runs against `/api/v1` by default and with `TEST_API_PATHS=legacy` (both in `make backend`): 1759 passed each. Docs: docs/api/versioning.md. Next release: switch to `redirect`, then `off` and remove the shim.

## Value

A stable, versioned API that mobile apps and integrations can rely on.

## Acceptance criteria

- [x] All tests pass against both paths during the alias period

