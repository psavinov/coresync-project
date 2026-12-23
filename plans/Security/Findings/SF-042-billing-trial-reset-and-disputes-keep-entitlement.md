# SF-042 · Billing abuse: a deleted and re-created account gets a new Premium trial; refunds and chargebacks don't end the paid role

| Field | Value |
|-------|-------|
| **ID** | SF-042 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: backend change with tests against the fake Stripe client |
| **Area** | Backend · billing |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | ASVS V2.3 (business logic), V11; CWE-840; OWASP API6:2023 |
| **Related tasks** | SR-10, SR-13, SF-015, E-10 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Found by code review; not exercised against a Stripe sandbox.
- Fixed in `656f0d0`. `trial_claims` (HMAC of the normalised email with SECRET_KEY, previous key also checked; TTL 3 years, migration 0063) is written when Stripe reports a trial and checked in `create_checkout` (test: delete → re-register same address → no `trial_period_days`). New webhook events `charge.refunded`, `charge.dispute.created`, `charge.dispute.closed`: full refund or lost dispute cancels running subscriptions at Stripe and ends the role (`end_paid_plans`); a partial refund or a won dispute changes nothing; an opened dispute is logged and kept in `billing_customers.disputes` (tests with the fake client). `docs/billing.md` has the dispute procedure; `retention.md` the claims row; `stripe listen` events in compose updated. **Before enabling billing:** re-run `scripts.stripe_sync` so the Stripe webhook endpoint subscribes to the three new events. Card-fingerprint matching not done (optional in the finding).

## Description

1. **Trial reset.** The 14-day Premium trial is limited by `billing_customers.trial_used`. Account deletion removes that row (`OWNED_BY_ID`), the deletion ledger keeps only a hash of the user id, and sign-up accepts the same email again, so delete → sign up → checkout gives another trial, any number of times (same root cause as SF-015 for social sanctions).
2. **Refund / dispute.** `HANDLED_EVENTS` has no `charge.refunded`, `charge.dispute.created` or `charge.dispute.closed`. A full refund made from the dashboard without cancelling the subscription, or a chargeback, leaves the subscription `active`, so the role stays until `current_period_end` + 3 days: up to a year on a yearly plan.

## Impact

Free use of paid features (AI quota, webhooks, limits): revenue and cost abuse, no data exposure. The trial needs a card each time; a chargeback needs a real payment first. Low likelihood during the beta (billing off) × low impact: Low.

## Steps to reproduce / evidence

1. `billing/service.py:180-182` (trial only when `not customer_doc.get("trial_used")`), `util/account_deletion.py:24` (`billing_customers` deleted), `billing/catalog.py:23` (`trial_days: 14`).
2. `billing/service.py:44-48` (`HANDLED_EVENTS`); `docs/billing.md:63-69` describes refunds as a manual dashboard action and doesn't mention disputes.

## Expected

One trial per person as far as we can tell (email hash, and Stripe's card fingerprint when available); a lost dispute or a full refund ends the role, or the runbook makes cancelling part of every refund.

## Analysis

Fix idea: (1) keep a salted hash of the normalised email of accounts that used a trial (same store as the SF-015 fix; state it in the privacy policy and `retention.md`), checked in `create_checkout`; optionally compare `payment_method.card.fingerprint` in `checkout.session.completed`. (2) Handle `charge.dispute.created` (flag + notify the owner), `charge.dispute.closed` with `lost` and `charge.refunded` with a full refund → cancel the subscription at Stripe, which revokes the role through the existing path; add the dispute steps to `docs/billing.md`.

## Acceptance criteria

- [x] A re-registered email that already used the trial gets no `trial_period_days` (test)
- [x] Lost dispute and full refund end the billing role (tests with the fake Stripe client); `docs/billing.md` has the dispute procedure
