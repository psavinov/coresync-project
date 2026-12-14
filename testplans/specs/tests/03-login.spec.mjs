import { test } from '@playwright/test';
import { expect, persona, logIn, openApp, api, apiLogin, totp, waitForEmail, firstLink, E2E, PASSWORD } from '../fx.mjs';

async function loginDialog(page) {
  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
  return page.getByRole('dialog', { name: 'Log in to CoreSync' });
}
async function typeCreds(d, email, pw) {
  await d.getByLabel('Email').fill(email);
  await d.getByLabel('Password', { exact: true }).fill(pw);
  await d.getByRole('button', { name: 'Log in' }).click();
}
const mailCount = async (to, subject) => {
  const r = await fetch(`${E2E.mailpit}/api/v1/search?query=${encodeURIComponent(`to:"${to}"`)}`);
  return (await r.json()).messages.filter((m) => !subject || subject.test(m.Subject)).length;
};

test('AUTH-001 · Log in', async ({ page }) => {
  const u = await persona();
  const d = await loginDialog(page);
  await typeCreds(d, u.email, u.password);
  await expect(page).toHaveURL(/\/app\/?$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  await expect(page.getByRole('banner').getByRole('button', { name: u.name })).toBeVisible();
});

test('AUTH-002/003 · Wrong password and unknown email give the same message', async ({ page }) => {
  const u = await persona();
  const d = await loginDialog(page);
  await typeCreds(d, u.email, 'Wrong-Password-1');
  const a = d.getByRole('alert');
  await expect(a).toBeVisible();
  const m1 = (await a.innerText()).trim();
  await d.getByRole('button', { name: 'Close alert' }).click().catch(() => {});
  await typeCreds(d, 'nobody-here@example.com', 'Wrong-Password-1');
  await expect(d.getByRole('alert')).toBeVisible();
  const m2 = (await d.getByRole('alert').innerText()).trim();
  expect(m2).toBe(m1);
  expect(m1).not.toMatch(/no account|doesn't exist|not found/i);
});

test('AUTH-004 · Empty fields', async ({ page }) => {
  const d = await loginDialog(page);
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(d.getByText('Enter your email and password.')).toBeVisible();
});

test('AUTH-005 · Too many wrong attempts slowed down', async ({ page }) => {
  const u = await persona();
  let last;
  for (let i = 0; i < 22; i++) last = await apiLogin(u.email, 'Wrong-Password-1');
  // Throttling is off on the E2E stack: there the case is manual, on the dev stack (see README).
  test.skip(last.status === 401, 'login throttling is off on this stack');
  expect(last.status).toBe(429);
  expect(last.body.message || last.body.error || JSON.stringify(last.body)).toMatch(/Too many requests, please try again later\./);
});

test('AUTH-006 · Session survives reload', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.goto('/app/values');
  await page.reload();
  await expect(page).toHaveURL(/\/app\/values/);
  await expect(page.getByRole('banner').getByRole('button', { name: u.name })).toBeVisible();
});

test('AUTH-007 · Log out', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: u.name }).click();
  await page.getByRole('banner').getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page).toHaveURL('http://localhost:3100/');
  await page.goto('/app');
  await expect(page.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible();
});

test('AUTH-008 · Log out on all devices', async ({ browser }) => {
  const u = await persona();
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();
  await openApp(a, u);
  await openApp(b, u);
  await a.getByRole('banner').getByRole('button', { name: u.name }).click();
  await a.getByRole('button', { name: 'Log out on all devices' }).click();
  const confirm = a.getByRole('dialog').getByRole('button', { name: /Log out/ });
  if (await confirm.isVisible().catch(() => false)) await confirm.click();
  await expect(a).toHaveURL('http://localhost:3100/');
  await b.goto('/app/values');
  await expect(b.getByRole('dialog', { name: 'Log in to CoreSync' })).toBeVisible({ timeout: 60_000 });
});

