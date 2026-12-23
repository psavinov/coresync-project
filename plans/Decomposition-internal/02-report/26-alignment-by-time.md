# I-02.26 · Alignment by time, leaning on what was done (algorithm 3.0)

| Field | Value |
|-------|-------|
| **ID** | I-02.26 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.28, I-04.32 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Effort = minutes (duration, capped, default for actions without one) × goal factor
- [x] 2. Planned share weighs ¼, done ¾
- [x] 3. What-if and best moves use the same minutes
- [x] 4. Scores of different algorithm versions are never compared as a trend
- [x] 5. "How is this calculated?", help, docs
- [x] 6. Tests, test plans, docs
- [x] 7. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. rules.EFFORT_DEFAULT_MINUTES 30, EFFORT_MAX_MINUTES 240, PLANNED_WEIGHT 0.25. Migration 0071 copies template durations to library actions. Scores move once for everybody; the report says why instead of showing a trend. The admin's average-score gauge mixes both versions for up to 35 days.

## Value

The score counts occurrences, so a daily minute outweighs a weekly two hours, and half of it is only planned.

## Acceptance criteria

- [x] A weekly 2-hour action outweighs a daily 1-minute one
- [x] Old saved reports still open with their own numbers
