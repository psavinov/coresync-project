# SI-030 · Split the largest components (MyCoreSync, Header, ActionEditor)

| Field | Value |
|-------|-------|
| **ID** | SI-030 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Restructure |
| **Priority** | P3 |
| **Risk** | Medium |
| **Area** | Frontend · canvas, shell |
| **Found in** | CS-11 (eslint complexity, hotspots #2/#3/#5) |
| **Related tasks** | CS-11, CS-13 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-030] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`MyCoreSync` CC 46 (156 lines), `Header` CC 33 (283), `ActionEditor` CC 40 (459 → 390 after SI-028/031/032/033).

## Proposed change

None beyond SI-028/031/032.

## Why it's behaviour-preserving

n/a

## Payoff

n/a

## Decision (only for ⚪ Dropped)

MyCoreSync's complexity is a flat list of `{route && <Page/>}` conditions: splitting it adds a layer without removing a decision. Header's inbox logic could become a `useInbox` hook, but its effects are interleaved with the logout reset effect that clears the inbox; moving them into a hook reorders effects in the commit (effect timing is behaviour, README guardrail). ActionEditor shrank by 69 lines through SI-028/031/032/033; what's left is form state whose effects (e.g. clearing the end date when repeat is off, also on mount) can't move into handlers without changing behaviour (SI-039).

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
