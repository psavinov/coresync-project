# BR-02 · Reliability and resilience

| Field | Value |
|-------|-------|
| **ID** | BR-02 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P1 · Code readiness |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Related tasks** | plan 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [ ] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Timeouts and shutdown done. Remaining: chaos-lite drill (stop Redis, Mongo, mail in turn on the E2E stack and record behaviour).

## Objective

A slow or failing dependency degrades one feature, not the whole app.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Explicit timeouts on every outbound call (AI, email, push, Stripe, Google, Nominatim, Redis, Mongo) — _all bounded (BI-013, commit fdaba62)_
- [ ] Retries with backoff + jitter only where idempotent; idempotency keys where not
- [ ] Graceful degradation: AI down → coach hidden/queued; email down → queued; Redis down → app still serves reads
- [x] Health/readiness checks reflect real dependencies without cascading failures — _`/health/live` (no dependencies) and `/health/ready` (Mongo, Redis, migrations)_
- [x] Graceful shutdown: in-flight requests and jobs finish; SSE clients reconnect cleanly — _stop grace periods 35 s API / 60 s worker (BI-013)_
- [x] Job failures: dead-letter/park, alert, safe rerun — _retries, `JobFailures`/`JobDeadLetters`/`JobOverdue` alerts, admin jobs API to inspect and requeue_
- [ ] Chaos-lite drill locally: stop each dependency container in turn and record behaviour

## Outputs

- Dependency failure matrix (dependency × observed behaviour × fix)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-013](Items/BI-013-outbound-timeouts.md) | Bounded waits on outbound calls and graceful stop | Must | ✅ Done |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
