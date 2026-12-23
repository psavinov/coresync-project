# I-02.22 · Guided weekly review (5 minutes)

| Field | Value |
|-------|-------|
| **ID** | I-02.22 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-02.17, I-02.02 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Actionability |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Route `/app/review` with steps: overdue goals → missed actions (bulk check-in/skip) → pick next week's top 3
- [x] 2. Finishing creates a `review` snapshot
- [x] 3. Skippable, resumable; localized; accessible stepper
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `/app/review` (App route, `review` flag via CanvasRoute → MyCoreSync, page title "Weekly review") renders `src/report/ReviewPage.js`: stepper (`<nav>` + `<ol>`, `aria-current="step"`, focus moves to each step's h2) with (1) overdue goals — Mark achieved / Update deadline (`?edit=deadline`) / Keep for now, (2) missed actions of the last 7 days — Done / Skip each or "Skip all" (`checkInAPICall`), (3) up to 3 focus goals (checkboxes, the rest disabled at 3). Next moves on whether or not anything was done (every step skippable). Progress (step, kept, focus, finished) lives in localStorage per user per ISO week (`reviewKey`), so it resumes. Finish → `POST /reports {trigger: "review", focus_goal_ids}`; done screen links the focus goals and the report. Entry: "Weekly review" in the report toolbar.
- BE: `GET /users/<id>/missed-occurrences?days=1–14` (due days before today without a log, archived actions excluded) in `action_log_controller`; `POST /users/<id>/reports` accepts `trigger: manual|review` and, for review, `focus_goal_ids` (≤ 3, own active goals, else 400/404) stored as `review.focus_goal_ids`; tracked as `report_generated {trigger: review}`. Only `weekly` snapshots send the "report ready" notification now (review is user-initiated). Tests `backend/test/test_weekly_review.py`, FE `__tests__/report/reviewPage.test.js`.
- Sunday entry point: Today shows a "Weekly review" aside (`canvas:today.review_*`, en + RU/ES drafts) linking to `/app/review` on Sundays until this week's review is finished. Week/progress helpers moved to `src/report/reviewState.js` (`reviewKey`, `loadReview`, `shouldPromptReview`) so Today doesn't pull in the lazy review page; `ReviewPage` re-exports `reviewKey`. Tests `__tests__/report/reviewState.test.js`. The `report:review.*` RU/ES drafts were already in (I-01.15/16).
- **Left:** native review of the RU/ES `report:review.*` + `canvas:today.review_*` drafts (then tick step 3 and ✅); not checked by eye.
- _Earlier:_ "localized" in step 3 needs RU/ES strings (`report:review.*`, with I-01.15/16); a Sunday entry point (e.g. the weekly-report notification or Today linking to `/app/review`) would help; not checked by eye.
- RU/ES `report:review.*` and `canvas:today.review_*` approved by the owner; review page covered by the 375 px layout walk (I-01.19).

## Value

A short Sunday ritual walks users through overdue goals, missed actions and next week's top 3, turning tracking into reflection.

## Acceptance criteria

- [x] Completing the flow creates a snapshot with trigger `review`

