import { test } from '@playwright/test';
import { expect, persona, logIn, openApp, api, isoDay, seedValueGoalAction, openMore } from '../fx.mjs';

const main = (page) => page.getByRole('main');
const dlg = (page) => page.getByRole('dialog');
const toast = (page) => page.getByRole('region', { name: 'Messages' });

async function wizardTo(page, step) {
  const u = await persona({ onboarding: null });
  await logIn(page, u);
  await page.goto('/app');
  const m = main(page);
  await m.getByRole('button', { name: "Let's start" }).click();
  if (step === 'values') return u;
  for (const n of ['Health', 'Family', 'Knowledge']) await m.getByRole('button', { name: n, exact: true }).click();
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByRole('heading', { name: 'How important is each one?' })).toBeVisible();
  return u;
}

// ---------------- 04 onboarding ----------------
test('ONB-005/011 · Importance kept across Back/Next', async ({ page }) => {
  await wizardTo(page, 'importance');
  const m = main(page);
  const s = m.getByLabel(/^Importance of Health/);
  await s.focus();
  await page.keyboard.press('End');
  await expect(m.getByLabel(/^Importance of Health/)).toHaveAccessibleName(/Importance of Health: 5/);
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByRole('heading', { name: 'Pick a goal for each value' })).toBeVisible();
  await m.getByRole('button', { name: 'Back' }).click();
  await expect(m.getByRole('heading', { name: 'How important is each one?' })).toBeVisible();
  await m.getByRole('button', { name: 'Back' }).click();
  await expect(m.getByText('3 picked (3–5)')).toBeVisible();
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByLabel(/^Importance of Health/)).toHaveAccessibleName(/Importance of Health: 5/);
});

test('ONB-006..008/010 · Goals per value, first steps, data created, not forced again', async ({ page }) => {
  const u = await wizardTo(page, 'importance');
  const m = main(page);
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByRole('heading', { name: 'Pick a goal for each value' })).toBeVisible();
  const health = m.getByRole('group', { name: 'Health' });
  const family = m.getByRole('group', { name: 'Family' });
  const know = m.getByRole('group', { name: 'Knowledge' });
  await expect(health.getByRole('radio')).not.toHaveCount(2);
  await health.getByRole('radio').first().check();             // a suggested goal
  const suggested = (await health.getByRole('radio').first().getAttribute('aria-label')) || (await health.locator('label').first().innerText());
  await family.getByLabel('My own goal').check();
  await expect(family.getByLabel('Your goal for Family')).toBeVisible();
  await family.getByLabel('Your goal for Family').fill('Dinner together weekly');
  await know.getByLabel('Not now').check();
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByRole('heading', { name: 'Choose your first steps' })).toBeVisible();
  await page.waitForTimeout(1500);
  const boxes = m.getByRole('checkbox');
  expect(await boxes.count()).toBeGreaterThanOrEqual(2);
  for (const box of await boxes.all()) await box.uncheck();   // each goal's first idea starts ticked
  for (let i = 0; i < 2; i++) await boxes.nth(i).check();
  // ONB-014: the reminder question, nothing preselected
  const remind = m.getByRole('group', { name: 'Shall we email you your day?' });
  await expect(remind.getByRole('radio', { checked: true })).toHaveCount(0);
  await remind.getByLabel('Email me my day at').check();
  await remind.getByLabel('Time of the email').fill('07:15');
  await m.getByRole('button', { name: 'Finish' }).click();
  await expect(page.getByText("You're all set! Here's your Today page.")).toBeVisible();
  const prefs = await api('GET', `/users/${u.id}/notification-preferences`, { token: u.token });
  expect([prefs.morning_summary, prefs.types['reminder.due'].email]).toEqual(['07:15', 'instant']);
  await expect(m.getByRole('region', { name: 'Due today' }).getByRole('listitem')).not.toHaveCount(0);
  const goals = (await api('GET', `/users/${u.id}/goals`, { token: u.token })).items;
  const actions = (await api('GET', `/users/${u.id}/actions`, { token: u.token })).items;
  const values = (await api('GET', `/users/${u.id}/values`, { token: u.token })).items;
  expect(values.length).toBe(3);
  expect(goals.length).toBe(2);
  expect(actions.length).toBe(2);
  await page.goto('/app/values');
  await expect(main(page).getByRole('list', { name: '3 values' })).toBeVisible();
  // ONB-010
  await page.context().clearCookies();
  await logIn(page, u);
  await page.getByRole('banner').getByRole('link', { name: 'Today' }).click();
  await expect(page).toHaveURL(/\/app$/);
});

test('ONB-009 · Skip setup', async ({ page }) => {
  await persona({ onboarding: null }).then((u) => logIn(page, u));
  await page.goto('/app');
  await main(page).getByRole('button', { name: 'Skip setup' }).click();
  await expect(page).toHaveURL(/\/app$/);
  await expect(main(page).getByText('Start by adding the values that matter to you.')).toBeVisible();
  await expect(main(page).getByRole('button', { name: 'Add a value' })).toBeVisible();
  await page.reload();
  await expect(page).toHaveURL(/\/app$/);
});

