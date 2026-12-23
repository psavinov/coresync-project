# 10. Billing & subscriptions plan

**Status:** built and tested in the Stripe sandbox, switched off for the beta; the live account, terms of sale and VAT registration are pending · [external tracker](Decomposition-external/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** Stripe remains the chosen payment processor (an explicit exception to the in-house-first policy, because payment processing can't be built in-house). Optional Stripe add-ons that have an in-house alternative (e.g. Stripe Tax → our own VAT rate table) default to the in-house option, and the paid add-on needs the author's explicit consent. The alternatives table in §10.2.1 is for reference only; switching providers needs the author's consent.

**Why it's needed:** the business model (one-pager: Basic free / Advanced $0.99 / Premium $2.99 per month) and plan 7's role matrix assume paid tiers exist, but nothing can take payment today. Plan 7 lists Stripe as "later, 4 d"; this plan makes it concrete. It's needed before the public launch if revenue validation is a Seed goal.

## 10.1 Scope

| In | Out (later) |
|----|-------------|
| Monthly and yearly plans for Advanced and Premium, free tier, trials, coupons | Native in-app purchases (needed only for iOS/Android apps, see plan 15) |
| EU VAT / sales tax handling, invoices, receipts | Team / family plans |
| Upgrade, downgrade, cancel, resume, dunning (failed payments) | Usage-based billing |
| Mapping subscriptions → plan 7 roles (entitlements) | Marketplace or partner payouts |

## 10.2 Provider: **Stripe** (recommended)
- **Stripe Checkout** (hosted payment page: cards, Apple Pay, Google Pay, SEPA, iDEAL/Bizum where available) means no card data touches our servers (PCI SAQ-A).
- **Stripe Customer Portal** for self-service plan changes, payment methods, invoices and cancellation, so we don't build billing UI.
- **VAT (in-house default):** Stripe *manual tax rates* per EU country, filled from a `vat_rates` table maintained in the repo (EU standard rates, updated when they change). We register for the EU OSS scheme and file quarterly returns from Stripe reports. **Stripe Tax** (automatic calculation, ~0.5 % per transaction) only with the author's consent, e.g. when selling outside the EU.
- **Prices in EUR** (primary market Spain) with USD and others as Stripe "currency options". Psychological pricing per currency: €0.99 / €2.99, yearly €9.99 / €29.99 (~2 months free).
- **Fees:** ~1.5 % + €0.25 per EEA card payment, plus Stripe Billing ~0.7 % and Tax ~0.5 %. **At €0.99 the €0.25 fixed fee eats ~30 %.** Recommendation: offer Advanced **yearly only** (€9.99/yr) or raise monthly to €1.99; keep Premium monthly + yearly. Re-check against the P&L sheet in `docs/`.

### 10.2.1 Stripe alternatives (reference)

Fees are **approximate public list prices for EU/EEA consumer card payments (late-2026 assumptions, before VAT)**; they vary by country, card type and volume, so verify before deciding. "MoR" = merchant of record (the provider is the legal seller and handles VAT, invoices and chargebacks).
Effective cost columns: provider fee on a single **€0.99** monthly charge and on a **€29.99** yearly charge, including the billing add-on where it's needed for subscriptions.

| Provider | Type | Typical fees | ≈ on €0.99 | ≈ on €29.99 | Pros | Cons |
|----------|------|-------------|-----------|------------|------|------|
| **Stripe** (chosen) | Processor + billing | EEA cards 1.5 % + €0.25 (premium/UK/intl. cards more, +2 % FX); Billing +0.7 %; Tax +0.5 % (optional) | €0.27 (27 %) | €0.91 (3 %) | Best DX and docs, Checkout + Customer Portal, SEPA, Apple/Google Pay, Bizum (ES), test clocks, huge ecosystem | Fixed fee hurts micro-prices; VAT filing is ours unless Stripe Tax; account risk reviews |
| **Paddle** | MoR | 5 % + $0.50 all-in | ≈ €0.51 (51 %) | ≈ €1.96 (6.5 %) | Zero tax administration worldwide (they're the seller), invoices, chargebacks, fraud handled | Expensive for small prices; less checkout control; approval/KYC; customers see Paddle on statements |
| **Lemon Squeezy** (owned by Stripe) | MoR | 5 % + $0.50 base (+ extra % for international cards / PayPal) | ≈ €0.51+ (≥ 51 %) | ≈ €1.96+ | Very simple setup, MoR, nice hosted checkout | Same micro-price problem; product future tied to Stripe's own MoR plans |
| **Mollie** (NL) | Processor (+ recurring API) | EEA cards ≈ 1.8 % + €0.25; SEPA Direct Debit ≈ €0.30; iDEAL ≈ €0.29; no monthly fee | ≈ €0.27 (27 %) | ≈ €0.79 (2.6 %) | EU company, simple pricing, strong local methods, cheap SEPA recurring | No hosted customer portal (we'd build plan changes/cancel UI); simpler dunning; VAT is ours |
| **Adyen** | Processor (enterprise) | Interchange++ + ≈ €0.11–0.13 per transaction; monthly minimums usually apply | low % but minimums | lowest at scale | Lowest effective % at high volume, global methods incl. Bizum, robust | Aimed at large merchants (minimums, onboarding), more integration work, billing logic ours |
| **Braintree** (PayPal) | Processor + recurring billing | ≈ 1.9 % + €0.30 (varies by country) | ≈ €0.32 (32 %) | ≈ €0.87 (2.9 %) | Cards and PayPal wallet in one, built-in subscriptions | Slower product evolution, PayPal risk policies, dated DX |
| **PayPal Subscriptions** | Wallet + subscriptions | Standard ≈ 2.9–3.5 % + €0.35; **micropayments** pricing ≈ 5 % + €0.10 for small tickets | ≈ €0.15 (15 %, micropayments) | ≈ €1.37 (4.6 %, standard) | Familiar to users, micropayment rate fits €0.99 well | Redirect UX, account holds, limited self-service portal, VAT ours; micropayments rate is bad for large charges |
| **GoCardless** | SEPA Direct Debit (bank) | ≈ 1 % + €0.20 per payment (capped) | ≈ €0.21 (21 %) | ≈ €0.50 (1.7 %) | Cheapest recurring EU bank payments, low failure rates for yearly plans | Bank debit only (no cards/wallets), settlement takes days, mandate UX |
| **Redsys** via a Spanish bank (TPV virtual) | Bank card gateway | Bank-negotiated, often ≈ 0.3–0.8 % per card payment (+ possible monthly fee) | ≈ €0.01–0.05 + fees | ≈ €0.10–0.25 | Lowest domestic card fees, Bizum, Spanish banks | No subscription engine (recurring via stored-card tokens built by us), dated APIs and DX, per-bank contracts, VAT ours |
| **Chargebee / Recurly** | Billing layer on top of a gateway | Chargebee: free up to a cumulative billing threshold, then ≈ 0.75 %; Recurly: monthly plans; **plus** gateway fees | gateway + 0–0.75 % | gateway + 0–0.75 % | Advanced dunning, revenue analytics, gateway-agnostic (switch processors later) | Another vendor; overkill at our size |
| **Polar** (open source) | MoR | ≈ 4 % + $0.40 | ≈ €0.41 (41 %) | ≈ €1.57 (5 %) | Open source, MoR, developer-friendly | Young company, oriented to digital/dev products, micro-price issue |

**Takeaways:**
- At **€0.99/month**, every card processor loses 20–50 % to fixed fees. That supports the recommendation above: Advanced as **yearly only** (or €1.99/month), or annual-first pricing.
- **Stripe** stays the best balance of features, DX and cost for our model.
- **Mollie** is the closest EU alternative if Stripe isn't possible (but we'd build the customer portal).
- An **MoR (Paddle)** only makes sense if the team wants zero tax administration and accepts ~6 % on yearly plans.
- **GoCardless** can be added later as a cheaper SEPA option for yearly plans.

## 10.3 Backend

```text
billing_customers { _id: user_id, stripe_customer_id, email, country, tax_ids?, created_at }
subscriptions     { _id: stripe_subscription_id, user_id, price_id, plan: "advanced"|"premium",
                    interval: "month"|"year", status: trialing|active|past_due|canceled|unpaid|incomplete,
                    current_period_end, cancel_at_period_end, trial_end, updated_at }
billing_events    { _id: stripe_event_id, type, received_at, processed_at, error? }   # idempotency + audit, TTL 1 y
plans_catalog     { _id: "advanced", stripe_product_id, prices: {month: {...}, year: {...}}, role: "advanced", active }
```

| Endpoint | Purpose |
|----------|---------|
| `GET /billing/plans` | Public plan list (localized names, prices from Stripe, cached) |
| `POST /billing/checkout-session {plan, interval, coupon?}` | Creates a Checkout Session (customer created lazily, `client_reference_id=user_id`), returns the URL |
| `POST /billing/portal-session` | Customer Portal URL |
| `GET /users/{id}/subscription` | Current status for the UI |
| `POST /billing/webhook` | Stripe webhook (signature verified with `STRIPE_WEBHOOK_SECRET`, no auth, no CSRF, raw body) |

**Webhook handling** (idempotent; store the event id first, process once, return 2xx quickly; heavy work goes to a job, see plan 12):
- `checkout.session.completed`, `customer.subscription.created/updated/deleted`, `invoice.paid`, `invoice.payment_failed`.
- On active or trialing: upsert the `role_assignments` row (plan 7) with `source: "billing"`, `role = plans_catalog.role`, `expires_at = current_period_end + 3 days grace`.
- On `past_due`: keep the role during grace and send a dunning email (plan 11); on `canceled`/`unpaid`, let the assignment expire.
- **Never** grant roles from the client redirect (`success_url`); only webhooks change entitlements.
- A reconciliation job compares Stripe subscriptions with `role_assignments` daily (catches missed webhooks).

**Account deletion (plan 5):** cancel the subscription immediately (prorated refund policy per the terms), keep invoices as legally required (tax records, ~6–10 years in Spain) in Stripe, delete the rest.

## 10.4 Frontend
- **Pricing page** (public, localized, light/dark): a 3-column comparison generated from plan 7 features (`GET /billing/plans` + feature labels) with a monthly/yearly toggle.
- **Upgrade prompts** from `useEntitlement()` (plan 7) link to Checkout with the right plan preselected.
- **Settings › Subscription**: current plan, renewal date, "Manage billing" (portal), cancel/resume state, past-due banner.
- Post-checkout page polls `GET /users/{id}/subscription` until the webhook lands (≤ 10 s), then celebrates. Entitlements are refreshed in AuthContext.
- Show prices **with VAT included** in the EU (legal requirement for B2C).

## 10.5 Legal & product
- Terms of sale, refund and withdrawal policy (EU 14-day right of withdrawal: digital content starts immediately with explicit consent at checkout), a cancellation flow at most as hard as sign-up (EU and US "click to cancel" rules).
- Trials: 14-day Premium trial without a card (converts to free), or with a card (converts to paid). Pick one and A/B test it (plan 14).
- Student or regional discounts via coupons; referral credits later.

## 10.6 Testing
- Stripe test mode + **Stripe CLI** (`stripe listen --forward-to localhost:8000/billing/webhook`) for local development.
- Unit: webhook signature failure → 400, duplicate event → no-op, each event type → correct role state, grace and expiry, reconciliation job.
- E2E in staging with test clocks (simulate renewals, failed payments, cancellations).

## 10.7 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Stripe products/prices/tax setup, plans catalog, checkout + portal sessions | 2 d |
| 2 | Webhook processing, idempotency, role assignment mapping, reconciliation job | 3 d |
| 3 | Pricing page, upgrade prompts, Settings › Subscription, post-checkout flow | 3 d |
| 4 | Dunning and receipt emails (with plan 11), legal pages, test-clock E2E | 2 d |
| **Total** | | **≈ 10 dev-days** (+ accountant/legal review of VAT and terms) |

Dependencies: plan 7 (roles), plan 11 (emails), plan 12 (jobs, secrets), plan 13 (legal).
