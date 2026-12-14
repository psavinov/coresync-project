// DS-25: each hero image pinned with ?hero=, in its own theme, at every width of the en projects (375 / 768 / 1280),
// with axe colour contrast over the hero text.
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const SETS = { light: ['L1', 'L2', 'L3', 'L4', 'L5'], dark: ['D1', 'D2', 'D3', 'D4', 'D5'] };

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.metadata.lang !== 'en', 'one language is enough for the photos');
});

test('hero images', async ({ page }, testInfo) => {
  for (const id of SETS[testInfo.project.metadata.theme]) {
    await page.goto(`/?hero=${id}`);
    const reject = page.getByRole('button', { name: 'Reject all' });
    // The notice appears after first paint on the first visit; answer it so it doesn't cover the first shot.
    if (await reject.waitFor({ timeout: 2000 }).then(() => true, () => false)) await reject.click();
    await expect(reject).toBeHidden();
    const hero = page.locator('#main');
    await expect(hero.locator('picture')).toHaveAttribute('data-hero-id', id);
    await expect.poll(() => hero.locator('img').evaluate((el) => el.complete && el.naturalWidth > 0)).toBe(true);
    await page.evaluate(() => document.fonts.ready);
    await expect.soft(hero).toHaveScreenshot(`hero-${id}.png`);
    // axe can't measure text over a photo (it reports those as incomplete); the per-pixel proof is images.test.js.
    const { violations } = await new AxeBuilder({ page }).include('#main').withRules(['color-contrast']).analyze();
    expect.soft(violations.flatMap((v) => v.nodes.map((n) => n.target.join(' '))), `contrast ${id}`).toEqual([]);
  }
});
