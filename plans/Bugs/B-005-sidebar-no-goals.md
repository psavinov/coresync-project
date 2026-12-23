# B-005 · Values sidebar doesn't show goals (count, names, navigation)

| Field | Value |
|-------|-------|
| **ID** | B-005 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · app shell / values sidebar |
| **Found in** | Desktop app shell (`components/shell/ValuesSidebar.js`), all `/app` pages |
| **Related tasks** | I-04.02, I-04.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Agree the behaviour (count badge + expandable goal list per value)
- [x] 2. Fix
- [x] 3. Regression test (counts, links, keyboard expand/collapse, collapsed sidebar)
- [x] 4. Verified by eye, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (2caa217). `ValuesSidebar` gets `goals` and `activeGoalId`: each value shows a goal count next to its link and a disclosure button (`aria-expanded`) that lists its goals as links (`goalOutline`: roots, sub-goals indented under the parent, ✓ for achieved). The value you're on starts expanded; on a goal page the value link is `aria-current="true"` and the goal link `page`. Collapsed rail: count in the tooltip. Tests: `appShell.test.js` [B-005] and updated sidebar tests. Checked by eye.

## Description

The values sidebar on the left (desktop) lists only the values. There is no indication how many goals each value has, which goals they are, and no way to jump to a particular goal.

## Steps to reproduce

1. On desktop (≥ 992 px), open any app page with values that have goals.
2. Look at the values sidebar on the left.

## Expected

Each value shows its goal count; it can be expanded to list its goals (sub-goals indented or reachable from the goal), each a link to `/app/goals/:id`; the current goal is highlighted.

## Actual

Only value names (colour dot + title) with links to the value page.

## Analysis

`ValuesSidebar` receives only `values` from `CanvasRoute` and renders one link per value. It needs `goals` too (already in `CanvasContext`), a disclosure button per value (`aria-expanded`, like `GoalTree`'s), a count, and goal links with `aria-current` for the active goal. Collapsed sidebar: keep dots only, count in the tooltip.

## Acceptance criteria

- [x] Goal count visible per value (text, not colour only)
- [x] Goals listed under an expanded value, each linking to its page; active goal marked
- [x] Works with the keyboard; collapsed sidebar still usable
