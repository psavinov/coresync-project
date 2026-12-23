# I-02.20 · Snapshot retention by role

| Field | Value |
|-------|-------|
| **ID** | I-02.20 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.17, I-07.05, I-12.08 |
| **Source** | [`02-report.md`](../../02-report.md) §2.7, 07 §7.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Prune job reads `reports.history.max_snapshots` / `max_age_days`
- [x] 2. Hide over-limit snapshots for 30 days before deletion (re-upgrade safety)
- [x] 3. Tests per role
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/report/retention.py`: `apply_user` ranks a user's snapshots newest first; outside `reports.history.max_snapshots` or `max_age_days` (from `rbac.service.compute`, uncached) → `hidden_at` set; back within limits → un-hidden; hidden ≥ 30 days → deleted. Runs at the end of `store.create_snapshot` and daily (`jobs/report_retention.py` `apply_report_retention`, 04:20 UTC, registered + scheduled). Every user-facing query uses `VISIBLE` (`hidden_at: None`): list, detail, compare, why. Tests `backend/test/test_report_retention.py` (free 4/30 d, advanced 52, premium unlimited, downgrade → nothing deleted, re-upgrade within 30 d restores, deletion after grace, API invisibility, job); `test_report_snapshots` API test now runs as advanced. Docs: `docs/privacy/retention.md`, `docs/security/rbac.md`. Data export still includes hidden snapshots (they're the user's data until deleted). No UI hint yet about hidden history: belongs with I-07.13 upgrade prompts.

## Value

Free users keep 4 snapshots, paid tiers keep more, without deleting anything abruptly on downgrade.

## Acceptance criteria

- [x] Downgrade never deletes immediately

