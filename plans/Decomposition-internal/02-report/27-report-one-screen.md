# I-02.27 · Report on one screen, the rest under Details

| Field | Value |
|-------|-------|
| **ID** | I-02.27 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.09, RP-04 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Score, one best move, value cards first; everything else in a "Details" disclosure (open state remembered; opened when printing)
- [x] 2. GOALS_WITHOUT_TARGETS only for goals with no target at all
- [x] 3. Tests, test plans, visual specs, docs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. useRememberedOpen (MoreOptions.js) keeps Details per user and device; beforeprint opens it without remembering. GOALS_WITHOUT_TARGETS needs all three levels empty.

## Value

The report has about 13 sections. The score, one next move and the values answer the question; the rest is there on request.

## Acceptance criteria

- [x] Nothing the report showed before is lost
