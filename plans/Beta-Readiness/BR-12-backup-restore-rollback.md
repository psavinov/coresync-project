# BR-12 · Backup, restore and rollback drills

| Field | Value |
|-------|-------|
| **ID** | BR-12 |
| **Type** | Readiness |
| **Status** | ⬜ Not started |
| **Phase** | P2 · Environment & operations |
| **Estimate** | 0.5 d |
| **Depends on** | BR-10 |
| **Related tasks** | plan 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [ ] 1. Scope confirmed (what exists today, what's missing)
- [ ] 2. Checklist walked (every item ticked or N/A with a reason)
- [ ] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [ ] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Objective

We've actually restored from backup and rolled back a release, on the clock.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Automated backups on the production setup, encrypted, off-host — _freshness is now measured and alerted: `BackupStale`, `RestoreDrillOverdue` (OB-09, OB-14); the production schedule itself is still open_
- [ ] Timed restore drill to a fresh environment; record RTO/RPO achieved
- [ ] Rollback drill: deploy N, roll back to N-1 (including after a migration)
- [ ] Runbook updated with real timings

## Outputs

- Drill log with timings

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
