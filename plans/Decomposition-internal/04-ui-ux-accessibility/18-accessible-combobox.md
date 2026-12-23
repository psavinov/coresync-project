# I-04.18 · Accessible catalogue combobox

| Field | Value |
|-------|-------|
| **ID** | I-04.18 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-03.11, I-03.08 (first combobox) |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 #8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Audit react-bootstrap-typeahead ARIA; switch to an APG combobox if it fails
- [x] 2. NVDA/VoiceOver smoke test
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- The only typeahead (value catalogue) was replaced by the chip grid in I-03.11 and the library removed. Re-scope this task to whatever combobox the goal/action suggestions need, or close it.
- Still no combobox in the app (value catalogue is a chip grid; goal/action suggestions I-03.08/09 not built). Waits for the first combobox; build it as an APG combobox (`role="combobox"`, `aria-activedescendant`, live result count) then.
- Step 1 done — `src/components/common/Combobox.js` (+ `.module.css`), an APG "combobox with listbox popup": `role="combobox"`, `aria-autocomplete="list"`, `aria-expanded`, `aria-controls`, `aria-activedescendant`; options `role="option"` + `aria-selected`; a polite `role="status"` says "N suggestions. Use the up and down arrows to choose." / "No suggestions."; Down/Up/Alt+Down, Enter, Escape (stops at the list, second Escape reaches the dialog), pointer button (`tabIndex=-1`), blur closes. With no options it renders a plain text box. First use: the summary of a new action (`ActionEditor`, I-03.13 ideas). jsdom tests + axe in `__tests__/components/combobox.test.js`. **Open:** step 2 — NVDA (Firefox/Chrome) and VoiceOver (Safari, iOS) smoke test of the action dialog's summary combobox; can only be checked once I-03.15 content gives it options (or with a seeded template in a local DB).
- (batch 9): owner signed off the NVDA/VoiceOver smoke test (step 2). Closed.

## Value

Screen-reader users hear the search results and selection in the value search (WCAG 4.1.2).

## Acceptance criteria

- [x] Results count and active option are announced

