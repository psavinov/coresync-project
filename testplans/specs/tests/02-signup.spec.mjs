import { test } from '@playwright/test';
import { expect, uniqueEmail, PASSWORD, waitForEmail, firstLink, persona, api, E2E, py } from '../fx.mjs';

async function openSignup(page, path = '/') {
  await page.goto(path);
  await page.getByRole('banner').getByRole('button', { name: 'Sign up' }).click();
  const d = page.getByRole('dialog', { name: 'Create your account' });
  await expect(d).toBeVisible();
  return d;
}
async function fill(d, { name = 'Sign Tester', email = uniqueEmail('sign'), pw = PASSWORD, pw2, dob = '1990-05-01', terms = true } = {}) {
  if (name) await d.getByLabel('Name').fill(name);
  if (email) await d.getByLabel('Email').fill(email);
  if (pw) await d.getByLabel('Password', { exact: true }).fill(pw);
  await d.getByLabel('Confirm password').fill(pw2 ?? pw ?? '');
  if (dob) await d.getByLabel('Date of birth').fill(dob);
  if (dob) await d.getByLabel('Date of birth').blur();   // an age message appears on blur and moves the boxes below
  if (terms) await d.getByLabel(/I agree to the Terms/).check();
  return email;
}
async function submit(page, d) {
  await expect(d.locator('.altcha[data-state="verified"]')).toBeVisible({ timeout: 20_000 });
  await page.waitForTimeout(3300);
  await d.getByRole('button', { name: 'Sign up' }).last().click();
}
const fieldError = (d, label, text) => d.getByLabel(label, { exact: true }).locator('xpath=ancestor::*[self::div][1]').getByText(text);

test('SIGN-001..003 · Sign up, verification email, confirm', async ({ page }) => {
  const d = await openSignup(page);
  const email = await fill(d);
  await submit(page, d);
  await expect(page).toHaveURL(/\/app\/welcome/, { timeout: 15_000 });
  await expect(page.getByRole('heading', { name: 'Welcome to CoreSync' })).toBeVisible();
  await expect(page.getByText(/Confirm your email: check/)).toBeVisible();   // DS-21/22 wording, in the banner slot
  const mail = await waitForEmail(email, { subject: /Confirm/ });
  expect(mail.text).toMatch(/verify-email/);
  const link = firstLink(mail.text, '/verify-email');
  await page.goto(link);
  await expect(page.getByText('Thanks! Your email address is confirmed.')).toBeVisible();
  // SIGN-004 · used link, already confirmed (B-062): says so rather than "invalid"
  await page.goto(link);
  await expect(page.getByText('Your email address is already confirmed.')).toBeVisible();
});

test('SIGN-004b · Broken link: signed out → log in; signed in and unconfirmed → Resend link', async ({ page }) => {
  await page.goto('/verify-email?token=broken123');
  await expect(page.getByText('This link is invalid or has expired.')).toBeVisible();
  await expect(page.getByText('Log in to get a new one.')).toBeVisible();
  const d = await openSignup(page);
  const email = await fill(d);
  await submit(page, d);
  await expect(page).toHaveURL(/\/app/, { timeout: 15_000 });
  await waitForEmail(email, { subject: /Confirm/ });
  await page.goto('/verify-email?token=broken123');
  const notice = page.getByRole('status').filter({ hasText: 'This link is invalid or has expired.' });
  await notice.getByRole('button', { name: 'Resend link' }).click();
  await expect(notice).toContainText('Sent! Check your inbox.');
});

test('SIGN-005 · Resend verification link', async ({ page }) => {
  const d = await openSignup(page);
  const email = await fill(d);
  await submit(page, d);
  await expect(page).toHaveURL(/\/app/, { timeout: 15_000 });
  await waitForEmail(email, { subject: /Confirm/ });
  await page.getByRole('button', { name: 'Resend link' }).click();
  await expect(page.getByText('Sent! Check your inbox.')).toBeVisible();
  await expect.poll(async () => {
    const r = await fetch(`${E2E.mailpit}/api/v1/search?query=${encodeURIComponent(`to:"${email}"`)}`);
    return (await r.json()).messages.length;
  }, { timeout: 15_000 }).toBe(2);
});

