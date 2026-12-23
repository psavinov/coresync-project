# B-099 · Checkout answers 503 "Payments aren't available right now" (Managed Payments; deleted Stripe customer)

| Field | Value |
|-------|-------|
| **ID** | B-099 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S1 Critical |
| **Area** | Backend · billing (Stripe Checkout) |
| **Found in** | owner report; local docker, /pricing → Continue to payment, error id e0a2108af5db43a0b447d1b7cb0377f2 |
| **Related tasks** | E-10.03, E-10.06, E-10.19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner; fixed the same day. While verifying, local MongoDB had crashed with ENOSPC (Docker
  VM disk full of build cache from the day's rebuilds): pruned build cache and dangling images (~41 GB), no data lost.

## Description

Every checkout failed with "Payments aren't available right now. Please try again later."

## Steps to reproduce

1. Local docker with the sandbox key; /pricing → choose a plan → Continue to payment.

## Expected

Redirect to Stripe Checkout.

## Actual

503 BILLING_UNAVAILABLE. API log: `custom_text cannot be used with Managed Payments, which is enabled by default on
your account`.

## Analysis

1. The Stripe account defaults Checkout to Managed Payments (Stripe as merchant of record), which refuses our
   `custom_text` and would also replace our own tax setup (seller registered in Spain, Stripe Tax). The lifecycle
   checks didn't catch it: they create subscriptions directly, not Checkout Sessions. Fix: `managed_payments:
   {enabled: false}` on every Checkout Session (`billing/service.py`).
2. Found while verifying: a stored Stripe customer that was deleted in Stripe (the lifecycle script's test clocks
   delete theirs; or the dashboard) failed with "No such customer". `ensure_customer` now checks the stored customer
   and creates a new one when it's gone (new idempotency key, `replaced_customer_ids`, trial-used flag kept).

## Acceptance criteria

- [x] Real Checkout Sessions created in the sandbox (box ticked and unticked)
- [x] Tests: `managed_payments` disabled; deleted customer replaced (test_billing)
