# CS-09 · Jobs, workers and delivery pipelines

| Field | Value |
|-------|-------|
| **ID** | CS-09 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P2 · Backend |
| **Estimate** | 0.5 d |
| **Depends on** | CS-06 |
| **Related tasks** | plans 08, 11, 12, 13 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; nothing pending.

## Objective

Background work (retention, digests, email/push, SSE fan-out, reports, AI) follows one scheduling/retry/idempotency pattern.

## Scope

**In:**

- Job definitions, schedulers, queues, retries, locks, email/push senders, SSE publishers

**Out:** Changing schedules or retry semantics

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Inventory jobs: 37 actors, all `@job(queue, max_retries, time_limit_seconds)`, periodic ones in `PERIODIC_JOBS` with a Redis tick lock, per-user ones via `schedules.dispatch_due`; idempotency keys at enqueue. One pattern, no variants
- [x] Unify job boilerplate: already one decorator (`jobs.job`); N/A
- [x] Unify email/push send path: all mail goes through `email_delivery.outbox` → `sender`; N/A
- [x] Duplicated scheduling definitions: schedules exist only in `PERIODIC_JOBS` (no compose/docs copies); N/A

## Method & tools

manual review, job snapshot tests from CS-02

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-016 | Share retry/discard of the stub and Redis queue inspectors | P1 | Low | ✅ Done |
| SI-018 | Use getLogger(__name__) where the explicit job logger name equals the module name | P2 | Low | ✅ Done |

## Summary

Jobs already follow one pattern (CONVENTIONS row "uniform"). Done: duplicate retry/discard of the two queue inspectors merged (SI-016) and 9 job loggers switched to `__name__` (SI-018; `jobs.runtime` and the `__main__` scheduler kept). Schedules, retries, queues, actor names and side-effect order untouched; job characterization tests green.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