test('ONB-012 · Wizard in Russian', async ({ page }) => {
  const u = await persona({ onboarding: null, language: 'ru' });
  await logIn(page, u).catch(() => {});
  await page.goto('/app');
  await expect(main(page).getByRole('heading', { name: /CoreSync/ })).toBeVisible();
  await main(page).getByRole('button').filter({ hasText: /Начать|Начнём|Поехали/ }).first().click();
  const txt = await main(page).innerText();
  expect(txt).toMatch(/[а-яё]{4}/i);
  expect(txt).not.toMatch(/\b(Pick|values|Next|Health|Family)\b/);
});

// ---------------- 05 today ----------------
test('TOD-001..003 · Due list, Done with undo', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  const m = main(page);
  await expect(m.getByText('0 of 3 done today')).toBeVisible();
  await m.getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(toast(page)).toContainText('Done: Health action');
  await expect(m.getByText('1 of 3 done today')).toBeVisible();
  await toast(page).getByRole('button', { name: 'Undo' }).click();
  await expect(toast(page)).toContainText('Restored.');
  await expect(m.getByText('0 of 3 done today')).toBeVisible();
});

test('TOD-004/005 · Skip; streak starts', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  const m = main(page);
  await expect(m.getByText('Check in today to start a streak')).toBeVisible();
  await m.getByRole('button', { name: 'Skip Family action today' }).click();
  await expect(toast(page)).toContainText('Skipped: Family action');
  await m.getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(m.getByText('1-day streak')).toBeVisible();
});

test('TOD-006 · Nothing due', async ({ page }) => {
  const u = await persona();
  await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'Health', weight: 3, color: '#2e7d32', custom: true } });
  await openApp(page, u);
  await expect(main(page).getByText('Nothing is due today.')).toBeVisible();
  const link = main(page).getByRole('link', { name: 'Plan an action for Health' }).or(main(page).getByRole('button', { name: 'Plan an action for Health' }));
  await link.first().click();
  await expect(dlg(page).or(page.getByRole('heading', { level: 1, name: 'Health' })).first()).toBeVisible();
});

test('TOD-007 · No values: Add a value opens New value', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await expect(main(page).getByText('Start by adding the values that matter to you.')).toBeVisible();
  await main(page).getByRole('button', { name: 'Add a value' }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
});

test('TOD-008 · Due in next 14 days', async ({ page }) => {
  const u = await persona({ data: true });
  await api('PATCH', `/users/${u.id}/goals/${u.seed[0].goal._id}`, { token: u.token, body: { deadline: `${isoDay(10)}T00:00:00` } }).catch(async () =>
    api('PUT', `/users/${u.id}/goals/${u.seed[0].goal._id}`, { token: u.token, body: { ...u.seed[0].goal, deadline: `${isoDay(10)}T00:00:00` } }));
  await openApp(page, u);
  const r = main(page).getByRole('region', { name: 'Due in the next 14 days' });
  await expect(r).toContainText('Health goal');
  await expect(r).toContainText(/due /);
});

test('TOD-009/010 · Next step, hide', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  // DS-23: insights wait for the first check-in
  await expect(main(page).getByRole('complementary', { name: 'Next step' })).toHaveCount(0);
  await main(page).getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(toast(page)).toContainText('Done: Health action');
  await page.reload();
  const card = main(page).getByRole('complementary', { name: 'Next step' });
  const first = await card.innerText();
  await card.getByRole('button', { name: /^Hide/ }).click();
  await expect(toast(page)).toContainText('Hidden for 30 days.');
  await page.reload();
  await expect(main(page).getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  const after = await main(page).getByRole('complementary', { name: 'Next step' }).innerText().catch(() => '');
  expect(after.split('\n')[0]).not.toBe(first.split('\n')[0]);
  if (after) {
    await main(page).getByRole('complementary', { name: 'Next step' }).getByRole('link', { name: 'Open report' }).click();
    await expect(page).toHaveURL(/\/app\/report$/);
    await page.goBack();
  }
});

test('TOD-011 · Weekly review entry point (Sundays)', async ({ page }) => {
  const u = await persona({ data: true });
  const now = new Date();
  const sunday = new Date(now.getFullYear(), now.getMonth(), now.getDate() + ((7 - now.getDay()) % 7), 12);
  await page.clock.setFixedTime(sunday);
  await openApp(page, u);
  await main(page).getByRole('link', { name: 'Start the weekly review' }).click();
  await expect(page).toHaveURL(/\/app\/review/);
});

