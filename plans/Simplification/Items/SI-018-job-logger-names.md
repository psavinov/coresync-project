# SI-018 · Use getLogger(__name__) where the explicit job logger name equals the module name

| Field | Value |
|-------|-------|
| **ID** | SI-018 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Rename/Move |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Backend · jobs |
| **Found in** | CS-09 (CONVENTIONS logging row) |
| **Related tasks** | CS-09, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-018] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

9 job modules used `logging.getLogger("jobs.x")` spelled out (`jobs/__init__`, archive, bounces, delivery, derived, matching, reminders, support_mailbox, weekly_reports).

## Proposed change

`logging.getLogger(__name__)` in those 9. Kept: `jobs/runtime.py` (`"jobs"` ≠ `jobs.runtime`) and `jobs/scheduler.py` (run as `python -m jobs.scheduler`, where `__name__` would be `__main__`).

## Why it's behaviour-preserving

Same logger name in every imported case, so log routing and log lines are identical. Gate green. Commit 9384283.

## Payoff

Copy-paste-safe logger names; matches the logging convention.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
