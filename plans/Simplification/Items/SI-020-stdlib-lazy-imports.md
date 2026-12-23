# SI-020 · Move 3 standard-library imports from function bodies to module level

| Field | Value |
|-------|-------|
| **ID** | SI-020 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Inline |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Backend · config/jobs/report |
| **Found in** | CS-06 (function-level import scan) |
| **Related tasks** | CS-06, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-020] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Besides the 210 function-level imports of project modules (CS-01 count), 4 function-level imports are standard library only: `zoneinfo` in `config._validate`, `datetime` inside the scheduler tick, `logging` in an except branch of `report.weekly`, `multiprocessing` in the load-test CLI.

## Proposed change

The first three at module level (`report.weekly` gets a module `log`, same logger name). The load-test one stays (CLI-only).

## Why it's behaviour-preserving

Stdlib modules can't create cycles; logger name `report.weekly` unchanged. Gate green. Commit 628f6fc.

## Payoff

Small; removes lazy imports that had no reason (CONVENTIONS imports row).

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
