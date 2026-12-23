# I-04.06 · Delete with 10-second Undo

| Field | Value |
|-------|-------|
| **ID** | I-04.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-04.05, I-04.04 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Delete → archive + toast with Undo (10 s) → restore on click
- [x] 2. Applies to values, goals, actions
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `CanvasContext.deleteValue/deleteGoal/deleteAction` now call `POST …/archive` (new `archive*APICall`/`restore*APICall` in `util/api/*.api.js`), drop the item and its children (goals under a value/goal, their actions) from state, and pass `successCallback(response, undo)`. `undo(onDone, onError)` restores on the server and reloads values, goals and actions.
- `toast.undoable(message, undo)` (FeedbackProvider, `UNDO_DURATION` 10 s): Undo button → "Restored." or an error toast (e.g. 409 "restore the value first"). Value/goal/action deletes no longer ask "are you sure?" — Undo is the safety net. The child-goal cascade question still uses `useConfirm`.
- Backend: added `POST /users/<u>/actions/<id>/archive|restore` (restore 409 while its goal is archived). Hard `DELETE` endpoints stay for API clients; the web app no longer calls them.
- Tests: context cascade/undo (`CanvasScroll.test.js`), components, `integration.test.js` end-to-end, `feedback.test.js` duration, `backend/test/test_archive.py` actions.

## Value

A mistaken delete is one tap away from being undone.

## Acceptance criteria

- [x] Undo restores the item and its children (integration test: archive → Undo → value and goals back)

