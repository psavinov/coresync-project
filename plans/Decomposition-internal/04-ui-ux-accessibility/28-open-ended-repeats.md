# I-04.28 · Open-ended repeats and renewing ended actions

| Field | Value |
|-------|-------|
| **ID** | I-04.28 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.18 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Repeating actions have no end date by default (editor, suggestions, onboarding, quick add); an end date is an option
- [x] 2. `duration_minutes` on actions replaces the end time; catalogue durations are kept
- [x] 3. `POST /users/<id>/actions/<id>/renew`: no end date any more, the gap doesn't count as missed
- [x] 4. Goal page and Today name ended actions, with Renew
- [x] 5. Tests, test plans, docs
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. Backend: action_minutes (util/date_util), SCHEDULE_FIELDS + pauses (report/occurrences), POST .../renew. SPA: EndedActions.js, duration select in ActionEditor. Existing 12-week actions keep their end date and get Renew when it passes.

## Value

Repeating actions stop silently after 12 weeks. A habit shouldn't need an end date, and an ended one should say so.

## Acceptance criteria

- [x] A suggested habit still shows on Today after 12 weeks
- [x] Renewing after a gap leaves follow-through unchanged for the gap
