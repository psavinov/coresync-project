// Triage fixtures: personas on the isolated E2E stack (coresync-e2e only).
import { createHmac } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { expect } from '@playwright/test';
import * as H from '../../frontend/coresync/e2e/helpers.js';
import { E2E } from '../../frontend/coresync/e2e/config.js';
export * from '../../frontend/coresync/e2e/helpers.js';
export { E2E };

const CONTAINER = 'coresync-e2e-api-1';

// Retry node-side fetches on network errors and log the cause (triage harness only).
if (!globalThis.__fetchWrapped) {
  const orig = globalThis.fetch;
  globalThis.fetch = async (url, opts) => {
    for (let i = 0; ; i++) {
      try { return await orig(url, opts); } catch (e) {
        console.error(`[fetch-retry ${i}] ${opts?.method || 'GET'} ${url}: ${e.cause?.code || e.cause?.message || e.message}`);
        if (i >= 3) throw e;
        await new Promise((r) => setTimeout(r, 500 * (i + 1)));
      }
    }
  };
  globalThis.__fetchWrapped = true;
}

/** Run Python inside the E2E api container with `db` connected to coresync_e2e. */
export function py(code) {
  const script = `import json, datetime\nfrom scripts._db import connect\ndb = connect()\nassert db.name == 'coresync_e2e'\n${code}\n`;
  return execFileSync('docker', ['exec', '-i', CONTAINER, 'python', '-'], { input: script, encoding: 'utf8' }).trim();
}

export function totp(base32Secret, at = Date.now()) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bits = '';
  for (const ch of base32Secret.replace(/=+$/, '').toUpperCase()) bits += alphabet.indexOf(ch).toString(2).padStart(5, '0');
  const key = Buffer.from(bits.match(/.{8}/g).map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(at / 30_000)));
  const mac = createHmac('sha1', key).update(counter).digest();
  const off = mac[mac.length - 1] & 0xf;
  return String((mac.readUInt32BE(off) & 0x7fffffff) % 1_000_000).padStart(6, '0');
}

export function verify(user) {
  py(`db.users.update_one({'_id': ${JSON.stringify(user.id)}}, {'$set': {'email_verified': True}})`);
}
export function age(user, days = 30) {
  const then = `datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(days=${days})`;
  py(`db.users.update_one({'_id': ${JSON.stringify(user.id)}}, {'$set': {'create_date': ${then}}})
db.users.update_one({'_id': ${JSON.stringify(user.id)}, 'onboarding.finished_at': {'$exists': True}}, {'$set': {'onboarding.finished_at': ${then}}})`);
}
/** AI coaching test data (plans/16-ai-coach-v2.md): `scripts.seed_coaching_demo` in the E2E API container. */
export function coachingDemo(user, scenarios = []) {
  const args = ['exec', CONTAINER, 'python', '-m', 'scripts.seed_coaching_demo', '--email', user.email, '--yes-test-data'];
  for (const s of scenarios) args.push('--scenario', s);
  return execFileSync('docker', args, { encoding: 'utf8' }).trim();
}

export function grantRole(user, role) {
  py(`from rbac.assignments import grant\ngrant(db, ${JSON.stringify(user.id)}, ${JSON.stringify(role)}, granted_by='e2e-triage', note='triage')`);
}

/**
 * persona({ plan: 'free'|'advanced'|'premium', verified, aged, data, name, language, dob })
 * data: seeds 3 values (Health, Family, Growth) each with a goal with targets and a daily action due today.
 */
export async function persona({ plan = 'free', verified = true, aged = true, data = false, name, tag, language = 'en', onboarding } = {}) {
  const user = await H.createUser({ name: name || `${plan[0].toUpperCase()}${plan.slice(1)} Tester`, tag: tag || plan, language, ...(onboarding !== undefined ? { onboarding } : {}) });
  if (verified) verify(user);
  if (aged) age(user);
  if (plan !== 'free') grantRole(user, plan);
  if (data) user.seed = await seedData(user);
  return user;
}

export async function seedData(user, values = ['Health', 'Family', 'Growth']) {
  const out = [];
  const colors = ['#2e7d32', '#1565c0', '#6a1b9a', '#c62828', '#ef6c00'];
  for (const [i, v] of values.entries()) {
    out.push(await H.seedValueGoalAction(user, { value: v, goal: `${v} goal`, action: `${v} action` }));
  }
  return out;
}

export async function apiLogin(email, password = H.PASSWORD) {
  const res = await fetch(`${E2E.api}/api/v1/auth/login`, {
    method: 'POST',
    headers: { Authorization: 'Basic ' + Buffer.from(`${email}:${password}`).toString('base64'), 'X-CoreSync-Client': 'web' },
  });
  return { status: res.status, body: await res.json().catch(() => null) };
}

