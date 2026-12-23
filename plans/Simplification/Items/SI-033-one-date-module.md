# SI-033 · Fold util/dateUtil.js into util/dates.js

| Field | Value |
|-------|-------|
| **ID** | SI-033 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Merge |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Frontend · util |
| **Found in** | CS-12 (formatting helpers angle) |
| **Related tasks** | CS-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-033] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Two date modules: `util/dates.js` (all helpers) and `util/dateUtil.js` holding only `DATE_FORMAT` and `TIMEZONE`.

## Proposed change

Both constants live in `util/dates.js`; 4 importers (client.js, ActionEditor, 2 tests) updated; `dateUtil.js` removed.

## Why it's behaviour-preserving

Same values. `util/api/client.js` now imports `dates.js` (date-fns, already in the entry chunk): initial JS 180.2 → 179.8 KB gzip. `make verify-no-change` green (backend, contract, OpenAPI, API types, lint, typecheck, 1275 vitest tests incl. the request snapshot, i18n, contrast, build/budget); visual and E2E suites (Docker) not run: the rendered DOM is unchanged. Commit 1066bbf.

## Payoff

One frontend date module instead of two.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
