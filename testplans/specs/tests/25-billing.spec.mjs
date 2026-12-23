// 25 · Billing and subscriptions. The E2E stack runs as the beta does: BILLING_ENABLED off and no Stripe key. So:
//  - subscriptions are put in place with `billing.service.sync_subscription` and a Stripe-shaped object (what the
//    webhook job does with Stripe's answer), which also grants / revokes the plan roles exactly as in production;
//  - section J (beta) is tested as it is; for sections A–I the SPA gets an "on sale" catalogue (which also turns the
//    upgrade buttons on, `useSalesOpen`) and a checkout URL from `page.route` mocks;
//  - everything that needs Stripe's own pages (payment, portal, test clocks, VAT) is manual: see the plan.
import { test } from '@playwright/test';
import { openDetails, expect, persona, openApp, api, py, inbox, waitForEmail, expectNoRawKeys, E2E } from '../fx.mjs';

const APP = 'http://localhost:3100';
const AMOUNTS = { advanced: { month: 299, year: 2999 }, premium: { month: 799, year: 7999 } };
const DAY = 86_400;

/** Put a subscription in place for `u` as Stripe would describe it; returns the stored doc's id and status. */
function subscribe(u, { plan = 'advanced', interval = 'month', status = 'active', cancel = false, trialDays = 0,
  startDaysAgo = 0, days = interval === 'year' ? 365 : 30, id, invoice } = {}) {
  const now = Math.floor(Date.now() / 1000);
  const start = now - startDaysAgo * DAY;
  const end = start + days * DAY;
  const sub = {
    id: id || `sub_e2e_${u.id}`,
    customer: { id: `cus_e2e_${u.id}`, metadata: { user_id: u.id } },
    status, currency: 'eur', cancel_at_period_end: cancel, cancel_at: cancel ? end : null,
    trial_end: trialDays ? start + trialDays * DAY : null, ended_at: status === 'canceled' ? now : null,
    metadata: { user_id: u.id, plan },
    items: { data: [{ current_period_start: start, current_period_end: trialDays ? start + trialDays * DAY : end,
      price: { id: `price_e2e_${plan}_${interval}`, lookup_key: `coresync_${plan}_${interval}`, currency: 'eur',
        unit_amount: AMOUNTS[plan][interval], recurring: { interval } } }] },
    latest_invoice: invoice || { status: 'paid', amount_due: trialDays ? 0 : AMOUNTS[plan][interval], billing_reason: 'subscription_create' },
  };
  const out = py(`from app_factory import create_app
from billing import service
ctx = create_app().app_context(); ctx.push()
doc = service.sync_subscription(db, json.loads(${JSON.stringify(JSON.stringify(sub))}))
print(json.dumps({'id': doc['_id'], 'status': doc['status']} if doc else None))`);
  return JSON.parse(out.split('\n').pop());
}

const entitlements = (u) => api('GET', '/me/entitlements', { token: u.token });

const raw = async (method, path, { token, body, headers = {} } = {}) => {
  const r = await fetch(`${E2E.api}/api/v1${path}`, { method, headers: { 'content-type': 'application/json', 'X-CoreSync-Client': 'web',
    ...(token ? { authorization: `Bearer ${token}` } : {}), ...headers }, body: body === undefined ? undefined : (typeof body === 'string' ? body : JSON.stringify(body)) });
  return { status: r.status, body: await r.json().catch(() => null), headers: r.headers };
};

// ---------------------------------------------------------------- mocks: a catalogue on sale, a checkout URL

let ON_SALE;
async function onSale() {
  if (ON_SALE) return ON_SALE;
  const real = (await raw('GET', '/billing/plans')).body;
  const roles = JSON.parse(py(`print(json.dumps({r['_id']: {'name': r.get('name'), 'rank': r.get('rank') or 0, 'features': r.get('features') or {}} for r in db.roles.find({'_id': {'$in': ['advanced', 'premium']}})}))`));
  const prices = (plan) => Object.fromEntries(['month', 'year'].map((i) => [i, { amounts: { eur: AMOUNTS[plan][i], usd: AMOUNTS[plan][i] }, lookup_key: `coresync_${plan}_${i}` }]));
  ON_SALE = { ...real, available: true, plans: ['advanced', 'premium'].map((id) => ({ id, role: id, name: roles[id].name, rank: roles[id].rank,
    trial_days: id === 'premium' ? 14 : 0, prices: prices(id), features: roles[id].features })) };
  return ON_SALE;
}

const CORS = { 'access-control-allow-origin': APP, 'access-control-allow-credentials': 'true' };
const STRIPE_URL = 'https://checkout.stripe.com/c/pay/cs_test_e2e';

