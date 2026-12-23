# I-03.12 · Goal editor: "Need inspiration?" panel

| Field | Value |
|-------|-------|
| **ID** | I-03.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-03.08 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Panel with 10 suggestions; click prefills title, min/target/stretch, importance, deadline toggle from `horizon`
- [x] 2. Show more / Not relevant (dismiss → event)
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- ✅: `src/canvas/GoalInspiration.js` (panel, `useGoalSuggestions`, `goalDraftFrom`, `deadlineForHorizon`) shown in the new-goal editor (`GoalEditor`, details tab, not when editing). Loads up to 30 ideas once per value, shows 10, "Show more" +10; `shown` events when the panel is open and an idea is on screen, `dismissed` on "Not relevant", `accepted` after the goal is created. Click fills title, min/mid/max, importance (`default_weight`) and the deadline (`3m` → +3 months, `1y` → +1 year, `ongoing` → off); `template_id` is sent even if the user rewords the title. API client `src/util/api/suggestions.api.js`. Panel is hidden when there are no ideas — i.e. everywhere until I-03.15 content exists. RU/ES strings are drafts (`canvas:suggest.*`). Tests: `__tests__/canvas/goalInspiration.test.js`.

## Value

One click prefills a well-formed goal with minimum/target/stretch levels, importance and deadline toggle.

## Acceptance criteria

- [x] User can edit before saving; created goal stores `template_id`

