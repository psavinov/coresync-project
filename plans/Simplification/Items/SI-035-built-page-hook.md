# SI-035 · Load the Help and Legal build-time pages through one hook

| Field | Value |
|-------|-------|
| **ID** | SI-035 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Frontend · routes |
| **Found in** | CS-12 (jscpd Help/Legal) |
| **Related tasks** | CS-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-035] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`routes/Help.js` and `routes/Legal.js` repeated the load effect (reset to loading, race guard, `null` on failure).

## Proposed change

`useBuiltPage(load, key, language)` next to `useRouterLinks` in Help.js. `WhatsNew` loads differently (no reset, errors ignored) and keeps its own effect.

## Why it's behaviour-preserving

Same effect body and dependencies, called at the same position (before `useRouterLinks`), so effect order is unchanged; `helpCenter.test` and `legal.test` cover loading, unknown pages and links. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit 14447f5.

## Payoff

One copy of the race-guarded loader.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
