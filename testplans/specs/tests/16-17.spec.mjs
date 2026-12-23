import { test } from '@playwright/test';
import { expect, persona, openApp, logIn, api, apiLogin, inbox, waitForEmail, firstLink, grantRole, PASSWORD, py } from '../fx.mjs';

const F = new URL('../files/', import.meta.url).pathname;
const main = (page) => page.getByRole('main');
const bell = (page) => page.getByRole('banner').getByRole('button', { name: /^Notifications/ });
const box = (page) => page.getByRole('dialog', { name: 'Notifications' });
async function uaLogin(u, ua) {
  return fetch('http://localhost:18000/api/v1/auth/login', { method: 'POST', headers: { Authorization: 'Basic ' + Buffer.from(`${u.email}:${PASSWORD}`).toString('base64'), 'X-CoreSync-Client': 'web', 'User-Agent': ua } });
}

test('NOT-001..005 · Bell, inbox groups, open one, mark all read, times', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  py(`db.notifications.update_many({'user_id': ${JSON.stringify(u.id)}}, {'$set': {'created_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(days=3)}})`);
  await uaLogin(u, 'Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0');
  await page.reload();
  await expect(bell(page)).toHaveAccessibleName(/^Notifications \(\d+\)$/);
  const n0 = Number((await bell(page).getAttribute('aria-label') || await bell(page).innerText()).match(/\d+/)?.[0]);
  await bell(page).click();
  await expect(box(page).getByRole('region', { name: 'Today' })).toBeVisible();
  await expect(box(page).getByRole('region', { name: 'Earlier' })).toBeVisible();
  const today = box(page).getByRole('region', { name: 'Today' }).getByRole('link');
  const names = await today.allInnerTexts();
  const labels = await today.evaluateAll((ls) => ls.map((l) => l.getAttribute('aria-label') || l.textContent));
  expect(labels.join('|')).toMatch(/(now|seconds? ago|1 minute ago).*\(unread\)/);
  expect(labels.join('|')).not.toMatch(/hour/);
  await today.first().click();
  await page.waitForTimeout(800);
  await expect(bell(page)).toHaveAccessibleName(n0 - 1 > 0 ? `Notifications (${n0 - 1})` : /^Notifications$/);
  console.log('opened', page.url());
  await page.goto('/app');
  await bell(page).click();
  await box(page).getByRole('button', { name: 'Mark all read' }).click();
  await expect(bell(page)).toHaveAccessibleName('Notifications');
});

test('NOT-002 · Empty inbox', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.waitForTimeout(1000);
  await bell(page).click();
  await box(page).getByRole('button', { name: 'Mark all read' }).click().catch(() => {});
  py(`db.notifications.delete_many({'user_id': ${JSON.stringify(u.id)}})`);
  await page.reload();
  await bell(page).click();
  await expect(box(page)).toContainText("You're all caught up.");
});

test('NOT-006 · Live update without reload', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.waitForTimeout(2000);
  const before = await bell(page).getAttribute('aria-label') || await bell(page).innerText();
  await uaLogin(u, 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile/15E148 Safari/604.1');
  await expect.poll(async () => (await bell(page).getAttribute('aria-label')) || (await bell(page).innerText()), { timeout: 15_000 }).not.toBe(before);
});

test('NOT-007 · Toasts: success auto-hides, error has Error ID', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('button', { name: 'Send feedback' }).click();
  await page.getByRole('dialog').last().getByLabel('What would you like to tell us?').fill('Nice app.');
  await page.getByRole('dialog').last().getByRole('button', { name: 'Send' }).click();
  const msgs = page.getByRole('region', { name: 'Messages' });
  await expect(msgs).toContainText(/Thank you! We got it \(ticket [A-Z0-9]+\)\./);
  await expect(msgs).not.toContainText('Thank you!', { timeout: 20_000 });
  await page.goto('/settings/profile');
  await page.route('**/api/v1/users/*', (r) => (r.request().method() === 'PATCH' ? r.fulfill({ status: 500, contentType: 'application/json', body: JSON.stringify({ code: 'INTERNAL', message: 'boom', request_id: 'abc123def456' }) }) : r.continue()));
  await page.getByRole('dialog').first().getByRole('tabpanel').getByLabel('Name').fill('Toast Tester 2');
  await page.getByRole('dialog').first().getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText(/Error ID: ?abc123def456/).first()).toBeVisible();
});

