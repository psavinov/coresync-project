// DI-006 + DI-007 at 375 px: logging in from the phone menu leaves no menu over the app, and with the cookie notice
// still unanswered every bottom action (onboarding Next) can be tapped.
import { test, expect, devices } from '@playwright/test';
import { createUser } from '../helpers.js';

test.use({ ...devices['iPhone 13'], viewport: { width: 375, height: 812 }, browserName: 'chromium', defaultBrowserType: 'chromium' });

test('phone: log in from the menu, then onboarding with the cookie notice up', async ({ page }) => {
  const user = await createUser({ tag: 'mobile-overlays', onboarding: null });
  await page.goto('/');
  const notice = page.locator('section[aria-labelledby="cookie-title"]');
  await expect(notice).toBeVisible();                       // deliberately left unanswered (DI-007)

  // DI-006: Log in lives in the menu at this width.
  const toggle = page.getByRole('button', { name: 'Open menu' });
  await toggle.click();
  await page.getByRole('navigation', { name: /main/i }).getByText('Log in', { exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await dialog.getByLabel('Email').fill(user.email);
  await dialog.getByLabel('Password', { exact: true }).fill(user.password);
  await dialog.getByRole('button', { name: 'Log in' }).click();
  await expect(page).toHaveURL(/\/app\/welcome$/);
  await expect(page.getByRole('button', { name: 'Open menu' })).toHaveAttribute('aria-expanded', 'false');
  await expect(page.getByRole('button', { name: 'Close menu' })).toHaveCount(0);

  // DI-007: the notice stays up; the page leaves room for it, so the buttons under it can still be tapped.
  const main = page.getByRole('main');
  await main.getByRole('button', { name: "Let's start" }).click();
  for (const name of ['Health', 'Family', 'Knowledge']) await main.getByRole('button', { name, exact: true }).click();
  await expect(notice).toBeVisible();
  const next = main.getByRole('button', { name: 'Next' });
  await next.scrollIntoViewIfNeeded();
  await next.click({ trial: true, timeout: 5000 });         // fails if the notice intercepts the tap
  await next.click();
  await expect(main.getByRole('heading', { name: 'How important is each one?' })).toBeVisible();
});

test('DI-004: /?login=1 opens the login dialog once; a reload after closing it shows none', async ({ page }) => {
  await page.goto('/?login=1');
  const dialog = page.getByRole('dialog', { name: 'Log in to CoreSync' });
  await expect(dialog).toBeVisible();
  await expect(page).toHaveURL(/\/$/);
  await dialog.getByRole('button', { name: 'Close' }).first().click();
  await expect(dialog).toBeHidden();
  await page.reload();
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await page.waitForTimeout(500);
  await expect(dialog).toHaveCount(0);
});
