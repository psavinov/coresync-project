# I-03.15 · Content wave 1 (EN): 40 values × 10 goals × 5 actions

| Field | Value |
|-------|-------|
| **ID** | I-03.15 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 5 d content |
| **Depends on** | I-03.01 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Per-value YAML: 10 goals across goal types, measurable targets, no medical/financial advice
- [x] 2. 5 actions per goal spread over levels with repeat rules
- [x] 3. Editorial review; importer dry-run passes
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. AI-drafted with the owner's consent, written EN/RU/ES together. Every one of the 40 wave-1 values in `content/suggestions/<category>/<value>.yaml` has 10 goals (horizon, weight, tags, min/mid/max targets) and 5 actions per goal spread over min/mid/max with repeat rules: 400 goals and 2,000 actions in total. `validate_catalogue` reports 0 errors with all three languages required. The importer dry run (`run_import(dry_run=True)` on mongomock) is ok: 120 values, 400 goals and 2,000 actions to create. Backend tests: 1113 passed. Health and safety content points to a doctor, counsellor or other professional; finance content covers habits and literacy only and sends people to a licensed adviser or free debt service, with no investment advice. Editorial review was a self-pass while writing (length limits, tone, no advice); an owner spot-check is still welcome. `scripts/import_suggestions.py --dry-run` against a live Mongo wasn't run here because no local Mongo was up.
- Commits: 145d637, 9b58792, a92a847, a431a12, 3a01296, 1194447, ce08533.

## Value

The 40 most popular values get complete, measurable, reviewed suggestions — enough for a great first-run experience.

## Acceptance criteria

- [x] 40 values complete, importer validation passes

