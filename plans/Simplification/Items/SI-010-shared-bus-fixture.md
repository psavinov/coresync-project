# SI-010 · Move the 6 copies of the pub/sub test fixture into conftest

| Field | Value |
|-------|-------|
| **ID** | SI-010 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Merge |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Tests |
| **Found in** | CS-16 (duplicate fixture scan) |
| **Related tasks** | CS-16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-010] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`bus` was defined in 6 test files (3 autouse without value, 3 returning the bus).

## Proposed change

One `bus` fixture in `conftest.py` returning the bus; the 3 autouse files use `pytestmark = usefixtures("bus")`.

## Why it's behaviour-preserving

Same 52 tests pass before and after in those files; ruff clean; full `make verify-no-change` green. Commit 4ed706a.

## Payoff

−28 lines, one place to change.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
