# DS-23 · Progressive disclosure and smart defaults

| Field | Value |
|-------|-------|
| **ID** | DS-23 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P4 · UX and hints |
| **Estimate** | 0.75 d |
| **Depends on** | DS-11, DS-19 |
| **Related tasks** | I-04.11, I-04.17 |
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

- Done in the [DS-23] commit after 9973d4f.

## Objective

Editors show only what's needed now; advanced options (repeat rules, reminders, sharing, colour) behind "More options"; sensible defaults so the first save works with one field.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** N/A: behaviour; collapsed sections styled through existing components.
- **Mobile + desktop:** Required fields fit on one 375 × 667 screen above the keyboard; "More options" is a full-width, touch-sized control.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Value, goal and action editors: required fields first, rest collapsed (state remembered per user locally) — _`components/common/MoreOptions.js` (remembered per user in localStorage `coresync.moreOptions`, summary of hidden values, forceOpen on errors). Value: colour + importance hidden. Goal: tabs removed; title, then Targets (Minimum shown; Target/Stretch on "Add Target and Stretch" or when filled), importance + deadline hidden. Action: "What will you do?" first, then date/time/repeat; reminder + Google Calendar hidden_
- [x] Defaults: weight 3, reminders off, today as start date, colour auto-assigned from the palette — _weight 3 (unchanged), reminders off (unchanged), new action at the next full hour (F12), end time follows start, value colour = first unused palette colour_
- [x] Measure clicks/fields to create the first value, goal and action before and after — _Typed fields to create: 1 each (unchanged). Fields on first view: value 4→2, goal 3 + hidden tab with 3 → title + Minimum (+2 on request), action 6→4. The goal's targets are no longer missed behind a tab (F11)_

## Outputs

- Simplified editors

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Progressive disclosure across the editors via a shared `MoreOptions` toggle: full width, 44 px tall, remembered per user, summarising what's hidden. The goal editor lost its tabs: targets sit on the form, with Minimum open (F11). A new action starts at the next full hour (F12). A new value takes the first unused palette colour. On the goal page an empty level is only its name plus "Add a target" (F10). Today shows no insight before the first check-in or within 7 days of onboarding (F9). Verified: vitest 1481, lint, build (CSS headroom 1.4 KB), E2E 30, visual 48 (goal editor rebaselined), layout 6. Sheet: audit/ds23/_sheet.jpg.

## Acceptance criteria

- [x] First value, goal and action each creatable with one typed field
- [x] Unit/E2E tests updated, a11y green
