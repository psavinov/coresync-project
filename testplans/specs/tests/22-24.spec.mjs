import { test } from '@playwright/test';
import { openDetails, expect, persona, logIn, openApp, api, admin, py, PASSWORD } from '../fx.mjs';

const main = (page) => page.getByRole('main');
const toast = (page) => page.getByRole('region', { name: 'Messages' });
const API = 'http://localhost:18000/api/v1';
const localDay = (tz, offsetDays = 0) => new Intl.DateTimeFormat('en-CA', { timeZone: tz }).format(new Date(Date.now() + offsetDays * 864e5));
async function zoned(browser, timezoneId) {
  const ctx = await browser.newContext({ timezoneId, viewport: { width: 1280, height: 900 }, baseURL: 'http://localhost:3100', serviceWorkers: 'block' });
  return { ctx, page: await ctx.newPage() };
}
const userDoc = (u, fields) => JSON.parse(py(`print(json.dumps(db.users.find_one({'_id': ${JSON.stringify(u.id)}}, ${JSON.stringify(Object.fromEntries(fields.map((f) => [f, 1])))}), default=str))`));

// ---------------- 22 time zones ----------------
test('TZ-001 · Today is the local day (Pacific/Auckland)', async ({ browser }) => {
  const tz = 'Pacific/Auckland';
  const u = await persona({ data: true });
  const s = u.seed[0];
  const day = localDay(tz);
  await api('POST', `/users/${u.id}/actions`, { token: u.token, body: {
    summary: 'Kiwi action', goal_id: s.goal._id, value_id: s.value._id, type: 'min', repeat: false, notify: false,
    start_date: `${day}T09:00:00`, end_date: `${day}T10:00:00` } });
  const { ctx, page } = await zoned(browser, tz);
  await openApp(page, u);
  await main(page).getByRole('button', { name: 'Mark Kiwi action done' }).click();
  await expect(toast(page)).toContainText('Done: Kiwi action');
  await ctx.close();
});

test('TZ-002 · The account remembers the browser time zone', async ({ browser }) => {
  const u = await persona();
  let { ctx, page } = await zoned(browser, 'America/New_York');
  await openApp(page, u);
  await expect.poll(() => userDoc(u, ['timezone']).timezone, { timeout: 10_000 }).toBe('America/New_York');
  await ctx.close();
  ({ ctx, page } = await zoned(browser, 'Asia/Tokyo'));
  await openApp(page, u);
  await expect.poll(() => userDoc(u, ['timezone']).timezone, { timeout: 10_000 }).toBe('Asia/Tokyo');
  await ctx.close();
});

test('TZ-003 · A reminder fires at the local time', async ({ browser }) => {
  const tz = 'America/New_York';
  const u = await persona({ data: true });
  const { ctx, page } = await zoned(browser, tz);
  await openApp(page, u);
  const s = u.seed[0];
  const day = localDay(tz, 1);
  // the editor's own path, with the browser's zone in X-Timezone
  await page.evaluate(async ({ id, token, s, day }) => {
    const r = await fetch(`http://localhost:18000/api/v1/users/${id}/actions`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CoreSync-Client': 'web', 'X-Timezone': Intl.DateTimeFormat().resolvedOptions().timeZone, Authorization: `Bearer ${token}` },
      body: JSON.stringify({ summary: 'NY reminder', goal_id: s.goal._id, value_id: s.value._id, type: 'min', repeat: false, notify: true, start_date: `${day}T10:00:00`, end_date: `${day}T11:00:00` }) });
    if (!r.ok) throw new Error(await r.text());
  }, { id: u.id, token: u.token, s, day });
  const row = JSON.parse(py(`a = db.actions.find_one({'user_id': ${JSON.stringify(u.id)}, 'summary': 'NY reminder'})\nprint(json.dumps(db.reminder_schedule.find_one({'_id': a['_id']}), default=str))`));
  expect(row.tz).toBe(tz);
  // 10:00 in New York, as UTC
  const offH = Number(new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', hourCycle: 'h23' }).format(new Date(`${day}T12:00:00Z`))) - 12;
  const [y, m, d] = day.split('-').map(Number);
  const expected = new Date(Date.UTC(y, m - 1, d, 10 - offH));
  expect(new Date(`${String(row.next_fire_at).replace(' ', 'T')}Z`).toISOString()).toBe(expected.toISOString());
  await ctx.close();
});

test('TZ-005 · Compare dates in the user\'s language order', async ({ page }) => {
  const u = await persona({ data: true, plan: 'advanced' });
  for (let i = 0; i < 2; i++) await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} }).catch(() => {});
  await openApp(page, u);
  const [y, m, d] = localDay('Europe/Madrid').split('-');
  for (const [language, date] of [['es', `${d}/${m}/${y}`], ['ru', `${d}.${m}.${y}`]]) {
    await api('PATCH', `/users/${u.id}`, { token: u.token, body: { language } });
    await page.goto('/app/report');
    await main(page).locator('summary').filter({ hasText: language === 'es' ? 'Detalles' : 'Подробнее' }).click();
    await page.waitForTimeout(100);
    await main(page).locator('details, button').filter({ hasText: language === 'es' ? /Comparar/ : /Сравн/ }).first().click();
    const opts = await main(page).getByRole('combobox').first().locator('option').allInnerTexts();
    expect(opts.join('\n')).toContain(date);
  }
});

