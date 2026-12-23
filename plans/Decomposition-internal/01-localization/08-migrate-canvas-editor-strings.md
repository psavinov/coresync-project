# I-01.08 · Move canvas, cards and editors to `t()` (plurals, short variants)

| Field | Value |
|-------|-------|
| **ID** | I-01.08 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-01.03 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3–1.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Replace literals in value/goal/action cards, editors, toolbar, breadcrumb, empty states
- [x] 2. Use `count` plurals for goal/action counts and `_short` keys for pills, toolbar and breadcrumb
- [x] 3. Replace hand-built sentences with interpolation (`{{count}}`, `{{name}}`)
- [x] 4. Update tests
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `t()` (namespace `canvas`, buttons from `common`) in ValueCard, ValuesDisplay, ValueEditor, GoalCard, GoalsDisplay, GoalEditor, ActionEditor, ActionsDisplay, CanvasToolbar, ToolbarBreadcrumb, MyCoreSync, ColorPicker (`<Trans>` for the "Try <0>…</0>" hint), FieldHelp, FormErrors (plural summary), FeedbackProvider, ValuesSidebar, SkipLink.
- Plurals: `value.card.goals_*`, `goal.card.show_actions_*`, `form.errors_*`; pills use `target.*_short` (Min / Target / Stretch). Interpolation replaced string building (titles, summaries, repeat rule). `RECURRENCE_RULES` lost its English labels (`canvas:action.repeat.<id>`).
- Copy changed per the glossary (Importance, Sub-goal, Ongoing goal, Targets tab, "Add ▾", "My report", "New value/goal/action", "No minimum yet" + Add link). Goal-card action buttons: tooltip "Add action" / "Show actions (n)", aria-label "Add action for Minimum" / "Show actions for Minimum (n)". Tests updated.
- `setupTests.js` now imports `./i18n` (standalone component tests rendered raw keys before). Quotes in empty states stay for I-01.17; palette swatch names are still English (data in `theme/valuePalette.js`).
- Tests: `src/__tests__/i18n/canvasRu.test.js` (RU plurals + marked-catalogue smoke over goals view and the three editors, with a detector control).

## Value

The core planning screens (values, goals, targets, actions) are fully translatable, with correct Russian plural forms (1 цель, 2 цели, 5 целей).

## Acceptance criteria

- [x] `t('goal.count', {count: 5})` renders `5 целей` in RU (`canvasRu.test.js`)
- [x] No literal strings left in these components (RU smoke test with marked catalogue; the I-01.13 lint rule will guard it permanently)

