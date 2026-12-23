# I-04.27 · Remove the legacy canvas code

| Field | Value |
|-------|-------|
| **ID** | I-04.27 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-04.07, I-04.08, I-04.09, I-04.11 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Delete `calculateNodeCoordinates`, old canvas components and their tests
- [x] 2. Remove unused CanvasContext state
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- (part 1): deleted the positioned value canvas — `ValuesDisplay`, `ValueCard`, `util/positionUtil.js` (`calculateNodeCoordinates`), their tests, the `/default_values` fetch in MyCoreSync (only the card tooltip used it), the `reservedWidth` plumbing, and their CSS rules. The long-string test now checks the values grid. CSS 34.8 → 34.7 KB.
- **Left:** the goal route still renders `GoalsDisplay` / `GoalCard` / `ActionsDisplay` (action editing, sub-goals) under GoalDetail, plus `CanvasToolbar` / `ToolbarBreadcrumb`. Port add/edit/delete of actions and sub-goals into GoalDetail, then delete those components, the accordion/breadcrumb Bootstrap partials if unused, and the remaining canvas CSS; then step 2 (CanvasContext state).
- (part 2, done): GoalDetail (`canvas/GoalDetail.js`) now has the goal's editing: back link to the value, Edit goal, Mark as achieved (asks whether to cascade to sub-goals), Delete goal (soft, Undo, goes back to the value), a Sub-goals list with "Add sub-goal", "Add action" per level and a per-action menu (Edit, Delete with Undo, and — for actions with `notify` — "Skip today's reminder" / "Stop reminders" via `setNotificationModeAPICall` modes 1 / 2, back from I-08.15). MyCoreSync opens the floating "+" editors and the report dialog itself. Deleted `GoalsDisplay`, `GoalCard`, `ActionsDisplay`, `CanvasToolbar`, `ToolbarBreadcrumb`, their tests, CSS and i18n keys (`toolbar.*`, `breadcrumb.*`, `action.list.*`, unused `goal.card.*`), and the Bootstrap partials accordion / breadcrumb / card / badge. Step 2: CanvasContext needed no change — every member is still used; the selection state lived in MyCoreSync and went with it. CSS 34.7 → 32.5 KB. Tests: `__tests__/canvas/goalDetail.test.js`.

## Value

Deletes absolute-positioned cards and nested modals, reducing bugs and bundle size.

## Acceptance criteria

- [x] No references remain; bundle shrinks

