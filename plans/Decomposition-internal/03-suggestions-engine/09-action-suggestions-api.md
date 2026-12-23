# I-03.09 · Action suggestions API for a goal and target level

| Field | Value |
|-------|-------|
| **ID** | I-03.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-03.08 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/suggestions/actions?goal_id=&level=&lang=&limit=5`
- [x] 2. By `template_id`, else by the goal's value templates; prefer requested level
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `GET /users/{id}/suggestions/actions?goal_id=&level=&lang=&limit=5` (also `/api/v1`), `suggestions/personal.action_suggestions`. Source: the goal's `template_id`, else every goal template of the goal's value (its `template_key` or the I-03.08 keyword mapping). Order: requested level first → source-goal order → popularity → id. Leaves out actions under that goal with the same `template_id` or a near-identical summary. Items: `{id, goal_template_ids, summary, target_level, repeat_rule, duration_minutes, lang}`; `matched_by: template|value`. 400 for a bad `level`, 404 for a missing/archived/foreign goal. Tests: `test_suggestions_personal.py` (actions section).

## Value

Users get concrete actions for each target level of a goal in one request.

## Acceptance criteria

- [x] Returns level-matching actions first

