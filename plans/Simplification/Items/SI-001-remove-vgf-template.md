# SI-001 · Remove frontend/vgf, the unreferenced vendored template

| Field | Value |
|-------|-------|
| **ID** | SI-001 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Remove |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Frontend |
| **Found in** | CS-04 (knip/vulture + grep) |
| **Related tasks** | CS-04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-001] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

108 files (~95k lines) removed; no reference anywhere in code, Docker, CI or docs.

## Proposed change

Delete it.

## Why it's behaviour-preserving

Searched for references (code, tests, scripts, docs, Docker); `make verify-no-change` green. Commit 72ff28b.

## Payoff

Less code to read and maintain.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
