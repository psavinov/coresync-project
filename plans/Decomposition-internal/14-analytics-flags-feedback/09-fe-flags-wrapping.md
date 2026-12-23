# I-14.09 · Frontend flags hook and wrapping risky features

| Field | Value |
|-------|-------|
| **ID** | I-14.09 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.08 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `useFlag(key)`; flags delivered with entitlements
- [x] 2. Wrap new canvas, report v2, SSE (polling fallback), social
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** flags come with `GET /me/entitlements` (`flags: evaluate_all(user)`), so they reload on login / token refresh / page load (no separate `/me/flags`). SPA `src/context/useFlag.js`: `useFlag(key, fallback)` + `FLAGS`; fallback = shipped behaviour, only an explicit `false` takes the old path. Rollout flags `backend/src/flags/rollout.py`, seeded by migration **0035_rollout_flags** (never overwrites): `sse` (off → no stream, every tab polls unread count; `NotificationsContext`), `canvas_map` (off → /app/map redirects to /app/values, link hidden), `report_v2` (off → /app/report/history and /app/review redirect to /app/report, links + Today review prompt hidden), `social` seeded dark (0 %, cohort beta) for plan 6 (no social code exists yet). The old canvas was already replaced in wave B, so 'new canvas' = the map view. conftest `db` fixture now clears the flags cache too (versions repeat across fresh DBs); `test_flags` starts with no flags. Tests: `backend/test/test_flags_rollout.py`, `__tests__/context/useFlag.test.js`, kill-switch cases in notifications, valuesGrid, reportPage, routing tests. Docs: `docs/analytics/feature-flags.md` §Frontend.

## Value

Each risky feature ships dark and is enabled for a cohort first.

## Acceptance criteria

- [x] Turning a flag off restores the old path

