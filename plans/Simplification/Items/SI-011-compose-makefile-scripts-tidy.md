# SI-011 · Compose / Makefile / scripts tidy-up

| Field | Value |
|-------|-------|
| **ID** | SI-011 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Merge |
| **Priority** | P3 |
| **Risk** | Low |
| **Area** | Config |
| **Found in** | CS-17 |
| **Related tasks** | CS-17 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-011] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Compose already uses anchors (`x-api-env`, `queue-health`); every compose env var is read by the backend; every script is referenced by docs, the Makefile, compose or a Dockerfile; `build-brand-icons.mjs` is unreferenced but a self-documented generator of committed assets.

## Proposed change

None (dropped).

## Why it's behaviour-preserving

n/a: no change made.

## Payoff

n/a

## Decision (only for ⚪ Dropped)

Nothing duplicated enough to justify an abstraction (README guardrails 5 and 6): the remaining repetitions (`image:`/`build:` pairs, three `dump_openapi` calls in the Makefile) change for their own reasons. `docker compose config` is identical before and after.

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
