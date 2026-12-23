// First-login wizard (I-04.17): values from the catalogue → importance → a goal → first steps → Today, resuming
// after a reload. Goal/action ideas need suggestion content (I-03.15), so this journey uses "My own goal".
import { test, expect } from '@playwright/test';
import { createUser, logIn } from '../helpers.js';
import { expectNoA11yViolations } from '../axe.js';

test('new account: wizard sets up values and a goal, survives a reload, ends on Today', async ({ page }, testInfo) => {
  const user = await createUser({ tag: 'onboarding', onboarding: null });
  await logIn(page, user);
  await page.goto('/app');
  await expect(page).toHaveURL(/\/app\/welcome$/);
  const main = page.getByRole('main');
  await expect(main.getByRole('heading', { name: 'Welcome to CoreSync' })).toBeVisible();
  await main.getByRole('button', { name: "Let's start" }).click();

  await expect(main.getByRole('heading', { name: 'What matters most to you?' })).toBeVisible();
  for (const name of ['Health', 'Family', 'Knowledge']) {
    await main.getByRole('button', { name, exact: true }).click();
  }
  await expect(main.getByText('3 picked (3–5)')).toBeVisible();
  await expectNoA11yViolations(page, testInfo, 'onboarding-values');
  await main.getByRole('button', { name: 'Next' }).click();

  await expect(main.getByRole('heading', { name: 'How important is each one?' })).toBeVisible();
  await page.reload();   // progress is stored on the account
  await expect(main.getByRole('heading', { name: 'How important is each one?' })).toBeVisible();
  await expect(main.getByLabel(/^Importance of Health/)).toBeVisible();
  await main.getByRole('button', { name: 'Next' }).click();

  await expect(main.getByRole('heading', { name: 'Pick a goal for each value' })).toBeVisible();
  const health = main.getByRole('group', { name: 'Health' });
  await health.getByLabel('My own goal').check();
  await health.getByLabel('Your goal for Health').fill('Run a 5k race');
  await expectNoA11yViolations(page, testInfo, 'onboarding-goals');
  await main.getByRole('button', { name: 'Next' }).click();

  await expect(main.getByRole('heading', { name: 'Choose your first steps' })).toBeVisible();
  const reminder = main.getByRole('group', { name: 'Shall we email you your day?' });      // I-08.22: nothing preselected
  await expect(reminder.getByRole('radio', { checked: true })).toHaveCount(0);
  await reminder.getByLabel('Email me my day at').check();
  await reminder.getByLabel('Time of the email').fill('07:30');
  await expectNoA11yViolations(page, testInfo, 'onboarding-actions');
  await main.getByRole('button', { name: 'Finish' }).click();

  await expect(page).toHaveURL(/\/app$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Today' })).toBeVisible();
  await expect(page.getByText("You're all set! Here's your Today page.")).toBeVisible();
  await page.reload();
  await expect(page).toHaveURL(/\/app$/);   // finished: never shown again
  await page.goto('/settings/notifications');
  await expect(main.locator('#notif-morning-time')).toHaveValue('07:30');
});
