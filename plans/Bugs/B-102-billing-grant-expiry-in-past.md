# B-102 · Billing sync crashes when a subscription is paid only up to more than 3 days ago (renewal still pending)

| Field | Value |
|-------|-------|
| **ID** | B-102 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Backend · billing (`billing/service.py` apply_role → `rbac.assignments.grant`) |
| **Found in** | `service.sync_subscription` (webhook job, daily reconciliation) |
| **Related tasks** | E-10.10, E-10.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by `testplans/specs/tests/25-billing.spec.mjs` (BIL-063); the test was titled "fails until B-102".
- Fixed: `apply_role` grants only when period end + grace is in the future, else revokes the billing role ("renewal unpaid"); the paid invoice grants it again. `reconcile` logs, reports (`errors`) and skips a failing subscription. Unit tests `test_unpaid_renewal_past_the_grace_lapses_without_error`, `test_reconcile_continues_past_a_failing_subscription`; BIL-063 passes. Backend suite 2368 passed; spec 25 44/44.

## Description

For an `active` subscription whose renewal invoice is still unpaid (e.g. a SEPA debit that takes days to confirm),
the role is held only to the period start + 3 days. Once that is in the past, `apply_role` asks
`assignments.grant` for an `expires_at` before now, which `Assignment` refuses: `sync_subscription` raises.

## Steps to reproduce

1. `service.sync_subscription(db, sub)` with `status: active`, `current_period_start` 5 days ago and
   `latest_invoice: {status: open, amount_due: 299, billing_reason: subscription_cycle}`.

## Expected

No error; the billing role lapses (paid period + grace are over) or is left to expire.

## Actual

`pydantic ValidationError: expires_at must be after granted_at` from `rbac/assignments.py` `grant`.
Consequences: every webhook event for that subscription fails and is retried (8 job retries, then the sweep, up
to 10 attempts); the daily reconciliation (`service.reconcile`) aborts at that subscription, so the ones after it
are never synced and no drift is revoked.

## Analysis

`apply_role`: `expires = period_end + GRACE_DAYS` can be `<= now`. Fix: when `expires <= now`, don't grant; revoke
(or let lapse) the billing assignment instead. Also make `reconcile` log and continue on one subscription's error.

## Acceptance criteria

- [x] The case above syncs without error and the user's plan is Free.
- [x] `reconcile` continues past a failing subscription and reports it.
- [x] BIL-063 passes; a unit test in `backend/test/test_billing.py`.
