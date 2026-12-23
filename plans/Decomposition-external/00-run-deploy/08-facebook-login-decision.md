# E-00.08 · Facebook login: add the button or remove the backend

| Field | Value |
|-------|-------|
| **ID** | E-00.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §3 gap 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Decide (author)
- [x] 2. (not needed) If kept: Facebook app setup + FE button + test on staging
- [x] 3. If dropped: remove backend route and tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Dropped: the endpoint, its config keys and tests were removed with SF-004, and a test checks that the route is gone. Step 2 doesn't apply.

## Value

Either users can log in with Facebook, or dead backend code is removed.

## Acceptance criteria

- [x] No half-implemented login path remains

