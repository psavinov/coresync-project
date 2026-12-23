# I-15.03 · Breaking-change check for the spec

| Field | Value |
|-------|-------|
| **ID** | I-15.03 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-15.02 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Committed spec snapshot; `make api-diff` with oasdiff (Docker) fails on breaking changes without a changelog entry
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `docs/api/openapi.snapshot.json` (baseline) + `make api-diff` (oasdiff v1.42.0 pinned by digest, Docker; not in `make check`) + `make api-snapshot`. `backend/src/scripts/dump_openapi.py` (placeholder config, no .env, deterministic), `scripts/api_diff.py` fails on ERR-level changes not acknowledged under "## Unreleased" in `docs/api/CHANGELOG.md` (`- BREAKING: <id> <METHOD> <path> — …`).
- Needed a generator fix so the check means something: responses are now typed from `Model(...).to_json()` returns (`<Model>Response`, serialization schema minus JSON_EXCLUDE), request models only from the body. 17/133 operations have typed responses (values/goals/actions…); hand-built JSON responses stay generic.
- Verified: removing `color` from ValueResponse → 5 breaking changes, exit 1. Tests `test_api_diff.py` (5).

## Value

Accidental breaking API changes are caught before they reach clients.

## Acceptance criteria

- [x] Removing a field fails the check

