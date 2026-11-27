// Theme and language: switching applies at once and is saved to the account (it survives a new session).
import { test, expect } from '@playwright/test';
import { createUser, openApp } from '../helpers.js';

test('theme and language follow the account into a new session', async ({ page, browser }) => {
  const user = await createUser({ tag: 'prefs' });
  await openApp(page, user);
  const html = page.locator('html');
  const banner = page.getByRole('banner');

  // Both choices are saved with a debounced PATCH /users/<id>; wait for each before using another session.
  const saved = (field) => page.waitForResponse((r) => r.request().method() === 'PATCH'
    && r.url().endsWith(`/users/${user.id}`) && r.request().postData()?.includes(`"${field}"`) && r.ok());

  const themeSaved = saved('theme');
  await banner.getByRole('button', { name: /^Theme:/ }).click();
  await banner.getByRole('menuitemradio', { name: 'Dark' }).click();
  await themeSaved;
  await expect(html).toHaveAttribute('data-bs-theme', 'dark');

  const languageSaved = saved('language');
  await banner.getByRole('button', { name: /^Language:/ }).click();
  await banner.getByRole('menuitemradio', { name: 'Español' }).click();
  await languageSaved;
  await expect(html).toHaveAttribute('lang', 'es');
  await expect(page.getByRole('heading', { level: 1, name: 'Hoy' })).toBeVisible();

  // A fresh browser context (no local storage) gets both back from the account after logging in.
  const other = await browser.newContext({ locale: 'en-GB', colorScheme: 'light', serviceWorkers: 'block' });
  const page2 = await other.newPage();
  try {
    await page2.goto('/');
    await page2.getByRole('banner').getByRole('button', { name: 'Log in' }).click();
    const dialog = page2.getByRole('dialog', { name: 'Log in to CoreSync' });
    await dialog.getByLabel('Email').fill(user.email);
    await dialog.getByLabel('Password', { exact: true }).fill(user.password);
    await dialog.getByRole('button', { name: 'Log in' }).click();
    await expect(page2.locator('html')).toHaveAttribute('lang', 'es');
    await expect(page2.locator('html')).toHaveAttribute('data-bs-theme', 'dark');
  } finally {
    await other.close();
  }
});
