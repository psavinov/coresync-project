# SI-013 · Merge remaining duplicated test fixtures (catalogue, fresh_cache, ctx)

| Field | Value |
|-------|-------|
| **ID** | SI-013 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Merge |
| **Priority** | P3 |
| **Risk** | Low |
| **Area** | Tests |
| **Found in** | CS-16 |
| **Related tasks** | CS-16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-013] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`catalogue` (4 files, each with its own RAW data), `fresh_cache` (2 files, different caches) and `ctx` (2 files) repeat 3-line bodies.

## Proposed change

None (dropped).

## Why it's behaviour-preserving

n/a: no change made.

## Payoff

n/a

## Decision (only for ⚪ Dropped)

They look alike but bind to per-file data/modules; sharing would couple unrelated test files (README guardrail 6). The identical `bus` fixture was merged in SI-010.

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
