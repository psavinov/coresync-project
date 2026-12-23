# SI-026 · Untangle the other complex backend functions

| Field | Value |
|-------|-------|
| **ID** | SI-026 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Restructure |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Backend |
| **Found in** | CS-08 (radon top 30) |
| **Related tasks** | CS-08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-026] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`user_controller.create_user` (24), `api_docs/openapi._Builder.operation` (42), `report/insights.build` (49), `social/matching.recompute_for` (44), `analytics/metrics.compute_day` (43) and other C+ functions.

## Proposed change

Extract steps as in SI-017.

## Why it's behaviour-preserving

n/a

## Payoff

Lower CC numbers.

## Decision (only for ⚪ Dropped)

`create_user` is already a flat sequence of guard clauses whose order is the API contract (which error a bad signup gets first); splitting moves branches without making it easier to read. The others are low-churn (HOTSPOTS: leave unless touched), and `openapi.py` output is pinned only as a whole document. Do them when a feature touches them.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
