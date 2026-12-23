# CS-11 · Frontend structure: folders, component boundaries, giant components

| Field | Value |
|-------|-------|
| **ID** | CS-11 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P3 · Frontend |
| **Estimate** | 1 d |
| **Depends on** | CS-03 |
| **Related tasks** | plans 04, 09 |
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

Components are small, named for what they do, and live where you'd look for them.

## Scope

**In:**

- `src/components`, pages, hooks, context, utils

**Out:** Visual or UX changes

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Folder layout per CONVENTIONS.md (feature folders vs type folders) — move files, update imports, no logic change: 25 loose files, P3 (SI-029, dropped: churn only)
- [x] Largest components (LOC/complexity) → split into presentational parts + hooks: ActionEditor −69 lines via SI-028/031/032/033; the rest SI-030 (dropped)
- [x] Prop drilling through 3+ levels vs contexts that hold unrelated state: N/A: canvas callbacks go at most two levels (MyCoreSync → GoalDetail → editors), below the threshold; 6 contexts, one concern each
- [x] Barrel files and circular imports (madge): no barrel files; 2 cycles → 0 (SI-028)
- [x] Dead routes/pages; duplicated layout shells: none; knip's "unused" routes/shell files are lazy `import()` targets

## Method & tools

madge, eslint complexity, source-map-explorer

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-028 | Break the 2 frontend import cycles (repeat rules, social card) | P1 | Low | ✅ Done |
| SI-029 | Move the loose components/ files into feature folders | P3 | Medium | ⚪ Dropped |
| SI-030 | Split the largest components (MyCoreSync, Header, ActionEditor) | P3 | Medium | ⚪ Dropped |

## Summary

Scoped with madge, eslint complexity, knip and the CS-01 hotspots (MyCoreSync, Header, ActionEditor). The one structural defect was 2 import cycles, removed by moving the shared pieces into their own modules (SI-028). Giant components: ActionEditor 459 → 390 lines through SI-028/031/032/033; MyCoreSync's complexity is flat route conditions and Header's inbox effects are interleaved with the logout reset, so splitting them would add layers or reorder effects (SI-030, dropped). Loose `components/` files stay until touched (SI-029, CONVENTIONS rule). No dead routes (knip's candidates are lazy imports), no barrels, no prop drilling past two levels. Metrics (from 6db568c to 5178838): madge cycles 2 → 0; frontend src −34 lines net. `make verify-no-change` green after every item (visual/E2E Docker suites not run: no DOM change).

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
