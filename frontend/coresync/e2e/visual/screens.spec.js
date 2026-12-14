// I-01.20 + I-09.23: screenshots per language (en, ru, es) × viewport (375, 1280) × theme (light, dark) of the main
// screens, compared with the baselines in e2e/visual/__screenshots__/<project>/, and an axe colour-contrast scan of
// each screen (0 violations of any impact). `npm run test:visual` compares; after an intentional change
// `npm run test:visual:update` rewrites them (review the diff in git before committing).
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { htmlReport } from '../axe.js';
import { settled, signedInAs, useDeviceLanguage } from './screens.js';

// Things that differ between runs: the unique sign-up address, the map embed, today's date.
const unstable = (page) => [page.locator('input[type="email"]'), page.locator('iframe'), page.locator('time')];

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.metadata.lang === 'en-XA', 'en-XA is for the layout walk, not for baselines');
});

/** axe `color-contrast` only (the full rule set runs in e2e/tests/a11y.spec.js); the cross-origin map is skipped. */
async function expectContrast(page, testInfo, name) {
  const { violations } = await new AxeBuilder({ page }).withRules(['color-contrast']).exclude('iframe').analyze();
  if (violations.length) {
    await testInfo.attach(`contrast-${name}.html`, { body: htmlReport(name, page.url(), violations), contentType: 'text/html' });
  }
  const found = violations.flatMap((v) => v.nodes.map((n) => `${n.target.join(' ')}: ${n.any[0]?.message || v.help}`));
  expect.soft(found, `colour contrast on ${name} (${testInfo.project.name})`).toEqual([]);
}

// DS-10: one primary action per screen. Exceptions: the landing page (header Sign up + hero Get started share one
// action, and the pricing cards each have their own); listed here so a new one is a decision, not an accident.
const PRIMARY_EXCEPTIONS = new Set(['landing']);

async function expectOnePrimary(page, testInfo, name) {
  if (PRIMARY_EXCEPTIONS.has(name)) return;
  const count = await page.locator('.btn-primary:visible').count();
  expect.soft(count, `primary buttons on ${name} (${testInfo.project.name})`).toBeLessThanOrEqual(1);
}

async function check(page, testInfo, name) {
  await expect.soft(page).toHaveScreenshot(`${name}.png`, { fullPage: name === 'landing', mask: unstable(page) });
  await expectContrast(page, testInfo, name);
  await expectOnePrimary(page, testInfo, name);
}

test('landing', async ({ page }, testInfo) => {
  await useDeviceLanguage(page, testInfo.project.metadata.lang);
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await check(page, testInfo, 'landing');
});

test('values, goal editor, report, settings', async ({ page }, testInfo) => {
  const { lang, theme } = testInfo.project.metadata;
  const { value, goal } = await signedInAs(page, lang, `visual-${lang}-${theme}`, { verified: true, theme });
  for (const [name, path] of [
    ['values', '/app/values'], ['value', `/app/values/${value._id}`], ['goal-editor', `/app/goals/${goal._id}?edit=targets`],
    ['report', '/app/report'], ['settings', '/settings'],
  ]) {
    await page.goto(path);
    await settled(page);
    await check(page, testInfo, name);
  }
});