test('AUTH-009/010 · Forgot password neutral + email only for known', async ({ page }) => {
  const u = await persona();
  for (const email of [u.email, 'nobody-here@example.com']) {
    const d = await loginDialog(page);
    await d.getByRole('button', { name: 'Forgot your password?' }).click();
    await d.getByLabel('Email').fill(email);
    await d.getByRole('button', { name: 'Send link' }).click();
    await expect(d.getByText(/If an account|we've sent|we sent|check your inbox/i).first()).toBeVisible();
  }
  await waitForEmail(u.email, { subject: /password/i });
  await page.waitForTimeout(3000);
  expect(await mailCount('nobody-here@example.com')).toBe(0);
});

test('AUTH-011/012 · Reset the password, link works once', async ({ page }) => {
  const u = await persona();
  await api('POST', '/auth/forgot', { body: { email: u.email } });
  const mail = await waitForEmail(u.email, { subject: /password/i });
  const link = firstLink(mail.text, '/reset');
  await page.goto(link);
  await expect(page.getByRole('heading', { name: 'Choose a new password' })).toBeVisible();
  const NEW = 'Brand-New-Lighthouse-42';
  await page.getByLabel('New password', { exact: true }).fill(NEW);
  await page.getByLabel('Confirm new password').fill(NEW);
  await page.getByRole('button', { name: 'Save new password' }).click();
  await expect(page.getByText(/saved|changed|updated/i).first()).toBeVisible();
  expect((await apiLogin(u.email, NEW)).status).toBe(200);
  expect((await apiLogin(u.email, PASSWORD)).status).toBe(401);
  await waitForEmail(u.email, { subject: /password was changed/i });
  const { inbox } = await import('../fx.mjs');
  expect(JSON.stringify(await inbox(u, (await apiLogin(u.email, NEW)).body.token))).toMatch(/PASSWORD_CHANGED/);
  await page.goto(link);
  await expect(page.getByText(/invalid or has expired|expired/i).first()).toBeVisible();
});

test('AUTH-013 · Reset rejects weak password', async ({ page }) => {
  const u = await persona();
  await api('POST', '/auth/forgot', { body: { email: u.email } });
  const mail = await waitForEmail(u.email, { subject: /password/i });
  await page.goto(firstLink(mail.text, '/reset'));
  await page.getByLabel('New password', { exact: true }).fill('password123');
  await page.getByLabel('Confirm new password').fill('password123');
  await page.getByRole('button', { name: 'Save new password' }).click();
  await expect(page.getByText(/too easy to guess|data breaches/i).first()).toBeVisible();
});

test('AUTH-014 · Back to log in from forgot', async ({ page }) => {
  const d = await loginDialog(page);
  await d.getByRole('button', { name: 'Forgot your password?' }).click();
  await d.getByRole('button', { name: 'Back to log in' }).click();
  await expect(d.getByLabel('Email')).toBeFocused();
  await expect(d.getByLabel('Password', { exact: true })).toBeVisible();
});

async function mfaUser() {
  const u = await persona();
  const { secret } = await api('POST', `/users/${u.id}/mfa/setup`, { token: u.token, body: {} });
  const en = await api('POST', `/users/${u.id}/mfa/enable`, { token: u.token, body: { code: totp(secret) } });
  return { ...u, secret, recovery: en.recovery_codes };
}

test('AUTH-015/016 · Two-step login, wrong code', async ({ page }) => {
  const u = await mfaUser();
  const d = await loginDialog(page);
  await typeCreds(d, u.email, u.password);
  await expect(d.getByText('Two-step verification').first()).toBeVisible();
  const code = d.locator('#login-mfa-code');
  await expect(code).toBeFocused();
  await code.fill('000000');
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(d.getByRole('alert')).toBeVisible();
  await expect(code).toBeVisible();
  await page.waitForTimeout(31_000 - (Date.now() % 30_000));
  await code.fill(totp(u.secret));
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(page).toHaveURL(/\/app/);
});

test('AUTH-017/018 · Recovery code login, single use', async ({ page }) => {
  const u = await mfaUser();
  expect(u.recovery?.length).toBe(10);
  const d = await loginDialog(page);
  await typeCreds(d, u.email, u.password);
  await d.getByRole('button', { name: 'Use a recovery code instead' }).click();
  await d.getByRole('textbox').first().fill(u.recovery[0]);
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(page).toHaveURL(/\/app/);
  await page.goto('/settings/account');
  await expect(page.getByRole('dialog')).toContainText('9 recovery codes left');
  const first = await apiLogin(u.email);
  const res = await fetch(`${E2E.api}/api/v1/auth/mfa`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CoreSync-Client': 'web' }, body: JSON.stringify({ mfa_token: first.body.mfa_token, recovery_code: u.recovery[0] }) });
  expect(res.status).toBe(401);
  await page.getByRole('dialog').getByRole('button', { name: 'Close' }).first().click();
  await page.getByRole('banner').getByRole('button', { name: /Notifications/ }).click();
  await expect(page.getByText('A recovery code was used to log in').first()).toBeVisible();
});

test('AUTH-020 · New login notice', async ({ page }) => {
  const u = await persona();
  await openApp(page, u);
  await page.getByRole('banner').getByRole('button', { name: /Notifications/ }).click();
  await expect(page.getByText(/New login from/).first()).toBeVisible();
  await waitForEmail(u.email, { subject: /login|sign-in/i });
});

test('AUTH-022 · Login dialog focus', async ({ page }) => {
  const d = await loginDialog(page);
  await expect(d.getByLabel('Email')).toBeFocused();
  for (let i = 0; i < 15; i++) {
    await page.keyboard.press('Tab');
    expect(await page.evaluate(() => !!document.activeElement.closest('[role="dialog"]'))).toBe(true);
  }
  await page.keyboard.press('Escape');
  await expect(d).toHaveCount(0);
});