/** Serve the on-sale catalogue; with `checkout`, also answer the checkout request and record its body. */
async function mockBilling(page, { checkout = true } = {}) {
  const sent = [];
  const body = await onSale();
  await page.route('**/api/v1/billing/plans', (route) => route.fulfill({ json: body, headers: CORS }));
  if (checkout) {
    await page.route('**/api/v1/billing/checkout-session', (route) => {
      if (route.request().method() !== 'POST') return route.continue();
      sent.push(route.request().postDataJSON());
      return route.fulfill({ json: { url: STRIPE_URL, id: 'cs_test_e2e' }, headers: CORS });
    });
    await page.route('https://checkout.stripe.com/**', (route) => route.fulfill({ contentType: 'text/html', body: '<h1>Stripe Checkout (mock)</h1>' }));
  }
  return sent;
}

const card = (page, id) => page.getByTestId(`pricing-${id}`);
const subscriptionTab = async (page) => {
  await page.goto('/settings/subscription');
  const s = page.locator('section[aria-labelledby="subscription-title"]');
  await expect(s.getByRole('heading', { name: 'Subscription' })).toBeVisible();
  return s;
};

// ---------------------------------------------------------------- A · plans page

test('BIL-009 · Billing off: paid plans not on sale, no error', async ({ page }) => {
  const r = await raw('GET', '/billing/plans');
  expect(r.status).toBe(200);
  expect(r.body.enabled).toBe(false);
  expect(r.body.available).toBe(false);
  expect(r.body.vat_included).toBe(true);
  expect(r.headers.get('cache-control')).toMatch(/max-age=300/);
  expect(r.body.plans.map((p) => [p.id, p.prices.month.amounts.eur])).toEqual([['advanced', 299], ['premium', 799]]);
  await page.goto('/pricing');
  await expect(page.getByRole('heading', { level: 1, name: 'Plans and pricing' })).toBeVisible();
  await expect(page.getByText("Paid plans aren't on sale yet. Start free today.")).toBeVisible();
  await expect(card(page, r.body.free.id)).toBeVisible();
  await expect(card(page, 'premium').getByText('Coming soon!')).toBeVisible();
});