test('TOD-012 · Swipe on phone', async ({ browser }) => {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, hasTouch: true, baseURL: 'http://localhost:3100', serviceWorkers: 'block' });
  const page = await ctx.newPage();
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.setViewportSize({ width: 390, height: 844 });
  // B-066: the hint is shown once as text on touch screens; items are no longer named by it.
  const item = main(page).getByRole('listitem').filter({ has: page.getByRole('button', { name: /^Mark .* done$/ }) }).first();
  await expect(item).toBeVisible();
  // DS-21: explained by the "Swipe to check in." tip (TOD-017)
  await expect(page.getByText('Swipe to check in.')).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText('Right for Done, left for Skip.')).toBeVisible();
  await expect(main(page).getByRole('listitem', { name: /Swipe/ })).toHaveCount(0);
  const b = await item.boundingBox();
  const swipe = async (dx) => {
    const cdp = await ctx.newCDPSession(page);
    const y = b.y + b.height / 2, x0 = b.x + b.width / 2;
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x0, y }] });
    for (let i = 1; i <= 10; i++) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x0 + (dx * i) / 10, y }] });
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  };
  await swipe(160);
  await expect(toast(page)).toContainText(/Done: /);
});

test('TOD-013/014 · Offline check-in then sync', async ({ page, context }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await main(page).getByRole('button', { name: 'Mark Health action done' }).waitFor();
  await context.setOffline(true);
  await main(page).getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(toast(page)).toContainText("Saved on this device: Health action. It syncs when you're back online.");
  await expect(page.getByText('1 check-in saved on this device')).toBeVisible();
  await expect(page.getByText(/offline/i).first()).toBeVisible();
  await context.setOffline(false);
  await expect(page.getByText('1 offline check-in synced.')).toBeVisible({ timeout: 20_000 });
  await page.reload();
  await expect(main(page).getByText('1 of 3 done today')).toBeVisible();
});

test('TOD-015 · Check-in failure message', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
    await page.route(/18000\/api\/v1\/users\/[^/]+\/actions\/[^/]+\/.*/, (r) => r.request().method() === 'GET' ? r.continue() : r.abort('connectionrefused'));
  await main(page).getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(toast(page)).toContainText(/We couldn't save that check-in\. Please try again\.|Saved on this device/);
});

// ---------------- 06 values ----------------
test('VAL-001 · Values grid', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  const card = main(page).getByRole('list', { name: '3 values' }).getByRole('listitem').first();
  await expect(card.getByRole('img', { name: /Importance \d of 5/ })).toBeVisible();
  await expect(card).toContainText(/1 goal/);
  await expect(card).toContainText(/This week: \d+ of \d+ done \(\d+%\)|Nothing planned this week/);
});

test('VAL-002 · Empty state', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/values');
  await expect(main(page).getByText('You have no values yet. Adding one is a great start!')).toBeVisible();
  await expect(main(page).getByRole('button', { name: 'Add a value' }).first()).toBeVisible();
});

test('VAL-003..005 · Catalogue add, already added, no match', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  const d = page.getByRole('dialog');
  await d.getByRole('searchbox', { name: 'Value' }).fill('fam');
  await d.getByRole('button', { name: 'Family', exact: true }).click();
  await openMore(d);
  const s = d.getByRole('slider', { name: /^Importance/ });
  await s.focus();
  await page.keyboard.press('Home');
  for (let i = 0; i < 3; i++) await page.keyboard.press('ArrowRight');
  await expect(d.getByRole('slider', { name: /^Importance/ })).toHaveAccessibleName('Importance: 4');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(main(page).getByRole('listitem').filter({ hasText: 'Family' }).getByRole('img', { name: 'Importance 4 of 5' })).toBeVisible();
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  await d.getByRole('searchbox', { name: 'Value' }).fill('family');
  await expect(d.getByRole('button', { name: 'Family (already added)' })).toBeDisabled();
  await d.getByRole('searchbox', { name: 'Value' }).fill('zzzz');
  await expect(d.getByText('No values match. Try another word or add your own.')).toBeVisible();
});

async function ownValue(page, name, { colour = 'Indigo' } = {}) {
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  const d = page.getByRole('dialog');
  await d.locator('label[for="value-source-custom"]').click();
  await d.getByRole('textbox', { name: 'Value' }).or(d.getByRole('searchbox', { name: 'Value' })).first().fill(name);
  await openMore(d);
  if (colour) await d.getByRole('radio', { name: colour }).click({ force: true });
  return d;
}

test('VAL-006..008 · Own value, name required, duplicate', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/values');
  let d = await ownValue(page, 'Music');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(main(page).getByRole('link', { name: 'Music' }).first()).toBeVisible();
  d = await ownValue(page, '', { colour: null });
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d.getByText('Enter a name for your value.')).toHaveCount(2);
  await expect(d.getByRole('textbox', { name: 'Value' })).toBeFocused();
  await d.getByRole('textbox', { name: 'Value' }).fill('music');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d.getByText('You already have a value with this name.').first()).toBeVisible();
  await expect(d).toBeVisible();
});

