# Billing (plan 10): Stripe subscriptions

Premium is sold as a Stripe subscription: hosted **Checkout** to pay, the **Customer Portal** to change
the card or plan, see invoices, cancel or resume. No card data touches our servers. Entitlements change only when
Stripe's **webhook** says so; the redirect back from Checkout grants nothing.

| Piece | Where |
|---|---|
| Plans, prices (EUR + USD option, VAT included), trial, VAT scheme | `backend/src/billing/catalog.py` |
| Stripe REST client (no SDK), webhook signature check | `backend/src/billing/stripe_api.py` |
| Checkout / Portal sessions, webhook processing, subscription → role, reconciliation, cancel on deletion | `backend/src/billing/service.py` |
| API: `GET /billing/plans`, `POST /billing/checkout-session`, `POST /billing/portal-session`, `GET /users/{id}/subscription`, `POST /billing/webhook` | `backend/src/billing/controller.py` |
| Jobs: event processing, sweep (5 min), daily reconciliation (05:10 UTC) | `backend/src/jobs/billing.py` |
| Emails: failed payment, receipt, trial ending (en/ru/es) | `backend/email-templates/src/billing_*` |
| Put the catalogue into Stripe | `python -m scripts.stripe_sync` |
| Lifecycle check on test clocks | `python -m scripts.stripe_lifecycle` |
| UI: `/pricing`, checkout dialog, `/billing/success`, Settings › Subscription, upgrade prompts | `frontend/coresync/src/billing/` |

## Two plans: Free and Premium (I-07.15)

Advanced ($2.99) is retired. `catalog.RETIRED_PLANS` maps it to `premium`:

* Migration 0073 gives everyone who had the `advanced` role Premium (same source and expiry), so nobody loses a feature.
  If an admin had edited the role so that it gives more than Premium, it stays with its holders and is only taken off
  sale (the migration logs a warning).
* A subscription on an old Advanced price keeps renewing at that price and gives Premium.
* `python -m scripts.stripe_sync` archives the Advanced product and its prices and leaves only Premium in the portal.
  **Run it once per Stripe account after deploying**; until then the old prices are only unused, not archived.
* Links to `/pricing?plan=advanced` open Premium.

Outgoing webhooks stay in the API for Premium (`integrations.webhooks`) but aren't advertised: they have no screen.

## Selling on or off: `BILLING_ENABLED` (beta: off)

`BILLING_ENABLED` (env, default `false`) decides whether paid plans are sold at all. Off (the friends-and-family beta):

* `GET /billing/plans` still lists every plan with its prices (from `catalog.py`, synced or not) with `enabled: false`,
  `available: false`; the plans page and the landing cards show them with a dashed border and "Coming soon!".
* `POST /billing/checkout-session` and `POST /billing/portal-session` answer 503 `BILLING_DISABLED`; Stripe isn't called.
* The SPA hides every upgrade button (profile menu, Settings › Subscription, upgrade prompts, `/pricing?plan=`) via
  `useSalesOpen()`, which reads `available`; prompts link to the Plans help article instead.
* Still on, so an existing subscription ends correctly: the webhook, the daily reconciliation, `GET
  /users/{id}/subscription`, and cancelling at Stripe when an account is deleted.

`available` is `BILLING_ENABLED` **and** Stripe configured **and** the catalogue synced. To sell: set
`BILLING_ENABLED=true` with the Stripe settings below and restart the API.

## VAT

The seller is registered in Spain and sells a digital service (SaaS) to consumers. **Stripe Tax** works out the tax
from the customer's billing address (collected at checkout, which is also the evidence of where they are); prices are
tax-inclusive, so everyone pays the list price and VAT is split out of it on the invoice.