test('BIL-001 · Plans page signed out: three cards, prices, trial, comparison table', async ({ page }) => {
  await mockBilling(page, { checkout: false });
  await page.goto('/pricing');
  await expect(card(page, 'free')).toContainText('€0');
  await expect(card(page, 'free').getByRole('button', { name: 'Start free' })).toBeVisible();
  await expect(card(page, 'advanced')).toContainText('€2.99');
  await expect(card(page, 'advanced')).toContainText('/ month');
  await expect(card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' })).toBeVisible();
  await expect(card(page, 'premium')).toContainText('€7.99');
  await expect(card(page, 'premium')).toContainText('14-day free trial');
  await expect(card(page, 'premium').getByRole('button', { name: 'Try Premium free for 14 days' })).toBeVisible();
  await expect(page.getByText("Paid plans aren't on sale yet.")).toHaveCount(0);
  const [h1, header] = [await page.getByRole('heading', { level: 1 }).boundingBox(), await page.locator('#header').boundingBox()];
  expect(h1.y, 'title below the fixed header (B-100)').toBeGreaterThanOrEqual(header.y + header.height);
  const table = page.getByRole('table', { name: 'Compare plans' });
  await expect(table.getByRole('columnheader')).toHaveText(['Feature', 'Free', 'Advanced', 'Premium']);
  expect(await table.getByRole('rowheader').count()).toBe(13);
  await expectNoRawKeys(page);
});

test('BIL-002 · Yearly prices and the monthly equivalent', async ({ page }) => {
  await mockBilling(page, { checkout: false });
  await page.goto('/pricing');
  const group = page.getByRole('group', { name: 'Billing period' });
  await group.getByRole('button', { name: 'Yearly' }).click();
  await expect(group.getByRole('button', { name: 'Yearly' })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByText('2 months free')).toBeVisible();
  await expect(card(page, 'advanced')).toContainText('€29.99');
  await expect(card(page, 'advanced')).toContainText("That's €2.50 a month");
  await expect(card(page, 'premium')).toContainText('€79.99');
  await expect(card(page, 'premium')).toContainText("That's €6.67 a month");
  await group.getByRole('button', { name: 'Monthly' }).click();
  await expect(card(page, 'advanced')).toContainText('€2.99');
  await expect(page.getByText('2 months free')).toHaveCount(0);
});

test('BIL-003 · Currency switch to USD', async ({ page }) => {
  await mockBilling(page, { checkout: false });
  await page.goto('/pricing');
  await expect(page.getByRole('combobox', { name: 'Currency' })).toHaveValue('eur');   // en-GB browser
  await page.getByRole('combobox', { name: 'Currency' }).selectOption('usd');
  await expect(card(page, 'advanced')).toContainText('$2.99');
  await expect(card(page, 'premium')).toContainText('$7.99');
});

test.describe('BIL-003 · en-US browser', () => {
  test.use({ locale: 'en-US' });
  test('BIL-003 · An en-US browser opens in USD', async ({ page }) => {
    await mockBilling(page, { checkout: false });
    await page.goto('/pricing');
    await expect(page.getByRole('combobox', { name: 'Currency' })).toHaveValue('usd');
  });
});

test('BIL-004 · Plans page in Spanish', async ({ page }) => {
  const u = await persona({ language: 'es' });
  await mockBilling(page, { checkout: false });
  await openApp(page, u);
  await page.goto('/pricing');
  await expect(card(page, 'advanced')).toContainText('2,99 €');
  await expect(page.getByRole('heading', { level: 1, name: 'Plans and pricing' })).toHaveCount(0);
  await expectNoRawKeys(page);
});

test('BIL-005 · Landing pricing section links to /pricing', async ({ page }) => {
  await page.goto('/');
  const sec = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Pricing', exact: true }) }).first();
  await sec.getByRole('link', { name: /compare/i }).first().click();
  await expect(page).toHaveURL(/\/pricing$/);
});

test('BIL-006 · Choosing a plan signed out opens log-in, no checkout', async ({ page }) => {
  const sent = await mockBilling(page);
  await page.goto('/pricing');
  await card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' }).click();
  await expect(page.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible();
  expect(sent).toEqual([]);
});

test('BIL-007 · Signed in Free: Free card is "Your plan"', async ({ page }) => {
  const u = await persona();
  await mockBilling(page, { checkout: false });
  await openApp(page, u);
  await page.goto('/pricing');
  await expect(card(page, 'free')).toContainText('Your plan');
  await expect(card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' })).toBeVisible();
});

test('BIL-008 · With a subscription: Manage billing / Switch to Premium, no checkout', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  const sent = await mockBilling(page);
  await openApp(page, u);
  await page.goto('/pricing');
  await expect(card(page, 'advanced').getByRole('button', { name: 'Manage billing' })).toBeVisible();
  await expect(card(page, 'premium').getByRole('button', { name: 'Switch to Premium' })).toBeVisible();
  await expect(page.getByRole('button', { name: /^(Choose|Try) / })).toHaveCount(0);
  await page.goto('/pricing?plan=premium');   // an upgrade link must not open a second checkout
  await expect(card(page, 'premium')).toBeVisible();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  expect(sent).toEqual([]);
});

test('BIL-010 · Back from a cancelled checkout', async ({ page }) => {
  await mockBilling(page, { checkout: false });
  await page.goto('/pricing?checkout=cancelled');
  const msg = page.getByText("Checkout was cancelled: you haven't been charged.");
  await expect(msg).toBeVisible();
  await page.getByRole('alert').getByRole('button', { name: /close/i }).click();
  await expect(msg).toHaveCount(0);
});

// ---------------------------------------------------------------- B · checkout dialog

test('BIL-011 · Checkout dialog contents and what it sends (box unticked)', async ({ page }) => {
  const u = await persona();
  const sent = await mockBilling(page);
  await openApp(page, u);
  await page.goto('/pricing');
  await card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' }).click();
  const d = page.getByRole('dialog', { name: 'Upgrade to Advanced' });
  await expect(d).toContainText('€2.99');
  await expect(d).toContainText('/ month');
  await expect(d).toContainText('VAT included where it applies');
  await expect(d).toContainText("You'll enter your payment details on Stripe's secure page.");
  const box = d.getByRole('checkbox', { name: 'Start my plan within the 14-day withdrawal period (optional)' });
  await expect(box).not.toBeChecked();
  await expect(d).toContainText('You can withdraw within 14 days of buying either way.');
  await expect(d.getByRole('button', { name: 'Have a discount code?' })).toBeVisible();
  await expect(d).not.toContainText('Free for the first');
  await d.getByRole('button', { name: 'Continue to payment' }).click();
  await expect(page).toHaveURL(STRIPE_URL);
  expect(sent).toEqual([{ plan: 'advanced', interval: 'month', currency: 'eur', immediate_start: false }]);
});

test('BIL-012 · Premium dialog mentions the trial', async ({ page }) => {
  const u = await persona();
  await mockBilling(page);
  await openApp(page, u);
  await page.goto('/pricing');
  await card(page, 'premium').getByRole('button', { name: 'Try Premium free for 14 days' }).click();
  const d = page.getByRole('dialog', { name: 'Upgrade to Premium' });
  await expect(d).toContainText('€7.99');
  await expect(d).toContainText("Free for the first 14 days. We'll remind you before the trial ends; cancel before then and you won't be charged.");
});

test('BIL-013/015/027 · Yearly + USD + ticked box + discount code are sent', async ({ page }) => {
  const u = await persona();
  const sent = await mockBilling(page);
  await openApp(page, u);
  await page.goto('/pricing');
  await page.getByRole('group', { name: 'Billing period' }).getByRole('button', { name: 'Yearly' }).click();
  await page.getByRole('combobox', { name: 'Currency' }).selectOption('usd');
  await card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' }).click();
  const d = page.getByRole('dialog', { name: 'Upgrade to Advanced' });
  await expect(d).toContainText('$29.99');
  await expect(d).toContainText('/ year');
  await d.getByRole('checkbox', { name: /Start my plan within the 14-day withdrawal period/ }).check();
  await d.getByRole('button', { name: 'Have a discount code?' }).click();
  const code = d.getByLabel('Discount code');
  await expect(code).toHaveAttribute('maxlength', '64');
  await expect(d).toContainText('You can also enter it on the payment page.');
  await code.fill('  TEST50 ');
  await d.getByRole('button', { name: 'Continue to payment' }).click();
  await expect(page).toHaveURL(STRIPE_URL);
  expect(sent).toEqual([{ plan: 'advanced', interval: 'year', currency: 'usd', immediate_start: true, coupon: 'TEST50' }]);
});

test('BIL-014 · Closing the dialog does nothing', async ({ page }) => {
  const u = await persona();
  const sent = await mockBilling(page);
  await openApp(page, u);
  await page.goto('/pricing');
  for (const close of [(d) => d.getByRole('button', { name: 'Cancel' }).click(), (d) => d.getByRole('button', { name: 'Close' }).click(), () => page.keyboard.press('Escape')]) {
    await card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' }).click();
    const d = page.getByRole('dialog', { name: 'Upgrade to Advanced' });
    await expect(d).toBeVisible();
    await close(d);
    await expect(d).toHaveCount(0);
  }
  expect(sent).toEqual([]);
  await expect(page).toHaveURL(/\/pricing$/);
});

test('BIL-083/094 · Checkout refused by the API: message in the dialog', async ({ page }) => {
  const u = await persona();
  await mockBilling(page, { checkout: false });   // the real API answers 503 BILLING_DISABLED (beta)
  await openApp(page, u);
  await page.goto('/pricing');
  await card(page, 'advanced').getByRole('button', { name: 'Choose Advanced' }).click();
  const d = page.getByRole('dialog', { name: 'Upgrade to Advanced' });
  await d.getByRole('button', { name: 'Continue to payment' }).click();
  await expect(d.getByRole('alert')).toContainText("Paid plans aren't on sale yet.");
  await expect(d.getByRole('button', { name: 'Continue to payment' })).toBeEnabled();
  await expect(page).toHaveURL(/\/pricing$/);
});

test('BIL-018 · Upgrade prompt opens /pricing with the Advanced checkout', async ({ page }) => {
  const u = await persona({ data: true });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await mockBilling(page);
  await openApp(page, u);
  await page.goto('/app/report');
  await openDetails(page);
  await page.getByRole('main').getByRole('link', { name: 'Upgrade to Advanced' }).first().click();
  await expect(page).toHaveURL(/\/pricing\?plan=advanced/);
  await expect(page.getByRole('dialog', { name: 'Upgrade to Advanced' })).toBeVisible();
});

test('BIL-019 · Profile menu: Free → Upgrade plan; Advanced → Manage subscription', async ({ page }) => {
  const free = await persona();
  await mockBilling(page, { checkout: false });
  await openApp(page, free);
  await page.getByRole('banner').getByRole('button', { name: free.name }).click();
  await expect(page.getByText('Free plan', { exact: true })).toBeVisible();
  await page.getByTestId('menu-plan').filter({ hasText: 'Upgrade plan' }).click();
  await expect(page).toHaveURL(/\/pricing$/);

  const paid = await persona();
  subscribe(paid);
  await page.context().clearCookies();
  await openApp(page, paid);
  await page.getByRole('banner').getByRole('button', { name: paid.name }).click();
  await expect(page.getByText('Advanced plan', { exact: true })).toBeVisible();
  await page.getByTestId('menu-plan').filter({ hasText: 'Manage subscription' }).click();
  await expect(page).toHaveURL(/\/settings\/subscription$/);
});

// ---------------------------------------------------------------- C · return page, plan roles

test('BIL-020 · Return page: active plan → "Welcome to Advanced!" and features on', async ({ page }) => {
  const u = await persona();
  expect((await entitlements(u)).plan).toBe('free');
  subscribe(u, { plan: 'advanced' });
  expect((await entitlements(u)).plan).toBe('advanced');
  await openApp(page, u);
  await page.goto('/billing/success?session_id=cs_test_e2e');
  await expect(page.getByRole('heading', { name: 'Welcome to Advanced!' })).toBeVisible({ timeout: 12_000 });
  const [h, header] = [await page.getByRole('heading', { name: 'Welcome to Advanced!' }).boundingBox(), await page.locator('#header').boundingBox()];
  expect(h.y, 'heading below the fixed header (B-100)').toBeGreaterThanOrEqual(header.y + header.height);
  await expect(page.getByText('Your plan is active. Everything it includes is ready to use.')).toBeVisible();
  await page.getByRole('link', { name: 'Go to CoreSync' }).click();
  await expect(page).toHaveURL(/\/app(\/|$)/);
});

test('BIL-050 · Return page for a Premium trial', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'premium', status: 'trialing', trialDays: 14 });
  expect((await entitlements(u)).plan).toBe('premium');
  await openApp(page, u);
  await page.goto('/billing/success?session_id=cs_test_e2e');
  await expect(page.getByRole('heading', { name: 'Welcome to Premium!' })).toBeVisible({ timeout: 12_000 });
  await expect(page.getByText("Your free trial has started. We'll remind you before it ends.")).toBeVisible();
  expect(py(`print(db.billing_customers.find_one({'_id': ${JSON.stringify(u.id)}})['trial_used'])`)).toBe('True');
});