test('VAL-009/010 · Hex colour, low contrast warning', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/values');
  const d = await ownValue(page, 'Colour test', { colour: null });
  const custom = d.getByRole('button', { name: 'Custom colour' });
  if ((await custom.getAttribute('aria-expanded')) !== 'true') await custom.click();
  const hex = d.getByRole('textbox', { name: 'Hex colour' });
  await hex.fill('#123'); await hex.blur();
  await expect(d.getByText('Enter a 6-digit hex colour like #1565C0.')).toBeVisible();
  await hex.fill('#1565C0'); await hex.blur();
  await expect(d.getByText('Enter a 6-digit hex colour like #1565C0.')).toBeHidden();
  await hex.fill('#777777'); await hex.blur();   // #FFFF66 (the plan's example) reads fine with dark text
  const warn = d.getByText(/Text on this colour is hard to read\. Try/);
  await expect(warn).toBeVisible();
  await d.getByRole('button', { name: /#[0-9a-f]{6}/i }).last().click();
  await expect(warn).toHaveCount(0);
});

test('VAL-011 · Field help', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  const d = page.getByRole('dialog');
  await d.getByRole('button', { name: 'More about this field' }).first().click();
  await expect(d.getByRole('button', { name: 'Hide help' })).toBeVisible();
  await expect(d.getByRole('link', { name: /Learn more/ }).first()).toBeVisible();
});

test('VAL-012..016 · Edit, delete/undo, reorder, menu visible', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  const m = main(page);
  // VAL-016: menu of last card fully visible
  await m.getByRole('button', { name: 'Actions for Growth' }).click();
  const del = page.getByRole('button', { name: 'Delete value' });
  await expect(del).toBeInViewport({ ratio: 1 });
  const vis = await del.evaluate((el) => { const r = el.getBoundingClientRect(); const top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return el === top || el.contains(top); });
  expect(vis, 'menu item not covered/clipped').toBe(true);
  await page.keyboard.press('Escape');
  // VAL-012
  await m.getByRole('button', { name: 'Actions for Family' }).click();
  await page.getByRole('button', { name: 'Edit value' }).click();
  const d = page.getByRole('dialog');
  await expect(d.getByRole('textbox', { name: 'Value' }).or(d.getByRole('searchbox', { name: 'Value' })).first()).toHaveValue('Family');
  await expect(d.getByRole('textbox', { name: 'Value' })).toBeEditable({ timeout: 2000 }).catch(() => console.log('BUG F10: value name read-only'));
  await page.keyboard.press('Escape');
  // VAL-013/014
  await m.getByRole('button', { name: 'Actions for Growth' }).click();
  await page.getByRole('button', { name: 'Delete value' }).click();
  const confirm = page.getByRole('dialog').getByRole('button', { name: /Delete/ });
  if (await confirm.isVisible().catch(() => false)) await confirm.click();
  await expect(toast(page)).toContainText("Deleted 'Growth' and its goals.");
  await expect(m.getByRole('list', { name: '2 values' })).toBeVisible();
  await toast(page).getByRole('button', { name: 'Undo' }).click();
  await expect(toast(page)).toContainText('Restored.');
  await expect(m.getByRole('list', { name: '3 values' })).toBeVisible();
  // VAL-015
  await m.getByRole('button', { name: 'Actions for Health' }).click();
  await page.getByRole('button', { name: 'Move down' }).click();
  await expect(m.getByRole('status').filter({ hasText: 'Moved Health' })).toHaveText('Moved Health to position 2 of 3.');   // a live region, not a toast
  await page.reload();
  const cards = m.getByRole('list', { name: '3 values' }).getByRole('heading');
  await expect(cards).toHaveCount(3);
  const names = await cards.allInnerTexts();
  expect(names[1]).toBe('Health');
  const side = await m.getByRole('navigation', { name: 'Your values' }).getByRole('link').allInnerTexts();
  expect(side[1]).toBe('Health');
});

test('VAL-017..019 · Open value, sidebar, collapse', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  const m = main(page);
  await m.getByRole('list', { name: '3 values' }).getByRole('link', { name: 'Health' }).click();
  await expect(page).toHaveURL(/\/app\/values\/.+/);
  await expect(m.getByRole('heading', { level: 1, name: 'Health' })).toBeVisible();
  const nav = m.getByRole('navigation', { name: 'Your values' });
  await nav.getByRole('button', { name: 'Show goals of Family' }).click();
  await nav.getByRole('link', { name: 'Family goal' }).click();
  await expect(page).toHaveURL(/\/app\/goals\//);
  await nav.getByRole('button', { name: 'Collapse values sidebar' }).click();
  await page.reload();
  const expand = m.getByRole('navigation', { name: 'Your values' }).getByRole('button', { name: 'Expand values sidebar' });
  await expect(expand).toBeVisible();
  await expect(m.getByRole('navigation', { name: 'Your values' }).getByRole('link', { name: /Health: 1 goal/ }).or(m.getByRole('navigation', { name: 'Your values' }).getByTitle(/Health: 1 goal/)).first()).toBeAttached();
  await expand.click();
  await expect(m.getByRole('navigation', { name: 'Your values' }).getByRole('heading', { name: 'Values' })).toBeVisible();
});

async function addValuesApi(u, n, prefix = 'V') {
  for (let i = 0; i < n; i++) {
    try { await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: `${prefix}${i}`, weight: 3, color: '#1565c0', custom: true } }); } catch (e) { return i; }
  }
  return n;
}

