# SI-041 · Cap function complexity in lint at today's maximum (ruff C901, eslint complexity)

| Field | Value |
|-------|-------|
| **ID** | SI-041 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Restructure |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Tooling · lint |
| **Found in** | CS-19 (checklist: keep guards permanent) |
| **Related tasks** | CS-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-041] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

Nothing stopped a function from growing more complex: ruff selected only `F`, `E9`; eslint had no `complexity` rule. Measured at HEAD: backend max mccabe 15 (`create_user`, `recompute_for`, `validate_catalogue`, `build_context`) except `_Builder.operation` in `api_docs/openapi.py` (22); frontend max 49 (`request` in `util/api/client.js`), 6 functions above 25.

## Proposed change

`backend/ruff.toml`: select `C901`, `max-complexity = 15`, `src/api_docs/openapi.py` exempt. `.eslintrc.cjs`: `complexity: ['error', 25]`, the 6 files above it (client.js, MyCoreSync, ActionEditor, Header, ValueEditor, Login) at 50. Ceilings to lower, never raise.

## Why it's behaviour-preserving

Lint configuration only; both pass at HEAD (`ruff check src test`, `npm run lint`). Commit d466a6c.

## Payoff

Complexity can no longer regress unnoticed; `make check` / `make verify-no-change` enforce it.

## Decision (only for ⚪ Dropped)

Reason (risk too high, payoff too low, needs a functional change → B-NNN or a new task).

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
