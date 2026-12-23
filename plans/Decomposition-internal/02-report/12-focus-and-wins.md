# I-02.12 · Focus and Wins sections

| Field | Value |
|-------|-------|
| **ID** | I-02.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-02.09 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Focus, Wins |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Focus: importance distribution (1–5) mini chart + ongoing goals per value + one sentence of advice when extreme
- [x] 2. Wins: goals achieved and streaks since last report
- [x] 3. Accessible chart (figcaption + data table in details)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/report/FocusAndWins.js`, both in the report's second column under the value cards. Focus: open goals per importance 1–5 (CSS bar chart, `aria-hidden`, with a `<figcaption>` and the numbers as a table in `<details>`), ongoing (no deadline, not achieved) goals per value, and one advice sentence from the FOCUS insight's first reason (reuses `insight.*.title/body`; `too_many_ongoing_goals` → `insight.too_many_ongoing`). It is the only priority-distribution section on the page (the old three warnings live only in the unused `ReportDisplay`, deleted by I-02.25).
- Wins: the WINS insight's goals (30-day window, linked) and the current check-in streak (`streakDays` from TodayView over the 56 days of logs ReportPage already loads). "Since last report" is the engine's 30-day window for now.
- Tests in `__tests__/report/reportPage.test.js`. CSS 33.3 / 35 KB.

## Value

One clear focus message replaces three overlapping warnings, and a Wins section celebrates progress, which drives retention.

## Acceptance criteria

- [x] Only one priority-distribution section exists

