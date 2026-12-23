# I-16.04 · AI quotas, kill switch and cache

| Field | Value |
|-------|-------|
| **ID** | I-16.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-16.01, I-07.06, I-14.08 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 Cost control |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ai.requests_per_day` per role
- [x] 2. Global kill-switch flag
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. RBAC limit `ai.requests_per_day` (day period; Premium 20, Advanced 3, Free 0; default 0) in `rbac/features.py` + `seed.py`. `backend/src/ai/access.py`: `run(db, user, use_case, request, language, quota=True)` = kill switch → quota (`check_limit`, 403 LIMIT_REACHED + upgrade hint) → `service.generate`; the unit is refunded for cache hits, resources answers and failures. Kill switch = flag `ai_kill_switch` (inverted: on = AI off → 503 `AI_DISABLED`; seeded off with rollout 100) or `AI_DISABLED=1`; unreadable flags fail closed. Migration 0056 (role seed + flag). SPA: `FLAGS.AI_KILL_SWITCH`, `errors:AI_DISABLED`, `plan.features.ai_requests_per_day`.
- Tests `test_ai_access.py` (9). Docs: `docs/ai/README.md` (Quotas and kill switch), `docs/api/error-codes.md`, `docs/analytics/feature-flags.md`. Next migration: 0057.
- Endpoints (I-16.06–16.09) must call `ai.access.run` (opt-in check added by I-16.05).

## Value

Costs and abuse stay under control.

## Acceptance criteria

- [x] Over-quota → `LIMIT_REACHED`

