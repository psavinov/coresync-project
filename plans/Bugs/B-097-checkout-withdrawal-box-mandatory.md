# B-097 · Checkout: the "start right away" withdrawal box is mandatory and its text misstates the law

| Field | Value |
|-------|-------|
| **ID** | B-097 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · billing checkout dialog / Backend · billing |
| **Found in** | owner report; /pricing → choose a plan |
| **Related tasks** | E-10.06, E-10.11, E-10.18 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner; fixed the same day. Legal summary needs the gestor/lawyer review of E-10.18.

## Description

The checkout dialog's "I want my plan to start right away" box had to be ticked (otherwise "Tick the box to agree
that your plan starts right away"; the API answered 400 WITHDRAWAL_CONSENT_REQUIRED), and its help said the buyer
loses the 14-day right of withdrawal.

## Steps to reproduce

1. Signed in on /pricing, choose a plan, leave the box unticked, press Continue to payment.

## Expected

The box is optional and its text is accurate.

## Actual

An error toast; the purchase can't go ahead without "waiving" the right.

## Analysis

For a subscription (a digital service) the right of withdrawal can't be excluded: asking for performance to start
within the 14 days only makes a withdrawal cost the days used (Directive 2011/83 art. 14(3), 16(a); CJEU, Sky
Österreich, 2026). Forcing the request and saying the right is lost was wrong. Fix: `CheckoutRequest.immediate_start`
(optional) replaces `withdrawal_waiver`; the subscription metadata records `withdrawal_refund` (`proportional` with
`immediate_start_requested_at`, or `full`); the dialog's box is optional with accurate copy (en/ru/es);
WITHDRAWAL_CONSENT_REQUIRED removed. docs/billing.md › Right of withdrawal.

## Acceptance criteria

- [x] Unticked: checkout opens, no error; metadata `withdrawal_refund: full` (test_billing, billing.test.js)
- [x] Ticked: `proportional` + consent time recorded
- [x] No text says the right of withdrawal is lost
