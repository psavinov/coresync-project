# Billing

Subscriptions through Stripe. Off unless `BILLING_ENABLED` is set and Stripe is configured; the private beta runs with it off.

| File | Contents |
|------|----------|
| [`catalog.py`](catalog.py) | What we sell: plans, prices, trials, VAT. The source of truth |
| [`service.py`](service.py) | Customers, Checkout and Portal sessions, webhook processing, plan roles |
| [`controller.py`](controller.py) | The API and the Stripe webhook |
| [`emails.py`](emails.py) | Receipt, failed payment, trial ending |
| [`stripe_api.py`](stripe_api.py) | A small Stripe client (no SDK) |

A user's plan changes only when a verified webhook says so, never because the browser returned from Checkout. After a
price change, run `python -m scripts.stripe_sync`. Setup, refunds and testing: [billing](../../../docs/billing.md).
