import { test } from '@playwright/test';
import { expect, persona, logIn, api } from '../fx.mjs';

// I-16.15: "What got in the way?" after Skip on Today. Optional, never blocks the skip.
const main = (page) => page.getByRole('main');
const toast = (page) => page.getByRole('region', { name: 'Messages' });
const box = (page, summary) => main(page).getByRole('region', { name: `What got in the way of “${summary}”?` });

async function today(page) {
  const u = await persona({ data: true });
  await logIn(page, u);
  await page.goto('/app');
  return u;
}

async function logOf(u, summary) {
  const actions = (await api('GET', `/users/${u.id}/actions`, { token: u.token })).items;
  const id = actions.find((a) => a.summary === summary)._id;
  const logs = await api('GET', `/users/${u.id}/action-logs`, { token: u.token });
  return logs.find((l) => l.action_id === id);
}

test('TOD-027/028 · Skip asks what got in the way; a chip saves it', async ({ page }) => {
  const u = await today(page);
  await main(page).getByRole('button', { name: 'Skip Family action today' }).click();
  await expect(toast(page)).toContainText('Skipped: Family action');
  const ask = box(page, 'Family action');
  for (const chip of ['No time', 'Low energy', 'Forgot', 'Plans changed', 'Didn\'t feel like it', 'Other…']) {
    await expect(ask.getByRole('button', { name: chip })).toBeVisible();
  }
  expect((await logOf(u, 'Family action')).status).toBe('skipped');            // saved before any answer
  await ask.getByRole('button', { name: 'Low energy' }).click();
  await expect(toast(page)).toContainText('Thanks, noted.');
  await expect(ask).toHaveCount(0);
  expect(await logOf(u, 'Family action')).toMatchObject({ status: 'skipped', reason: 'energy' });
});

test('TOD-029/030 · "Not now" sends nothing; Other… takes a note; a crisis note shows support', async ({ page }) => {
  const u = await today(page);
  await main(page).getByRole('button', { name: 'Skip Family action today' }).click();
  await box(page, 'Family action').getByRole('button', { name: 'Close without a reason' }).click();
  await expect(box(page, 'Family action')).toHaveCount(0);
  expect((await logOf(u, 'Family action')).reason).toBeNull();

  await main(page).getByRole('button', { name: 'Skip Health action today' }).click();
  const ask = box(page, 'Health action');
  await ask.getByRole('button', { name: 'Other…' }).click();
  await expect(ask.getByLabel('In a few words (optional)')).toBeFocused();
  await ask.getByLabel('In a few words (optional)').fill("I don't want to live anymore");
  await ask.getByRole('button', { name: 'Save' }).click();
  const card = main(page).getByRole('region', { name: 'Support resources' });
  await expect(card.getByRole('link').first()).toBeVisible();
  await main(page).getByRole('button', { name: 'Close' }).click();
  await expect(card).toHaveCount(0);
  expect((await logOf(u, 'Health action')).status).toBe('skipped');
});
