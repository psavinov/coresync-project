// Report pages for a seeded user: the report, its history and the weekly review open with their content.
import { test, expect } from '@playwright/test';
import { api, createUser, openApp, seedValueGoalAction } from '../helpers.js';

test('report, history and weekly review render for a seeded plan', async ({ page }) => {
  const user = await createUser({ tag: 'report' });
  const { action } = await seedValueGoalAction(user, { value: 'Learning', goal: 'Read 12 books', action: 'Read 20 pages' });
  await api('POST', `/users/${user.id}/actions/${action._id}/logs`, {
    token: user.token, body: { date: new Date().toISOString().slice(0, 10), status: 'done' },
  });
  await openApp(page, user);
  const main = page.getByRole('main');

  await page.goto('/app/report');
  await expect(page.getByRole('heading', { level: 1, name: 'Report' })).toBeVisible();
  for (const region of ['Summary', 'Best next move', 'Your values']) {
    await expect(main.getByRole('region', { name: region })).toBeVisible();
  }
  await main.locator('summary').filter({ hasText: 'Details' }).click();       // I-02.27: the rest of the report
  for (const region of ['Goal health', 'Focus', 'Wins']) {
    await expect(main.getByRole('region', { name: region })).toBeVisible();
  }
  await expect(main.getByRole('region', { name: 'Summary' })).toContainText('1 of 1 done');
  await expect(main.getByRole('region', { name: 'Goal health' })).toContainText('All your goals look healthy.');   // one target level is enough (I-02.27)

  await main.getByRole('link', { name: 'History' }).click();
  await expect(page).toHaveURL(/\/app\/report\/history$/);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();

  await page.goto('/app/report');
  await main.getByRole('link', { name: 'Weekly review' }).click();
  await expect(page).toHaveURL(/\/app\/review$/);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(main).toContainText('Learning');
});
