import { test } from '@playwright/test';
import { expect, persona, logIn, api, seedData } from '../fx.mjs';

// I-16.16: quick add from a sentence on Today (every plan, no AI opt-in).
const main = (page) => page.getByRole('main');
const toast = (page) => page.getByRole('region', { name: 'Messages' });

test('TOD-032/033 · A sentence becomes a draft; nothing is created before Save', async ({ page }) => {
  const u = await persona({ plan: 'free' });
  await seedData(u, ['Health']);
  await logIn(page, u);
  await page.goto('/app');
  const before = (await api('GET', `/users/${u.id}/actions`, { token: u.token })).items.length;
  await main(page).getByLabel('Add an action in one sentence').fill('Health action every Saturday at 9am');
  await main(page).getByRole('button', { name: 'Draft it' }).click();
  const card = main(page).getByRole('group', { name: 'Action draft' });
  await expect(card).toContainText('Weekly · Sat · 09:00');
  await expect(card.getByLabel(/For the goal/)).toHaveValue(/.+/);
  expect((await api('GET', `/users/${u.id}/actions`, { token: u.token })).items.length).toBe(before);
  await card.getByRole('button', { name: 'Review and save' }).click();
  const editor = page.getByRole('dialog');
  await expect(editor.getByText('Suggested').first()).toBeVisible();
  await expect(editor.locator('#start-time')).toHaveValue('09:00');
  await editor.getByRole('button', { name: 'Save' }).click();
  await expect(toast(page)).toContainText('Action added.');
  const actions = (await api('GET', `/users/${u.id}/actions`, { token: u.token })).items;
  expect(actions.length).toBe(before + 1);
  const added = actions.find((a) => a.start_date.endsWith('T09:00:00') && a.repeat_rule === 'weekly');
  expect(new Date(added.start_date).getDay()).toBe(6);
});

test('TOD-034 / ACT-024 · N times a week is one action on weekdays; the days can be changed', async ({ page }) => {
  const u = await persona({ data: true });
  await openApp(page, u);
  await page.getByLabel('Add an action in one sentence').fill('Jog three times a week at 7am');
  await page.getByRole('button', { name: 'Draft it' }).click();
  await page.getByLabel(/For the goal/).selectOption(u.seed[0].goal._id);
  await page.getByRole('button', { name: 'Review and save' }).click();
  const days = page.getByRole('group', { name: 'On these days' });
  await expect(days.getByRole('button', { pressed: true })).toHaveText(['Mon', 'Wed', 'Fri']);
  await days.getByRole('button', { name: 'Fri' }).click();
  await days.getByRole('button', { name: 'Sat' }).click();
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Action added.')).toBeVisible();
  await page.goto(`/app/goals/${u.seed[0].goal._id}`);
  await expect(page.getByRole('listitem').filter({ hasText: 'Jog' }).last()).toContainText('Weekly · Mon, Wed, Sat');
});