test('BIL-025 · The return page grants nothing on its own', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/billing/success?session_id=cs_test_fake');
  await expect(page.getByText('Confirming your payment…')).toBeVisible();
  await expect(page.getByText(/We've got your payment and are activating your plan\./)).toBeVisible({ timeout: 15_000 });
  await page.getByRole('link', { name: 'Open Settings › Subscription' }).click();
  await expect(page).toHaveURL(/\/settings\/subscription$/);
  expect((await entitlements(u)).plan).toBe('free');
});

test('BIL-042 · Subscription ends → Free, inbox notice, data kept', async () => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  for (let i = 0; i < 12; i++) await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: `V${i}`, weight: 3, color: '#1565c0', custom: true } });
  subscribe(u, { plan: 'advanced', status: 'canceled' });
  expect((await entitlements(u)).plan).toBe('free');
  expect(JSON.stringify(await inbox(u))).toMatch(/ROLE_CHANGED/);
  const values = await api('GET', `/users/${u.id}/values`, { token: u.token });
  expect((values.items || values).length).toBe(12);
});

test('BIL-045/046 · Plan change moves the role (Advanced → Premium → Advanced)', async () => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  subscribe(u, { plan: 'premium' });
  expect((await entitlements(u)).plan).toBe('premium');
  const live = () => JSON.parse(py(`print(json.dumps(sorted(d['role'] for d in db.role_assignments.find({'user_id': ${JSON.stringify(u.id)}, 'active': True, 'source': 'billing'}))))`));
  expect(live()).toEqual(['premium']);
  subscribe(u, { plan: 'advanced' });
  expect((await entitlements(u)).plan).toBe('advanced');
  expect(live()).toEqual(['advanced']);
});

