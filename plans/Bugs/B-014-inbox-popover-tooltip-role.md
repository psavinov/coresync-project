# B-014 · Bell inbox is exposed as a tooltip; its heading contains the "Mark all read" button

| Field | Value |
|-------|-------|
| **ID** | B-014 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / bell inbox (a11y) |
| **Found in** | `components/InboxPopover.js` (react-bootstrap `Popover`) |
| **Related tasks** | I-08.15, I-04.21 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found while writing the I-12.15 notifications flow (it selects the inbox with `getByRole('tooltip')`; change that line when this is fixed).
- Fixed in the working tree, committed: `InboxPopover` passes `role="dialog"` + `aria-labelledby="inbox-title"`; the header is a `div` with `<h2 id="inbox-title">` and the "Mark all read" button beside it; the bell has `aria-haspopup="dialog"`. Test: `layout.test.js` "the inbox is a dialog named Notifications, not a tooltip (B-014)" incl. axe; layout tests 35 passed. E2E selector switched to `getByRole('dialog', { name: 'Notifications' })`. Committed 61bc4fa. Verified: frontend 889 tests (lines 98.0 %, branches 90.5 %), lint, build budgets; backend 997 passed; E2E 5/5 on a rebuilt stack (21 s). Inbox header checked in a screenshot (title left, Mark all read right; fresh alert reads "now").

## Description

Screen readers announce the open inbox as a tooltip, which is meant for non-interactive hints; the inbox holds links and a button.

## Steps to reproduce

1. Log in, click the bell. Inspect the accessibility tree.

## Expected

A dialog (or a labelled region/menu) named "Notifications"; the heading is just "Notifications".

## Actual

`tooltip` > `heading "Notifications Mark all read"` (the button is inside the `<h2>`).

## Analysis

react-bootstrap `Popover` renders `role="tooltip"`. Pass `role="dialog"` + `aria-labelledby` to the heading id, move "Mark all read" out of the `<h2>`, keep focus handling (Escape returns focus to the bell). Add an axe/role unit test.

## Acceptance criteria

- [x] Inbox exposed as `dialog "Notifications"`; heading name is "Notifications"
