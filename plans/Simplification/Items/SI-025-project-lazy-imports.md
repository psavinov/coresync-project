# SI-025 · Hoist the 210 project-level function-level imports

| Field | Value |
|-------|-------|
| **ID** | SI-025 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Inline |
| **Priority** | P3 |
| **Risk** | High |
| **Area** | Backend |
| **Found in** | CS-06 (pyimports.py) |
| **Related tasks** | CS-06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-025] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

210 function-level imports of project modules (CS-01 count). Counting them the import graph has one 98-module cycle; without them there is no real cycle (the reported eager cycle `ai.weekly` ↔ `report.weekly` is a tool artefact: `from ai import weekly` inside a function is resolved to the package `ai` for the lazy set but to `ai.weekly` for the full set).

## Proposed change

Hoist the ones that don't close a cycle.

## Why it's behaviour-preserving

n/a

## Payoff

Cosmetic.

## Decision (only for ⚪ Dropped)

Most of them do close cycles or defer import-time side effects (Dramatiq broker setup in `jobs.runtime`, actor registration, optional AI/S3 clients). Telling the two apart needs per-import startup analysis and a cold-start test for web, worker and scheduler; the payoff is cosmetic. Only the 3 stdlib ones were done (SI-020).

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