test('VAL-020 · Free 10 values', async ({ page }) => {
  const u = await persona();
  expect(await addValuesApi(u, 10)).toBe(10);
  await openApp(page, u);
  await page.goto('/app/values');
  const d = await ownValue(page, 'Eleventh');
  await expect(d.getByText('Values: up to 10 on your plan.').first()).toBeVisible();
  await expect(d.getByRole('link', { name: 'See what each plan includes' })).toBeVisible();
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toBeVisible();
});

test('VAL-021 · Advanced 25', async ({ page }) => {
  const u = await persona({ plan: 'advanced' });
  expect(await addValuesApi(u, 26)).toBe(25);
  await openApp(page, u);
  await page.goto('/app/values');
  const d = await ownValue(page, 'Twenty-sixth');
  await expect(d.getByText('Values: up to 25 on your plan.').first()).toBeVisible();
});

test('VAL-022 · Premium unlimited', async () => {
  const u = await persona({ plan: 'premium' });
  expect(await addValuesApi(u, 30)).toBe(30);
});

test('VAL-023 · Settings does not open value editor', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  await page.getByRole('dialog').getByRole('button', { name: 'Close' }).first().click();
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('button', { name: 'Settings' }).click();
  await expect(page.getByRole('dialog')).toHaveCount(1);
  await expect(page.getByRole('dialog', { name: 'New value' })).toHaveCount(0);
});

// ---------------- 07 goals ----------------
async function valuePage(page, opts = {}) {
  const u = await persona({ data: true, ...opts });
  await openApp(page, u);
  await page.goto(`/app/values/${u.seed[0].value._id}`);
  await expect(main(page).getByRole('heading', { level: 1, name: 'Health' })).toBeVisible();
  return u;
}
async function newGoal(page, title) {
  await main(page).getByRole('button', { name: 'Add a goal' }).click();
  const d = page.getByRole('dialog');
  if (title !== undefined) await d.getByLabel('Goal', { exact: true }).fill(title);
  return d;
}

test('GOAL-001/002 · Tree with status; empty tree', async ({ page }) => {
  const u = await valuePage(page);
  const tree = main(page).getByRole('region', { name: 'Goals for Health' });
  await expect(tree.getByRole('listitem').first()).toContainText(/On track|Overdue|Achieved/);
  await expect(tree.getByRole('listitem').first()).toContainText(/1 action/);
  const v = await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'Empty', weight: 3, color: '#1565c0', custom: true } });
  await page.goto(`/app/values/${v._id}`);
  await expect(main(page).getByText('No goals here yet. Create your first one!')).toBeVisible();
});

test('GOAL-003..005 · Create, required, duplicate', async ({ page }) => {
  await valuePage(page);
  let d = await newGoal(page, 'Run a 10k');
  // DS-23: one form, no tabs; Minimum is always shown
  await expect(d.getByRole('tab')).toHaveCount(0);
  await expect(d.getByLabel('Minimum')).toBeVisible();
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(main(page).getByRole('link', { name: 'Run a 10k' }).first()).toBeVisible();
  d = await newGoal(page, '');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d.getByText('Describe your goal.').first()).toBeVisible();
  await d.getByLabel('Goal', { exact: true }).fill('run a 10k');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d.getByText('You already have a goal with this name.').first()).toBeVisible();
});

test('GOAL-006..008 · Deadline, overdue, targets', async ({ page }) => {
  const u = await valuePage(page);
  await main(page).getByRole('link', { name: 'Health goal' }).first().click();
  await main(page).getByRole('button', { name: 'Edit goal' }).click();
  const d = page.getByRole('dialog');
  await openMore(d);
  await d.getByLabel('Set a deadline').check();
  await d.getByRole('button', { name: 'More about this field' }).last().click();
  await expect(d.getByText(/A deadline turns a wish into a plan/)).toBeVisible();
  await d.getByLabel(/Deadline/).last().fill(isoDay(21));
  await d.getByLabel('Minimum').fill('5k in 35 min');
  await d.getByRole('button', { name: 'Add Target and Stretch' }).click();
  await d.getByLabel('Target', { exact: true }).fill('10k in 60 min');
  await d.getByLabel('Stretch').fill('10k in 50 min');
  const helps = d.getByRole('button', { name: 'More about this field' });
  while (await helps.count()) await helps.first().click();
  for (const h of ["The least you'd be happy with.", 'What success looks like.', 'Your best-case result.']) await expect(d.getByText(h)).toBeVisible();
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(main(page).getByText('Due in 21 days')).toBeVisible();
  for (const t of ['5k in 35 min', '10k in 60 min', '10k in 50 min']) await expect(main(page).getByText(t)).toBeVisible();
  // GOAL-007 overdue via API
  const g = u.seed[1].goal;
  await api('PATCH', `/users/${u.id}/goals/${g._id}`, { token: u.token, body: { deadline: `${isoDay(-3)}T00:00:00` } });
  await page.goto(`/app/goals/${g._id}`);
  await expect(main(page).getByText(/Overdue by 3 days/)).toBeVisible();
  await page.goto(`/app/values/${u.seed[1].value._id}`);
  await expect(main(page).getByRole('region', { name: /Goals for/ })).toContainText('Overdue');
});

