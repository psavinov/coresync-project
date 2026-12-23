# SI-012 · Static inline styles to module classes

| Field | Value |
|-------|-------|
| **ID** | SI-012 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Restructure |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Frontend |
| **Found in** | CS-14 |
| **Related tasks** | CS-14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-012] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

22 files use `style={{}}`: mostly one-off sizes (`maxWidth`, `resize: none`, `z-index`), which have no Bootstrap utility, and computed values that must stay inline.

## Proposed change

None (dropped).

## Why it's behaviour-preserving

n/a: no change made.

## Payoff

n/a

## Decision (only for ⚪ Dropped)

Each conversion adds a class with one user, and the visual baseline (needs Docker) was not run. Payoff too small for the risk.

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
