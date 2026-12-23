# CS-06 · Backend structure: layers, module boundaries, cycles

| Field | Value |
|-------|-------|
| **ID** | CS-06 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P2 · Backend |
| **Estimate** | 1 d |
| **Depends on** | CS-03 |
| **Related tasks** | — |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; nothing pending.

## Objective

Each backend module has one clear job and depends in one direction.

## Scope

**In:**

- Controllers/blueprints, services, data access, utils, auth/rbac, jobs, integrations

**Out:** Changing URLs, payloads or DB schema

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Map current layering: controllers use `get_db()` and call services; services take `db` (CONVENTIONS). Nothing new to move beyond SI-024
- [x] Break import cycles: no real top-level cycle; the reported `ai.weekly` ↔ `report.weekly` is a tool artefact (SI-025). Lazy-import cycle left (SI-025)
- [x] Split god modules: `app_factory` fan-out is registration by design; `config._validate` split under CS-08 (SI-017)
- [x] `util/` grab-bag: every util module has a name and ≥ 2 users or a script user (`metrics`, `retired_fields`); N/A
- [x] Indirection with one implementation: none found (the inspectors have two, SI-016)
- [x] Consistent module naming: legacy `controller/` → SI-024 (P3, dropped)

## Method & tools

pydeps, radon, manual review

## Outputs

- Before/after module diagram
- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-020 | Move 3 standard-library imports from function bodies to module level | P2 | Low | ✅ Done |
| SI-024 | Move the 16 legacy controller/ modules into feature packages | P3 | Medium | ⚪ Dropped |
| SI-025 | Hoist the remaining ~206 project-level function-level imports | P3 | High | ⚪ Dropped |

## Summary

Structure is already one-directional at module level: no real eager cycle (the one the CS-01 tool reported is an artefact of how it resolves `from pkg import mod` inside functions, SI-025). Done: SI-020 hoisted the 3 standard-library function-level imports. Dropped: moving the 16 legacy controllers (SI-024, CONVENTIONS P3) and hoisting the 210 project-level lazy imports (SI-025, many break cycles or defer broker/client setup). Metrics: project-level function-level imports 210 → 210 (the 3 hoisted were stdlib, not in that count); module cycles unchanged (1 reported, 0 real).

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
