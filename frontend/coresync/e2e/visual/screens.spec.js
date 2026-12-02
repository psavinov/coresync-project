// I-01.20: screenshots per language (en, ru, es) × viewport (375, 1280) of the main screens, compared with the
// baselines in e2e/visual/__screenshots__/<project>/. `npm run test:visual` compares; after an intentional change
// `npm run test:visual:update` rewrites them (review the diff in git before committing).
import { test, expect } from '@playwright/test';
import { settled, signedInAs, useDeviceLanguage } from './screens.js';

// Things that differ between runs: the unique sign-up address, the map embed, today's date.
const unstable = (page) => [page.locator('input[type="email"]'), page.locator('iframe'), page.locator('time')];

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.metadata.lang === 'en-XA', 'en-XA is for the layout walk, not for baselines');
});

async function shot(page, name) {
  await expect(page).toHaveScreenshot(`${name}.png`, { fullPage: name === 'landing', mask: unstable(page) });
}

test('landing', async ({ page }, testInfo) => {
  await useDeviceLanguage(page, testInfo.project.metadata.lang);
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await shot(page, 'landing');
});

test('values, goal editor, report, settings', async ({ page }, testInfo) => {
  const { lang } = testInfo.project.metadata;
  const { value, goal } = await signedInAs(page, lang, `visual-${lang}`, { verified: true });
  for (const [name, path] of [
    ['values', '/app/values'], ['value', `/app/values/${value._id}`], ['goal-editor', `/app/goals/${goal._id}?edit=targets`],
    ['report', '/app/report'], ['settings', '/settings'],
  ]) {
    await page.goto(path);
    await settled(page);
    await shot(page, name);
  }
});
