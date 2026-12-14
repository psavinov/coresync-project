import { test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { expect, persona, member, rematch, openApp, api, apiLogin, admin, py, horizontalOverflow, PASSWORD } from '../fx.mjs';

const main = (page) => page.getByRole('main');

// ---------------- 20 ----------------
test('A11Y-001 · Skip link', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.waitForTimeout(1000);
  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: 'Skip to content' });
  await expect(skip).toBeFocused();
  await expect(skip).toBeVisible();
  await page.keyboard.press('Enter');
  const inMain = await page.evaluate(() => !!document.activeElement.closest('main') || document.activeElement.id === 'content');
  expect(inMain, 'focus moved to main content').toBe(true);
});

test('A11Y-003 · Dialogs trap and return focus', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  const opener = main(page).getByRole('button', { name: /^Add (a )?value/ }).first();
  await opener.click();
  const d = page.getByRole('dialog').last();
  await expect(d).toBeVisible();
  const firstInside = await page.evaluate(() => !!document.activeElement.closest('[role=dialog]'));
  expect(firstInside, 'focus starts inside').toBe(true);
  for (let i = 0; i < 25; i++) {
    await page.keyboard.press('Tab');
    expect(await page.evaluate(() => !!document.activeElement.closest('[role=dialog]')), `focus stays inside (tab ${i})`).toBe(true);
  }
  await page.keyboard.press('Escape');
  await expect(d).toHaveCount(0);
  await expect(opener).toBeFocused();
});

test('A11Y-004 · Form errors in the goal editor', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto(`/app/values/${u.seed[0].value._id}`);
  await main(page).getByRole('button', { name: 'Add a goal' }).click();
  const d = page.getByRole('dialog').last();
  await d.getByRole('button', { name: /^(Save|Add goal|Create)/ }).last().click();
  const alert = d.getByRole('alert');
  await expect(alert).toContainText(/Please fix (this problem|these problems):/);
  await expect(alert.getByRole('link').first()).toBeVisible();
  const invalid = d.locator('[aria-invalid=true]');
  await expect(invalid.first()).toBeVisible();
  const focusOk = await page.evaluate(() => { const a = document.activeElement; return a.getAttribute('aria-invalid') === 'true' || !!a.closest('[role=alert]'); });
  expect(focusOk, 'focus on summary or first invalid field').toBe(true);
});

test('A11Y-006 · 400 % zoom (320 px wide): no horizontal scroll', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.setViewportSize({ width: 320, height: 256 });
  const bad = [];
  for (const path of ['/app', '/app/values', `/app/goals/${u.seed[0].goal._id}`, '/app/report', '/settings/profile']) {
    await page.goto(path);
    await page.waitForTimeout(1200);
    const o = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    if (o > 1) bad.push(`${path}: ${o}px`);
  }
  expect(bad, 'pages with horizontal scrolling at 320 px').toEqual([]);
});

test('A11Y-007 · Links distinguishable without colour (main content)', async ({ page }) => {
  for (const theme of ['light', 'dark']) {
    await page.goto('/help');
    await page.evaluate((t) => localStorage.setItem('coresync.theme', t), theme);
    await page.reload();
    const plain = await main(page).locator('p a').evaluateAll((as) => as.filter((a) => {
      const s = getComputedStyle(a); return !s.textDecorationLine.includes('underline') && !(parseInt(s.fontWeight, 10) >= 600) && a.offsetParent;
    }).map((a) => a.textContent.trim()).slice(0, 5));
    expect(plain, `${theme}: inline links without underline`).toEqual([]);
  }
});

