# SI-029 · Move the loose components/ files into feature folders

| Field | Value |
|-------|-------|
| **ID** | SI-029 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Rename/Move |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Frontend · layout |
| **Found in** | CS-11 (layout review vs CONVENTIONS) |
| **Related tasks** | CS-11, CS-03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-029] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

25 loose files in `components/` (Login, Signup, Settings, Header, AccountSecurity, …). CONVENTIONS (Layout row) wants feature folders, moved only with their tests, as pure moves.

## Proposed change

None in this cycle.

## Why it's behaviour-preserving

n/a

## Payoff

n/a

## Decision (only for ⚪ Dropped)

Pure churn now: ~25 files, their tests (mirrored paths) and every importer (Header has fan-out 20, AuthContext-style fan-in for several) would move with no logic payoff, and the rule in CONVENTIONS already says "only when touching them for another reason". Kept as the convention; not scheduled.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
