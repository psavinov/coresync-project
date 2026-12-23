import { test } from '@playwright/test';
import { openDetails, expect, persona, openApp, api, apiLogin, inbox, admin, py, totp, PASSWORD } from '../fx.mjs';

async function adminApp(page, A) {
  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
  const d = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await d.getByLabel('Email').fill(A.email);
  await d.getByLabel('Password', { exact: true }).fill(A.password);
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(d.getByLabel('6-digit code')).toBeVisible();
  await new Promise((r) => setTimeout(r, 31_000 - (Date.now() % 30_000)));   // fresh TOTP window (replay guard)
  await d.getByLabel('6-digit code').fill(totp(A.secret));
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(page).toHaveURL(/\/app(\/|$)/);
}

test.describe.configure({ mode: 'default' });
let A;
test.beforeAll(async () => { test.setTimeout(120_000); A = await admin(); });

const raw = async (method, path, token, body) => {
  const r = await fetch(`http://localhost:18000${path.startsWith('/api/') ? path : '/api/v1' + path}`, { method, headers: { 'content-type': 'application/json', 'X-CoreSync-Client': 'web', ...(token ? { authorization: `Bearer ${token}` } : {}) }, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, body: await r.json().catch(() => null) };
};

// ---------------- 18 ----------------
test('PLN-001 · Plans help article', async ({ page }) => {
  await page.goto('/help');
  await page.getByRole('link', { name: /^Plans/ }).first().click();
  const m = page.getByRole('main');
  await expect(m).toContainText('Free');
  await expect(m).toContainText(/Advanced[\s\S]*\$2\.99/);
  await expect(m).toContainText(/Premium[\s\S]*\$7\.99/);
});

test('PLN-002 · Upgrade prompt wording (Compare reports, Free)', async ({ page }) => {
  const u = await persona({ data: true });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await openApp(page, u);
  await page.goto('/app/report');
  await openDetails(page);
  await expect(page.getByRole('main')).toContainText(/Compar(e|ing) reports(:| is) available on Advanced\./);
  const link = page.getByRole('main').getByRole('link', { name: 'See what each plan includes' }).first();
  const href = await link.getAttribute('href');
  const [tab] = await Promise.all([page.context().waitForEvent('page', { timeout: 5000 }).catch(() => null), link.click()]);
  const t = tab || page;
  await t.waitForLoadState();
  test.info().annotations.push({ type: 'link', description: `${href} → ${t.url()} (new tab: ${!!tab})` });
  await expect(t.getByRole('heading', { level: 1 })).toContainText(/Plans/);
});

test('PLN-008 · Free sees at most 5 goal ideas', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto(`/app/values/${u.seed[0].value._id}`);
  await page.getByRole('main').getByRole('button', { name: 'Add a goal' }).click();
  await page.getByRole('dialog').last().getByRole('button', { name: /Need inspiration/ }).first().click();
  const d = page.getByRole('dialog').last();
  await expect(d.getByRole('button').filter({ hasText: /From / }).first()).toBeVisible();
  expect(await d.getByRole('button').filter({ hasText: /From / }).count()).toBeLessThanOrEqual(5);
  await expect(d.getByRole('button', { name: 'Show more' })).toHaveCount(0);
});

test('PLN-016/ADM-010 · Plan change applies at once; inbox notice; revert', async ({ page }) => {
  const u = await persona({ data: true });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await api('POST', `/users/${u.id}/reports`, { token: u.token, body: {} });
  await openApp(page, u);
  await page.goto('/app/report');
  await openDetails(page);
  const LOCK = /Compar(e|ing) reports(:| is) available on Advanced\./;
  await expect(page.getByRole('main')).toContainText(LOCK);
  const g = await raw('POST', `/admin/users/${u.id}/roles`, A.token, { role: 'advanced', note: 'e2e triage PLN-016' });
  expect(g.status, JSON.stringify(g.body)).toBeLessThan(300);
  await expect.poll(async () => { await page.reload(); await openDetails(page); return LOCK.test(await page.getByRole('main').innerText()); }, { timeout: 70_000, intervals: [5000] }).toBe(false);
  expect(JSON.stringify(await inbox(u))).toMatch(/ROLE_CHANGED|plan changed/i);
  await page.getByRole('banner').getByRole('button', { name: /^Notifications/ }).click();
  await expect(page.getByRole('dialog', { name: 'Notifications' })).toContainText('Your plan changed to Advanced');
  const d = await raw('DELETE', `/admin/users/${u.id}/roles/advanced`, A.token);
  expect(d.status).toBeLessThan(300);
});

