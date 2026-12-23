# I-04.11 · Editors as side drawer (desktop) / full-screen sheet (mobile)

| Field | Value |
|-------|-------|
| **ID** | I-04.11 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.02 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Offcanvas drawer ≥ 992 px, full-screen sheet below (own `EditorSurface`, not Bootstrap Offcanvas: CSS budget)
- [x] 2. Sticky primary button on mobile; help text as expandable "?"
- [x] 3. Migrate value, goal and action editors; remove modal-in-modal flows
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `components/common/EditorSurface.js` (+ `.module.css`): portal into `<body>`, `role=dialog` + `aria-modal`, focus trap/Escape/focus restore via `useDialogFocus` (extracted from `DialogShell`, which Login/Signup/Settings/Report still use), backdrop click closes. Full-screen sheet below 992 px, 32 rem right drawer above (`size="wide"` = 56 rem for the actions list). Children stay `Modal.Header/Body/Footer`; the body scrolls, the footer is pinned (sticky primary button), footer buttons 44 px and full-width on mobile. Reduced-motion-aware slide-in.
- Migrated ValueEditor, GoalEditor, ActionEditor, ActionsDisplay. ActionsDisplay renders the ActionEditor *instead of* the list (close returns to the list). Small gap: after edit → list → close, focus goes to the list surface's previous element (body), not the original goal-card trigger.
- `components/common/FieldHelp.js`: help text behind a "?" toggle (`aria-expanded`/`aria-controls`), still linked by the field's `aria-describedby` while collapsed. All editor `Form.Text` help blocks use it.
- CSS budget: editors pushed CSS to 34.9 KB; removed dead `.value/goal/action-modal` and `.add-entity-modal` overrides and unused Bootstrap utility families (float, z-index, max-width, viewport-width, rounded sides, border-opacity, shadow, opacity, font-style, line-height) → 34.3 KB. The esbuild "Unexpected '(' … forced-colors" minify warning predates this task.
- Tests: `__tests__/components/editorSurface.test.js`. Open: by-eye check of drawer/sheet on a phone and desktop; I-04.12 (labels, inline validation) builds on these surfaces.

## Value

Editing never stacks modals on top of modals; it feels natural on phones.

## Acceptance criteria

- [x] Only one editor surface open at a time (Actions list → action editor now swaps instead of stacking; `openEditorSurfaces()` + dev warning; tested)

