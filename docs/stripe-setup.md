# Set up Stripe

How to connect CoreSync to your own Stripe account and sell Premium. No Stripe account comes with the project.

**You don't need Stripe to run CoreSync.** Without a key the app works in full, everyone is on Free, and Premium shows
"Coming soon!". You can still give someone Premium by hand ([security/rbac.md](security/rbac.md)).

How billing works inside the app (roles, refunds, VAT rules) is in [billing.md](billing.md). Stripe renames dashboard
pages now and then; the links below go straight to them.

## Before you start: is this set up for you?

The code assumes a seller **registered for VAT in Spain** who sells to consumers. Check these first:

| What | Where | Default |
|---|---|---|
| Who sells (name, address, tax id) | `entity.json`, see [legal-entity.md](legal-entity.md) | placeholders |
| Country you are registered for tax in | `TAX_COUNTRY` in `backend/src/billing/catalog.py` | `ES` |
| How VAT is charged across the EU | `VAT_SCHEME` in the same file, see [billing.md](billing.md#vat) | `small_seller` |
| Prices, currencies, free trial | `PLANS` in the same file | 7.99 a month, 79.99 a year (EUR or USD), 14 days |

- **The setup script adds a tax registration for `TAX_COUNTRY` to your Stripe account**, and ends other registrations
  for that country. Run it on the live account only if you really are registered there. Ask a tax adviser if unsure.
- **Another EU country:** change `TAX_COUNTRY`. The VAT comments and tests describe Spain; review them too.
- **Outside the EU:** the registration has a different shape in Stripe, so `_registration_options()` and `_scheme_of()`
  in `backend/src/scripts/stripe_sync.py` need a code change as well.
- **Changing a price:** besides `catalog.py`, update `PLAN_PRICES` in `frontend/coresync/src/components/Pricing.js`
  (landing page) and `frontend/coresync/src/help/content/{en,es,ru}/plans.md`.

## 1. Create the account

1. Register at <https://dashboard.stripe.com/register> and confirm your email.
2. Turn on two-step login: [Personal details](https://dashboard.stripe.com/settings/user).

That is enough for testing. Real payments also need step 3.

## 2. Try it in a sandbox (recommended)

A sandbox is a separate test area of your account where no real money moves.

1. In the dashboard, open the account picker, choose **Sandboxes**, and create or open one.
2. Inside the sandbox open [API keys](https://dashboard.stripe.com/apikeys) and copy the **secret key** (`sk_test_…`).
3. Put it in the `.env` file next to `docker-compose.yml`. Git ignores this file; never commit the key.
   ```sh
   STRIPE_SECRET_KEY=sk_test_…
   BILLING_ENABLED=true
   ```
4. Start the app: `docker compose up -d --build`. This creates the product, prices, tax settings and customer portal in
   the sandbox, and forwards Stripe's webhooks to your machine. Check it worked:
   ```sh
   docker compose logs stripe-sync      # ends with "synced 1 plans, …"
   docker compose logs stripe-listen    # "Ready!"
   ```
5. Sign in, open `/pricing`, choose Premium and pay with card `4242 4242 4242 4242`, any future date and any CVC.
   Settings › Subscription then shows Premium.

More test cards, and a script that simulates renewals and failed payments:
[billing.md](billing.md#run-it-locally-against-the-stripe-sandbox).

## 3. Activate the account for real payments

In the live account (not the sandbox):

1. **Business details:** complete [onboarding](https://dashboard.stripe.com/account/onboarding). Stripe checks your
   identity and business. The country can't be changed after activation.
2. **Bank account** for payouts: [Money management](https://dashboard.stripe.com/settings/money-management).
3. **Public details:** the business name, support contact and the text on card statements, in
   [Public details](https://dashboard.stripe.com/settings/public). Use the same name and address as in `entity.json`.
4. **Tax:** set your head office address in [Tax settings](https://dashboard.stripe.com/settings/tax). Stripe Tax is a
   paid service; see [its pricing](https://stripe.com/tax/pricing).
5. **Failed payments:** in [Billing settings](https://dashboard.stripe.com/settings/billing/automatic), choose to
   cancel the subscription when all retries fail. The app then moves the user back to Free.

## 4. Create the live keys

On the live [API keys](https://dashboard.stripe.com/apikeys) page choose **Create secret key** twice, with custom
permissions. A live key is shown only once, so save it in a password manager.

| Key | Used for | Permissions |
|---|---|---|
| **CoreSync app** | the running app | **Write:** Customers, Checkout Sessions, Customer portal, Subscriptions. **Read:** Invoices, Charges, Disputes, Promotion codes, Products, Prices |
| **CoreSync setup** | the script in step 5 only | **Write:** Products, Prices, Tax settings and registrations, Tax rates, Customer portal, Webhook endpoints |

If a permission is missing, Stripe's error message names it; add it to the key and try again.

## 5. Connect the production server

The app must already run on its public HTTPS address ([runbooks/production-host.md](runbooks/production-host.md);
`$C` below is defined there). Run the commands from the project folder on the server.

1. Create the product, prices, tax registration, portal and webhook with the **setup** key:
   ```sh
   read -rs STRIPE_SECRET_KEY && export STRIPE_SECRET_KEY     # paste the setup key; it isn't shown
   export STRIPE_WEBHOOK_SECRET=whsec_pending                 # a placeholder: the real one doesn't exist yet
   HOOK=https://<your API host>/api/v1/billing/webhook
   $C run --rm --no-deps api python -m scripts.stripe_sync --webhook-url "$HOOK" --dry-run   # only lists the changes
   $C run --rm --no-deps api python -m scripts.stripe_sync --webhook-url "$HOOK"
   unset STRIPE_SECRET_KEY STRIPE_WEBHOOK_SECRET
   ```
   The last command prints `STRIPE_WEBHOOK_SECRET=whsec_…` **once**. Copy it. If you lose it, open the endpoint in
   [Webhooks](https://dashboard.stripe.com/webhooks) and choose **Reveal secret**.
2. Add the **app** key and the webhook secret to the project `.env`. Not to `secrets/app.env`: Compose ignores these
   three settings there.
   ```sh
   STRIPE_SECRET_KEY=rk_live_…
   STRIPE_WEBHOOK_SECRET=whsec_…
   BILLING_ENABLED=true
   ```
3. Restart: `$C up -d --wait --no-build`.
4. Delete the setup key in the dashboard, or keep it safe for later price changes.

## 6. Check it

- [ ] `https://<your API host>/api/v1/billing/plans` shows `"available": true`.
- [ ] You can start Premium with a real card, and Settings › Subscription shows it within a minute. The first purchase
      starts a 14-day free trial, so nothing is charged yet.
- [ ] In [Webhooks](https://dashboard.stripe.com/webhooks), the deliveries to your address succeed.
- [ ] **Manage billing** opens Stripe's page, and cancelling there shows in the app.
- [ ] A real charge works: cancel the trial **immediately** in the dashboard, then buy again with the same account
      (there is only one trial per person, so this one is charged). The invoice shows your business name, address and
      the right tax.
- [ ] Refund that payment in full from the dashboard: the account goes back to Free.
- [ ] A lawyer or adviser has checked your terms of sale, withdrawal policy and VAT setup.

## Later

- **Change a price:** edit it (see the first section), deploy, and run step 5.1 again. New buyers pay the new price;
  existing subscribers keep the old one.
- **Stop selling:** set `BILLING_ENABLED=false` and restart. Existing subscriptions go on, but **Manage billing** is
  off too, so users can't cancel by themselves: cancel for them in the dashboard.
- **Replace a key:** create a new one, change it in `.env`, restart, then delete the old one.
- **Moving a database from a sandbox to live:** test subscriptions stay in the database and block those users from
  buying. Start live with a fresh database, or delete the test users first.

## If something is wrong

| You see | Do this |
|---|---|
| "Coming soon!" on the pricing page | `BILLING_ENABLED` isn't `true`, the key is missing, or the setup script hasn't run on this database |
| `STRIPE_SECRET_KEY outside dev mode requires STRIPE_WEBHOOK_SECRET` | Add the webhook secret to `.env` (for step 5.1, the placeholder) |
| `A live Stripe key isn't accepted in dev mode` | Live keys only work in production; use a sandbox key on your machine |
| Paid, but still on Free | Look at the failed deliveries in Webhooks. A signature error means the wrong `STRIPE_WEBHOOK_SECRET`. A daily job also repairs missed events |
| `Stripe Tax isn't active yet` | Finish the head office address in Tax settings, then run the script again |
