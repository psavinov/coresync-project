# I-02.04 · Expected vs done occurrences calculator

| Field | Value |
|-------|-------|
| **ID** | I-02.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.01 |
| **Source** | [`02-report.md`](../../02-report.md) §2.4–2.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pure function: occurrences of an action between two dates (uses `date_util.matches_recurrence`, user timezone)
- [x] 2. Aggregate per action/goal/value: expected, done, skipped
- [x] 3. Property tests across recurrence types and DST
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/report/occurrences.py`: `occurrences(action, start, end)` (one-off → its day; repeating → every day `matches_recurrence` accepts, start/end clipped, unknown rule → none) and `aggregate(actions, logs, start, end)` → expected / done / skipped per action, goal, value and total; logs only count on expected days inside the period. Works on local calendar days, so DST can't shift an occurrence.
- Tests: `backend/test/test_occurrences.py` — manual fixtures for every rule (incl. month-end and Feb 29 clamping), a DST day, and a seeded property test (400 random schedules) against an independent stepping generator (no `hypothesis` dependency added).

## Value

Turns recurrence rules into "you planned 12, did 8", the input for follow-through % and effort metrics.

## Acceptance criteria

- [x] Matches manual counts for daily/weekly/2-weekly/monthly/yearly fixtures