| Customer | VAT | Why |
|---|---|---|
| Spain (peninsula, Balearic Islands) | Spanish IVA 21 % | domestic supply |
| Other EU country, consumer | Spanish IVA 21 % while cross-border EU B2C sales stay **≤ €10,000** a year (this and last year); above it, that country's VAT through the Union OSS | Directive 2006/112/EC art. 58 / 59c; LIVA art. 70.Uno.4º and 73 |
| Canary Islands, Ceuta, Melilla | none (outside the EU VAT area; IGIC/IPSI isn't charged by us) | LIVA art. 3 |
| Outside the EU | none from Spain | place of supply is the customer's country |
| EU business with a VAT number | treated as a consumer for now (21 % IVA, which they can reclaim). The reverse charge needs ROI registration (modelo 036) and modelo 349 first | LIVA art. 69.Uno.1º, 84.Uno.2º |

The scheme is `catalog.VAT_SCHEME`: `small_seller` (now) or `oss_union` (once registered for OSS: modelo 035, then
quarterly modelo 369). Change it and re-run `scripts.stripe_sync`: it ends the old Stripe Tax registration and adds the
new one. Stripe Tax's dashboard tracks the €10,000 threshold. `python -m scripts.stripe_lifecycle --scenario tax`
checks the result per location against the sandbox.

Some non-EU countries tax foreign sellers of digital services directly (the UK from the first sale; Norway,
Switzerland, Australia and others above their thresholds). Stripe Tax monitors these; registering there is a decision
for you and your gestor. This page isn't tax advice: have a gestor confirm it before launch (E-10.20).

## Right of withdrawal (B-097)

EU consumers can withdraw from a subscription within 14 days of buying; for a subscription (a digital service) that
right can't be waived (Directive 2011/83 art. 14(3), 16(a); CJEU, Sky Österreich, 2026). The checkout dialog has an
optional box asking for the plan to start within that period. The subscription's metadata records the outcome:

| `withdrawal_refund` | Box | A withdrawal within 14 days |
|---|---|---|
| `proportional` (+ `immediate_start_requested_at`) | ticked | refunded minus the days used |
| `full` | unticked | refunded in full |

Either way the plan starts once the payment is confirmed. Withdrawals come in through support for now: cancel the
subscription and refund the charge from the Stripe dashboard. Terms of sale (E-10.18) must describe this.

## Refunds and disputes (SF-042)

The webhook handles `charge.refunded`, `charge.dispute.created` and `charge.dispute.closed`:

- **Full refund** (the charge shows `refunded: true`): the customer's running subscriptions are cancelled at Stripe
  (no proration, no new invoice) and the billing role ends at once. A **partial refund** (a proportional withdrawal,
  a goodwill credit) changes nothing: cancel the subscription yourself when the refund is a withdrawal.
- **Dispute opened**: logged as a warning (`billing: dispute … opened`) and added to `billing_customers.disputes`;
  Stripe also emails the account owner. Answer it in the dashboard (Payments › Disputes) before the deadline with the
  evidence: the invoice, the checkout consent (`immediate_start_requested_at`), the user's activity dates.
- **Dispute closed**: `lost` cancels the subscriptions and ends the role as for a full refund; `won` changes nothing.

One free trial per address: when Stripe reports a trial, a keyed hash of the address goes into `trial_claims` (kept
3 years, no user id). A later checkout with the same address, after the account was deleted and created again, gets
no trial.

## Roles

An `active` or `trialing` subscription holds the plan's role (`source: "billing"`) until the period end + 3 days.
`past_due` keeps the role it has (the grace period) and emails the user; `canceled`, `unpaid`, `incomplete_expired`
and `paused` end it. A plan change moves the role. Roles granted by hand (`source: "manual"`) are never touched, and
billing can't grant staff roles. The daily reconciliation re-reads every Stripe subscription and fixes drift
(a missed webhook); webhook events are stored first (idempotent), processed by the worker with fresh state from
Stripe, and retried by the sweep.

## Run it locally against the Stripe sandbox

1. **Secret key:** Stripe dashboard (the sandbox) → Developers → API keys → *Secret key*. Put it in the project's
   `.env` (next to `docker-compose.yml`, git-ignored): `STRIPE_SECRET_KEY=sk_test_…`, plus `BILLING_ENABLED=true`.
   That's all that's needed locally; a live key is refused.
2. **Start everything** with the usual command: `docker compose up -d --build`. With the key set, two extra services run:
   * `stripe-sync` (one-shot, after `migrate`): products, prices, Stripe Tax and portal into the sandbox
     (`scripts.stripe_sync`, idempotent: changes in `catalog.py` are applied on the next `up`);
   * `stripe-listen` (Stripe's CLI image): forwards the billing webhook events to `api` and hands its signing secret
     to the API through the `stripe-webhook` volume (`STRIPE_WEBHOOK_SECRET`, if set, takes precedence).

   Without the key both print "billing off" and exit; billing endpoints answer 503. Logs:
   `docker compose logs -f stripe-listen`. Production leaves both out (`docker-compose.prod.yml`).
3. **Buy a plan:** open `/pricing` in the app (signed in), choose a plan, tick the withdrawal box, pay on Stripe's
   page with a test card, and land on `/billing/success`, which waits for the webhook. Test cards:

   | Card | What happens |
   |---|---|
   | `4242 4242 4242 4242` | pays |
   | `4000 0025 0000 3155` | asks for 3-D Secure |
   | `4000 0000 0000 0341` | saves, then every charge fails (try a renewal on a test clock: dunning) |
   | `4000 0000 0000 9995` | declined |

   Any future expiry date, any CVC; pick Spain as the billing country to see 21 % VAT inside the price.
4. **Manage it:** Settings › Subscription → *Manage billing* opens the portal (cancel at period end, resume, switch
   plan, invoices). Changes come back through the webhook within seconds.
5. **Whole lifecycle in minutes** (renewal, failed payment and grace, trial conversion, VAT by location) on test
   clocks, with the stack running:
   ```sh
   docker compose run --rm --no-deps stripe-sync python -m scripts.stripe_lifecycle --email you@example.com
   ```
   (`--scenario tax` for one; `--via-cli` runs it on the host through a logged-in Stripe CLI instead.)
   Use a test account: it ends with no subscription; the clocks (and their customers) are deleted.

Emails land in Mailpit (http://localhost:8025); previews: http://localhost:8000/dev/emails/billing_receipt.
Coupons: create a coupon and a promotion code in the sandbox dashboard; enter it in the checkout dialog or on
Stripe's page.

## Production

* `STRIPE_SECRET_KEY` (a restricted key is enough: Customers, Checkout Sessions, Customer portal, Subscriptions,
  Invoices, Prices/Products read, Promotion codes read), `STRIPE_WEBHOOK_SECRET` in the secret store; the API refuses
  a key without the webhook secret outside dev mode.
* `python -m scripts.stripe_sync --webhook-url https://<api host>/api/v1/billing/webhook` creates the products,
  prices, Stripe Tax settings and registration, portal configuration and the webhook endpoint, and prints its
  signing secret once. Stripe Tax costs 0.5 % per transaction where tax is calculated.
* Activate the Stripe account (business details, bank account) before taking live payments.
* VAT: in the live account, set the head office address (Settings › Tax) and confirm the Spain registration the sync
  created; switch `VAT_SCHEME` to `oss_union` when the €10,000 threshold is reached (E-10.20, with the gestor).
* Terms of sale / withdrawal policy (E-10.18) need legal review before launch; the portal links to `/privacy` and
  `/terms` once `APP_BASE_URL` is https.
