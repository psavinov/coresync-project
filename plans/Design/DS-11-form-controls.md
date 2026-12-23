# DS-11 · Form controls

| Field | Value |
|-------|-------|
| **ID** | DS-11 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P2 · Components |
| **Estimate** | 1 d |
| **Depends on** | DS-08, DS-09 |
| **Related tasks** | I-04.12, I-04.18, I-04.19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit f73970e. Decisions: (1) controls keep the Border-strong outline in Night as well as the subtle fill (surface-2): the fill alone isn't 3:1 against the surface, so the outline carries WCAG 1.4.11 (new pair Border-strong on surface-2 passes); (2) switches → checkboxes wherever a Save button commits the form (goal deadline, action repeat / Google Calendar / reminder, sign-up news and terms, Settings news, cookie choices); instant settings keep switches (motion, notifications, privacy, AI, community, goal filter); (3) the date field is the native <input type=date>, so the browser draws its picker (N/A for popover styling); (4) autofill uses Core 100 / Core 900 with body text instead of the browser's yellow/blue.

## Objective

Inputs, textarea, select, combobox, date, colour, checkbox, radio, switch, help and error text in the new style, 40 px controls, filled-subtle in dark.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Fields, focus, error and autofill colours in both themes; native pickers get `color-scheme`.
- **Mobile + desktop:** Input font ≥ 16 px (no iOS zoom on focus); correct `type` / `inputmode` / `autocomplete` for mobile keyboards; date and colour pickers usable with touch; fields not hidden by the on-screen keyboard.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Label above, help below, error with icon (existing `FormErrors`, `FieldHelp` restyled) — _labels 600 weight above (as before); help below via FieldHelp (unchanged behaviour); FieldError now shows an alert icon + message (`invalid-feedback` as flex)_
- [x] Switch only for instant settings; audit Settings usages — _audit: 11 switches stay (instant), 9 converted to checkboxes (decision 2); guard test_
- [x] Combobox and date field popovers use elevation 2 + radius 10 — _Combobox listbox: radius md, shadow md, subtle border; date: N/A (native picker)_
- [x] Autofill colours in both themes — _-webkit-autofill → --cs-primary-subtle fill, --cs-text text and caret, focus ring kept_

## Outputs

- Form styles

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Form controls on the tokens: 40 px fields and selects (32 px sm), Border-strong outline (≥ 3:1 on surface and surface-2 in both themes, now in the contrast check), a subtle fill in Night, hover and focus borders, visible unchecked radios and checkboxes, error colour from --cs-danger with an icon on field errors, and token autofill. Switches now appear only where a change applies at once; forms with a Save button use checkboxes. The combobox popover gets elevation 2 and radius 10. axe (visual + a11y E2E) and keyboard E2E pass. Before/after: `audit/ds11/`.

## Acceptance criteria

- [x] axe and keyboard tests for forms green — _visual axe scan (48) + a11y / mfa-focus / signup E2E (26) pass_
- [x] Border-strong ≥ 3:1 on both surfaces — _surface, bg and surface-2, both themes, in `check:contrast`_