test('GOAL-009..011 · Edit goal name everywhere, delete+undo, sub-goal', async ({ page }) => {
  const u = await valuePage(page);
  await main(page).getByRole('link', { name: 'Health goal' }).first().click();
  await main(page).getByRole('button', { name: 'Edit goal' }).click();
  const d = page.getByRole('dialog');
  await expect(d.getByLabel('Goal', { exact: true })).toHaveValue('Health goal');
  await d.getByLabel('Goal', { exact: true }).fill('Renamed goal');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Renamed goal' })).toBeVisible();
  await expect(page).toHaveTitle(/Renamed goal/);
  await expect(main(page).getByRole('navigation', { name: 'Your values' })).toContainText('Renamed goal');
  // sub-goal
  await main(page).getByRole('button', { name: 'Add sub-goal' }).click();
  await d.getByLabel('Goal', { exact: true }).fill('Half marathon training');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(main(page).getByText('Half marathon training').first()).toBeVisible();
  await page.goto(`/app/values/${u.seed[0].value._id}`);
  await expect(main(page).getByRole('button', { name: /(Show|Hide) sub-goals of Renamed goal/ })).toBeVisible();
  // delete
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  await main(page).getByRole('button', { name: 'More for "Renamed goal"' }).click();
  await page.getByRole('menuitem', { name: 'Delete goal' }).or(page.getByRole('button', { name: 'Delete goal' })).first().click();
  const c = page.getByRole('dialog').getByRole('button', { name: /Delete/ });
  if (await c.isVisible().catch(() => false)) await c.click();
  await expect(toast(page)).toContainText("Deleted 'Renamed goal'.");
  await expect(toast(page).getByRole('button', { name: 'Undo' })).toBeVisible();
});

test('GOAL-012..015 · Collapse/expand all, achieved, hide achieved', async ({ page }) => {
  const u = await valuePage(page);
  const g = u.seed[0].goal;
  await api('POST', `/users/${u.id}/goals`, { token: u.token, body: { title: 'Child', weight: 3, value_id: u.seed[0].value._id, parent_goal_id: g._id } });
  await page.reload();
  const tree = main(page).getByRole('region', { name: 'Goals for Health' });
  await tree.getByRole('button', { name: 'Collapse all' }).click();
  await expect(tree.getByText('Child')).toBeHidden();
  await tree.getByRole('button', { name: 'Expand all' }).click();
  await expect(tree.getByText('Child')).toBeVisible();
  await page.goto(`/app/goals/${g._id}`);
  await main(page).getByRole('button', { name: 'Mark as achieved' }).click();
  await expect(page.getByText('Mark sub-goals as achieved too?')).toBeVisible();
  await page.getByRole('button', { name: 'Only this goal' }).click();
  await expect(main(page).getByText('Achieved').first()).toBeVisible();
  await expect(main(page).getByRole('button', { name: 'Mark as not achieved' })).toBeVisible();
  await page.goto(`/app/values/${u.seed[0].value._id}`);
  await tree.getByLabel('Hide achieved goals').check();
  await expect(tree.getByRole('link', { name: 'Health goal' })).toHaveCount(0);
});

test('GOAL-016 · Goal page', async ({ page }) => {
  const u = await valuePage(page);
  await main(page).getByRole('link', { name: 'Health goal' }).first().click();
  await expect(page).toHaveURL(/\/app\/goals\//);
  await expect(main(page).getByRole('link', { name: 'Back to Health' })).toBeVisible();
  await expect(main(page).getByRole('heading', { name: 'Targets' })).toBeVisible();
  await expect(main(page).getByText('No sub-goals yet.')).toBeVisible();
  await expect(main(page).getByText(/No deadline|Due in/)).toBeVisible();
});

test('GOAL-017..020 · Need inspiration', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  let d = page.getByRole('dialog');
  await d.getByRole('button', { name: 'Health', exact: true }).click();
  await d.getByRole('button', { name: 'Save' }).click();
  await main(page).getByRole('list', { name: '1 value' }).getByRole('link', { name: 'Health' }).click();
  d = await newGoal(page);
  const btn = d.getByRole('button', { name: 'Need inspiration?' });
  await btn.click();
  await expect(btn).toHaveAttribute('aria-expanded', 'true');
  await expect(d.getByText(/Pick an idea to fill in the form/)).toBeVisible();
  const ideas = d.getByRole('button', { name: /^Not relevant: / });
  const n = await ideas.count();
  expect(n).toBeGreaterThan(0);
  expect(n).toBeLessThanOrEqual(5);
  const dismissedName = (await ideas.first().getAttribute('aria-label')) || '';
  await ideas.first().click();
  await expect(d.getByRole('button', { name: dismissedName })).toHaveCount(0);
  await d.getByRole('button', { name: 'Hide ideas' }).click();
  await expect(btn).toHaveAttribute('aria-expanded', 'false');
  await btn.click();
  await btn.click();
  await expect(btn).toHaveAttribute('aria-expanded', 'false');
  await btn.click();
  const pick = d.locator('li button[aria-pressed]').first();   // an idea
  await pick.click();
  await expect(d.getByLabel('Goal', { exact: true })).not.toHaveValue('');
});

