# SI-009 · Use useTranslation('common') instead of the implicit default

| Field | Value |
|-------|-------|
| **ID** | SI-009 |
| **Type** | Simplification item |
| **Status** | ✅ Done |
| **Kind** | Rename/Move |
| **Priority** | P2 |
| **Risk** | Low |
| **Area** | Frontend |
| **Found in** | CS-15 (CONVENTIONS i18n row) |
| **Related tasks** | CS-15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [x] 2. Refactor done (one commit `[SI-009] …`; moves/renames separate from logic edits)
- [x] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [x] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

44 call sites used `useTranslation()` (implicit `common`), others name the namespace.

## Proposed change

Write `useTranslation('common')` in all 37 files, as CONVENTIONS.md prescribes.

## Why it's behaviour-preserving

`defaultNS` is `common` in `src/i18n.js`, so the resolved namespace is identical. Lint, vitest, i18n check and build green. Commit 3b2d8e0.

## Payoff

One way to call it.

## Decision (only for ⚪ Dropped)

n/a

## Acceptance criteria

- [x] No functional change (API, UI, data, side effects, config, performance)
