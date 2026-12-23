# B-100 · Return page after paying (/billing/success): the fixed header covers the message

| Field | Value |
|-------|-------|
| **ID** | B-100 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · billing (`billing/CheckoutSuccess.js`, app shell) |
| **Found in** | /billing/success, E2E stack, 1280×900 |
| **Related tasks** | E-10.14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by `testplans/specs/tests/25-billing.spec.mjs` (BIL-025); the test was titled "fails until B-100".
- Fixed: `Pricing.module.css` `.page` now pads below the 90 px header like Help/Legal (`calc(90px + …)`), covering `/billing/success` and `/pricing` (whose title was also under the header). BIL-001/020/025 check the title is below the header. Backend suite 2368 passed; spec 25 44/44.

## Description

After paying on Stripe, the buyer lands on `/billing/success`, but its content sits under the fixed header: the
"Confirming…", "Welcome to <plan>!" and the "slow" message with its link are hidden, and the link can't be clicked.

## Steps to reproduce

1. Log in, open `/billing/success?session_id=cs_test_fake`.
2. Wait 10 s for the "We've got your payment…" message.

## Expected

The message and "Open Settings › Subscription" are visible below the header and clickable.

## Actual

The page area under the header is empty; the alert is at y≈80–105 px, behind the header, which intercepts the click
(screenshot: `testplans/specs/.results/25-billing-BIL-025-*/test-failed-1.png`).

## Analysis

`App.js` renders `/billing/success` through `app(...)`, which expects canvas routes that offset themselves below the
fixed header; `CheckoutSuccess` uses only `Pricing.module.css` `.page` (no top offset). `/pricing` (not in `app()`)
is fine. Fix: give the success page the same top offset as other app pages (or render it like `/pricing`).

## Acceptance criteria

- [x] All three states of `/billing/success` are fully visible below the header at desktop and mobile widths.
- [x] BIL-025 passes; BIL-020 also checks the heading is in the viewport, not under the header.
