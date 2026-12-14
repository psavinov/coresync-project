// The core loop in the UI: value (from the catalogue) → goal with a target → repeating action → check in on
// Today → the report counts it.
import { test, expect } from '@playwright/test';
import { createUser, openApp } from '../helpers.js';

const isoDay = (offsetDays = 0) => new Date(Date.now() + offsetDays * 864e5).toISOString().slice(0, 10);

test('value → goal → action → check-in → report', async ({ page }) => {
  const user = await createUser({ tag: 'plan' });
  await openApp(page, user);
  const main = page.getByRole('main');
  const dialog = page.getByRole('dialog');          // editor titles follow what you type, so no name here

  await page.getByRole('banner').getByRole('link', { name: 'Values' }).click();
  await main.getByRole('button', { name: 'Add a value' }).click();
  await dialog.getByRole('group', { name: 'Health' }).getByRole('button', { name: 'Health', exact: true }).click();
  await dialog.getByRole('button', { name: 'Save' }).click();
  await expect(dialog).toHaveCount(0);
  await main.getByRole('list', { name: '1 value' }).getByRole('link', { name: 'Health' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Health' })).toBeVisible();

  await main.getByRole('button', { name: 'Add a goal' }).click();
  const goalHelp = dialog.getByText('Describe your goal in a few words.');   // B-030: field help really toggles
  await expect(goalHelp).toBeHidden();
  await dialog.getByRole('button', { name: 'More about this field' }).first().click();
  await expect(goalHelp).toBeVisible();
  await dialog.getByRole('button', { name: 'Hide help' }).click();
  await expect(goalHelp).toBeHidden();
  await dialog.getByLabel('Goal', { exact: true }).fill('Run a 5k race');
  await dialog.getByRole('tab', { name: 'Targets' }).click();
  await dialog.getByLabel('Minimum').fill('One run a week');
  await dialog.getByRole('button', { name: 'Save' }).click();
  await expect(dialog).toHaveCount(0);
  await main.getByRole('region', { name: 'Goals for Health' }).getByRole('link', { name: 'Run a 5k race' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Run a 5k race' })).toBeVisible();

  await main.getByRole('button', { name: 'Add action for Minimum' }).click();
  await dialog.getByLabel('What will you do?').fill('Go for a run');
  await dialog.getByLabel('Repeat this action').check();
  await dialog.getByLabel('End date').fill(isoDay(28));
  await dialog.getByRole('button', { name: 'Save' }).click();
  await expect(dialog).toHaveCount(0);
  await expect(main.getByRole('region', { name: 'Run a 5k race' })).toContainText('Go for a run');

  await page.getByRole('banner').getByRole('link', { name: 'Today' }).click();
  await expect(main.getByText('0 of 1 done today')).toBeVisible();
  await main.getByRole('button', { name: 'Mark Go for a run done' }).click();
  await expect(main.getByText('1 of 1 done today')).toBeVisible();
  await expect(main.getByText('1-day streak')).toBeVisible();

  await page.getByRole('banner').getByRole('link', { name: 'Report' }).click();
  const summary = main.getByRole('region', { name: 'Summary' });
  await expect(summary).toContainText('Follow-through');
  await expect(summary).toContainText('1 of 1 done');
  await expect(main.getByRole('region', { name: 'Your values' })).toContainText('Health');
});
