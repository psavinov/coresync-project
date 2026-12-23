# SI-040 · Fix 2 doc references to a removed make target and a test file that never existed

| Field | Value |
|-------|-------|
| **ID** | SI-040 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Rename/Move |
| **Priority** | P1 |
| **Risk** | Low |
| **Area** | Docs |
| **Found in** | CS-18 (link/path/target checker over all tracked *.md) |
| **Related tasks** | CS-18 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-040] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

A script checked every relative link, backticked repo path and `make <target>` in the tracked `.md` files (excluding `plans/` and the app's own help/legal content, whose `/help/…` links are SPA routes). Two real misses: `docs/security/asvs-l2.md` (V15.1.1) named `make audit`, which doesn't exist (the audits run under `make security`); `backend/src/migrations/README.md` told authors to add tests to `backend/test/test_migrations_versions.py`, which doesn't exist (migration tests live in `backend/test/test_migrations.py`). No doc mentions a removed identifier (`vgf`, `dateUtil`, `useQuote`, `useStableRandom`, `usehooks`, the `_dump`/`_now` copies, `LoadingOverlay` copies).

## Proposed change

Replace the two references with the real target and file.

## Why it's behaviour-preserving

Markdown only; no code, config or build input touched. Commit with the doc fixes: see `git log` `[SI-040]`.

## Payoff

Docs no longer send a reader to a missing make target or test file.

## Decision (only for ⚪ Dropped)

Reason (risk too high, payoff too low, needs a functional change → B-NNN or a new task).

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
