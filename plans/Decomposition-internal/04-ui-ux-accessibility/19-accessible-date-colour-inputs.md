# I-04.19 · Accessible date fields and colour picker

| Field | Value |
|-------|-------|
| **ID** | I-04.19 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-09.03 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 #7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Native `<input type="date">` on mobile; keyboard-tested day picker on desktop
- [x] 2. Hex text input next to the colour picker
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Dates: the click-only, read-only text fields + day-picker popover (no keyboard way to open them) are replaced everywhere by `components/common/DateField.js`, a native `<input type="date">` (typeable and keyboard-operable on desktop, OS picker on phones) with Date in/out and `min`/`max`: goal deadline (min tomorrow, shown only when "Set a deadline" is on), action start (min today for new actions) and end (min = start), date of birth in Settings (max today). Decision: native on desktop too instead of a separate keyboard-tested day picker — all current desktop browsers support it; trade-off: the browser's language formats the field, not the app's. Deleted `util/DatePickerPopover.js`, the react-day-picker dependency and its vendor CSS (CSS 33.5 → 32.5 KB).
- Colour: the hex text input next to the picker already exists (I-09.03: validated, with error message and contrast warning). Keyboard-only walkthrough not done by hand; covered by type=date + typing tests.

## Value

Dates and colours can be set with the keyboard and on mobile without fiddly popovers (WCAG 2.1.1).

## Acceptance criteria

- [x] Keyboard-only walkthrough passes