test('SIGN-006 · Name is required', async ({ page }) => {
  const d = await openSignup(page);
  const email = await fill(d, { name: '' });
  await submit(page, d);
  await expect(d.getByRole('alert')).toContainText('Enter your name.');
  await expect(d.getByText('Enter your name.')).toHaveCount(2);   // summary + next to the field
  expect((await fetch(`${E2E.mailpit}/api/v1/search?query=${encodeURIComponent(`to:"${email}"`)}`).then((r) => r.json())).messages.length).toBe(0);
});

test('SIGN-007 · Invalid email', async ({ page }) => {
  const d = await openSignup(page);
  await fill(d, { email: 'not-an-email' });
  await submit(page, d);
  await expect(d.getByText('Enter a valid email address.').first()).toBeVisible();
});

test('SIGN-008 · Passwords must match', async ({ page }) => {
  const d = await openSignup(page);
  await fill(d, { pw2: 'Different-Horse-7-Battery' });
  await submit(page, d);
  await expect(d.getByText("The passwords don't match.").first()).toBeVisible();
});

test('SIGN-009 · Weak password refused', async ({ page }) => {
  const d = await openSignup(page);
  await fill(d, { pw: 'password123' });
  await expect(d.getByText(/Password strength: (Very weak|Weak)/)).toBeVisible();
  await submit(page, d);
  await expect(d.getByRole('alert')).toContainText(/Try a longer phrase or mix in more words\.|breach/);
  await expect(page).not.toHaveURL(/\/app/);
});

test('SIGN-010 · Strength meter reacts', async ({ page }) => {
  const d = await openSignup(page);
  const pw = d.getByLabel('Password', { exact: true });
  await pw.fill('abc');
  await expect(d.getByText(/Password strength: Very weak/)).toBeVisible();
  await pw.fill('correct horse battery staple orbit');
  await expect(d.getByText(/Password strength: (Strong|Very strong)/)).toBeVisible();
});

test('SIGN-011 · Terms must be accepted', async ({ page }) => {
  const d = await openSignup(page);
  await fill(d, { terms: false });
  await submit(page, d);
  await expect(d.getByText('Please agree to the Terms and Conditions.').first()).toBeVisible();
});

test('SIGN-012 · DOB required', async ({ page }) => {
  const d = await openSignup(page);
  await fill(d, { dob: '' });
  await submit(page, d);
  await expect(d.getByText('Please enter your date of birth.').first()).toBeVisible();
});

test('SIGN-013 · Under 16 refused', async ({ page }) => {
  const d = await openSignup(page);
  const y = new Date().getFullYear() - 15;
  await fill(d, { dob: `${y}-01-01` });
  await submit(page, d);
  await expect(d.getByText(/16/).first()).toBeVisible();
  await expect(page).not.toHaveURL(/\/app/);
});

test('SIGN-014 · Email already in use', async ({ page }) => {
  const u = await persona({ aged: false });
  const d = await openSignup(page);
  await fill(d, { email: u.email });
  await submit(page, d);
  await expect(d.getByRole('alert')).toContainText(/already|taken|in use/i);
  const n = py(`print(db.users.count_documents({'email': ${JSON.stringify(u.email)}}))`);
  expect(n).toBe('1');
});

test('SIGN-015 · Disposable email refused', async ({ page }) => {
  const d = await openSignup(page);
  await fill(d, { email: `test${Date.now()}@mailinator.com` });
  await submit(page, d);
  await expect(d.getByRole('alert')).toContainText(/permanent/i);
});

test('SIGN-016 · Bot check before sending', async ({ page }) => {
  const d = await openSignup(page);
  const email = await fill(d);
  await d.getByRole('button', { name: 'Sign up' }).last().click();
  await expect(page).toHaveURL(/\/app/, { timeout: 25_000 });
  await expect(d).toHaveCount(0);
});

