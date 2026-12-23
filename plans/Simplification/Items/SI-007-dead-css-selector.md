# SI-007 · Drop dead .report-modal selector and merge duplicate .settings-modal rules

| Field | Value |
|-------|-------|
| **ID** | SI-007 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Remove |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend |
| **Found in** | CS-14 (selector scan of all CSS vs JS/HTML) |
| **Related tasks** | CS-14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-007] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`.report-modal` in vendor.css matches no element (no JS/HTML uses it). `.settings-modal .modal-content` was declared twice in a row (border, then height).

## Proposed change

Remove the dead selector; merge the two `.settings-modal .modal-content` rules into one (same declarations, same order).

## Why it's behaviour-preserving

Same computed styles on every element; CSS gzip size unchanged within budget. `make verify-no-change` green. Commit ba11b21.

## Payoff

A few lines less in vendor.css.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