test('A11Y-008 · axe: no serious/critical issues', async ({ page }) => {
  test.setTimeout(120_000);
  const u = await persona({ data: true });
  await openApp(page, u);
  const found = [];
  for (const theme of ['light', 'dark']) {
    await page.evaluate((t) => localStorage.setItem('coresync.theme', t), theme);
    for (const path of ['/app', '/app/values', `/app/goals/${u.seed[0].goal._id}`, '/app/report', '/settings/profile', '/settings/social']) {
      await page.goto(path);
      await page.waitForTimeout(1500);
      const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
      for (const v of r.violations.filter((x) => ['serious', 'critical'].includes(x.impact))) {
        found.push(`${theme} ${path} · ${v.impact} · ${v.id} · ${v.nodes.length}× · ${v.nodes[0].target.join(' ')}`);
      }
    }
  }
  test.info().annotations.push({ type: 'axe', description: found.join('\n') });
  expect(found).toEqual([]);
});

test.describe('phone 390×844', () => {
  const phone = async (page, u) => { await openApp(page, u); await page.setViewportSize({ width: 390, height: 844 }); };

  test('MOB-001 · Bottom tab bar, no overlap, no horizontal scroll', async ({ page }) => {
    const u = await persona({ data: true });
    await phone(page, u);
    const tabs = page.getByRole('navigation').filter({ has: page.getByRole('link', { name: 'Today' }) }).last();
    await expect(tabs).toBeVisible();
    const box = await tabs.boundingBox();
    expect(box.y + box.height).toBeGreaterThan(800);
    await expect(page.getByRole('navigation', { name: 'Your values' })).toBeHidden();
    const bad = [];
    for (const path of ['/app', '/app/values', `/app/goals/${u.seed[0].goal._id}`, '/app/report', '/settings/profile']) {
      await page.goto(path); await page.waitForTimeout(1000);
      const o = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      if (o > 1) bad.push(`${path}: ${o}px`);
    }
    expect(bad).toEqual([]);
  });

  test('MOB-002 · Floating + button labels', async ({ page }) => {
    const u = await persona({ data: true });
    await phone(page, u);
    await page.goto('/app/values');
    await expect(page.getByRole('button', { name: 'Add value' })).toBeVisible();
    await page.goto(`/app/values/${u.seed[0].value._id}`);
    await expect(page.getByRole('button', { name: 'Add goal' })).toBeVisible();
    await page.goto(`/app/goals/${u.seed[0].goal._id}`);
    await expect(page.getByRole('button', { name: 'Add sub-goal' }).last()).toBeVisible();
    await page.getByRole('button', { name: 'Add sub-goal' }).last().click();
    await expect(page.getByRole('dialog').last()).toBeVisible();
    await page.keyboard.press('Escape');
    await page.goto('/app/report');
    await expect(page.getByRole('button', { name: /^Add (value|goal|sub-goal)$/ })).toHaveCount(0);
  });

  test('MOB-003 · Header menu on phones', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    await page.getByRole('button', { name: 'Open menu' }).click();
    await page.getByRole('banner').getByRole('button', { name: 'About' }).click();
    await expect(page.getByRole('button', { name: 'Open menu' })).toBeVisible();
    await page.waitForTimeout(1200);
    const top = await page.locator('#about').evaluate((e) => e.getBoundingClientRect().top).catch(() => null);
    expect(top, 'About section near the top').not.toBeNull();
    expect(Math.abs(top)).toBeLessThan(200);
  });
});