test('SIGN-017 · News off by default', async ({ page }) => {
  const d = await openSignup(page);
  await expect(d.getByLabel('Send me CoreSync news')).not.toBeChecked();
  await fill(d);
  await submit(page, d);
  await expect(page).toHaveURL(/\/app/, { timeout: 15_000 });
  await page.goto('/settings/account');
  await expect(page.getByRole('dialog').getByLabel('Send me CoreSync news')).not.toBeChecked();
});

test('SIGN-018 · Switch sign-up / log-in', async ({ page }) => {
  const d = await openSignup(page);
  await d.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('dialog')).toHaveCount(1);
  const l = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await expect(l).toBeVisible();
  await l.getByRole('button', { name: 'Sign up' }).click();
  await expect(page.getByRole('dialog')).toHaveCount(1);
  await expect(page.getByRole('dialog', { name: 'Create your account' })).toBeVisible();
});

test('SIGN-021 · Welcome and email in Spanish', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /^Language/ }).click();
  await page.getByRole('menuitemradio', { name: 'Español' }).click();
  await page.getByRole('banner').getByRole('button', { name: /Regístrate|Crear cuenta|Registrarse/ }).click();
  const d = page.getByRole('dialog');
  const email = uniqueEmail('es');
  await d.getByLabel('Nombre').fill('Ana');
  await d.getByLabel(/Correo/).fill(email);
  await d.getByLabel('Contraseña', { exact: true }).fill(PASSWORD);
  await d.getByLabel(/Confirma/).fill(PASSWORD);
  await d.getByLabel(/nacimiento/).fill('1990-05-01');
  await d.getByRole('checkbox', { name: /Acepto/ }).check();
  await expect(d.locator('.altcha[data-state="verified"]')).toBeVisible({ timeout: 20_000 });
  await page.waitForTimeout(3300);
  await d.getByRole('button', { name: /Regístrate|Crear cuenta|Registrarse/ }).last().click();
  await expect(page).toHaveURL(/\/app\/welcome/, { timeout: 15_000 });
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Bienvenid/);
  const mail = await waitForEmail(email);
  expect(mail.subject).toMatch(/Confirma|correo/i);
});

// SIGN-022 · invite-only (mocked: the E2E API runs with open sign-up; the server side is in test_beta_invites.py)
test('SIGN-022 · Invite-only sign-up', async ({ page }) => {
  const CORS = { 'access-control-allow-origin': E2E.app, 'access-control-allow-credentials': 'true' };
  await page.route('**/api/v1/signup/options', (route) => route.fulfill({ json: { invite_required: true }, headers: CORS }));
  const sent = [];
  await page.route('**/api/v1/users', async (route) => {
    if (route.request().method() !== 'POST') return route.fallback();
    sent.push(route.request().postDataJSON());
    return route.fulfill({ status: 400, headers: CORS, json: { error: 'Bad Request', code: 'INVITE_INVALID',
      message: "This invite code isn't valid or has been used up.", fields: [{ field: 'invite_code', rule: 'invalid' }] } });
  });
  await page.goto('/?invite=FAMILY');
  const d = page.getByRole('dialog', { name: 'Create your account' });
  await expect(d).toBeVisible();
  await expect(d.getByLabel('Invite code')).toHaveValue('FAMILY');
  await expect(d.getByText('CoreSync is in a private beta. Enter the code from your invitation.')).toBeVisible();
  await d.getByLabel('Invite code').fill('');
  await fill(d);
  await submit(page, d);
  await expect(fieldError(d, 'Invite code', 'Enter your invite code.')).toBeVisible();
  expect(sent).toHaveLength(0);
  await d.getByLabel('Invite code').fill('WRONG1');
  await d.getByRole('button', { name: 'Sign up' }).last().click();
  await expect(d.getByText("This invite code isn't valid or has been used up.")).toBeVisible();
  expect(sent[0].invite_code).toBe('WRONG1');
});

test('SIGN-023 · Open sign-up has no invite field', async ({ page }) => {
  expect((await api('get', '/api/v1/signup/options')).body).toEqual({ invite_required: false });
  const d = await openSignup(page);
  await expect(d.getByLabel('Name')).toBeVisible();
  await expect(d.getByLabel('Invite code')).toHaveCount(0);
});
