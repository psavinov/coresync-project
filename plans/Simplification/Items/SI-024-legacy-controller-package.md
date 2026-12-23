# SI-024 · Move the 16 legacy controller/ modules into feature packages

| Field | Value |
|-------|-------|
| **ID** | SI-024 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Rename/Move |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Backend · layout |
| **Found in** | CS-06 (layout review) |
| **Related tasks** | CS-06, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-024] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

16 controllers live in the central `controller/` package while 22 are in feature packages.

## Proposed change

Pure moves into feature packages with test import updates.

## Why it's behaviour-preserving

n/a

## Payoff

Consistent layout.

## Decision (only for ⚪ Dropped)

CONVENTIONS (layout row) makes this P3 and only when a module is touched for another reason: pure moves churn imports in tests, `app_factory` and blame for no behaviour or size gain. Revisit per module.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
