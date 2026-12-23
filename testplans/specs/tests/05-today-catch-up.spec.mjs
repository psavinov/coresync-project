import { test } from '@playwright/test';
import { expect, persona, openApp, api, isoDay } from '../fx.mjs';

const section = (page, name) => page.getByRole('region', { name });
const action = (u, body) => api('POST', `/users/${u.id}/actions`, { token: u.token, body: {
  goal_id: u.seed[0].goal._id, value_id: u.seed[0].value._id, type: 'min', notify: false, repeat: false, ...body } });

test('TOD-036 · Catch up on yesterday: Done, Undo, Skip', async ({ page }) => {
  const u = await persona({ data: true });
  await action(u, { summary: 'Evening walk', repeat: true, repeat_rule: 'daily', start_date: `${isoDay(-1)}T19:00:00` });
  await openApp(page, u);
  const catchUp = section(page, 'Catch up');
  await expect(catchUp.getByRole('listitem').filter({ hasText: 'Evening walk' })).toContainText('Yesterday');
  await catchUp.getByRole('button', { name: /^Mark Evening walk done on/ }).click();
  await expect(catchUp.getByText('Evening walk')).toHaveCount(0);
  await expect(page.getByText('1-day streak')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Mark Evening walk done', exact: true })).toBeVisible();   // today's own
  const logs = await api('GET', `/users/${u.id}/action-logs?from=${isoDay(-1)}&to=${isoDay(-1)}`, { token: u.token });
  expect(logs.map((l) => l.status)).toEqual(['done']);
  await page.getByRole('button', { name: 'Undo' }).click();
  await catchUp.getByRole('button', { name: /^Skip Evening walk on/ }).click();
  await expect(page.getByRole('heading', { name: 'What got in the way of “Evening walk”?' })).toBeVisible();
});

test('TOD-037 · A missed one-off moves to today or tomorrow', async ({ page }) => {
  const u = await persona({ data: true });
  await action(u, { summary: 'Buy shoes', start_date: `${isoDay(-3)}T10:00:00`, duration_minutes: 30 });
  await action(u, { summary: 'Call bank', start_date: `${isoDay(-2)}T11:00:00` });
  await openApp(page, u);
  await page.getByRole('button', { name: 'Move to today: Buy shoes' }).click();
  await expect(page.getByText('“Buy shoes” is now due today.')).toBeVisible();
  await expect(section(page, 'Due today').getByRole('listitem').filter({ hasText: 'Buy shoes' })).toContainText('10:00–10:30');
  await page.getByRole('button', { name: 'Move to tomorrow: Call bank' }).click();
  await expect(page.getByText('“Call bank” is now due tomorrow.')).toBeVisible();
  await expect(page.getByText('Call bank', { exact: true })).toHaveCount(0);
});

test('ACT-014 / TOD-038 · Pause one action, pause everything, resume', async ({ page }) => {
  const u = await persona({ data: true });
  for (const summary of ['Walk', 'Read']) {
    await action(u, { summary, repeat: true, repeat_rule: 'daily', start_date: `${isoDay(0)}T07:00:00` });
  }
  await openApp(page, u);
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  await page.getByRole('button', { name: 'Options for "Walk"' }).click();
  await page.getByRole('button', { name: 'Pause', exact: true }).click();
  await page.getByRole('dialog', { name: 'Pause “Walk”' }).getByRole('button', { name: 'Pause' }).click();
  await expect(page.getByText('“Walk” is paused.')).toBeVisible();

  await page.goto('/settings/notifications');
  const all = page.getByRole('region', { name: 'Pause everything' });
  await all.getByLabel('Until a date').check();
  await all.getByLabel('Due again from').fill(isoDay(7));
  await all.getByRole('button', { name: 'Pause' }).click();
  await expect(all.getByText(/^Everything is paused until/)).toBeVisible();

  await page.goto('/app');
  await expect(page.getByText(/^Everything is paused until/)).toBeVisible();
  await expect(page.getByText('Nothing is due today.')).toBeVisible();
  await page.getByRole('button', { name: 'Resume' }).click();
  await expect(page.getByRole('button', { name: 'Mark Read done', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Mark Walk done', exact: true })).toHaveCount(0);   // paused on its own
});
