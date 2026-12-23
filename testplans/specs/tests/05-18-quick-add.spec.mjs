import { test } from '@playwright/test';
import { expect, persona, logIn, openApp, api, seedData } from '../fx.mjs';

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
  await expect(card.getByLabel(/What it's for/)).toHaveValue(/.+/);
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
  await page.getByLabel(/What it's for/).selectOption(u.seed[0].goal._id);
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

test('ACT-025..027 · Everyday actions: a value without goals is enough', async ({ page }) => {
  const u = await persona();
  const value = await api('POST', `/users/${u.id}/values`, { token: u.token, body: { title: 'Calm', weight: 3, color: '#1565c0', custom: true } });
  await openApp(page, u);
  await page.goto(`/app/values/${value._id}`);
  const everyday = page.getByRole('region', { name: 'Everyday actions' });
  await everyday.getByRole('button', { name: 'Add action' }).click();
  await page.locator('#summary').fill('Take a walk');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(everyday.getByText('Take a walk')).toBeVisible();

  await page.goto('/app');
  await page.getByLabel('Add an action in one sentence').fill('Read every evening at 9pm');
  await page.getByRole('button', { name: 'Draft it' }).click();
  await page.getByLabel(/What it's for/).selectOption(`value:${value._id}`);
  await page.getByRole('button', { name: 'Review and save' }).click();
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Action added.')).toBeVisible();
  const actions = (await api('GET', `/users/${u.id}/actions`, { token: u.token })).items;
  expect(actions.map((a) => [a.goal_id ?? null, a.value_id])).toEqual([[null, value._id], [null, value._id]]);

  await api('POST', `/users/${u.id}/values/${value._id}/archive`, { token: u.token });
  expect((await api('GET', `/users/${u.id}/actions`, { token: u.token })).items).toHaveLength(0);
  await api('POST', `/users/${u.id}/values/${value._id}/restore`, { token: u.token });
  expect((await api('GET', `/users/${u.id}/actions`, { token: u.token })).items).toHaveLength(2);
});
