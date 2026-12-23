# I-03.13 · Suggested actions on target rows + bulk add

| Field | Value |
|-------|-------|
| **ID** | I-03.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-03.09 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. "Suggested actions (5)" on each target row and in the actions dialog with one-click Add (summary + repeat rule)
- [x] 2. Bulk "Add all 3 minimum actions"
- [x] 3. Events sent for shown/accepted/dismissed
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- ✅: ladder: `src/canvas/ActionSuggestions.js` (`LevelSuggestions`, `useActionSuggestions`, `actionFromSuggestion`, `groupByLevel`) under each rung of `GoalDetail` — "Suggested actions (n)" disclosure, ≤ 5 per level from one `GET …/suggestions/actions?limit=15`, one-click Add (summary, level, repeat rule; starts at the next full hour, repeating ones run 12 weeks, no reminder/calendar), "Not relevant" (dismissed), and on Minimum "Add all 3 minimum actions". Every add goes through the new `POST /users/{id}/actions/batch` (≤ 10, all validated before any insert; `action_controller.create_actions`) and `CanvasContext.addActions`, whose single Undo deletes the new actions (`toast.undoable(msg, undo, doneMessage)` now takes the after-undo text). Actions dialog: the summary field is the I-04.18 combobox listing this level's ideas; picking one fills summary + repeat rule (+ a 12-week end date) and sends `template_id`. Events: shown (list opened), accepted (created), dismissed. Tests: `__tests__/canvas/actionSuggestions.test.js`, `__tests__/components/combobox.test.js`, backend `test_actions_notifications.py` (batch). Nothing shows until I-03.15 content exists.

## Value

Users go from goal to concrete, scheduled actions in seconds.

## Acceptance criteria

- [x] Bulk add creates actions in one request or a batched sequence with a single undo

