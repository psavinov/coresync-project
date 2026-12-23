# SI-038 · Load values, goals and actions in CanvasContext through one loader

| Field | Value |
|-------|-------|
| **ID** | SI-038 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Extract |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Frontend · context |
| **Found in** | CS-13 (jscpd CanvasContext) |
| **Related tasks** | CS-13 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-038] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

`getValues`, `getGoals`, `getActions` were 3 copies of the same callback (set list, mark loaded also on failure, pass through), the actions block mis-indented by 2.

## Proposed change

`load(apiCall, store, key)` returns the loader; the three are `useMemo(() => load(…), [load])`. The action block re-indented (whitespace only).

## Why it's behaviour-preserving

Same calls and order. The loaders stay referentially stable (MyCoreSync lists them as effect dependencies): pinned by a new characterization test with the failure path, sorting and identity, which passes on the old and the new code. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit 5178838.

## Payoff

−19 lines net; the 3 optimistic `update*` copies stay (goal strips `update_children`, value sorts; a shared helper would take 10 positional arguments).

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
