# BI-012 · Migration rehearsal on beta-sized data (local)

| Field | Value |
|-------|-------|
| **ID** | BI-012 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Ops · data |
| **Found in** | BR-03 |
| **Related tasks** | BR-03, BR-10, BR-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Owner: there is no production-like copy; the only test target is local Mongo in Docker. Unblocked and done on the E2E stack (`coresync-e2e`, Mongo 7) with 150 users seeded through the API (67,930 documents).
- Results (`docs/runbooks/deploy-rollback.md` "Migration rehearsal"): fresh install 60 migrations 17 s; last 10 revert+reapply 0.1 s; all 60 revert+reapply 4.7 s, counts and indexes identical, consistency 0 findings; backup 1 s (2.9 MB), restore 5 s, identical.
- Found and fixed B-105 (down() not idempotent at 0020; 0015 can't revert over a live inbox, now refuses clearly).

## Gap

Migrations are forward-only and idempotent (runner with lock, `migrations status`, readiness check), and the rollback runbook says to restore a backup when a release with migrations must be undone. None of this has been run on a copy of production-like data.

## Proposal

On staging (BR-10): restore a production-like backup, run `migrate`, time it, run the consistency check; then the BR-12 rollback drill (deploy N, migrate, roll back to N-1 via restore). Record timings in `docs/runbooks/deploy-rollback.md`. 0.25 d once staging exists.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Rehearsal timed on a beta-sized dataset (local Docker Mongo; no staging exists)
- [x] Rollback-after-migration drill done: revert/reapply and backup/restore (BR-12)