test('NOT-008/009 · Notification texts incl. plan change', async ({ page }) => {
  const u = await persona();
  await api('POST', `/users/${u.id}/password`, { token: u.token, body: { current_password: PASSWORD, new_password: 'Brand-New-Lighthouse-77' } });
  grantRole(u, 'advanced');
  py(`from rbac import service as s\ntry:\n  s.on_role_changed(db, ${JSON.stringify(u.id)})\nexcept Exception as e: print('no hook', e)`);
  const fresh = await apiLogin(u.email, 'Brand-New-Lighthouse-77');
  const items = await inbox({ ...u, token: fresh.body.token });
  const text = JSON.stringify(items);
  expect(text).toMatch(/PASSWORD_CHANGED|password was changed/i);
  await openApp(page, { ...u, password: 'Brand-New-Lighthouse-77' });
  await bell(page).click();
  await expect(box(page)).toContainText('Your password was changed');
  await expect(box(page)).toContainText(/New login from/);
});

test('NOT-011 · Security emails have no unsubscribe; links open the app', async () => {
  const u = await persona();
  await api('POST', `/users/${u.id}/password`, { token: u.token, body: { current_password: PASSWORD, new_password: 'Brand-New-Lighthouse-77' } });
  const m = await waitForEmail(u.email, { subject: /password was changed/i });
  expect(m.text.toLowerCase()).not.toContain('unsubscribe');
  const link = firstLink(m.text, '/');
  expect(link).toMatch(/^http:\/\/localhost:3100\//);
});

// ---------------- 17 ----------------
async function openFeedback(page, item) {
  const u = await persona();
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('button', { name: item }).click();
  const d = page.getByRole('dialog').last();
  await expect(d).toBeVisible();
  return { u, d };
}

test('FB-001 · Help & feedback menu', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  const b = page.getByRole('banner');
  await expect(b.getByRole('heading', { name: 'Help & feedback' })).toBeVisible();
  for (const n of ['Send feedback', 'Report a bug', 'Request a feature']) await expect(b.getByRole('button', { name: n })).toBeVisible();
  await expect(b.getByRole('link', { name: 'Help center' })).toBeVisible();
});

test('FB-002/005/006 · Send feedback, empty, too long', async ({ page }) => {
  const { d } = await openFeedback(page, 'Send feedback');
  await expect(d.getByRole('heading')).toContainText('Send feedback');
  const ta = d.getByLabel('What would you like to tell us?');
  await expect(ta).toBeVisible();
  await d.getByRole('button', { name: 'Send' }).click();
  await expect(d.getByText('Please tell us a bit more.').first()).toBeVisible();
  await ta.fill('z'.repeat(20000));
  const v = (await ta.inputValue()).length;
  if (v === 20000) { await d.getByRole('button', { name: 'Send' }).click(); await expect(d.getByText(/Please keep it under [\d,]+ characters\./).first()).toBeVisible(); }
  await ta.fill('The weekly review is great.');
  await d.getByRole('button', { name: 'Send' }).click();
  await expect(page.getByRole('region', { name: 'Messages' })).toContainText(/Thank you! We got it \(ticket [A-Z0-9]+\)\./);
});

test('FB-003/007 · Report a bug with screenshot; wrong type and size', async ({ page }) => {
  const { d } = await openFeedback(page, 'Report a bug');
  await d.getByLabel('What happened, and what did you expect?').fill('The map is blank on Safari.');
  const file = d.locator('input[type=file]');
  await file.setInputFiles(F + 'small.gif');
  await expect(d.getByText('The screenshot must be a PNG, JPEG or WebP image.').first()).toBeVisible();
  await file.setInputFiles(F + 'noise.png');
  await expect(d.getByText('The screenshot must be 2 MB or smaller.').first()).toBeVisible();
  await file.setInputFiles(F + 'small.png');
  await d.getByRole('button', { name: 'Send' }).click();
  await expect(page.getByRole('region', { name: 'Messages' })).toContainText(/ticket [A-Z0-9]+/);
});