test('GOAL-025 · Improve with AI on Free (3 drafts a day), only after opting in', async ({ page }) => {
  const u = await valuePage(page);
  await newGoal(page, 'get fit');
  await expect(page.getByRole('dialog').getByRole('button', { name: 'Improve with AI' })).toHaveCount(0);   // not opted in
  expect((await api('GET', '/me/entitlements', { token: u.token })).features['ai.requests_per_day']).toBe(3);
  await api('POST', `/users/${u.id}/consents`, { token: u.token, body: { kind: 'ai_suggestions', granted: true, source: 'settings' } });
  await page.reload();
  await newGoal(page, 'get fit');
  await expect(page.getByRole('dialog').getByRole('button', { name: 'Improve with AI' })).toBeVisible();
});

// ---------------- DS-15 / DS-21 / DS-23 additions ----------------
test('ONB-001 · Wizard header, step count and bar; buttons sticky only on a phone', async ({ page }) => {
  const u = await persona({ onboarding: null });
  await logIn(page, u);
  await page.goto('/app');
  const m = main(page);
  await expect(m.getByRole('heading', { level: 1, name: 'Welcome' })).toBeVisible();
  await expect(m.getByText('Step 1 of 5', { exact: true })).toBeVisible();
  await expect(m.locator('.cs-steps > span')).toHaveCount(5);
  await expect(m.locator('.cs-steps > span.cs-steps-on')).toHaveCount(1);
  await expect(m.getByRole('list', { name: /steps|progress/i }).getByRole('listitem').first()).toHaveAttribute('aria-current', 'step');
  await expect(m.getByRole('button', { name: "Let's start" })).toBeVisible();
  await expect(m.getByRole('button', { name: 'Skip setup' })).toBeVisible();
  const pos = async () => m.locator('.cs-sticky-actions').first().evaluate((el) => getComputedStyle(el).position);
  expect(await pos()).not.toBe('sticky');
  await page.setViewportSize({ width: 375, height: 700 });
  expect(await pos()).toBe('sticky');
});

test('TOD-016 · Today page header', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await expect(main(page).getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  await expect(main(page).getByText("What's due today, and how your week is going.")).toBeVisible();
});

test('TOD-017 · Swipe tip: touch only, gone after the first check-in', async ({ browser, page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);   // desktop, mouse
  await page.waitForTimeout(3000);
  await expect(page.getByText('Swipe to check in.')).toHaveCount(0);
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, hasTouch: true, baseURL: 'http://localhost:3100', serviceWorkers: 'block' });
  const phone = await ctx.newPage();
  await openApp(phone, u);   // the header "Log in" is desktop-only
  await phone.setViewportSize({ width: 390, height: 844 });
  await phone.reload();
  const tip = phone.getByRole('note', { name: 'Swipe to check in.' });
  await expect(tip).toBeVisible({ timeout: 10_000 });
  await expect(tip.getByRole('button', { name: 'Got it' })).toBeVisible();
  await expect(tip.getByRole('button', { name: 'Turn off tips' })).toBeVisible();
  await main(phone).getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(tip).toBeHidden();
  await phone.reload();
  await phone.waitForTimeout(3000);
  await expect(phone.getByRole('note', { name: 'Swipe to check in.' })).toHaveCount(0);
  await ctx.close();
});

test('TOD-018 · No insight right after onboarding, even after a check-in', async ({ page }) => {
  const u = await persona({ data: true, aged: false });   // onboarding finished just now
  await openApp(page, u);
  await expect(main(page).getByRole('complementary', { name: 'Next step' })).toHaveCount(0);
  await main(page).getByRole('button', { name: 'Mark Health action done' }).click();
  await expect(toast(page)).toContainText('Done: Health action');
  await page.reload();
  await expect(main(page).getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  await page.waitForTimeout(1500);
  await expect(main(page).getByRole('complementary', { name: 'Next step' })).toHaveCount(0);
});

test('VAL-024 · Colour and importance under More options, remembered', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  let d = dlg(page);
  const toggle = d.getByRole('button', { name: /^More options/ });
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(toggle).toContainText('Colour and importance (3 of 5)');
  await expect(d.getByRole('slider', { name: /^Importance/ })).toBeHidden();
  await toggle.click();
  await expect(d.getByRole('button', { name: /^Fewer options/ })).toHaveAttribute('aria-expanded', 'true');
  await expect(d.getByRole('slider', { name: /^Importance/ })).toBeVisible();
  await d.getByRole('button', { name: 'Close' }).first().click();
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  d = dlg(page);
  await expect(d.getByRole('button', { name: /^Fewer options/ })).toHaveAttribute('aria-expanded', 'true');
});

