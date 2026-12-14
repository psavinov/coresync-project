// Sign-up through the real form (ALTCHA solved by the widget), then verify the email via the link in Mailpit.
import { test, expect } from '@playwright/test';
import { PASSWORD, firstLink, uniqueEmail, waitForEmail } from '../helpers.js';

test('sign up, confirm the email from Mailpit, banner goes away', async ({ page }) => {
  const email = uniqueEmail('signup');
  await page.goto('/');
  await page.getByRole('banner').getByRole('button', { name: 'Sign up' }).click();
  const opened = Date.now();
  const dialog = page.getByRole('dialog', { name: 'Create your account' });
  await dialog.getByLabel('Name').fill('Ada Signup');
  await dialog.getByLabel('Email').fill(email);
  await dialog.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await dialog.getByLabel('Confirm password').fill(PASSWORD);
  await dialog.getByLabel('Date of birth').fill('1990-05-01');
  await dialog.getByLabel(/I agree to the Terms/).check();
  await expect(dialog.locator('.altcha[data-state="verified"]')).toBeVisible();
  // People take longer than 3 s to fill the form; the server rejects faster submissions (bot_protection.MIN_FILL_SECONDS).
  await page.waitForTimeout(Math.max(0, 3_300 - (Date.now() - opened)));
  await dialog.getByRole('button', { name: 'Sign up' }).click();

  const banner = page.getByRole('status').filter({ hasText: 'Please confirm your email address' });   // DS-13: polite, it persists
  await expect(banner).toContainText(email);

  const mail = await waitForEmail(email, { subject: /Confirm your email/ });
  await page.goto(firstLink(mail.text, '/verify-email'));
  await expect(page.getByText('Thanks! Your email address is confirmed.')).toBeVisible();

  // A brand-new account meets the setup wizard first (I-04.17); skipping it lands on Today.
  await page.goto('/app');
  await expect(page).toHaveURL(/\/app\/welcome$/);
  await page.getByRole('button', { name: 'Skip setup' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  await expect(banner).toHaveCount(0);
});
