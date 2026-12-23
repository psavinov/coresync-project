# B-006 · Value screen: goals blend in with the title and "Add a goal"

| Field | Value |
|-------|-------|
| **ID** | B-006 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · value page (goal tree) |
| **Found in** | `/app/values/:valueId` (`canvas/GoalTree.js`) |
| **Related tasks** | I-04.08, B-001 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce (light and dark theme, after B-001)
- [x] 2. Fix
- [x] 3. Regression test (structure: header region separate from the goals list)
- [x] 4. Verified by eye, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (94b8836). `GoalTree`: header block (title, goal count, Expand/Collapse/Add) with a bottom border, then a card (`--cs-surface`, border, radius, shadow) holding the "Hide achieved goals" filter and the goal rows, each ≥ 48 px with a separator; page max width 56rem. App pages now start at the top (`.canvas-container` `justify-content: flex-start`). Test: `goalTree.test.js` [B-006]. Checked by eye in light and dark.

## Description

On a value's page, the goals aren't clearly visible and aren't visually separated from the page title and the **Add a goal** button.

## Steps to reproduce

1. Open `/app/values/<id>` for a value with a few goals.

## Expected

A clear header (value title, actions) and, below it, a distinct list of goals: each goal as a row or card with enough contrast, spacing and a separator, so the goals read as the main content.

## Actual

Title, toolbar buttons, the "Hide achieved goals" switch and the goal rows run together.

## Analysis

`GoalTree` renders everything in one `section` with small gaps (`GoalTree.module.css`): plain text rows with no surface or borders, directly on the canvas — made worse by the dark scrim of B-001. Fix: header block (title + buttons) with a bottom border/margin, goals in a card surface (`--cs-surface`, border, `--cs-radius-lg`), rows separated (border or 8 px gap) and ≥ 44 px tall, goal count in the header, empty state inside the card.

## Acceptance criteria

- [x] Goals list is visually separate from the header and the controls
- [x] Each goal row is clearly delimited and readable in both themes (contrast ≥ 4.5:1)
- [x] Works at 320 px
