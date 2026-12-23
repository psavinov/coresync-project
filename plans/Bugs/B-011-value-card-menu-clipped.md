# B-011 · Values page: the value card's "…" menu is cut off inside the card

| Field | Value |
|-------|-------|
| **ID** | B-011 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · values grid |
| **Found in** | `/app/values` (header → Values), value card "…" menu (`canvas/ValuesGrid.js`) |
| **Related tasks** | I-04.08, I-04.10 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (00f6dfb). `ValuesGrid.module.css`: removed `overflow: hidden` from `.card`; `.card::before` (the stripe) now covers the border edge and rounds its own left corners. `ValuesGrid.js`: the card's `Dropdown` tracks `onToggle` and adds `.menuOpen` (`z-index: 10`, vs `1` for every closed menu) so the open menu covers the next cards' "…" buttons. Measured in Chrome with `elementFromPoint` on every menu item, for all three seeded cards at 1280 and 390 px: before, "Delete value" (and "Move down") hidden on every card; after, all items visible and on top. Tests: `cssArchitecture.test.js` [B-011], `valuesGrid.test.js` [B-011].

## Description

On the Values page (header → Values), each value card has a "…" menu button. Clicking it opens the menu (Open, Edit, Move up/down, Delete) inside the card: the menu is cut off at the card's bottom edge, so the lower items (often Delete) are hidden or half visible.

## Steps to reproduce

1. Click **Values** in the header.
2. Click "…" on a value card.

## Expected

The menu floats over the page, fully visible, above neighbouring cards.

## Actual

The menu is clipped by the card; items below the card's bottom edge can't be seen or clicked.

## Analysis

`.card` in `ValuesGrid.module.css` has `overflow: hidden` (it keeps the 6 px value-colour stripe, `.card::before`, inside the rounded corners). The dropdown menu is a descendant of the card, so it is clipped. Separately, `.menu` has `z-index: 1` (to sit above the card-wide stretched title link); every card's menu has the same z-index, so an open menu reaching into the next row would be painted under the next card's "…" button.

## Acceptance criteria

- [x] The card no longer clips its content; the stripe keeps its rounded corners
- [x] The open menu is fully visible and above the neighbouring cards (incl. the next row's "…" buttons)
- [x] Every item is clickable, for the first and the last card, at desktop and mobile widths