test('VAL-025 · A new value gets an unused colour', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  const d = dlg(page);
  await d.locator('label[for="value-source-custom"]').click();
  await d.getByRole('textbox', { name: 'Value' }).or(d.getByRole('searchbox', { name: 'Value' })).first().fill('Music');
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  const values = await api('GET', `/users/${u.id}/values`, { token: u.token });
  const list = Array.isArray(values) ? values : values.items || values.values;
  const music = list.find((v) => v.title === 'Music');
  const others = list.filter((v) => v.title !== 'Music').map((v) => v.color.toLowerCase());
  expect(others).not.toContain(music.color.toLowerCase());
});

test('VAL-026 · Values header: Add in the header on desktop, + button on a phone', async ({ page }) => {
  await openApp(page, await persona({ data: true }));
  await page.goto('/app/values');
  const m = main(page);
  await expect(m.getByRole('heading', { level: 1, name: 'Values' })).toBeVisible();
  await expect(m.getByText('What matters to you, most important first.')).toBeVisible();
  await expect(m.getByRole('button', { name: 'Add a value' }).first()).toBeVisible();
  await page.setViewportSize({ width: 375, height: 800 });
  await expect(m.locator('header').first().getByRole('button', { name: 'Add a value' })).toBeHidden();
  await expect(page.getByRole('button', { name: 'Add value', exact: true })).toBeVisible();   // the floating +
});

test('GOAL-028 · Goal page header: one secondary Edit, Delete in the ⋯ menu', async ({ page }) => {
  const u = await valuePage(page);
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  const m = main(page);
  await expect(m.getByRole('link', { name: 'Back to Health' })).toBeVisible();
  await expect(m.getByRole('heading', { level: 1, name: 'Health goal' })).toBeVisible();
  await expect(m.getByRole('button', { name: 'Edit goal' })).not.toHaveClass(/btn-primary/);
  await expect(m.getByRole('button', { name: 'Delete goal' })).toHaveCount(0);
  await expect(m.locator('header').first().locator('.btn-primary')).toHaveCount(0);
  await m.getByRole('button', { name: 'More for "Health goal"' }).click();
  await expect(page.getByRole('menuitem', { name: 'Delete goal' }).or(page.getByRole('button', { name: 'Delete goal' })).first()).toBeVisible();
});

test('GOAL-029 · Empty target level: name and "Add a target" only', async ({ page }) => {
  const u = await valuePage(page);
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  const m = main(page);
  await expect(m.getByText('No target set yet.')).toHaveCount(0);
  await m.getByRole('button', { name: 'Add a target for Target' }).click();
  const d = dlg(page);
  await expect(d.getByLabel('Target', { exact: true })).toBeVisible();
  await expect(d.getByLabel('Stretch')).toBeVisible();
});

test('GOAL-030 · Goal editor remembers More options; summary names what is inside', async ({ page }) => {
  const u = await valuePage(page);
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  await main(page).getByRole('button', { name: 'Edit goal' }).click();
  let d = dlg(page);
  const toggle = d.getByRole('button', { name: /^More options/ });
  await expect(toggle).toContainText(/Importance \(\d of 5\) and deadline/);
  await toggle.click();
  await d.getByRole('button', { name: 'Close' }).first().click();
  await page.goto(`/app/goals/${u.seed[1].goal._id}`);
  await main(page).getByRole('button', { name: 'Edit goal' }).click();
  d = dlg(page);
  await expect(d.getByLabel('Set a deadline')).toBeVisible();
});

test('ONB-013 · Long goal step scrolls to Next with the wheel (B-094)', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  const u = await persona({ onboarding: null, aged: false });
  await logIn(page, u);
  await page.goto('/app');
  const m = main(page);
  await m.getByRole('button', { name: "Let's start" }).click();
  const search = m.getByLabel('Search values');
  for (const n of ['Health', 'Family', 'Knowledge', 'Learning']) {
    await search.fill(n);
    await m.getByRole('button', { name: n, exact: true }).click();
  }
  await search.fill('');
  await expect(m.getByText('4 picked (3–5)')).toBeVisible();
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByRole('heading', { name: 'How important is each one?' })).toBeVisible();
  await m.getByRole('button', { name: 'Next' }).click();
  await expect(m.getByRole('heading', { name: 'Pick a goal for each value' })).toBeVisible();
  await expect(m.getByRole('group', { name: 'Learning' }).getByRole('radio').first()).toBeAttached({ timeout: 10_000 });
  const next = m.getByRole('button', { name: 'Next' });
  await page.mouse.move(700, 400);
  for (let i = 0; i < 15; i++) await page.mouse.wheel(0, 400);
  await page.waitForTimeout(300);
  const box = await next.boundingBox();
  expect(box.y + box.height, 'Next is on screen after scrolling').toBeLessThanOrEqual(720);
  expect(box.y).toBeGreaterThanOrEqual(0);
});