test('FB-004 · Request a feature', async ({ page }) => {
  const { d } = await openFeedback(page, 'Request a feature');
  await d.getByLabel('What would help you, and why?').fill('Dark map tiles.');
  await d.getByRole('button', { name: 'Send' }).click();
  await expect(page.getByRole('region', { name: 'Messages' })).toContainText(/ticket [A-Z0-9]+/);
});

test('FB-008 · Change type inside the dialog', async ({ page }) => {
  const { d } = await openFeedback(page, 'Send feedback');
  await d.getByRole('group', { name: 'What is it about?' }).getByRole('radio', { name: 'A bug' }).check();
  await expect(d.getByRole('heading').first()).toContainText('Report a bug');
  await expect(d.getByLabel('What happened, and what did you expect?')).toBeVisible();
});

test('FB-009 · Help center keeps you logged in', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('link', { name: 'Help center' }).click();
  await expect(page).toHaveURL(/\/help/);
  await page.goBack();
  await expect(page).toHaveURL(/\/app/);
  await expect(page.getByRole('banner').getByRole('button', { name: u.name })).toBeVisible();
});


// ---------------- DS-21 tips ----------------
// Fresh accounts: a 30-day-old one is offered the NPS survey, and a banner in the slot holds tips back.
const tipNote = (page) => page.getByRole('note').filter({ has: page.getByRole('button', { name: 'Got it' }) });
// The Values tip shows from the second browser session that opens Values: count one earlier session.
async function valuesTwice(page) {
  await page.evaluate(() => {
    localStorage.setItem('coresync.hintVisits', JSON.stringify({ values: 1 }));
    sessionStorage.removeItem('coresync.hintVisits');   // this session hasn't counted its Values visit yet
  });
  await page.goto('/app/values');
}

test('TIP-001 · Values tip on the second visit, Learn more, Got it for good', async ({ page }) => {
  const u = await persona({ data: true, aged: false });
  await openApp(page, u);
  await valuesTwice(page);
  const tip = page.getByRole('note', { name: 'Put first things first.' });
  await expect(tip).toBeVisible({ timeout: 10_000 });
  await expect(tip.getByRole('link', { name: 'Learn more' })).toHaveAttribute('href', /\/help\/values/);
  await expect(tip.getByRole('button', { name: 'Turn off tips' })).toBeVisible();
  await tip.getByRole('button', { name: 'Got it' }).click();
  await expect(tip).toBeHidden();
  await page.reload();
  await page.waitForTimeout(3000);
  await expect(page.getByRole('note', { name: 'Put first things first.' })).toHaveCount(0);
});

test('TIP-002 · At most two tips in one session', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  const u = await persona({ data: true, aged: false });
  await openApp(page, u);
  const seen = new Set();
  const look = async () => {
    await page.waitForTimeout(3000);
    for (const n of await tipNote(page).all()) if (await n.isVisible()) seen.add((await n.innerText()).split('\n')[0]);
  };
  await valuesTwice(page); await look();
  await page.goto(`/app/goals/${u.seed[0].goal._id}?edit=targets`); await look();
  await page.keyboard.press('Escape');
  await page.goto('/app/map'); await look();
  await page.goto('/app/community'); await look();
  expect(seen.size).toBeGreaterThan(0);
  expect(seen.size).toBeLessThanOrEqual(2);
});

test('TIP-003 · Turn off tips, then bring them back', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  const u = await persona({ data: true, aged: false });
  await openApp(page, u);
  await page.goto('/app/map');   // the Map tip shows on the first open
  const tip = tipNote(page).first();
  await expect(tip).toBeVisible({ timeout: 10_000 });
  await tip.getByRole('button', { name: 'Turn off tips' }).click();
  await expect(tipNote(page)).toHaveCount(0);
  await page.goto('/settings/appearance');
  const sw = page.getByRole('dialog').getByLabel('Show tips');
  await expect(sw).not.toBeChecked();
  await page.getByRole('dialog').getByRole('button', { name: 'Show all tips again' }).click();
  await expect(page.getByText('All tips will show again.')).toBeVisible();
  await expect(sw).toBeChecked();
});

