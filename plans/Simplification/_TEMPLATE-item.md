# SI-NNN · Short title: what gets simpler, where

| Field | Value |
|-------|-------|
| **ID** | SI-NNN |
| **Type** | Simplification item |
| **Status** | ⬜ Open |
| **Kind** | Remove · Inline · Merge · Extract · Restructure · Rename/Move |
| **Priority** | P1 · P2 · P3 |
| **Risk** | Low · Medium · High |
| **Area** | Backend · … / Frontend · … / Tests / Ops |
| **Found in** | CS-NN (tool or manual) |
| **Related tasks** | CS-NN, I-NN.NN, B-NNN |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-NNN] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

What's there now and why it's more complex than needed (file paths, counts: N copies, complexity score, LOC).

## Proposed change

The simpler shape; which convention from `CONVENTIONS.md` it moves toward.

## Why it's behaviour-preserving

Callers, dynamic uses checked (getattr, string imports, lazy routes, i18n dynamic keys), tests that cover it, observable outputs that must stay identical.

## Payoff

LOC / complexity / duplication / dependency removed; what becomes easier.

## Decision (only for ⚪ Dropped)

Reason (risk too high, payoff too low, needs a functional change → B-NNN or a new task).

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
- [ ] …
