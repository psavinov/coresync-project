# BR-03 · Data integrity, time handling and migrations

| Field | Value |
|-------|-------|
| **ID** | BR-03 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P1 · Code readiness |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Related tasks** | B-013, plan 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [x] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, BI-012 included: rehearsed on the local Docker Mongo with 150 users (no staging exists); repeat on the beta server after the first deploy.

## Objective

Data stays consistent across collections, timestamps are right in every timezone, and schema changes during the beta are safe.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Cross-collection consistency without transactions: orphans (goals without values, actions without goals, notifications for deleted users) — _BI-011: checks for every user-owned collection plus value/goal/action/check-in references_
- [x] Write a consistency-check script; run it on the seeded dataset and later nightly in beta — _BI-011: `python -m scripts.consistency_check`; nightly job `check_consistency`. Local dev data: one account removed outside the app left rows (not in the deletion ledger, so not an app bug); 41 accounts without a profile are fine (created on first read)_
- [x] Mongo JSON-schema validators (or app-level) on core collections — _N/A for the beta: every write is validated by pydantic models (`db/model/*`) and fields are whitelisted per endpoint; DB validators would duplicate them and complicate migrations. Revisit after the beta_
- [x] Time: all storage in UTC, rendering in the user's timezone; DST transitions; day boundaries for streaks/reports; tests around midnight and DST — _in place: UTC in Mongo, `X-Timezone` per request, DST and midnight tests for schedules, reminders, weekly reports, calendar feed, streaks (`test_schedules.py`, `test_reminder_worker.py`, `test_weekly_reports.py`, `test_calendar_feed.py`, `test_derived_signals.py`)_
- [x] Migrations: forward-only but rehearsed on a copy of production-like data; documented rollback (restore) path — _runner with lock, `migrations status`, readiness fails while pending, rollback = restore (`docs/runbooks/deploy-rollback.md`). Rehearsal on production-like data: BI-012, blocked on BR-10_
- [x] Uniqueness constraints (emails case-insensitive, one profile per user) enforced by indexes, not only code — _unique `users.email` with emails normalised (lower-case, trimmed) on every write; unique `profiles.handle_lc`; one weekly report per week, one check-in per occurrence; the consistency check flags any legacy mixed-case or duplicate email_

## Outputs

- Consistency-check script
- Timezone/DST test list

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-011](Items/BI-011-consistency-check.md) | No check for broken references between collections | Should | ✅ Done |
| [BI-012](Items/BI-012-migration-rehearsal.md) | Migration rehearsal on beta-sized data (local) | Must | ✅ Done |

## Summary

Data integrity is sound in code (unique indexes, normalised emails, UTC with DST tests). Added a consistency check with a nightly job (BI-011). The migration rehearsal on production-like data waits for staging (BI-012, BR-10/BR-12).

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
