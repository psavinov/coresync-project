// Random hero per theme (DS-25): one image per page load, only the active theme's, and a theme switch downloads only
// the paired image. Runs against the E2E build, where ?hero= pinning is allowed (VITE_HERO_PIN=1).
import { test, expect } from '@playwright/test';

const heroRequests = (page) => {
  const urls = [];
  page.on('request', (request) => { if (request.url().includes('/img/hero/')) urls.push(new URL(request.url()).pathname); });
  return urls;
};

for (const width of [375, 768, 1280]) {
  for (const scheme of ['light', 'dark']) {
    test(`${width}px ${scheme}: exactly one hero image, from the ${scheme} set, in the size for the width`, async ({ browser }) => {
      const context = await browser.newContext({ viewport: { width, height: 800 }, colorScheme: scheme, serviceWorkers: 'block' });
      const page = await context.newPage();
      try {
        const urls = heroRequests(page);
        await page.goto('/');
        const img = page.locator('#main picture img');
        await expect(img).toHaveCount(1);
        await expect.poll(() => img.evaluate((el) => el.complete && el.naturalWidth > 0)).toBe(true);
        await page.waitForTimeout(300);
        expect(urls).toHaveLength(1);
        const size = width <= 767 ? 'sm' : width <= 1280 ? 'md' : 'lg';
        expect(urls[0]).toMatch(new RegExp(`^/img/hero/${scheme === 'dark' ? 'D' : 'L'}[1-5]-${size}\\.avif$`));
        // The same session keeps its image after a reload.
        await page.reload();
        await expect.poll(() => img.evaluate((el) => el.currentSrc)).toContain(urls[0]);
      } finally {
        await context.close();
      }
    });
  }
}

test('a theme switch downloads only the paired image and keeps one picture after the fade', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: 'light', serviceWorkers: 'block' });
  const page = await context.newPage();
  try {
    const urls = heroRequests(page);
    await page.goto('/?hero=L2');
    await expect(page.locator('#main picture')).toHaveAttribute('data-hero-id', 'L2');
    await page.emulateMedia({ colorScheme: 'dark' });          // System theme follows the OS live
    await expect(page.locator('html')).toHaveAttribute('data-bs-theme', 'dark');
    await expect(page.locator('#main picture')).toHaveCount(1);
    await expect(page.locator('#main picture')).toHaveAttribute('data-hero-id', 'D5');
    expect(urls).toEqual(['/img/hero/L2-md.avif', '/img/hero/D5-md.avif']);
  } finally {
    await context.close();
  }
});
