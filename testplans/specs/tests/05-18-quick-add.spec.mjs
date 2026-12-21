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
