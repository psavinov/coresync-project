# I-04.12 · Inline validation with accessible errors

| Field | Value |
|-------|-------|
| **ID** | I-04.12 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-04.11 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 #5–6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Visible `<label>` for every field; `aria-describedby` for help and error text
- [x] 2. Field-level errors with `aria-invalid`, live region summary on submit
- [x] 3. Replace placeholder-as-label inputs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `components/common/FormErrors.js`: `useFieldErrors(problems)` (`fieldProps(id, helpId)` → `aria-invalid` + `aria-describedby` help + error + onBlur touch; `validate()` on Save reveals all, focuses the first invalid field via an effect), `<FieldError>`, `<ErrorSummary>` (role=alert, links to fields). Problems show after leaving the field or on Save; duplicates (`immediate`) while typing.
- Value, goal (switches to the Details tab on error) and action editors use it; Save is no longer silently disabled (only while saving). Visible labels added: login email/password, action "Repeat" and "Google Calendar" selects (earlier I-04.21: editor titles, weights, targets, deadline, radios). Icon buttons in the actions list got names.
- Time inputs keep `aria-label` (they sit next to the labelled date). Typeahead's open combobox lacks `aria-controls` → I-04.18.
- Tests: editor tests in `values/goals/actions.test.js`, axe in `__tests__/routes/axeFull.test.js`.

## Value

Users see what's wrong while typing, and screen readers announce it (WCAG 1.3.1, 3.3.2, 4.1.3).

## Acceptance criteria

- [x] axe clean on all editors (value, goal, action, actions list; value editor also in its error state — typeahead `aria-required-attr` excepted until I-04.18)

