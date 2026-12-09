// B-038 / B-039: the cookie notice is non-modal. Until the visitor chooses, it must not cover an open dialog's
// buttons, and its link must stand out without colour.
import { test, expect } from '@playwright/test';

test('dialog buttons stay usable while the cookie banner shows; its link is underlined', async ({ page }) => {
  await page.goto('/');
  const notice = page.getByRole('region', { name: 'Cookies and similar storage' });
  await expect(notice).toBeVisible();
  await expect(notice.getByRole('link')).toHaveCSS('text-decoration-line', 'underline');

  for (const [opener, title, action] of [['Log in', 'Log in to CoreSync', 'Log in'], ['Sign up', 'Create your account', 'Sign up']]) {
    await page.getByRole('banner').getByRole('button', { name: opener }).click();
    const dialog = page.getByRole('dialog', { name: title });
    // A trial click runs every actionability check, including that nothing else receives the click.
    await dialog.getByRole('button', { name: action, exact: true }).click({ trial: true, timeout: 5_000 });
    await dialog.getByRole('button', { name: 'Close' }).first().click();
    await expect(dialog).toHaveCount(0);
  }
  await expect(notice).toBeVisible();   // still there: closing a dialog isn't a choice
});
