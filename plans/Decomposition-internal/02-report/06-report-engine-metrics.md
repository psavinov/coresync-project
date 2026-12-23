# I-02.06 · Report engine v2: alignment, effort share and follow-through

| Field | Value |
|-------|-------|
| **ID** | I-02.06 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-02.04, I-02.05 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Metrics |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pure functions in `report/engine.py`: I_v, P_v, D_v, E_v (with no-log and no-action fallbacks), A, value status, follow-through
- [x] 2. Return the inputs used for each number (for "why" explanations)
- [x] 3. Exhaustive unit tests with fixtures (empty user, no actions, no logs, extreme distributions)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/report/engine.py` `compute(values, goals, actions, logs, today)` → `{algorithm_version, alignment (0–100 or None), follow_through (or None), effort_basis (blend | planned | done | goals), by_value: {id: {importance, effort, status, inputs}}, inputs: {today, follow_through counts, rules}}`. Building blocks are exported (`importance_shares`, `weighted_effort`, `effort_shares`, `value_status`, `alignment_score`, `follow_through`). Achieved goals and their actions don't count as effort.
- Fallback order for E: blend → planned only → done only → goal counts. `SCORE_MAX` added to rules; `MAX_GAP = 2` is the math bound, not a tunable.
- Not wired to an endpoint yet: I-02.07 adds insight codes, I-02.08 the preview endpoint.
- Tests: `backend/test/test_report_engine.py` (empty user, no goals, no actions, no logs, done-only, achieved goals, extreme distribution, follow-through window, status boundaries).

## Value

Replaces the misleading 0–4 "score" with an explainable 0–100 alignment score that reflects real effort, not just importance numbers.

## Acceptance criteria

- [x] A value with one importance-5 goal and no actions is no longer "perfect"
- [x] 100 % branch coverage of `engine.py` (`pytest --cov=report.engine --cov-branch`)

