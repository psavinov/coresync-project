# B-003 · No space between buttons placed side by side

| Field | Value |
|-------|-------|
| **ID** | B-003 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · styles |
| **Found in** | Screens with two or more adjacent buttons (dialogs, toolbars, cards) |
| **Related tasks** | I-09.04, I-09.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Audit where buttons touch (grep containers without `gap`)
- [x] 2. Fix
- [x] 3. Regression test (CSS rule present; key screens checked)
- [x] 4. Verified by eye, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (56da405). `styles/utilities.css`: `:where(.btn) + :where(.btn) { margin-inline-start: var(--cs-space-2) }`, reset to 0 inside containers that space their children (`[class*="gap-"]`, `.btn-group`, `.btn-group-vertical`, `.input-group`, `.modal-footer`, `.cs-gap`). Module button rows that use `gap` (Today, report steps/toolbar, checklist, weekly review) carry `cs-gap` and use 8 px. Test: `cssArchitecture.test.js` [B-003].

## Description

When two buttons are in a row, they touch each other: there is no gap between them.

## Steps to reproduce

1. Open any dialog or card that has two buttons next to each other (e.g. Cancel / Save, Install / Not now, report toolbar).

## Expected

8 px between adjacent buttons (`--cs-space-2`).

## Actual

0 px in some places.

## Analysis

Spacing currently depends on each container having `gap` or Bootstrap `me-*` classes; containers without them render buttons flush. Fix once, globally: `.btn + .btn { margin-inline-start: var(--cs-space-2) }` in `styles/utilities.css` (skipped inside flex/grid containers that already set `gap`, e.g. via `:where()` so it's easy to override), plus `gap: var(--cs-space-2)` on the known button rows. Check `.btn-group` (joined buttons) stays joined.

## Acceptance criteria

- [x] Adjacent buttons are 8 px apart everywhere (horizontally; wrapped rows also 8 px vertically)
- [x] Button groups that are meant to be joined stay joined
