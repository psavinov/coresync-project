# B-101 · A plan change made by billing doesn't tell the user (no "Your plan changed" inbox notice)

| Field | Value |
|-------|-------|
| **ID** | B-101 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · billing (`billing/service.py` apply_role), notifications |
| **Found in** | webhook processing / `sync_subscription` |
| **Related tasks** | E-10.13, I-08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by `testplans/specs/tests/25-billing.spec.mjs` (BIL-042); the test was titled "fails until B-101".
- Fixed: `sync_subscription` compares the effective plan before/after `apply_role` and calls `producers.role_changed` when it differs (not for renewals). Unit test `test_billing_plan_changes_notify_the_user_but_renewals_dont`; BIL-042 passes. Backend suite 2368 passed; spec 25 44/44.

## Description

When an admin changes a plan the user gets "Your plan changed to <plan>" in the inbox (PLN-016). When billing
changes it (bought, upgraded, downgraded, ended), nothing is sent.

## Steps to reproduce

1. Give an account Advanced through a subscription (webhook, or `service.sync_subscription`).
2. End the subscription (`status: canceled`).
3. Open the bell inbox.

## Expected

"Your plan changed to Free" (and "… to Advanced" when it started), as for an admin change.

## Actual

Inbox empty (`GET /users/<id>/inbox` → `[]`).

## Analysis

`producers.role_changed` is documented as "called by plan 7 billing / admin" but only `rbac/admin_controller.py`
calls it. `billing.service.apply_role` grants/revokes via `rbac.assignments` without notifying. Fix: compare the
effective plan before/after in `apply_role` (or `sync_subscription`) and call `producers.role_changed` when it
differs; not for a renewal that only moves `expires_at`.

## Acceptance criteria

- [x] Start, plan change and end of a subscription each produce one ROLE_CHANGED notice; a renewal produces none.
- [x] BIL-042 passes.
