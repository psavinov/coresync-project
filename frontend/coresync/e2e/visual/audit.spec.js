// Design audit (DS-01 / DS-24): full-page screenshots of every route for one width × theme project, written to
// $AUDIT_DIR (default e2e/.audit)/<project>/<screen>.png. Never fails on looks; it fails only when a screen can't load.
import path from 'node:path';
import { test, expect } from '@playwright/test';
import { answerCookieNotice, createUser } from '../helpers.js';
import { logInAnyWidth, settled, signedInAs } from './screens.js';

const OUT = process.env.AUDIT_DIR || path.resolve('e2e/.audit');

async function shot(page, testInfo, name) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(OUT, testInfo.project.name, `${name}.png`), fullPage: true, animations: 'disabled' });
}

async function visit(page, url) {
  await page.goto(url);
  await settled(page);
}

test('anonymous pages', async ({ page }, testInfo) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await shot(page, testInfo, 'landing-with-cookie-notice');
  await answerCookieNotice(page);
  await shot(page, testInfo, 'landing');
  if (testInfo.project.metadata.width < 992) {   // collapsed header: open the menu
    const toggle = page.getByRole('button', { name: 'Open menu' });
    try {
      await toggle.click({ timeout: 5000 });
      await shot(page, testInfo, 'nav-menu-open');
    } catch { /* no collapsed menu at this width */ }
  }
  await page.keyboard.press('Escape');
  for (const [name, url] of [['help', '/help'], ['whats-new', '/whats-new'], ['accessibility', '/accessibility'],
    ['privacy', '/privacy'], ['terms', '/terms'], ['not-found', '/no-such-page']]) {
    await visit(page, url);
    await shot(page, testInfo, name);
  }
  await page.goto('/?login=1');
  await expect(page.getByRole('dialog')).toBeVisible();
  await shot(page, testInfo, 'login-dialog');
  await page.keyboard.press('Escape');
});

test('onboarding (new account)', async ({ page }, testInfo) => {
  const user = await createUser({ tag: `audit-new-${testInfo.project.name}`, theme: testInfo.project.metadata.theme });
  await logInAnyWidth(page, user);
  await page.goto('/app/welcome');
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await shot(page, testInfo, 'onboarding');
  await page.goto('/app');
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await shot(page, testInfo, 'today-empty');
});

test('app pages (seeded account)', async ({ page }, testInfo) => {
  const { theme } = testInfo.project.metadata;
  const { value, goal } = await signedInAs(page, 'en', `audit-${testInfo.project.name}`, { verified: true, theme });
  const screens = [
    ['today', '/app'], ['values', '/app/values'], ['value', `/app/values/${value._id}`], ['goal', `/app/goals/${goal._id}`],
    ['goal-editor', `/app/goals/${goal._id}?edit=targets`], ['map', '/app/map'], ['report', '/app/report'],
    ['report-history', '/app/report/history'], ['review', '/app/review'], ['community', '/app/community'],
    ['settings', '/settings'],   // DS-14: the section list on phones
    ...['profile', 'social', 'account', 'notifications', 'language', 'appearance'].map((tab) => [`settings-${tab}`, `/settings/${tab}`]),
  ];
  for (const [name, url] of screens) {
    await page.goto(url);
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
    await page.locator('[aria-busy="true"]').first().waitFor({ state: 'detached', timeout: 5000 }).catch(() => {});
    await shot(page, testInfo, name);
  }
  // Value editor dialog and the inbox, as overlays.
  await visit(page, '/app/values');
  const add = page.getByRole('button', { name: /add value/i }).first();
  if (await add.isVisible()) {
    await add.click();
    await expect(page.getByRole('dialog')).toBeVisible();
    await shot(page, testInfo, 'value-editor');
  }
});
