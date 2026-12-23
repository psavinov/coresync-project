# SI-006 · Remove getGoalSuggestionsAPICall (unused)

| Field | Value |
|-------|-------|
| **ID** | SI-006 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Remove |
| **Priority** | P3 |
| **Risk** | Low |
| **Area** | Frontend |
| **Found in** | CS-04 (knip/vulture + grep) |
| **Related tasks** | CS-04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-006] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Pinned by the request snapshot baseline (CS-02); removing it changes the baseline. Revisit with an explicit baseline re-record.

## Proposed change

Delete it, once the baseline may change.

## Why it's behaviour-preserving

n/a (dropped).

## Payoff

Less code to read and maintain.

## Decision (only for ⚪ Dropped)

Pinned by the request snapshot baseline (CS-02); removing it changes the baseline. Revisit with an explicit baseline re-record.

## Acceptance criteria

- [ ] No functional change