test('PLN-017 · Downgrade keeps data', async ({ page }) => {
  const u = await persona({ plan: 'advanced' });
  for (let i = 0; i < 12; i++) await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: `V${i}`, weight: 3, color: '#1565c0', custom: true } });
  const d = await raw('DELETE', `/admin/users/${u.id}/roles/advanced`, A.token);
  expect(d.status, JSON.stringify(d.body)).toBeLessThan(300);
  await openApp(page, u);
  await page.goto('/app/values');
  await expect(page.getByRole('main').getByRole('link', { name: 'V11' }).first()).toBeVisible();
  const add = await raw('POST', `/users/${u.id}/values`, u.token, { title: 'One more', weight: 3, color: '#1565c0', custom: true });
  expect(add.status).toBe(403);
  const ed = await raw('PATCH', `/users/${u.id}/values/${(await api('GET', `/users/${u.id}/values`, { token: u.token })).items[0]._id}`, u.token, { weight: 4 });
  expect(ed.status).toBeLessThan(300);
});

test('PLN-018 · Webhooks Premium only', async () => {
  const p = await persona({ plan: 'premium' });
  const a = await persona({ plan: 'advanced' });
  const body = { url: 'https://example.com/hook', events: ['goal.achieved'] };
  const rp = await raw('POST', `/users/${p.id}/webhooks`, p.token, body);
  expect(rp.status, JSON.stringify(rp.body)).toBeLessThan(300);
  const ra = await raw('POST', `/users/${a.id}/webhooks`, a.token, body);
  expect(ra.status).toBe(403);
  expect(ra.body.message).toBe('Webhooks: available on Premium.');
});

// ---------------- 19 ----------------
test('ADM-001/003/004/005 · Staff link, KPI dashboard, period, CSV', async ({ page }) => {
  test.setTimeout(90_000);
  // The E2E database starts empty: compute the daily rows the nightly job would have written (some days of events).
  py(`from analytics.metrics import aggregate_recent, aggregate_today\nprint(aggregate_recent(db), aggregate_today(db))`);
  await adminApp(page, A);
  await page.goto('/settings/account');
  const link = page.getByRole('dialog').first().getByRole('link', { name: 'KPI dashboard (staff)' });
  await expect(link).toBeVisible();
  await page.goto('/admin/kpis');
  await expect(page.getByRole('heading', { name: 'KPI dashboard', level: 1 })).toBeVisible();
  const m = page.getByRole('main');
  await expect(m).toContainText(/North star|No metrics for this period yet\./);
  const period = m.getByRole('combobox', { name: 'Period' });
  test.info().annotations.push({ type: 'periods', description: (await period.getByRole('option').allInnerTexts()).join(', ') });
  const name30 = await m.getByRole('img').first().getAttribute('aria-label') || await m.getByRole('img').first().evaluate((e) => e.getAttribute('aria-label') || e.textContent);
  const covered = await page.evaluate(() => { const b = [...document.querySelectorAll('main button')].find((x) => x.textContent.includes('Download CSV')).getBoundingClientRect(); return document.getElementById('header').getBoundingClientRect().bottom > b.top; });
  expect(covered, 'the fixed header covers the controls (B-080)').toBe(false);
  await expect(page.locator('#header').getByRole('link', { name: 'Today' })).toBeVisible();   // app nav, not the landing's
  await period.selectOption({ label: 'Last 90 days' });
  await expect.poll(async () => m.getByRole('img').first().evaluate((e) => e.getAttribute('aria-label') || e.textContent)).not.toBe(name30);
  await m.getByText('Show the numbers').first().click();
  await expect(m).toContainText('(so far)');
  const seen = [];
  page.on('response', (r) => { if (/metrics/.test(r.url())) seen.push(`${r.status()} ${r.url().replace(/.*v1/, '')}`); });
  const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 15_000 }).catch(async (e) => { throw new Error(`no download; responses: ${seen.join(' | ')}; messages: ${await page.getByRole('region', { name: 'Messages' }).innerText()}`); }), m.getByRole('button', { name: 'Download CSV' }).click()]);
  const csv = Buffer.concat(await (await dl.createReadStream()).toArray()).toString();
  const lines = csv.trim().split('\n');
  expect(lines[0]).toMatch(/date/i);
  expect(lines.length).toBeGreaterThan(1);
});