test('BIL-061 · Payment due keeps the plan (grace)', async () => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  subscribe(u, { plan: 'advanced', status: 'past_due' });
  expect((await entitlements(u)).plan).toBe('advanced');
});

test('BIL-063 · An unpaid renewal holds the plan only 3 days past the paid period', async () => {
  const u = await persona();
  // Renewed 5 days ago, renewal invoice still open: paid until 5 days ago, + 3 days grace = ended 2 days ago.
  subscribe(u, { plan: 'advanced', startDaysAgo: 5, invoice: { status: 'open', amount_due: 299, billing_reason: 'subscription_cycle' } });
  expect((await entitlements(u)).plan).toBe('free');
  const fresh = await persona();
  subscribe(fresh, { plan: 'advanced', startDaysAgo: 1, invoice: { status: 'open', amount_due: 299, billing_reason: 'subscription_cycle' } });
  expect((await entitlements(fresh)).plan).toBe('advanced');
});

test('BIL-082 · A plan given by hand is never touched by billing', async () => {
  const u = await persona({ plan: 'advanced' });   // manual grant
  subscribe(u, { plan: 'advanced' });
  subscribe(u, { plan: 'advanced', status: 'canceled' });
  expect((await entitlements(u)).plan).toBe('advanced');
  expect(py(`print(db.role_assignments.find_one({'user_id': ${JSON.stringify(u.id)}, 'role': 'advanced', 'active': True})['source'])`)).toBe('manual');
});

// ---------------------------------------------------------------- D · Settings › Subscription

test('BIL-030 · Settings › Subscription, Free account', async ({ page }) => {
  const u = await persona();
  await mockBilling(page, { checkout: false });
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText('Free');
  await expect(s.getByTestId('upgrade-pitch')).toHaveText('Advanced and Premium give you more values, report comparisons and AI help. Premium starts with a 14-day free trial.');
  await expect(s.getByRole('button', { name: 'Manage billing' })).toHaveCount(0);
  await s.getByRole('link', { name: 'Upgrade your plan' }).click();
  await expect(page).toHaveURL(/\/pricing$/);
});

test('BIL-031/094 · Active subscription; Manage billing refused while billing is off', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  await mockBilling(page, { checkout: false });   // the page thinks it's on sale; the API (BILLING_ENABLED off) refuses
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText('Advanced');
  await expect(s).toContainText('Active');
  await expect(s).toContainText('€2.99 a month');
  await expect(s).toContainText(/Renews on .+\./);
  await expect(s.getByTestId('upgrade-pitch')).toHaveCount(0);
  await expect(s.getByRole('link', { name: 'Compare plans' })).toHaveAttribute('href', '/pricing');
  await expect(s).toContainText("Manage billing opens Stripe's secure page");
  await s.getByRole('button', { name: 'Manage billing' }).click();
  await expect(s.getByRole('alert')).toContainText("Paid plans aren't on sale yet.");
  await expect(s.getByRole('button', { name: 'Manage billing' })).toBeEnabled();
});

