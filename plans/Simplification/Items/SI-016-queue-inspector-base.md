# SI-016 · Share retry/discard of the stub and Redis queue inspectors

| Field | Value |
|-------|-------|
| **ID** | SI-016 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Backend · jobs |
| **Found in** | CS-07 (jscpd clone jobs/inspect.py) |
| **Related tasks** | CS-09, CS-07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-016] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`StubInspector` and `RedisInspector` in `jobs/inspect.py` each had the same `retry`/`discard` (12 lines) on top of their own `_take`.

## Proposed change

`_Inspector` base class with `__init__(broker)`, `retry`, `discard`; both inspectors subclass it and keep `_take`.

## Why it's behaviour-preserving

Same code moved, not changed. Class names, `inspector()` factory and the `isinstance(..., StubInspector)` check unchanged. `test_jobs_admin.py` covers retry/discard on both inspectors. Gate green. Commit 1b7ebea.

## Payoff

−10 lines; the jscpd clone in jobs is gone.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
