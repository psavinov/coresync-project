// DS-09: the design gallery (/dev/design) section by section, in the en projects only (375 / 768 / 1280 × light / dark).
// A tighter per-pixel threshold than the screens suite, so token retunes (a slightly different blue) show up here.
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const SECTIONS = ['colours', 'type', 'shape', 'buttons', 'forms', 'cards', 'chips', 'feedback', 'overlays', 'hints', 'imagery', 'icons'];

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.metadata.lang !== 'en', 'the gallery has no translated text');
});

test('design gallery', async ({ page }, testInfo) => {
  await page.goto('/dev/design');
  await expect(page.getByRole('heading', { level: 1, name: 'Design gallery' })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  const reject = page.getByRole('button', { name: 'Reject all' });   // the cookie notice would cover the sections
  if (await reject.isVisible()) await reject.click();
  await expect(reject).toBeHidden();
  // The fixed header would cover section tops (CSSOM, since the CSP blocks inline style tags).
  await page.evaluate(() => { document.getElementById('header').style.visibility = 'hidden'; });
  for (const id of SECTIONS) {
    const section = page.locator(`[data-gallery-section="${id}"]`);
    await section.scrollIntoViewIfNeeded();
    await expect.soft(section).toHaveScreenshot(`gallery-${id}.png`, { threshold: 0.05 });
  }
  const { violations } = await new AxeBuilder({ page }).include('[data-gallery-section]').withRules(['color-contrast']).analyze();
  const found = violations.flatMap((v) => v.nodes.map((n) => `${n.target.join(' ')}: ${n.any[0]?.message || v.help}`));
  // The ramp swatches and the contrast table show raw colours on purpose; everything else must pass.
  expect.soft(found.filter((f) => !/rampStep|pair|surface/.test(f)), `colour contrast (${testInfo.project.name})`).toEqual([]);
});
