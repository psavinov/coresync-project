# Plans and checkout

| File | Contents |
|------|----------|
| [`PricingPage.js`](PricingPage.js) | The plans page |
| [`CheckoutDialog.js`](CheckoutDialog.js), [`CheckoutSuccess.js`](CheckoutSuccess.js) | Before and after Stripe's payment page |
| [`SubscriptionSettings.js`](SubscriptionSettings.js) | Settings: the current plan |
| [`useSalesOpen.js`](useSalesOpen.js) | Whether plans can be bought right now |
| [`useUpgrade.js`](useUpgrade.js) | Where the upgrade button leads |
| [`money.js`](money.js) | Prices in the user's format; amounts are in cents |

Card details never touch our app: payment happens on Stripe's page. Backend: [`backend/src/billing/`](../../../../backend/src/billing/README.md).
