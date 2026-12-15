# 25 · Billing and subscriptions

Buying, keeping, changing and ending a paid plan (Advanced, Premium) through Stripe: the plans page, the checkout
dialog, Stripe's payment page, the return to the app, Settings › Subscription, Stripe's billing page ("Manage
billing"), the free trial, renewals and failed payments, billing emails, and what happens to a subscription when the
account is deleted. What each plan *allows* once it's active is in `18-plans-and-limits.md`.

## Where to test

| What | Where |
|------|-------|
| Most cases | The local stack **with billing on**: `BILLING_ENABLED=true` and a Stripe sandbox key (`sk_test_…`) in the project's `.env`, then `docker compose up -d --build` (see `docs/billing.md`). Without the key every case marked **Needs: Stripe** can't be run. |
| Section J (beta) | Any stack with `BILLING_ENABLED` unset or `false` (the default, also on the E2E stack and in production during the beta). |
| Stripe's side (payments, customers, invoices, test clocks) | Stripe dashboard, **sandbox** only. Never a live account. |
| Emails | Mailpit: http://localhost:8025 |

Sections A–I describe paid plans **on sale** (`BILLING_ENABLED=true`). Cases marked **Needs: Stripe** go through
Stripe's pages and need the sandbox key too. The others also run without Stripe: the developer can put a subscription
in place (the spec does it, and makes the plans page believe the plans are on sale). Section J is the beta: paid plans
shown but not sold.

**Use a new account per purchase** (`tester+bil<n>@example.com`): a Premium trial can only be used once per account,
and an account with a running subscription can't start a second checkout. Cancel what you bought at the end (BIL-044)
so the sandbox doesn't keep charging test clocks.

## Prices

All prices include VAT where it applies. The same numbers are used in EUR and USD.

| Plan | Monthly | Yearly ("2 months free") | Trial |
|------|---------|--------------------------|-------|
| Advanced | €2.99 | €29.99 (that's €2.50 a month) | none |
| Premium | €7.99 | €79.99 (that's €6.67 a month) | 14 days, card required |

## Stripe test cards

Any future expiry date, any CVC, any name.

| Card | What happens |
|------|--------------|
| `4242 4242 4242 4242` | Payment goes through |
| `4000 0025 0000 3155` | Asks for 3-D Secure (approve or fail it in Stripe's pop-up) |
| `4000 0000 0000 9995` | Declined (insufficient funds) |
| `4000 0000 0000 0341` | Saved fine, but every later charge fails (renewal failures) |

---

## A · Plans page

### BIL-001 · Plans page, signed out
- User: nobody
- Steps: 1. Open `/pricing`.
- Expected: Heading "Plans and pricing". Three cards: Free (€0), Advanced (€2.99 / month), Premium (€7.99 / month).
  Free has "Start free"; Advanced "Choose Advanced"; Premium "Try Premium free for 14 days" and "14-day free trial".
  A "Compare plans" table follows, with the rows from the README's limits table.

### BIL-002 · Yearly prices
- User: nobody
- Steps: 1. `/pricing`. 2. Click **Yearly**.
- Expected: "2 months free" appears. Advanced €29.99 / year, "That's €2.50 a month"; Premium €79.99 / year,
  "That's €6.67 a month". Click **Monthly**: the monthly prices are back. The pressed button is highlighted.

### BIL-003 · Currency
- User: nobody
- Steps: 1. `/pricing`. 2. In **Currency** pick USD.
- Expected: $2.99 and $7.99 a month (the same numbers). A browser set to English (United States) opens in USD by
  default; any other language or region opens in EUR.

### BIL-004 · Prices in Spanish and Russian
- User: nobody
- Steps: 1. Switch the site to Español, open `/pricing`. 2. Repeat in Русский.
- Expected: Everything translated; prices written the local way ("2,99 €"). No untranslated text or raw keys.

### BIL-005 · Landing page links to the plans page
- User: nobody
- Steps: 1. Landing page › Pricing section. 2. Click the "compare" link under the cards.
- Expected: `/pricing` opens.

### BIL-006 · Choosing a plan while signed out
- User: nobody
- Steps: 1. `/pricing`. 2. Click **Choose Advanced**.
- Expected: The log-in dialog opens. Nothing is charged; no Stripe page opens.

### BIL-007 · Plans page while signed in (Free)
- User: a new account (Free)
- Steps: 1. Log in, open `/pricing`.
- Expected: The Free card says "Your plan" and is highlighted. Advanced and Premium have their Choose / Try buttons.

### BIL-008 · Plans page with a running subscription
- User: an account with Advanced bought (BIL-020)
- Steps: 1. Open `/pricing`.
- Expected: Advanced is highlighted with **Manage billing**; Premium shows **Switch to Premium** (also opens Stripe's
  billing page). There's no way to start a second checkout.

### BIL-009 · Paid plans not on sale
- User: nobody
- Before you start: `BILLING_ENABLED` off, or on without a Stripe key.
- Steps: 1. Open `/pricing`.
- Expected: As BIL-090: "Paid plans aren't on sale yet. Start free today.", prices shown, "Coming soon!" instead of
  any Choose button. No error page.

### BIL-010 · Returning from a cancelled checkout
- User: a new account
- Steps: 1. Open `/pricing?checkout=cancelled` (Stripe sends you here when you click "back" on its page, BIL-024).
- Expected: "Checkout was cancelled: you haven't been charged." The message can be closed.

## B · Checkout dialog

### BIL-011 · Checkout dialog contents
- User: a new account
- Steps: 1. `/pricing`, Monthly, EUR. 2. **Choose Advanced**.
- Expected: Dialog "Upgrade to Advanced": "€2.99 / month", "VAT included where it applies", a line saying payment
  details are entered on Stripe's secure page. An **unticked** box "Start my plan within the 14-day withdrawal period
  (optional)" with its explanation. A "Have a discount code?" link. Buttons Cancel and **Continue to payment**.

### BIL-012 · Premium dialog mentions the trial
- User: a new account
- Steps: 1. **Try Premium free for 14 days**.
- Expected: "Upgrade to Premium", €7.99 / month and "Free for the first 14 days. We'll remind you before the trial
  ends; cancel before then and you won't be charged."

### BIL-013 · Yearly and USD carry into the dialog
- User: a new account
- Steps: 1. Pick Yearly and USD. 2. **Choose Advanced**.
- Expected: "$29.99 / year". Continue: Stripe's page shows $29.99 a year (Needs: Stripe).

### BIL-014 · Closing the dialog
- User: a new account
- Steps: 1. Open the checkout dialog. 2. Cancel (or the ×, or Esc).
- Expected: Dialog closes, nothing else happens. While "Continue to payment" is busy, the dialog can't be closed.

### BIL-015 · Discount code field
- User: a new account
- Steps: 1. In the dialog, click "Have a discount code?".
- Expected: A "Discount code" field (at most 64 characters) with "You can also enter it on the payment page."

### BIL-016 · Invalid discount code
- User: a new account
- Needs: Stripe
- Steps: 1. Enter `NOPE123` as the discount code. 2. Continue to payment.
- Expected: The dialog stays open with "That discount code isn't valid." Nothing is charged.

### BIL-017 · Valid discount code
- User: a new account
- Needs: Stripe, a promotion code made in the sandbox dashboard (e.g. 50 % off once, code `TEST50`)
- Steps: 1. Enter `TEST50`. 2. Continue to payment.
- Expected: Stripe's page shows the discount already applied and the reduced total. Pay (BIL-020): the receipt
  email shows the reduced amount.

### BIL-018 · Upgrade prompts open the checkout
- User: a new account with 2 saved reports
- Steps: 1. Report › the "Comparing reports is available on Advanced." prompt. 2. Click **Upgrade to Advanced**.
- Expected: `/pricing?plan=advanced` opens with the Advanced checkout dialog already open. For an account with a
  subscription, the dialog doesn't open.

### BIL-019 · Profile menu plan line
- Users: a new account (Free), an account with Advanced bought
- Steps: 1. Open the profile menu (top right).
- Expected: Free: "Free plan" and **Upgrade plan**, which opens `/pricing`. Advanced: "Advanced plan" and **Manage
  subscription**, which opens Settings › Subscription.

## C · Paying on Stripe

### BIL-020 · Buy Advanced monthly
- User: a new account
- Needs: Stripe
- Steps: 1. **Choose Advanced** › Continue to payment. 2. On Stripe's page: card `4242 4242 4242 4242`, billing
   country Spain, pay.
- Expected: Stripe's page is in the account's language and shows €2.99 a month. After paying you land on
  `/billing/success`: "Confirming your payment…", then within ~10 s "Welcome to Advanced!", "Your plan is active.
  Everything it includes is ready to use." and **Go to CoreSync**. Advanced features (e.g. Compare reports) work
  without logging out.

### BIL-021 · Billing address is required
- User: a new account
- Needs: Stripe
- Steps: 1. Start a checkout. 2. Try to pay without a billing address.
- Expected: Stripe asks for the address; payment isn't possible without it.

### BIL-022 · VAT inside the price
- User: a new account (one per country)
- Needs: Stripe
- Steps: 1. Buy Premium monthly with billing country Spain; then (new accounts) France, Canary Islands (Spain, postal
   code 35001), United States.
- Expected: Everyone pays €7.99. Spain and France: the invoice shows 21 % IVA included (€1.39 of €7.99). Canary
  Islands and United States: no VAT line. The developer's check: `python -m scripts.stripe_lifecycle --scenario tax`.

### BIL-023 · 3-D Secure
- User: a new account
- Needs: Stripe
- Steps: 1. Pay with `4000 0025 0000 3155`. 2. Approve in the pop-up. 3. New account: same card, fail it.
- Expected: Approved: like BIL-020. Failed: Stripe says the payment failed and lets you try another card; the
  account stays Free.

### BIL-024 · Declined card, then going back
- User: a new account
- Needs: Stripe
- Steps: 1. Pay with `4000 0000 0000 9995`. 2. Then click Stripe's back arrow.
- Expected: Stripe shows the decline. Back in the app at `/pricing?checkout=cancelled` with "Checkout was cancelled:
  you haven't been charged." The account is still Free; Settings › Subscription shows no plan.

### BIL-025 · The return page grants nothing on its own
- User: a new account
- Needs: Stripe
- Steps: 1. Without paying, open `/billing/success?session_id=cs_test_fake`.
- Expected: "Confirming your payment…", then after ~10 s "We've got your payment and are activating your plan. This
  can take a minute; you'll see it in Settings › Subscription." with a link there. The account is still Free.

### BIL-026 · Slow confirmation
- User: a new account
- Needs: Stripe
- Steps: 1. Ask the developer to stop the `stripe-listen` service. 2. Buy Advanced. 3. After the slow message,
   restart `stripe-listen` and open Settings › Subscription.
- Expected: The slow message as in BIL-025; once the webhook arrives the plan is active (at the latest after the
  5-minute retry sweep). Nobody is charged twice.

### BIL-027 · "Start within the withdrawal period" recorded
- User: two new accounts
- Needs: Stripe
- Steps: 1. Account 1: buy with the box **ticked**. 2. Account 2: buy with it **unticked**.
- Expected: Both plans start right away. In the Stripe dashboard the subscriptions' metadata say
  `withdrawal_refund: proportional` with `immediate_start_requested_at` (account 1) and `withdrawal_refund: full`
  (account 2).

### BIL-028 · No second checkout
- User: an account with Advanced bought
- Steps: 1. In the browser console or the API docs, ask for a checkout session again (`POST /billing/checkout-session`).
- Expected: Refused with 409 `ALREADY_SUBSCRIBED` ("You already have a subscription: change it from Manage billing.").

### BIL-029 · Two tabs, one purchase
- User: a new account
- Needs: Stripe
- Steps: 1. Open the Advanced checkout in two tabs. 2. Pay in the first. 3. Try to pay in the second.
- Expected: The first works. In the second, either Stripe refuses or, if it's paid too, the developer sees two
  subscriptions in Stripe: file a bug either way if a second charge goes through.

## D · Settings › Subscription

### BIL-030 · Free account
- User: a new account
- Steps: 1. Settings › Subscription.
- Expected: "Free", "Advanced and Premium give you more values, report comparisons and AI help. Premium starts with a
  14-day free trial." and **Upgrade your plan** (opens `/pricing`). No "Manage billing".

### BIL-031 · Active subscription
- User: an account with Advanced monthly
- Steps: 1. Settings › Subscription.
- Expected: "Advanced" with an **Active** badge, "€2.99 a month", "Renews on <date a month after buying>.",
  **Manage billing** and **Compare plans**. The help line explains what Manage billing opens.

### BIL-032 · Trial
- User: an account with a Premium trial (BIL-050)
- Steps: 1. Settings › Subscription.
- Expected: "Premium", **Free trial** badge, "€7.99 a month", "Free trial until <date 14 days after starting>; then
  the plan continues as paid."

### BIL-033 · Cancelled, still running
- User: an account that cancelled in Manage billing (BIL-041)
- Steps: 1. Settings › Subscription.
- Expected: Still **Active**, "Cancelled: your plan ends on <period end>. You can resume it in Manage billing." The
  plan's features keep working until then.

### BIL-034 · Payment due
- User: an account whose renewal failed (BIL-061)
- Steps: 1. Settings › Subscription.
- Expected: A warning: "Your last payment didn't go through. Update your payment method by <date> to keep your plan."
  **Payment due** badge, "Your plan stays on until <date> while we retry the payment." The plan's features still work.

### BIL-035 · Ended
- User: an account whose subscription ended (BIL-042 or BIL-063)
- Steps: 1. Settings › Subscription.
- Expected: "Free", **Cancelled** badge, "Your paid plan has ended.", the upgrade pitch, **Upgrade your plan** and
  **Manage billing** (old invoices stay reachable).

### BIL-036 · Being activated
- User: an account whose subscription is active in Stripe but whose plan isn't on yet (developer sets this up)
- Steps: 1. Settings › Subscription.
- Expected: "Your plan is being activated; this can take a minute."

### BIL-037 · Subscription page in Spanish
- User: an account with Advanced, language Español
- Steps: 1. Settings › Suscripción.
- Expected: All text translated, "2,99 €", dates in Spanish format.

## E · Manage billing (Stripe's billing page)

### BIL-040 · Opening Manage billing
- User: an account with Advanced
- Needs: Stripe
- Steps: 1. Settings › Subscription › **Manage billing**.
- Expected: Stripe's billing page opens showing CoreSync Advanced, the card and invoices. Its "Return" link goes back
  to Settings › Subscription.

### BIL-041 · Cancel at the end of the period
- User: an account with Advanced
- Needs: Stripe
- Steps: 1. Manage billing › Cancel subscription › confirm. 2. Return to the app.
- Expected: Within a few seconds Settings › Subscription shows BIL-033. Nothing is refunded; Advanced features still
  work.

### BIL-042 · Plan ends after cancelling
- User: the account from BIL-041
- Needs: Stripe with a test clock (developer: `python -m scripts.stripe_lifecycle`) or a sandbox subscription
  cancelled "immediately" from the dashboard
- Steps: 1. Let the period end (or cancel immediately in the dashboard). 2. Reload the app.
- Expected: BIL-035. The inbox says "Your plan changed to Free". All data stays (values over the Free limit stay and
  are editable; only adding more is blocked, PLN-017).

### BIL-043 · Resume a cancelled subscription
- User: the account from BIL-041, before the period ends
- Needs: Stripe
- Steps: 1. Manage billing › Renew / Don't cancel. 2. Return.
- Expected: Settings › Subscription is back to "Renews on <date>." No new charge.

### BIL-044 · Cancel to clean up
- User: any test account with a subscription
- Needs: Stripe
- Steps: 1. Manage billing › Cancel. 2. Developer: cancel immediately in the sandbox dashboard if the account must be
   Free now.
- Expected: As BIL-041 / BIL-042.

### BIL-045 · Upgrade Advanced → Premium
- User: an account with Advanced monthly
- Needs: Stripe
- Steps: 1. Manage billing › Update plan › Premium monthly › confirm.
- Expected: Stripe shows the prorated amount. Within seconds the app shows Premium (Settings and profile menu);
  Premium features work (e.g. AI goal ideas); Advanced is no longer listed separately.

### BIL-046 · Downgrade Premium → Advanced
- User: an account with Premium (paid, not trial)
- Needs: Stripe
- Steps: 1. Manage billing › Update plan › Advanced.
- Expected: The app shows Advanced; Premium-only features are locked with an upgrade prompt; no data is lost.

### BIL-047 · Switch monthly → yearly
- User: an account with Advanced monthly
- Needs: Stripe
- Steps: 1. Manage billing › Update plan › Advanced yearly.
- Expected: Settings › Subscription shows "€29.99 a year" and a renewal date a year ahead.

### BIL-048 · Change the card
- User: an account with Advanced
- Needs: Stripe
- Steps: 1. Manage billing › Add payment method › `4242 4242 4242 4242`, make it the default.
- Expected: The new card is shown; nothing changes in the app.

### BIL-049 · Invoices
- User: an account with a paid subscription
- Needs: Stripe
- Steps: 1. Manage billing › Invoice history › open the latest invoice.
- Expected: The invoice shows the amount paid, VAT (BIL-022) and the billing address; it can be downloaded as PDF.

## F · Free trial (Premium)

### BIL-050 · Start the trial
- User: a new account
- Needs: Stripe
- Steps: 1. **Try Premium free for 14 days** › Continue to payment. 2. Stripe asks for a card but charges €0 today;
   use `4242 4242 4242 4242`.
- Expected: `/billing/success` shows "Welcome to Premium!" and "Your free trial has started. We'll remind you before
  it ends." Premium features work. Settings › Subscription as in BIL-032. No receipt email (nothing was paid).

### BIL-051 · Trial ending reminder
- User: the account from BIL-050
- Needs: Stripe with a test clock (developer)
- Steps: 1. Move the clock to 3 days before the trial ends.
- Expected: Email "Your CoreSync Premium trial ends soon": the end date, "€7.99", and a **Manage subscription**
  button to Settings › Subscription.

### BIL-052 · Trial turns into a paid plan
- User: the account from BIL-050
- Needs: Stripe with a test clock (`stripe_lifecycle` scenario `trial`)
- Steps: 1. Move the clock past the trial end.
- Expected: The card is charged €7.99; receipt email (BIL-070); Settings › Subscription shows **Active**, "Renews on
  …". Premium never switched off in between.

### BIL-053 · Cancel during the trial
- User: a new account on a Premium trial
- Needs: Stripe
- Steps: 1. Manage billing › Cancel. 2. Return.
- Expected: Settings › Subscription: "Free trial until <date>; it won't continue after that." When the trial ends
  nothing is charged and the account goes back to Free.

### BIL-054 · Only one trial per account
- User: the account from BIL-053, after the trial ended
- Needs: Stripe
- Steps: 1. `/pricing` › Premium › Continue to payment.
- Expected: Stripe's page charges €7.99 today; there's no second free trial.

## G · Renewals and failed payments

The developer runs these on test clocks: `python -m scripts.stripe_lifecycle --email <account>` (scenarios `renewal`,
`failure`, `trial`, `tax`) and reports ✔/✘ per step. A tester can follow along in the app and in Mailpit.

### BIL-060 · Renewal
- User: an account with Advanced monthly on a test clock
- Needs: Stripe with a test clock
- Steps: 1. Move the clock past the period end.
- Expected: The card is charged €2.99 again; receipt email; "Renews on" moves a month ahead; Advanced never switches
  off.

### BIL-061 · Failed renewal (dunning)
- User: an account with Advanced paid by `4000 0000 0000 0341` on a test clock
- Needs: Stripe with a test clock (`failure` scenario)
- Steps: 1. Move the clock past the period end.
- Expected: Email "Your CoreSync payment didn't go through" with the amount, the next retry date, the date the plan
  stays on until, and **Update payment method**. Settings › Subscription as in BIL-034. Advanced still works.

### BIL-062 · Fixing the card after a failure
- User: the account from BIL-061
- Needs: Stripe
- Steps: 1. Manage billing › add `4242 4242 4242 4242` as default (Stripe retries, or pay the open invoice there).
- Expected: The invoice is paid; receipt email; the warning disappears and the badge is **Active** again.

### BIL-063 · Retries run out
- User: the account from BIL-061, card not fixed
- Needs: Stripe with a test clock
- Steps: 1. Move the clock past Stripe's last retry.
- Expected: The subscription is cancelled (or unpaid); the account is Free again (BIL-035), data kept. At the latest
  3 days after the paid period ended, the paid features switch off even if Stripe hasn't given up yet.

## H · Emails

### BIL-070 · Receipt
- User: an account that just paid
- Needs: Stripe
- Steps: 1. Open Mailpit.
- Expected: "Your CoreSync receipt": the amount paid (€2.99), the plan, "Your plan renews on <date>.", **View
  invoice** (opens Stripe's invoice) and a "Manage subscription" link to Settings › Subscription. Arrives once, even
  if Stripe sends the event twice.

### BIL-071 · Emails in the account's language
- User: an account with language Español (and one with Русский)
- Steps: 1. Trigger a receipt (BIL-070), a failed payment (BIL-061) and a trial reminder (BIL-051), or ask the
   developer for the previews `/dev/emails/billing_receipt`, `billing_payment_failed`, `billing_trial_ending`.
- Expected: Translated subject and text; amounts written "2,99 €"; dates in the local format.

### BIL-072 · Billing emails ignore marketing opt-outs
- User: an account with all email notifications turned off in Settings › Notifications
- Steps: 1. Trigger a receipt.
- Expected: The receipt still arrives (it's transactional).

## I · Account, plans set by hand, safety

### BIL-080 · Deleting an account cancels the subscription
- User: a new account with Advanced
- Needs: Stripe
- Steps: 1. Settings › Account › Delete account, confirm.
- Expected: The account is deleted. In the sandbox dashboard the subscription is cancelled at once (no refund); the
  customer and invoices stay in Stripe.

### BIL-081 · Deleting while Stripe can't be reached
- User: an account with a running subscription
- Before you start: the developer makes Stripe unreachable (e.g. removes the key and restarts `api`)
- Steps: 1. Delete the account.
- Expected: "We couldn't cancel your subscription just now, so your account wasn't deleted. Please try again in a
  few minutes." The account still works.

### BIL-082 · A plan given by an admin isn't touched by billing
- User: a new account; Admin
- Needs: Stripe
- Steps: 1. Admin gives the account Advanced by hand (ADM-010). 2. The account buys Advanced, then cancels it
   immediately (developer, dashboard).
- Expected: The account keeps Advanced (the admin's grant) after the subscription ends.

### BIL-083 · Payments unavailable
- User: a new account
- Before you start: `BILLING_ENABLED=true` but no Stripe key, or Stripe unreachable
- Steps: 1. Settings › Subscription. 2. If an account with a subscription is available, click Manage billing.
- Expected: The page loads. Manage billing shows "Payments aren't available right now. Please try again later." and
  stays usable; no blank page.

### BIL-084 · Someone else's subscription
- User: two new accounts A and B
- Steps: 1. With A's session, call `GET /users/<B's id>/subscription` (API docs).
- Expected: Refused (403); nothing about B is shown.

### BIL-085 · Fake payment notifications are refused
- User: nobody
- Steps: 1. Send `POST /api/v1/billing/webhook` with a made-up body and no or a wrong `Stripe-Signature`.
- Expected: 400 "Invalid signature."; no plan changes.

### BIL-086 · Missed notification is fixed overnight
- User: an account with Advanced
- Needs: Stripe; developer
- Steps: 1. Developer stops `stripe-listen`, cancels the subscription immediately in the dashboard, starts
   `stripe-listen` again (the event is lost). 2. Developer runs the daily reconciliation job (`reconcile_billing`).
- Expected: After the job the account is Free; the job's log names the corrected account.

### BIL-087 · Withdrawal within 14 days (support)
- User: an account that bought within the last 14 days
- Needs: Stripe
- Steps: 1. Ask for a withdrawal through Help & feedback. 2. Support cancels the subscription and refunds in the
   Stripe dashboard according to the subscription's `withdrawal_refund` (BIL-027).
- Expected: Box unticked: full refund. Box ticked: refund minus the days used. The account goes back to Free.

## J · Beta: paid plans shown, not sold (`BILLING_ENABLED` off)

For the friends-and-family beta everyone is on Free. Plans and prices stay visible; nothing can be bought.

### BIL-090 · Plans page during the beta
- User: nobody, then a new account
- Steps: 1. Open `/pricing`. 2. Switch to Yearly and to USD.
- Expected: "Paid plans aren't on sale yet. Start free today." All three cards keep their prices (also yearly and in
  USD). Advanced and Premium have a **dashed blue border** and a centred **"Coming soon!"** in the same blue instead of
  a button; Free has neither (signed in it says "Your plan"). In "Compare plans" the Advanced and Premium columns are
  framed with the same dashed border, with "Coming soon!" under their names. Dark theme: the blue stays readable.

### BIL-091 · Landing page pricing during the beta
- User: nobody
- Steps: 1. Landing page › Pricing.
- Expected: The Advanced and Premium cards have the dashed blue border and "Coming soon!" at the bottom; Free doesn't.

### BIL-092 · No upgrade button anywhere
- User: a new account with 2 saved reports, 10 values
- Steps: 1. Profile menu. 2. Settings › Subscription. 3. Report (Compare reports prompt), Report › History, the
   import dialog over the values limit. 4. Open `/pricing?plan=advanced`.
- Expected: 1. "Free plan", no "Upgrade plan". 2. "Advanced and Premium are coming soon: more values, an automatic
  weekly report, report comparisons and more AI drafts." and **Compare plans** (to `/pricing`); no "Upgrade your plan",
  no "Manage billing". 3. Each prompt keeps its sentence ("…: available on Advanced.") with a "See what each plan
  includes" link instead of an "Upgrade to …" button. 4. No checkout dialog opens.

### BIL-093 · Beta in Spanish and Russian
- User: a new account, language Español, then Русский
- Steps: 1. `/pricing`, the landing Pricing section and Settings › Subscription.
- Expected: "¡Próximamente!" / "Скоро!" and the translated "coming soon" text; no English left.

### BIL-094 · Billing API refuses to sell
- User: a new account
- Steps: 1. With the account's token call `POST /billing/checkout-session` (any body) and `POST /billing/portal-session`.
   2. Call `GET /billing/plans`.
- Expected: 1. 503 with code `BILLING_DISABLED` ("Paid plans aren't on sale yet."), even for a malformed body; nothing
  reaches Stripe. 2. 200 with `enabled: false`, `available: false` and the plans with their prices.

### BIL-095 · What still works during the beta
- User: an account with a subscription from before the beta (developer sets it up), Admin
- Steps: 1. Settings › Subscription. 2. Developer: end the subscription in Stripe (or send its webhook). 3. Delete
   an account that has a subscription.
- Expected: 1. The subscription is shown (status, dates), without Manage billing. 2. The webhook is still accepted and
  the plan ends (BIL-042). 3. Deletion still cancels the subscription at Stripe first (BIL-080 / BIL-081).

### BIL-096 · Selling again
- User: developer
- Steps: 1. Set `BILLING_ENABLED=true` (with the Stripe key) and restart `api`. 2. Reload `/pricing`.
- Expected: Choose / Try buttons are back, no "Coming soon!"; sections A–I apply.