test('BIL-032 · Trial', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'premium', status: 'trialing', trialDays: 14 });
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText('Premium');
  await expect(s).toContainText('Free trial');
  await expect(s).toContainText('€7.99 a month');
  await expect(s).toContainText(/Free trial until .+; then the plan continues as paid\./);
});

test('BIL-053 · Trial cancelled', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'premium', status: 'trialing', trialDays: 14, cancel: true });
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText(/Free trial until .+; it won't continue after that\./);
});

test('BIL-033 · Cancelled, still running', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'advanced', cancel: true });
  expect((await entitlements(u)).plan).toBe('advanced');
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText('Active');
  await expect(s).toContainText(/Cancelled: your plan ends on .+\. You can resume it in Manage billing\./);
});

test('BIL-034 · Payment due banner', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  subscribe(u, { plan: 'advanced', status: 'past_due' });
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s.getByTestId('past-due-banner')).toContainText(/Your last payment didn't go through\. Update your payment method by .+ to keep your plan\./);
  await expect(s).toContainText('Payment due');
  await expect(s).toContainText(/Your plan stays on until .+ while we retry the payment\./);
});

test('BIL-035 · Ended', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  subscribe(u, { plan: 'advanced', status: 'canceled' });
  await mockBilling(page, { checkout: false });
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText('Free');
  await expect(s).toContainText('Cancelled');
  await expect(s).toContainText('Your paid plan has ended.');
  await expect(s.getByTestId('upgrade-pitch')).toBeVisible();
  await expect(s.getByRole('link', { name: 'Upgrade your plan' })).toBeVisible();
  await expect(s.getByRole('button', { name: 'Manage billing' })).toBeVisible();
});

test('BIL-036 · Active in Stripe, plan not on yet: "being activated"', async ({ page }) => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  py(`db.role_assignments.update_many({'user_id': ${JSON.stringify(u.id)}, 'source': 'billing'}, {'$set': {'expires_at': datetime.datetime(2000, 1, 1)}})`);
  await openApp(page, u);
  const s = await subscriptionTab(page);
  await expect(s).toContainText('Your plan is being activated; this can take a minute.');
});

test('BIL-037 · Subscription page in Spanish', async ({ page }) => {
  const u = await persona({ language: 'es' });
  subscribe(u, { plan: 'advanced' });
  await openApp(page, u);
  await page.goto('/settings/subscription');
  const s = page.locator('section[aria-labelledby="subscription-title"]');
  await expect(s).toContainText('2,99 €');
  await expect(s).not.toContainText('Renews on');
  await expectNoRawKeys(page);
});

// ---------------------------------------------------------------- H · emails (sent as the webhook job sends them)

function sendBillingEmail(u, kind) {
  py(`from app_factory import create_app
from billing import emails, service
ctx = create_app().app_context(); ctx.push()
sub = service.current_subscription(db, ${JSON.stringify(u.id)})
inv = {'amount_paid': sub['amount'], 'amount_due': sub['amount'], 'currency': 'eur', 'hosted_invoice_url': 'https://invoice.stripe.com/i/e2e',
       'next_payment_attempt': int(datetime.datetime.now().timestamp()) + 3 * 86400}
{'receipt': lambda: emails.receipt(db, sub, inv), 'failed': lambda: emails.payment_failed(db, sub, inv),
 'trial': lambda: emails.trial_ending(db, sub)}[${JSON.stringify(kind)}]()`);
}

test('BIL-070 · Receipt email', async () => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  sendBillingEmail(u, 'receipt');
  const m = await waitForEmail(u.email, { subject: /^Your CoreSync receipt$/ });
  expect(m.text).toContain('Thanks for your payment of €2.99 for the Advanced plan.');
  expect(m.text).toMatch(/Your plan renews on .+\./);
  expect(m.text).toContain('View invoice: https://invoice.stripe.com/i/e2e');
  expect(m.text).toMatch(/Manage subscription: \S+\/settings\/subscription/);
});