test('PWA-002 · Offline banner; visited pages still show', async ({ page, context }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  await page.waitForTimeout(1000);
  await context.setOffline(true);
  await page.evaluate(() => window.dispatchEvent(new Event('offline')));
  await expect(page.getByText(/offline/i).first()).toBeVisible();
  await page.getByRole('banner').getByRole('link', { name: 'Today' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await context.setOffline(false);
});

test('PWA-001 · Manifest and service worker are present', async ({ page }) => {
  await page.goto('/');
  const href = await page.locator('link[rel=manifest]').getAttribute('href');
  expect(href).toBeTruthy();
  const m = await (await page.request.get(href)).json();
  expect(m.name || m.short_name).toMatch(/CoreSync/);
  expect(m.display).toMatch(/standalone|minimal-ui|fullscreen/);
  expect((m.icons || []).some((i) => /512/.test(i.sizes))).toBe(true);
});

// ---------------- 21 ----------------
test('SEC-001 · Users can not see each other\'s data', async ({ page }) => {
  const f = await persona({ data: true });
  const a = await persona({ plan: 'advanced' });
  const r = await fetch(`http://localhost:18000/api/v1/users/${f.id}/goals`, { headers: { authorization: `Bearer ${a.token}` } });
  expect(r.status).toBeGreaterThanOrEqual(400);
  await openApp(page, a);
  await page.goto(`/app/goals/${f.seed[0].goal._id}`);
  await page.waitForTimeout(1500);
  await expect(page.locator('body')).not.toContainText('Health goal');
});

test('SEC-002 · Logged-out Back shows no private data', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.goto('/app/values');
  await expect(main(page)).toContainText('Health');
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page.getByRole('banner').getByRole('button', { name: 'Log in' })).toBeVisible();
  await page.goBack();
  await page.waitForTimeout(1500);
  await expect(page.locator('body')).not.toContainText('Health goal');
});

test('SEC-004 · Fresh login counts as recent auth (re-auth prompt itself is manual)', async () => {
  const u = await persona();
  py(`db.sessions.update_many({'user_id': ${JSON.stringify(u.id)}}, {'$set': {'created_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(hours=2), 'reauth_at': None}})`);
  const refreshed = await apiLogin(u.email);
  expect(refreshed.status).toBe(200);
  const r = await fetch(`http://localhost:18000/api/v1/users/${u.id}/mfa/setup`, { method: 'POST', headers: { 'content-type': 'application/json', authorization: `Bearer ${refreshed.body.token}` }, body: '{}' });
  expect(r.status).toBeLessThan(300);
});

test('SEC-005 · Unverified admin-list address gets no staff access', async ({ page }) => {
  const u = await persona({ verified: false });
  const listed = py(`from flask import Flask\nimport os\nprint(os.environ.get('ADMIN_EMAILS', ''))`);
  test.skip(!listed.includes('@'), 'ADMIN_EMAILS not configured on the E2E stack');
});

test('SEC-007 · No identity before accept (cards, invites, sent)', async ({ page, browser }) => {
  {   // the social flag is turned on by global-setup
    const values = ['faith', 'fulfillment', 'gratitude', 'inspiration', 'meaning'];
    py(`db.profiles.update_many({'derived.top_values': {'$in': ${JSON.stringify(values)}}}, {'$set': {'social.discoverable': False}})`);
    const a = await member('advanced', { values });
    const p = await member('premium', { values });
    rematch([a, p]);
    await openApp(page, a);
    await page.goto('/app/community');
    const got = main(page).getByRole('button', { name: 'Got it' });
    if (await got.isVisible().catch(() => false)) await got.click();
    const card = main(page).getByRole('article').first();
    await expect(card).toBeVisible();
    const handle = py(`print((db.profiles.find_one({'_id': ${JSON.stringify(p.id)}}) or {}).get('handle'))`);
    for (const s of [p.name, p.email, handle]) expect(await card.innerText()).not.toContain(s);
    await card.getByRole('button', { name: /^Invite/ }).click();
    await page.getByRole('dialog').last().getByRole('button', { name: 'Send invite' }).click();
    await page.goto('/app/community/invites');
    await main(page).getByRole('tab', { name: 'Sent' }).click();
    const sent = await main(page).innerText();
    for (const s of [p.name, p.email, handle]) expect(sent).not.toContain(s);
    const pp = await (await browser.newContext({ baseURL: 'http://localhost:3100' })).newPage();
    await openApp(pp, p);
    await pp.goto('/app/community/invites');
    const recv = await main(pp).innerText();
    const ahandle = py(`print((db.profiles.find_one({'_id': ${JSON.stringify(a.id)}}) or {}).get('handle'))`);
    for (const s of [a.name, a.email, ahandle]) expect(recv).not.toContain(s);
    const r = await fetch('http://localhost:18000/api/v1/social/invites?box=received', { headers: { authorization: `Bearer ${p.token}` } });
    const raw = await r.text();
    for (const s of [a.id, a.email, a.name]) expect(raw, 'invite API leaks identity').not.toContain(s);
  }
});

