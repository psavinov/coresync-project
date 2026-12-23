# I-04.15 · Today view (default screen after login)

| Field | Value |
|-------|-------|
| **ID** | I-04.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-04.02, I-02.02 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/app`: due actions grouped by value colour with Done/Skip (swipe on mobile)
- [x] 2. Due-soon goals (14 days), streak counter, one top report insight
- [x] 3. Empty state suggesting an action for the most important value
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `canvas/TodayView.js` + CSS on `/app` (`today` prop): due actions (`/actions/due-today`) grouped by value with a colour stripe, goal name, Done / Skip buttons (optimistic, Undo toast, rollback on error) and swipe right = Done / left = Skip on touch; "N of M done today" and the streak (`streakDays`, last 60 days of `action-logs`) update without a reload; goals due within 14 days (`dueSoonGoals`); the report's top insight (`getReportV2APICall`, EN line per code under `report:code.<code_lowercase>`; I-02.14 adds params + RU/ES). Empty states: plan an action for the most important value, or add a first value.
- The positioned canvas (ValuesDisplay / ValueCard) is no longer routed anywhere; delete it with I-04.27. Integration tests now go Today → Values tab → grid.
- **CSS 34.8 / 35 KB**: the next UI task must free CSS first (drop the canvas CSS with I-04.27, or unused Bootstrap partials).
- Tests: `__tests__/canvas/todayView.test.js`, integration "Today: Done checks an action in…".

## Value

The heart of the app: what to do today, checked off in one tap, with streaks and the top insight to keep momentum.

## Acceptance criteria

- [x] Checking in updates counts without reload
- [x] Usable one-handed on a phone (44 px Done/Skip buttons, swipe; by-eye phone check still open)

