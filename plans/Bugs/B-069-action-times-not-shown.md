# B-069 · Action start/end times are saved but not shown on the goal page or Today

| Field | Value |
|-------|-------|
| **ID** | B-069 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · goal page ladder (`canvas/GoalDetail.js`), Today (`canvas/TodayView.js`) |
| **Found in** | /app/goals/:id (ACT-006) |
| **Related tasks** | I-04.x |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. New `actionTimes(action)` in util/dates.js: 'HH:mm–HH:mm' for repeating actions (start/end time), 'HH:mm' for one-offs (end is just start+1 h) or equal times. Ladder: repeat label · times (one-offs already showed date + time). Today: times · goal under the summary. 24-hour HH:mm in all languages, as elsewhere in the app. Tests: dates.test.js, goalDetail/todayView updated; testplan ACT-006 asserts '07:00–07:30' and passes.


## Description

An action with Start time 07:00 and End time 07:30 is listed only as "Morning stretch · Daily"; the times appear nowhere.

## Steps to reproduce

1. Goal page › Add action › Summary "Morning stretch", Start time 07:00, Repeat daily, End date in 10 days, End time 07:30 › Save.

## Expected

Times are saved and shown (ACT-006).

## Actual

Ladder item text: "Morning stretch Daily 0 0 0 0"; Today item: summary + goal only.

## Analysis

Show "07:00–07:30" next to the repeat label (ladder) and the summary (Today), formatted per language.

## Acceptance criteria

- [x] Ladder and Today show the time range when set
- [x] Untimed actions unchanged
