# SI-022 · Extract the action cascade delete shared by goal and value deletion

| Field | Value |
|-------|-------|
| **ID** | SI-022 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Backend · controllers |
| **Found in** | CS-07 (jscpd clone goal/value controllers) |
| **Related tasks** | CS-07, CS-06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-022] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`controller/goal_controller.py` and `controller/value_controller.py` delete a parent's actions with the same 5 lines (find ids → reminder_skips.delete_many → reminder_schedule.remove_actions → actions.delete_many), BE-14.

## Proposed change

One `util.actions.delete_actions(db, user_id, query)`, called by `delete_goal` and `delete_value`. A small `util/` module rather than the legacy `controller/` package (SI-024 dropped) or `util/archive.py` (`reminder_schedule` imports `archive` at module level: a cycle).

## Why it's behaviour-preserving

Same queries with the same filters, in the same order (find ids with `{goal_id|value_id, user_id}` → `reminder_skips.delete_many` with the user filter → `reminder_schedule.remove_actions` → `actions.delete_many`), nothing when there are no actions. Pinned first by `test_delete_cascade_characterization.py` (goal and value: this user's actions, skips and schedule rows go; another user's and other parents' rows stay; no actions → nothing touched), green on the old and the new code. `make verify-no-change` green (contract replay, OpenAPI, 1275 vitest, build). Commit feb52fb.

## Payoff

−13 / +4 lines in the controllers (+11 in `util/actions.py`); one cascade to keep in sync with the reminder tables; `reminder_skips` import gone from both controllers. Backend jscpd clones 3 → 2.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
