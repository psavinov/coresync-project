# I-04.16 · Optimistic updates and skeleton loaders

| Field | Value |
|-------|-------|
| **ID** | I-04.16 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.07 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Optimistic create/update/delete with rollback + error toast
- [x] 2. Skeleton components for grid, tree, goal detail, Today
- [x] 3. Remove full-screen spinners
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `CanvasContext`: `optimisticUpdate` / `optimisticCreate` (temporary `pending-…` id with `pending: true`, replaced by the server item) / `optimisticRemove` for values, goals and actions; a failure rolls back only what that call changed and the caller's error toast shows (existing `toast.error` paths). Goal deletes remove the sub-tree and its actions at once; `updateGoal` keeps `update_children` out of local state (the server cascades; callers reload). `loaded` flags per list.
- `components/common/Skeleton.js` (grid / list / detail shapes, one `role="status"` + `aria-busy` with a hidden label; pulse only without reduced motion) shown by MyCoreSync during the first load of the values grid, Today, a value's goal tree and a goal page — no false "no values yet" flash. The full-screen spinners (session restore in `RequireAuth`, translations in `App`) are skeletons now; editor save overlays stay (they block a dialog, not the screen).
- Tests: `__tests__/context/canvasOptimistic.test.js` (network-failure rollback for update / create / goal delete / value delete), `__tests__/components/skeleton.test.js`.

## Value

The app feels instant: changes show immediately and loading states look like the content they replace.

## Acceptance criteria

- [x] Rollback tested for network failures