/** A verified admin with MFA on, logged in with the second factor: { ...user, token (mfa) , secret }. */
export async function admin() {
  const user = await persona({ plan: 'free', name: 'Admin Tester', tag: 'admin' });
  grantRole(user, 'admin');
  const { secret } = await H.api('POST', `/users/${user.id}/mfa/setup`, { token: user.token, body: {} });
  const en = await H.api('POST', `/users/${user.id}/mfa/enable`, { token: user.token, body: { code: totp(secret) } });
  const first = await apiLogin(user.email);
  await new Promise((r) => setTimeout(r, 31_000 - (Date.now() % 30_000)));   // next TOTP window (used-code replay guard)
  const done = await H.api('POST', '/auth/mfa', { body: { mfa_token: first.body.mfa_token, code: totp(secret) } });
  return { ...user, token: done.token, secret, recovery: en.recovery_codes };
}

export const isoDay = (offsetDays = 0) => new Date(Date.now() + offsetDays * 864e5).toISOString().slice(0, 10);

/** Fail the test if the page shows a raw i18n key like `landing.hero.title`. */
export async function expectNoRawKeys(page) {
  const text = await page.locator('body').innerText();
  const raw = text.match(/\b[a-z]+(?:\.[a-z][A-Za-z0-9_]+){2,}\b/g) || [];
  expect(raw.filter((k) => !/\.(com|me|co|info|org|html?|js|png|io)\b/.test(k) && !k.includes('@'))).toEqual([]);
}

/** Elements overflowing the viewport horizontally (layout sanity). */
export async function horizontalOverflow(page) {
  return page.evaluate(() => {
    const w = document.documentElement.clientWidth;
    const out = [];
    for (const el of document.querySelectorAll('body *')) {
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      if (r.width && r.right > w + 1 && cs.visibility !== 'hidden' && cs.position !== 'fixed') {
        if (!el.closest('[aria-hidden="true"], .visually-hidden, .sr-only')) out.push(`${el.tagName.toLowerCase()}.${[...el.classList].join('.')} → ${Math.round(r.right)}`);
      }
    }
    return out.slice(0, 10);
  });
}

export { expect };

export async function inbox(user, token = user.token) {
  const r = await H.api('GET', `/users/${user.id}/inbox`, { token });
  return r.items || r.notifications || r;
}

/** Community-ready persona: verified, 8 days old, 5 shared values, consent + discoverable. Call `rematch()` after making all. */
export async function member(plan = 'advanced', opts = {}) {
  const u = await persona({ plan, data: false, ...opts });
  py(`db.users.update_one({'_id': ${JSON.stringify(u.id)}}, {'$addToSet': {'cohorts': 'beta'}})`);
  u.seed = [];
  for (const [i, key] of (opts.values || ['achievement', 'ambition', 'dependability', 'expertise', 'initiative']).entries()) {
    const v = await H.api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: key[0].toUpperCase() + key.slice(1), template_key: key, weight: 5 - Math.min(i, 2), color: '#2e7d32' } });
    const g = await H.api('POST', `/users/${u.id}/goals`, { token: u.token, body: { title: `${key} goal`, weight: 3, value_id: v._id, min: '1 a week' } });
    u.seed.push({ value: v, goal: g });
  }
  await H.api('POST', `/users/${u.id}/consents`, { token: u.token, body: { kind: 'matching_values', granted: true, source: 'community_setup' } });
  await H.api('PATCH', `/users/${u.id}/profile`, { token: u.token, body: { intents: ['accountability_partner'], languages: ['en'], social: { discoverable: true } } });
  return u;
}
/** Recompute derived signals and match lists for these users (the scheduler would do it within minutes). */
export function rematch(users) {
  const ids = JSON.stringify(users.map((u) => u.id));
  return py(`from app_factory import create_app\nfrom util import derived_signals\nfrom social import matching\nctx = create_app().app_context(); ctx.push()\nfor i in ${ids}: derived_signals.recompute(db, i)\nfor i in ${ids}: matching.recompute_for(db, i)\nprint({i: db.match_candidates.count_documents({'user_id': i}) for i in ${ids}})`);
}

/** I-02.27: open the report's "Details" if it is closed (remembered per user on the device). */
export async function openDetails(page) {
  const summary = page.getByRole('main').locator('summary').filter({ has: page.getByRole('heading', { name: 'Details' }) });
  await summary.waitFor();
  if (!(await summary.evaluate((el) => el.parentElement.open))) await summary.click();
}

/** DS-23: open an editor's "More options" section if it is closed (its state is remembered per user). */
export async function openMore(scope) {
  const toggle = scope.getByRole('button', { name: /^More options/ });
  if (await toggle.count()) await toggle.click();
}