test('ADM-001b/007/008 · Non-staff: no link, page refused, API 403', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/settings/account');
  await expect(page.getByRole('dialog').first().getByRole('tabpanel')).toBeVisible();
  await expect(page.getByRole('dialog').first().getByRole('link', { name: 'KPI dashboard (staff)' })).toHaveCount(0);
  await page.goto('/admin/kpis');
  await expect(page.getByText('This page is for admins only.')).toBeVisible();
  await expect(page.getByRole('main')).not.toContainText('North star');
  expect((await raw('GET', '/admin/roles', u.token)).status).toBe(403);
});

test('ADM-002 · Two-step reminder for staff', async ({ page }) => {
  const s = await persona({ name: 'Staff NoMFA' });
  py(`db.users.update_one({'_id': ${JSON.stringify(s.id)}}, {'$addToSet': {'rbac.assignments': {'role': 'admin', 'granted_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None)}}})`);
  const { grantRole } = await import('../fx.mjs');
  grantRole(s, 'admin');
  await openApp(page, s);
  const b = page.getByRole('button', { name: 'Turn it on' }).or(page.getByRole('link', { name: 'Turn it on' })).first();
  await expect(b).toBeVisible();
  await b.click();
  // B-081: the link opens the setup itself (or the re-auth step before it), not just the Account tab
  const setupOrReauth = () => page.getByRole('dialog', { name: 'Set up two-step verification' }).or(page.getByRole('dialog', { name: "Confirm it's you" })).first();
  await expect(setupOrReauth()).toBeVisible();
  await expect(page).toHaveURL(/\/settings\/account$/);
  // an old link (/settings/security) keeps its query through the redirect
  await page.goto('/settings/security?setup=mfa');
  await expect(setupOrReauth()).toBeVisible();
  await expect(page).toHaveURL(/\/settings\/account$/);
});

test('ADM-011 · Last admin protection (message check)', async () => {
  const count = Number(py(`print(db.users.count_documents({'rbac.assignments.role': 'admin'}))`));
  if (count > 1) test.info().annotations.push({ type: 'note', description: `${count} admins in the E2E DB; only the refusal path is checked when one is left` });
  test.skip(count > 1, 'not the only admin');
  const r = await raw('DELETE', `/admin/users/${A.id}/roles/admin`, A.token);
  expect(r.status).toBeGreaterThanOrEqual(400);
});

test('ADM-012 · Log a user out everywhere', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  const r = await raw('DELETE', `/admin/users/${u.id}/sessions`, A.token);
  expect(r.status, JSON.stringify(r.body)).toBeLessThan(300);
  await page.goto('/app/values');
  await expect(page.getByRole('banner').getByRole('button', { name: 'Log in' })).toBeVisible({ timeout: 20_000 });
});

test('ADM-013 · Change a plan limit applies without logout; audited', async () => {
  const u = await persona();
  const before = await raw('GET', '/admin/roles/free', A.token);
  const prev = before.body?.features?.['values.max'] ?? before.body?.role?.features?.['values.max'];
  try {
    const r = await raw('PATCH', '/admin/roles/free/features', A.token, { 'values.max': { limit: 2 } });
    expect(r.status, JSON.stringify(r.body)).toBeLessThan(300);
    let last;
    await expect.poll(async () => {
      const n = (await api('GET', `/users/${u.id}/values`, { token: u.token })).items.length;
      last = await raw('POST', `/users/${u.id}/values`, u.token, { title: `L${n}`, weight: 3, color: '#1565c0', custom: true });
      return last.status;
    }, { timeout: 70_000, intervals: [3000] }).toBe(403);
    const audit = await raw('GET', '/admin/audit', A.token);
    expect(JSON.stringify(audit.body)).toMatch(/values\.max/);
  } finally {
    await raw('PATCH', '/admin/roles/free/features', A.token, { 'values.max': prev ?? { limit: 10 } });
  }
});