// ---------------- 23 errors ----------------
async function newValue(page, name = 'Music') {
  await page.goto('/app/values');
  await main(page).getByRole('button', { name: 'Add a value' }).first().click();
  const d = page.getByRole('dialog');
  await d.locator('label[for="value-source-custom"]').click();
  await d.getByRole('textbox', { name: 'Value' }).or(d.getByRole('searchbox', { name: 'Value' })).first().fill(name);
  return d;
}
const failValues = (page, status, code) => page.route(/18000\/api\/v1\/users\/[^/]+\/values$/, (r) => (r.request().method() === 'POST'
  ? r.fulfill({ status, contentType: 'application/json', body: JSON.stringify({ code, message: 'x', error: 'x' }) }) : r.continue()));

test('ERR-001 · Server error while saving keeps the input', async ({ page }) => {
  await openApp(page, await persona());
  await failValues(page, 500, 'SERVER_ERROR');
  const d = await newValue(page);
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Something went wrong on our side. Please try again.').first()).toBeVisible();
  await expect(d.getByRole('textbox', { name: 'Value' }).or(d.getByRole('searchbox', { name: 'Value' })).first()).toHaveValue('Music');
});

test('ERR-002 · No connection while saving, then it works', async ({ page, context }) => {
  await openApp(page, await persona());
  const d = await newValue(page);
  await context.setOffline(true);
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText("We can't reach CoreSync. Please check your connection and try again.").first()).toBeVisible();
  await expect(d).toBeVisible();
  await context.setOffline(false);
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(d).toHaveCount(0);
  await expect(main(page).getByRole('link', { name: 'Music' }).first()).toBeVisible();
});

test('ERR-003 · Edited on another device', async ({ browser }) => {
  const u = await persona({ data: true });
  const tabs = [];
  for (let i = 0; i < 2; i++) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, baseURL: 'http://localhost:3100', serviceWorkers: 'block' });
    const page = await ctx.newPage();
    await openApp(page, u);
    await page.goto(`/app/goals/${u.seed[0].goal._id}`);
    await main(page).getByRole('button', { name: 'Edit goal' }).click();
    tabs.push({ ctx, page, d: page.getByRole('dialog') });
  }
  await tabs[0].d.getByLabel('Goal', { exact: true }).fill('First tab name');
  await tabs[0].d.getByRole('button', { name: 'Save' }).click();
  await expect(tabs[0].d).toHaveCount(0);
  await tabs[1].d.getByLabel('Goal', { exact: true }).fill('Second tab name');
  await tabs[1].d.getByRole('button', { name: 'Save' }).click();
  const p2 = tabs[1].page;
  await expect(p2.getByRole('heading', { name: 'Changed on another device' })).toBeVisible();
  await expect(p2.getByRole('dialog').getByLabel('Goal', { exact: true })).toHaveValue('Second tab name');
  await p2.getByRole('button', { name: 'Reload' }).click();
  await expect(p2.getByRole('heading', { level: 1, name: 'First tab name' })).toBeVisible();
  for (const t of tabs) await t.ctx.close();
});

test('ERR-004 · Too many requests', async ({ page }) => {
  await openApp(page, await persona());
  await failValues(page, 429, 'RATE_LIMITED');
  const d = await newValue(page);
  await d.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Too many attempts. Please wait a moment and try again.').first()).toBeVisible();
});

test('ERR-005 · Link to a deleted goal', async ({ page }) => {
  const u = await persona({ data: true });
  const g = u.seed[0].goal;
  await api('POST', `/users/${u.id}/goals/${g._id}/archive`, { token: u.token });   // what "Delete goal" does
  await openApp(page, u);
  await page.goto(`/app/goals/${g._id}`);
  await expect(main(page).getByText(/couldn.t find|can.t be found|not found/i).first()).toBeVisible({ timeout: 10_000 });
  await expect(main(page).getByRole('link', { name: /Values|Back/ }).first()).toBeVisible();
});

test('ERR-006 · Bouncing email banner', async ({ page }) => {
  const u = await persona();
  py(`db.users.update_one({'_id': ${JSON.stringify(u.id)}}, {'$set': {'email_status': 'undeliverable'}})`);
  await openApp(page, u);
  await expect(page.getByText(`Emails to ${u.email} are bouncing.`, { exact: false })).toBeVisible();
  await page.getByRole('link', { name: 'Update email' }).click();
  await expect(page).toHaveURL(/\/settings\/profile/);
});

test('ERR-007 · Unknown page inside the app', async ({ page }) => {
  await openApp(page, await persona());
  await page.goto('/app/nothing-here');
  await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible();
});

