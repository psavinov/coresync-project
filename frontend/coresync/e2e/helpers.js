// Seed/reset helpers for the E2E suite (I-12.15): users through the real API (with the ALTCHA proof of work,
// like the browser widget), emails through the Mailpit API, and the UI login.
import { createHash } from 'node:crypto';
import { expect } from '@playwright/test';
import { E2E } from './config.js';

export const PASSWORD = 'Correct-Horse-9-Battery';
const MIN_FILL_MS = 3_100;            // util/bot_protection.MIN_FILL_SECONDS + a margin

let counter = 0;
export function uniqueEmail(tag = 'user') {
  counter += 1;
  return `e2e+${tag}-${Date.now().toString(36)}-${process.pid}-${counter}@example.com`;
}

export async function api(method, path, { body, token } = {}) {
  const res = await fetch(E2E.api + (path.startsWith('/api/') ? path : `/api/v1${path}`), {   // I-15.01
    method,
    headers: {
      'Content-Type': 'application/json', 'X-CoreSync-Client': 'web', 'X-Timezone': 'Europe/Madrid',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) throw new Error(`${method} ${path} → ${res.status} ${text.slice(0, 300)}`);
  return data;
}

/** Solve an ALTCHA challenge the way the widget does; resolves once the minimum fill time has passed. */
export async function solveAltcha() {
  const ch = await api('GET', '/auth/challenge');
  const started = Date.now();   // after the response: the server stamps "issued" while the request is in flight
  let number = -1;
  for (let i = 0; i <= ch.maxnumber; i += 1) {
    if (createHash('sha256').update(`${ch.salt}${i}`).digest('hex') === ch.challenge) { number = i; break; }
  }
  if (number < 0) throw new Error('ALTCHA challenge not solvable');
  const { algorithm, challenge, salt, signature } = ch;
  const payload = Buffer.from(JSON.stringify({ algorithm, challenge, salt, signature, number })).toString('base64');
  await new Promise((r) => setTimeout(r, Math.max(0, MIN_FILL_MS - (Date.now() - started))));
  return payload;
}

/**
 * A signed-up (unverified) user: { id, token, email, password, name }. The first-login wizard (I-04.17) is marked
 * skipped so journeys start on Today; pass `onboarding: null` to meet it.
 */
export async function createUser({ name = 'E2E User', language = 'en', theme, tag, onboarding = 'skipped' } = {}) {
  const email = uniqueEmail(tag);
  const user = await api('POST', '/users', {
    body: {
      name, email, password: PASSWORD, agreed_with_terms: true, subscribed_to_news: false,
      date_of_birth: '1990-01-01T00:00:00', language, ...(theme ? { theme } : {}), altcha: await solveAltcha(),
    },
  });
  if (onboarding) {
    await api('PUT', `/users/${user._id}/onboarding`, { token: user.token, body: { status: onboarding, step: 0 } });
  }
  return { id: user._id, token: user.token, email, password: PASSWORD, name };
}

/** Value → goal → daily action for `user`, starting today. Returns { value, goal, action }. */
export async function seedValueGoalAction(user, { value = 'Health', goal = 'Run 5k', action = 'Morning run' } = {}) {
  const auth = { token: user.token };
  const v = await api('POST', `/users/${user.id}/values`, { ...auth, body: { title: value, weight: 5, color: '#2e7d32', custom: true } });
  const g = await api('POST', `/users/${user.id}/goals`, { ...auth, body: { title: goal, weight: 4, value_id: v._id, min: '1 run a week' } });
  const today = new Date();
  const day = (d) => d.toISOString().slice(0, 10);
  const a = await api('POST', `/users/${user.id}/actions`, {
    ...auth,
    body: {
      summary: action, goal_id: g._id, value_id: v._id, type: 'min', repeat: true, repeat_rule: 'daily', notify: false,
      start_date: `${day(today)}T07:00:00`, end_date: `${day(new Date(today.getTime() + 30 * 864e5))}T08:00:00`,
    },
  });
  return { value: v, goal: g, action: a };
}

// --- Mailpit (http://localhost:18025, API docs: /api/v1) ---------------------------------------------------

export async function clearMailbox() {
  await fetch(`${E2E.mailpit}/api/v1/messages`, { method: 'DELETE' });
}

/** Waits for the newest email to `to` (optionally with a subject matching `subject`); returns { subject, text, html }. */
export async function waitForEmail(to, { subject, timeout = 20_000 } = {}) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    const res = await fetch(`${E2E.mailpit}/api/v1/search?query=${encodeURIComponent(`to:"${to}"`)}`);
    const { messages = [] } = await res.json();
    const hit = messages.find((m) => !subject || subject.test(m.Subject));
    if (hit) {
      const msg = await (await fetch(`${E2E.mailpit}/api/v1/message/${hit.ID}`)).json();
      return { subject: msg.Subject, text: msg.Text, html: msg.HTML };
    }
    await new Promise((r) => setTimeout(r, 300));
  }
  throw new Error(`No email to ${to}${subject ? ` matching ${subject}` : ''} within ${timeout / 1000}s`);
}

export function firstLink(text, pathPart) {
  const link = (text.match(/https?:\/\/\S+/g) || []).find((url) => url.includes(pathPart));
  if (!link) throw new Error(`No link containing ${pathPart} in:\n${text}`);
  return link.replace(/[>)\].,]+$/, '');
}

// --- UI ------------------------------------------------------------------------------------------------------

export async function logIn(page, user) {
  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
  const dialog = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await dialog.getByLabel('Email').fill(user.email);
  await dialog.getByLabel('Password', { exact: true }).fill(user.password);
  await dialog.getByRole('button', { name: 'Log in' }).click();
  // B-047: logging in on the landing page opens the app; the header shows the profile menu instead of "Log in".
  await expect(page).toHaveURL(/\/app(\/|$)/);
  await expect(page.getByRole('banner').getByRole('button', { name: user.name })).toBeVisible();
  await answerCookieNotice(page);
}

/**
 * Answer the cookie notice ("Reject all", the first action) as a visitor would, so the non-modal banner doesn't sit
 * over the page under test (B-038). Found by its structure, so it works in every locale; tests of the notice itself
 * (cookie-banner.spec.js, the anonymous a11y pages) don't call it.
 */
export async function answerCookieNotice(page) {
  const notice = page.locator('section[aria-labelledby="cookie-title"]');
  if (await notice.isVisible()) {
    await notice.getByRole('button').first().click();
    await expect(notice).toBeHidden();
  }
}

/** Log in and open the app (Today). */
export async function openApp(page, user) {
  await logIn(page, user);
  await page.goto('/app');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
}
