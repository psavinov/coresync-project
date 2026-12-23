# I-15.11 · `/api/v1/app-config` with minimum supported version

| Field | Value |
|-------|-------|
| **ID** | I-15.11 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Public endpoint returning min/latest versions and feature hints from config
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/app_config/controller.py`: public `GET /api/v1/app-config` from APP_* settings (min/latest version and store URL per platform, feature hints, maintenance message); `?platform&version` adds `update: required|recommended|none` (packaging.Version). Cache-Control public 5 min + ETag/304; 120/min per IP. Versions validated at startup (`config._validate_app_versions`).
- Tests `test_app_config.py` (13). Docs `docs/api/app-config.md`, `.env.example`. `schema.d.ts` regenerated.

## Value

Old app versions can be told to update when the API changes.

## Acceptance criteria

- [x] Cached response

