# I-14.18 · Remove the experiments module

| Field | Value |
|-------|-------|
| **ID** | I-14.18 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.10 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Remove module, routes, metrics and docs (variant flags stay)
- [x] 2. Migration drops the empty collection; data is kept if there is any
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. Migration 0072 drops the collection only when empty; the exporter's Mongo view and coresync_experiments_running are gone. If a dashboard outside the repo used that metric, it goes blank.

## Value

Nothing uses it, and a beta of 20–150 people is too small for A/B tests.

## Acceptance criteria

- [x] `/admin/experiments` is gone from the API contract
