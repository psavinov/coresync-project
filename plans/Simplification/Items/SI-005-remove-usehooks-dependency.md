# SI-005 · Remove unused @uidotdev/usehooks dependency

| Field | Value |
|-------|-------|
| **ID** | SI-005 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Remove |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend |
| **Found in** | CS-05 (knip/vulture + grep) |
| **Related tasks** | CS-05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-005] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Listed in package.json, imported nowhere. All Python deps and other npm deps are still referenced.

## Proposed change

Delete it.

## Why it's behaviour-preserving

Searched for references (code, tests, scripts, docs, Docker); `make verify-no-change` green. Commit 4ebfafa.

## Payoff

Less code to read and maintain.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