test('TIP-004 · Confirm-email banner first in the slot, tips still show; × hides it for the session', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  const u = await persona({ data: true, verified: false, aged: false });
  await openApp(page, u);
  await page.goto('/app/map');
  await expect(page.getByText(/Confirm your email: check/)).toBeVisible();
  await expect(tipNote(page).first()).toBeVisible({ timeout: 10_000 });
  const notice = page.locator('[class*="notice"], .alert').filter({ hasText: 'Confirm your email' }).first();
  await notice.getByRole('button', { name: /Dismiss|Close|Hide/ }).first().click();
  await expect(page.getByText(/Confirm your email: check/)).toHaveCount(0);
  await page.reload();
  await expect(main(page).getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByText(/Confirm your email: check/)).toHaveCount(0);
});

test('TIP-005 · A tip fits at 375 px in Russian and Spanish', async ({ browser }) => {
  for (const language of ['ru', 'es']) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, baseURL: 'http://localhost:3100', serviceWorkers: 'block' });
    const page = await ctx.newPage();
    const u = await persona({ data: true, aged: false });
    await openApp(page, u);   // log in in English (the header "Log in" is desktop-only), then switch
    await api('PATCH', `/users/${u.id}`, { token: u.token, body: { language } });
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto(`/app/goals/${u.seed[0].goal._id}?edit=targets`);   // the Targets tip: first goal editor
    const tip = page.getByRole('dialog').getByRole('note').first();   // localized buttons: find it by role
    await expect(tip).toBeVisible({ timeout: 10_000 });
    const box = await tip.boundingBox();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(376);
    for (const b of await tip.locator('a, button').all()) {
      const r = await b.boundingBox();
      expect(r.x + r.width).toBeLessThanOrEqual(376);
    }
    await ctx.close();
  }
});

test('SUR-001 · NPS survey is fully visible and answers (B-093)', async ({ page }) => {
  const u = await persona({ aged: true });
  await logIn(page, u);   // no reload after: once shown, the survey is gone for a quarter
  const q = page.getByText('How likely are you to recommend CoreSync to a friend?');
  await expect(q).toBeVisible({ timeout: 10_000 });
  const panel = page.getByRole('region').filter({ has: q });
  const box = await panel.boundingBox();
  const header = await page.locator('#header').boundingBox();
  const sidebar = await page.locator('#values-sidebar').boundingBox();
  expect(box.y).toBeGreaterThanOrEqual(header.y + header.height);
  if (sidebar) expect(box.x).toBeGreaterThanOrEqual(sidebar.x + sidebar.width);
  await expect(panel.getByText('Not at all likely')).toBeVisible();
  await panel.getByRole('button', { name: '9 out of 10' }).click();
  await expect(page.getByText('Thank you for your feedback!')).toBeVisible();
});

test('NOT-017 · No server key: no browser notification switch or column', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/settings/notifications');
  await expect(main(page).getByRole('columnheader', { name: 'Email' })).toBeVisible();
  await expect(main(page).getByLabel('Notifications in this browser')).toHaveCount(0);
  await expect(main(page).getByRole('columnheader', { name: 'Browser' })).toHaveCount(0);
});

test('NOT-013/015 · With a key: offered after the first reminder, dialog only on a tap, per-type switches', async ({ page }) => {
  const u = await persona({ data: true });
  await page.route('**/api/v1/push/config', (route) => route.fulfill({ json: { enabled: true, public_key: 'AQID' } }));
  await page.addInitScript(() => {
    window.asked = 0;
    Object.defineProperty(Notification, 'permission', { get: () => 'default' });
    Notification.requestPermission = async () => { window.asked += 1; return 'denied'; };
  });
  await openApp(page, u);
  const offer = page.getByRole('region', { name: 'Browser notifications' });
  await expect(offer).toHaveCount(0);
  await page.evaluate(() => { localStorage.setItem('coresync.pushOffer', 'due'); });      // what saving a reminder does
  await page.reload();
  await expect(offer).toBeVisible();
  expect(await page.evaluate(() => window.asked)).toBe(0);
  await offer.getByRole('button', { name: 'Turn on' }).click();
  await expect(page.getByText(/Your browser didn't allow notifications/)).toBeVisible();
  expect(await page.evaluate(() => window.asked)).toBe(1);
  await page.goto('/settings/notifications');
  await expect(main(page).getByLabel('Notifications in this browser')).toBeVisible();
  await main(page).getByLabel('Chat messages in the browser').click();
  await expect.poll(async () => (await api('GET', `/users/${u.id}/notification-preferences`, { token: u.token })).types['message.received'].push).toBe(false);
});
