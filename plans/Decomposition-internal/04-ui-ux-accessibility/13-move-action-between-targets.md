# I-04.13 · Move an action between target levels

| Field | Value |
|-------|-------|
| **ID** | I-04.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-04.09 |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §3 gap 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Backend: allow changing `target_level` on action update (validated)
- [x] 2. UI: "Move to…" menu on actions
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. BE: `ActionUpdate` accepts `type` (min | mid | max, not nullable; the field the plan calls "target_level"); the change log records it; check-ins are keyed by action id, so history stays (`test_moving_an_action_to_another_target_level_keeps_its_check_ins`). FE: each action's menu on the goal page has "Move to <other level>" items (`moveAction` → `updateAction`, success / error toasts); its 4-week check-in strip moves with it.

## Value

Users can promote an action from Minimum to Target (or back) without deleting and recreating it.

## Acceptance criteria

- [x] Check-in history is preserved after a move