// ---------------- 24 native-app API ----------------
const tokenCall = (body, basic) => fetch(`${API}/auth/token`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CoreSync-Client': 'ios', ...(basic ? { Authorization: 'Basic ' + Buffer.from(basic).toString('base64') } : {}) }, body: JSON.stringify(body) });
const authed = (token) => ({ 'Content-Type': 'application/json', 'X-CoreSync-Client': 'ios', Authorization: `Bearer ${token}` });
async function appLogin(u) {
  const r = await tokenCall({ client: 'ios', grant_type: 'password' }, `${u.email}:${PASSWORD}`);
  const body = await r.json();
  return { r, body };
}
const access = (b) => b.token || b.access_token;

test('API-001..003 · App login, refresh rotation and reuse, bad client/grant', async () => {
  const u = await persona();
  const { r, body } = await appLogin(u);
  expect(r.status, JSON.stringify(body)).toBe(200);
  expect(body.refresh_token).toBeTruthy();
  expect(body.refresh_expires_at).toBeTruthy();
  expect(r.headers.get('set-cookie') || '').not.toMatch(/refresh/i);
  const r2 = await tokenCall({ client: 'ios', grant_type: 'refresh_token', refresh_token: body.refresh_token });
  const b2 = await r2.json();
  expect(r2.status).toBe(200);
  expect(b2.refresh_token).not.toBe(body.refresh_token);
  // past the 30 s retry window (auth/sessions.ROTATION_GRACE) a reused token is theft
  const sid = body.refresh_token.split('.')[0];
  py(`db.sessions.update_one({'_id': ${JSON.stringify(sid)}}, {'$set': {'rotated_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(seconds=60)}})`);
  const reuse = await tokenCall({ client: 'ios', grant_type: 'refresh_token', refresh_token: body.refresh_token });
  expect(reuse.status).toBe(401);
  const after = await tokenCall({ client: 'ios', grant_type: 'refresh_token', refresh_token: b2.refresh_token });
  expect(after.status).toBe(401);   // reuse ended the whole session
  const badClient = await tokenCall({ client: 'web', grant_type: 'password' }, `${u.email}:${PASSWORD}`);
  expect(badClient.status).toBe(400);
  expect((await badClient.json()).message).toBe('client must be ios or android.');
  const badGrant = await tokenCall({ client: 'ios', grant_type: 'magic' }, `${u.email}:${PASSWORD}`);
  expect(badGrant.status).toBe(400);
  expect((await badGrant.json()).message).toMatch(/grant_type must be one of/);
});

test('API-004..006 · Devices: register once, revoke drops it, delete, others refused', async () => {
  const u = await persona();
  const { body } = await appLogin(u);
  const token = 'a'.repeat(64);
  const reg = () => fetch(`${API}/users/${u.id}/devices`, { method: 'POST', headers: authed(access(body)), body: JSON.stringify({ platform: 'ios', token }) });
  expect((await reg()).status).toBeLessThan(300);
  expect((await reg()).status).toBeLessThan(300);
  const list = async (t) => fetch(`${API}/users/${u.id}/devices`, { headers: authed(t) });
  let devices = await (await list(access(body))).json();
  devices = Array.isArray(devices) ? devices : devices.devices || devices.items;
  expect(devices.length).toBe(1);
  const other = await persona();
  expect([403, 404]).toContain((await list(other.token)).status);
  const del = await fetch(`${API}/users/${u.id}/devices/${devices[0]._id || devices[0].id}`, { method: 'DELETE', headers: authed(access(body)) });
  expect(del.status).toBeLessThan(300);
  // register again, then revoke the app session: the device goes with it
  expect((await reg()).status).toBeLessThan(300);
  const rv = await fetch(`${API}/auth/token/revoke`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CoreSync-Client': 'ios' }, body: JSON.stringify({ refresh_token: body.refresh_token }) });
  expect((await rv.json()).message).toBe('Logged out.');
  const again = await appLogin(u);
  let left = await (await list(access(again.body))).json();
  left = Array.isArray(left) ? left : left.devices || left.items;
  expect(left.length).toBe(0);
});

test('ERR-008 · A tab older than the last deploy reloads, then says so', async ({ page }) => {
  await page.goto('/');
  let reloads = 0;
  page.on('load', () => { reloads += 1; });
  await page.route(/\/assets\/Help-[^/]+\.js$/, (route) => route.fulfill({ status: 404, body: 'gone' }));
  await page.getByRole('contentinfo').getByRole('link', { name: 'Help' }).click();
  await expect(page.getByRole('heading', { name: 'CoreSync has been updated' })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole('button', { name: 'Reload' })).toBeVisible();
  expect(reloads).toBe(1);                           // reloaded once by itself, not in a loop
  await page.unroute(/\/assets\/Help-[^/]+\.js$/);
  await page.getByRole('button', { name: 'Reload' }).click();
  await expect(page.getByRole('heading', { level: 1 })).not.toHaveText('CoreSync has been updated');
});