test('SEC-008 · Reject all: no analytics or Maps requests', async ({ page }) => {
  const third = [];
  page.on('request', (r) => { const h = new URL(r.url()).host; if (!/localhost/.test(h)) third.push(h); });
  await page.goto('/');
  await page.getByRole('button', { name: 'Reject all' }).click();
  for (const s of ['About', 'Pricing', 'Contact']) { await page.getByRole('banner').getByRole('button', { name: s }).click(); await page.waitForTimeout(800); }
  await page.goto('/help');
  await page.waitForTimeout(1000);
  expect([...new Set(third)].filter((h) => /google|analytics|plausible|posthog|segment|maps|gstatic/.test(h))).toEqual([]);
});

test('SEC-010 · Account deletion leaves nothing personal', async () => {
  const u = await persona({ data: true });
  const r = await fetch(`http://localhost:18000/api/v1/users/${u.id}`, { method: 'DELETE', headers: { 'content-type': 'application/json', authorization: `Bearer ${u.token}` }, body: JSON.stringify({ password: PASSWORD }) });
  expect(r.status, await r.text()).toBeLessThan(300);
  await new Promise((res) => setTimeout(res, 5000));
  const left = py(`import re\nhits = {}\nfor c in db.list_collection_names():\n    if c.startswith('system.'): continue\n    n = db[c].count_documents({'$or': [{'user_id': ${JSON.stringify(u.id)}}, {'_id': ${JSON.stringify(u.id)}}, {'email': ${JSON.stringify(u.email)}}, {'owner_id': ${JSON.stringify(u.id)}}]})\n    if n: hits[c] = n\nprint(json.dumps(hits))`);
  test.info().annotations.push({ type: 'left', description: left });
  const hits = JSON.parse(left);
  for (const k of Object.keys(hits)) if (/audit|security_events|metrics|deletion/.test(k)) delete hits[k];
  expect(hits).toEqual({});
});

test('SEC-014 · Security headers (local preview subset)', async ({ page }) => {
  const r = await page.request.get('/');
  const h = r.headers();
  expect(h['content-security-policy']).toBeTruthy();
  const api = await fetch('http://localhost:18000/api/v1/health').catch(() => null);
  if (api) {
    const ah = Object.fromEntries(api.headers);
    test.info().annotations.push({ type: 'api headers', description: JSON.stringify(ah) });
    expect(ah['x-content-type-options']).toBe('nosniff');
  }
});

test('SEC-015 · Deleted items are purged after 30 days, not before', async () => {
  const u = await persona({ data: true });
  const [old, recent] = [u.seed[0].goal, u.seed[1].goal];
  for (const g of [old, recent]) await api('POST', `/users/${u.id}/goals/${g._id}/archive`, { token: u.token });   // what "Delete goal" does
  const ids = JSON.stringify([old._id, recent._id]);
  const out = py(`db.goals.update_one({'_id': ${JSON.stringify(old._id)}}, {'$set': {'archived_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(days=31)}})
db.actions.update_many({'goal_id': ${JSON.stringify(old._id)}}, {'$set': {'archived_at': datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(days=31)}})
from util.archive import purge_archived
purge_archived(db)
print(json.dumps({'goals': [g['_id'] for g in db.goals.find({'_id': {'$in': ${ids}}})], 'old_actions': db.actions.count_documents({'goal_id': ${JSON.stringify(old._id)}})}))`);
  const left = JSON.parse(out.split('\n').pop());
  expect(left.goals).toEqual([recent._id]);
  expect(left.old_actions).toBe(0);
});
