# I-13.12 · Data retention jobs

| Field | Value |
|-------|-------|
| **ID** | I-13.12 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.08 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.2 Retention |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Warn inactive accounts at 18 months (email), delete at 24
- [x] 2. Logs/error events 30–90 days; other TTLs verified
- [x] 3. Dry-run mode + tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/retention.py`: `touch()` sets `users.last_active_at` (≤ daily, clears a warning) on session start and refresh; `run(db, now, dry_run)` warns at 18 months (email `account_inactive`, EN/RU/ES — native review needed) and deletes at 24 months once warned ≥ 30 days earlier (full erasure), and purges deliveries > 90 days and job_runs > 30 days. Migration `0023_users_last_active` (back-fill + index; next **0024**). Job `jobs/retention.apply_retention` daily 04:00.
- Schedule: `docs/privacy/retention.md` (TTLs verified there). Request-log rotation is host configuration.
- Tests: `backend/test/test_retention.py`.

## Value

Old data is removed on schedule, as the privacy policy promises.

## Acceptance criteria

- [x] Retention schedule documented and enforced

