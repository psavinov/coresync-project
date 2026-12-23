// GOAL-034 / GOAL-035 (I-04.33): goals counted in numbers.
import { test } from '@playwright/test';
import { expect, persona, openApp, api } from '../fx.mjs';

test('GOAL-034 / GOAL-035 · Check-ins add up to the target levels', async ({ page }) => {
  const u = await persona();
  const value = await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'Health', weight: 3, color: '#1565c0', custom: true } });
  const goal = await api('POST', `/users/${u.id}/goals`, { token: u.token, body: { title: 'Run more', weight: 3, value_id: value._id } });
  const start = `${new Date().getUTCFullYear() - 1}-01-01T07:00:00`;
  const action = await api('POST', `/users/${u.id}/actions`, { token: u.token,
    body: { goal_id: goal._id, summary: 'Run', type: 'min', repeat: true, repeat_rule: 'daily', start_date: start } });
  await openApp(page, u);
  await page.goto(`/app/goals/${goal._id}`);
  await page.getByRole('button', { name: 'Edit', exact: true }).first().click();
  await page.getByLabel('Count it in numbers').check();
  await page.getByLabel('What do you count?').fill('runs');
  await page.locator('#measure-min').fill('1');
  await page.locator('#measure-mid').fill('20');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('0 of 1 runs')).toBeVisible();
  await expect(page.getByRole('button', { name: /^Mark .* reached$/ })).toHaveCount(0);

  const day = (ago) => new Date(Date.now() - ago * 864e5).toISOString().slice(0, 10);
  await api('POST', `/users/${u.id}/actions/${action._id}/logs`, { token: u.token, body: { date: day(2), status: 'done' } });
  await api('PATCH', `/users/${u.id}/actions/${action._id}`, { token: u.token, body: { progress_amount: 5 } });
  await api('POST', `/users/${u.id}/actions/${action._id}/logs`, { token: u.token, body: { date: day(1), status: 'done' } });
  await page.reload();
  await expect(page.getByText('6 of 20 runs')).toBeVisible();
});