test('BIL-061 · Failed payment email', async () => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  subscribe(u, { plan: 'advanced', status: 'past_due' });
  sendBillingEmail(u, 'failed');
  const m = await waitForEmail(u.email, { subject: /^Your CoreSync payment didn't go through$/ });
  expect(m.text).toContain('We couldn\'t take the €2.99 payment for your Advanced plan.');
  expect(m.text).toMatch(/We'll try again on .+\. Your plan stays on meanwhile, until .+ at the latest\./);
  expect(m.text).toMatch(/Update payment method: \S+\/settings\/subscription/);
});

test('BIL-051 · Trial ending email', async () => {
  const u = await persona();
  subscribe(u, { plan: 'premium', status: 'trialing', trialDays: 14 });
  sendBillingEmail(u, 'trial');
  const m = await waitForEmail(u.email, { subject: /^Your CoreSync Premium trial ends soon$/ });
  expect(m.text).toMatch(/Your free Premium trial ends on .+\./);
  expect(m.text).toContain('at €7.99');
});

test('BIL-071 · Billing email in Spanish', async () => {
  const u = await persona({ language: 'es' });
  subscribe(u, { plan: 'advanced' });
  sendBillingEmail(u, 'receipt');
  const m = await waitForEmail(u.email, { subject: /^Tu\ recibo\ de\ CoreSync$/ });
  expect(m.text).toMatch(/2,99\s€/);   // a non-breaking space
});

test('BIL-072 · Receipt arrives with email notifications off', async () => {
  const u = await persona();
  // A spam complaint unsubscribes the user from every non-transactional category (email_delivery/complaints.py).
  py(`db.users.update_one({'_id': ${JSON.stringify(u.id)}}, {'$set': {'subscribed_to_news': False, 'email_complained_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None)}})`);
  subscribe(u, { plan: 'advanced' });
  sendBillingEmail(u, 'receipt');
  await waitForEmail(u.email, { subject: /^Your CoreSync receipt$/ });
});

// ---------------------------------------------------------------- I · account and API safety

test('BIL-081 · Account deletion stops while the subscription can\'t be cancelled', async () => {
  const u = await persona();
  subscribe(u, { plan: 'advanced' });
  const r = await raw('DELETE', `/users/${u.id}`, { token: u.token, body: { password: u.password } });
  expect(r.status, JSON.stringify(r.body)).toBe(503);
  expect(r.body.code).toBe('BILLING_UNAVAILABLE');
  expect(r.body.message || r.body.error).toMatch(/We couldn't cancel your subscription just now, so your account wasn't deleted\./);
  expect((await raw('GET', `/users/${u.id}/subscription`, { token: u.token })).status).toBe(200);
});

test('BIL-084 · Someone else\'s subscription is refused', async () => {
  const [a, b] = [await persona(), await persona()];
  subscribe(b, { plan: 'advanced' });
  const r = await raw('GET', `/users/${b.id}/subscription`, { token: a.token });
  expect(r.status).toBe(403);
  expect(JSON.stringify(r.body)).not.toMatch(/advanced/);
  expect((await raw('GET', `/users/${b.id}/subscription`)).status).toBe(401);
  const own = await raw('GET', `/users/${b.id}/subscription`, { token: b.token });
  expect(own.body).toMatchObject({ status: 'active', plan: 'advanced', interval: 'month', amount: 299, currency: 'eur', role_active: true, has_billing_account: true });
  expect(own.headers.get('cache-control')).toBe('no-store');
});

test('BIL-085 · Webhook without a valid signature is refused', async () => {
  const u = await persona();
  const evt = JSON.stringify({ id: 'evt_e2e_fake', type: 'customer.subscription.updated', data: { object: { id: `sub_e2e_${u.id}` } } });
  for (const headers of [{}, { 'Stripe-Signature': `t=${Math.floor(Date.now() / 1000)},v1=deadbeef` }]) {
    const r = await raw('POST', '/billing/webhook', { body: evt, headers });
    expect(r.status).toBe(400);
    expect(r.body.code).toBe('INVALID_SIGNATURE');
  }
  expect(py(`print(db.billing_events.count_documents({'_id': 'evt_e2e_fake'}))`)).toBe('0');
  expect((await entitlements(u)).plan).toBe('free');
});

test('BIL-094 · Billing API refuses to sell during the beta (BILLING_DISABLED), sign-in still checked first', async () => {
  const u = await persona();
  expect((await raw('POST', '/billing/checkout-session', { body: { plan: 'advanced', interval: 'month' } })).status).toBe(401);
  expect((await raw('POST', '/billing/portal-session')).status).toBe(401);
  for (const body of [{ plan: 'advanced', interval: 'month' }, { plan: 'gold', interval: 'week' }, { plan: 'advanced', interval: 'month', role: 'admin' }]) {
    const r = await raw('POST', '/billing/checkout-session', { token: u.token, body });
    expect(r.status, JSON.stringify(body)).toBe(503);
    expect(r.body.code).toBe('BILLING_DISABLED');
    expect(r.body.message).toBe("Paid plans aren't on sale yet.");
  }
  const portal = await raw('POST', '/billing/portal-session', { token: u.token });
  expect([portal.status, portal.body.code]).toEqual([503, 'BILLING_DISABLED']);
  const plans = (await raw('GET', '/billing/plans')).body;
  expect([plans.enabled, plans.available]).toEqual([false, false]);
});

// ---------------------------------------------------------------- J · beta: shown, not sold (no mocks)

async function dashed(locator) {
  return locator.evaluate((el) => { const cs = getComputedStyle(el); return [cs.borderLeftStyle, cs.borderLeftColor]; });
}

test('BIL-090 · Plans page in the beta: prices, dashed paid plans, "Coming soon!", no buttons', async ({ page }) => {
  const u = await persona();   // no mocks: the real API, BILLING_ENABLED off, nothing synced to Stripe
  await openApp(page, u);
  await page.goto('/pricing?plan=advanced');
  await expect(page.getByText("Paid plans aren't on sale yet. Start free today.")).toBeVisible();
  await expect(card(page, 'free')).toContainText('Your plan');
  await expect(card(page, 'free')).not.toContainText('Coming soon!');
  const free = await dashed(card(page, 'free'));
  for (const id of ['advanced', 'premium']) {
    await expect(card(page, id)).toContainText(id === 'advanced' ? '€2.99' : '€7.99');
    await expect(card(page, id).getByText('Coming soon!')).toBeVisible();
    await expect(card(page, id).getByRole('button')).toHaveCount(0);
    const [style, color] = await dashed(card(page, id));
    expect(style).toBe('dashed');
    expect(color).not.toBe(free[1]);
    expect(await card(page, id).getByText('Coming soon!').evaluate((el) => [getComputedStyle(el).color, getComputedStyle(el).textAlign])).toEqual([color, 'center']);
  }
  expect((await dashed(card(page, 'free')))[0]).not.toBe('dashed');
  await page.getByRole('group', { name: 'Billing period' }).getByRole('button', { name: 'Yearly' }).click();
  await expect(card(page, 'premium')).toContainText('€79.99');
  const table = page.getByRole('table', { name: 'Compare plans' });
  await expect(table.getByRole('columnheader')).toHaveText(['Feature', 'Free', 'AdvancedComing soon!', 'PremiumComing soon!']);
  expect((await dashed(table.getByRole('columnheader', { name: /^Advanced/ })))[0]).toBe('dashed');
  await expect(page.getByRole('dialog')).toHaveCount(0);           // ?plan= opens nothing
  await expectNoRawKeys(page);
});

test('BIL-091 · Landing pricing in the beta: paid cards dashed with "Coming soon!"', async ({ page }) => {
  await page.goto('/#pricing');
  const sec = page.locator('#pricing');
  for (const id of ['advanced', 'premium']) {
    await expect(sec.getByTestId(`plan-${id}`).getByText('Coming soon!')).toBeVisible();
    expect((await dashed(sec.getByTestId(`plan-${id}`)))[0]).toBe('dashed');
  }
  await expect(sec.getByTestId('plan-free').getByText('Coming soon!')).toHaveCount(0);
  await expect(sec.getByTestId('plan-free')).toContainText('Goal and action ideas, community and chat');
  await expect(sec.getByTestId('plan-free')).toContainText('3 AI drafts a day');
  await expect(sec.getByTestId('plan-advanced')).toContainText('10 AI drafts a day');
  await expect(sec.getByTestId('plan-premium')).toContainText('AI coach: up to 30 drafts a day');
});

test('BIL-092 · No upgrade button anywhere in the beta', async ({ page }) => {
  const u = await persona({ data: true });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await expect(page.getByText('Free plan', { exact: true })).toBeVisible();
  await expect(page.getByText('Upgrade plan')).toHaveCount(0);
  await page.keyboard.press('Escape');
  const s = await subscriptionTab(page);
  await expect(s.getByTestId('upgrade-pitch')).toHaveText('Advanced and Premium are coming soon: more values, an automatic weekly report, report comparisons and more AI drafts.');
  await expect(s.getByRole('link', { name: 'Upgrade your plan' })).toHaveCount(0);
  await expect(s.getByRole('button', { name: 'Manage billing' })).toHaveCount(0);
  await expect(s.getByRole('link', { name: 'Compare plans' })).toHaveAttribute('href', '/pricing');
  for (const path of ['/app/report', '/app/report/history']) {
    await page.goto(path);
    if (path === '/app/report') await openDetails(page);
    await expect(page.getByRole('main').getByRole('note').first()).toContainText(/available on Advanced\./);
    await expect(page.getByRole('main').getByRole('link', { name: /^Upgrade to / })).toHaveCount(0);
    await expect(page.getByRole('main').getByRole('link', { name: 'See what each plan includes' }).first()).toBeVisible();
  }
});

for (const [language, soon, pitch] of [['es', '¡Próximamente!', 'llegarán pronto'], ['ru', 'Скоро!', 'скоро появятся']]) {
  test(`BIL-093 · Beta texts in ${language}`, async ({ page }) => {
    const u = await persona({ language });
    await openApp(page, u);
    await page.goto('/pricing');
    await expect(page.getByTestId('pricing-advanced').getByText(soon)).toBeVisible();
    await expect(page.getByRole('table').getByText(soon)).toHaveCount(2);
    await expectNoRawKeys(page);
    await page.goto('/settings/subscription');
    const s = page.locator('section[aria-labelledby="subscription-title"]');
    await expect(s.getByTestId('upgrade-pitch')).toContainText(pitch);
    await expectNoRawKeys(page);
  });
}
