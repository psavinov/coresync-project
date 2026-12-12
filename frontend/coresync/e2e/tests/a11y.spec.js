// axe on every route (I-04.22): anonymous pages and dialogs, then every app page and settings tab for a seeded
// user in the light and dark themes. Serious/critical violations fail; each scan is in the HTML report.
import { test, expect } from '@playwright/test';
import { expectNoA11yViolations } from '../axe.js';
import { api, createUser, logIn, seedValueGoalAction } from '../helpers.js';

test.use({ reducedMotion: 'reduce' });   // scan settled pages, not fades half-way through (colour contrast)

/** The page is ready: its h1 is shown and no skeleton (aria-busy) is left. */
async function settled(page) {
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
}

test('anonymous pages and dialogs', async ({ page }, testInfo) => {
  for (const [name, path] of [
    ['landing', '/'], ['accessibility', '/accessibility'], ['not-found', '/no-such-page'],
    ['forgot-password', '/forgot-password'], ['reset-password', '/reset-password?token=e2e-invalid'],
    ['verify-email', '/verify-email?token=e2e-invalid'],
  ]) {
    await page.goto(path);
    await expect(page.locator('#root')).not.toBeEmpty();
    if (name === 'landing' || name === 'accessibility' || name === 'not-found') await settled(page);
    await expectNoA11yViolations(page, testInfo, name);
  }

  await page.goto('/');
  for (const [name, button, title] of [['login', 'Log in', 'Log in to CoreSync'], ['signup', 'Sign up', 'Create your account']]) {
    await page.getByRole('banner').getByRole('button', { name: button }).click();
    const dialog = page.getByRole('dialog', { name: title });
    await expect(dialog).toBeVisible();
    await expectNoA11yViolations(page, testInfo, `${name}-dialog`);
    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
  }
});

for (const theme of ['light', 'dark']) {
  test(`app pages and settings (${theme} theme)`, async ({ page }, testInfo) => {
    test.setTimeout(120_000);
    const user = await createUser({ tag: `a11y-${theme}`, theme });
    const { value, goal, action } = await seedValueGoalAction(user, { value: 'Health', goal: 'Run 5k', action: 'Morning run' });
    await api('POST', `/users/${user.id}/actions/${action._id}/logs`, {
      token: user.token, body: { date: new Date().toISOString().slice(0, 10), status: 'done' },
    });
    await logIn(page, user);
    await page.goto('/');   // B-047: login opens the app; the signed-in landing page is still scanned
    await settled(page);
    await expectNoA11yViolations(page, testInfo, `${theme}-landing-signed-in`);

    for (const [name, path] of [
      ['today', '/app'], ['values', '/app/values'], ['value', `/app/values/${value._id}`], ['goal', `/app/goals/${goal._id}`],
      ['report', '/app/report'], ['report-history', '/app/report/history'], ['review', '/app/review'], ['map', '/app/map'],
    ]) {
      await page.goto(path);
      await settled(page);
      await expectNoA11yViolations(page, testInfo, `${theme}-${name}`);
    }

    // The bell's inbox popover (a new-login alert is waiting in it).
    await page.goto('/app');
    await settled(page);
    await page.getByRole('button', { name: /notifications/i }).click();
    await expect(page.getByRole('dialog', { name: /notifications/i })).toBeVisible();
    await expectNoA11yViolations(page, testInfo, `${theme}-inbox`);
    await page.keyboard.press('Escape');

    await page.goto('/settings');
    const settings = page.getByRole('dialog');
    await expect(settings).toBeVisible();
    for (const tab of ['Profile', 'Social & privacy', 'Account', 'Language', 'Appearance']) {   // I-05.16 tabs
      await settings.getByRole('tab', { name: tab }).click();
      await expect(settings.getByRole('tab', { name: tab })).toHaveAttribute('aria-selected', 'true');
      await expect(settings.locator('[aria-busy="true"]')).toHaveCount(0);
      await expectNoA11yViolations(page, testInfo, `${theme}-settings-${tab.toLowerCase().replace(/\W+/g, '-')}`);
    }
  });
}