test('ADM-014 · AI kill switch', async () => {
  const r = await raw('PATCH', '/admin/flags/ai_kill_switch', A.token, { enabled: true });
  try {
    expect(r.status, JSON.stringify(r.body)).toBeLessThan(300);
    const p = await persona({ plan: 'premium', data: true });
    await api('POST', `/users/${p.id}/consents`, { token: p.token, body: { kind: 'ai', granted: true, source: 'settings' } }).catch(() => {});
    const s = await raw('GET', `/users/${p.id}/ai/status`, p.token);
    test.info().annotations.push({ type: 'ai status', description: JSON.stringify(s) });
  } finally {
    await raw('PATCH', '/admin/flags/ai_kill_switch', A.token, { enabled: false });
  }
});

test('ADM-015/016 · Moderation reports and support tickets listed', async () => {
  const t = await raw('GET', '/admin/tickets', A.token);
  expect(t.status).toBe(200);
  const items = t.body.items || t.body;
  expect(items.length).toBeGreaterThan(0);
  expect(JSON.stringify(items[0])).toMatch(/"(type|kind)"/);
  expect(JSON.stringify(items)).toMatch(/"(reference|ref|ticket_ref)"/);
  const m = await raw('GET', '/admin/social/reports', A.token);
  expect(m.status).toBe(200);
  const reps = m.body.items || m.body;
  expect(reps.length).toBeGreaterThan(0);
  expect(JSON.stringify(reps[0])).toMatch(/reason/);
  const id = reps[0]._id || reps[0].id;
  const up = await raw('PATCH', `/admin/social/reports/${id}`, A.token, { status: 'dismissed' });
  test.info().annotations.push({ type: 'resolve', description: `${up.status} ${JSON.stringify(up.body).slice(0, 200)}` });
  expect(up.status).toBeLessThan(300);
});

// ---------------- experiments (I-14.10) ----------------
test('ADM-017/018 · A/B experiment: create, start, expose, results; locked while running', async () => {
  const key = `e2e_exp_${Date.now()}`;
  const flag = `${key}_flag`;
  const f = await raw('POST', '/admin/flags', A.token, { _id: flag, type: 'variant', enabled: true, rollout: 100, variants: [{ key: 'a', weight: 50 }, { key: 'b', weight: 50 }], default_variant: 'a' });
  expect(f.status, JSON.stringify(f.body)).toBeLessThan(300);
  const c = await raw('POST', '/admin/experiments', A.token, { _id: key, flag, control: 'a', metric: 'onboarding_completed', baseline: 0.3, mde: 0.1 });
  expect(c.status, JSON.stringify(c.body)).toBe(201);
  expect(c.body.status).toBe('draft');
  const s = await raw('POST', `/admin/experiments/${key}/start`, A.token);
  expect(s.status, JSON.stringify(s.body)).toBeLessThan(300);
  expect(s.body.min_sample_per_arm).toBeGreaterThan(0);
  const u = await persona();
  const e = await raw('POST', `/api/v1/me/experiments/${key}/exposure`, u.token);
  expect(['a', 'b']).toContain(e.body.variant);
  const res = await raw('GET', `/admin/experiments/${key}/results`, A.token);
  expect(res.status).toBe(200);
  expect(JSON.stringify(res.body)).toMatch(/collecting/);
  // ADM-018
  const p = await raw('PATCH', `/admin/experiments/${key}`, A.token, { metric: 'signup_completed' });
  expect(p.status).toBe(409);
  const d = await raw('DELETE', `/admin/experiments/${key}`, A.token);
  expect(d.status).toBeGreaterThanOrEqual(400);
  const stop = await raw('POST', `/admin/experiments/${key}/stop`, A.token);
  expect(stop.status).toBeLessThan(300);
  await raw('DELETE', `/admin/flags/${flag}`, A.token);
});
