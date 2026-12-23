# SI-021 · Build social UserFacts in one helper shared by load_user and load_users

| Field | Value |
|-------|-------|
| **ID** | SI-021 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Backend · social |
| **Found in** | CS-07 (jscpd clone social/rules.py) |
| **Related tasks** | CS-07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-021] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`social/rules.py` built `UserFacts` from profile + eligibility verdict with the same 5 lines in `load_user` and in the batch `load_users`.

## Proposed change

`_user_facts(user_id, profile, verdict)` used by both.

## Why it's behaviour-preserving

Same fields, same defaults; both loaders change for the same reason (what a user fact is). 212 social/matching tests pass; gate green. Commit 6db568c.

## Payoff

−2 lines, one place to add a fact.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
